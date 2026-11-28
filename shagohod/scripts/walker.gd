class_name Walker
extends Node3D
## Гигантский шагоход.
##
## Корневой узел хранит положение по XZ, высоту корпуса и курс (поворот вокруг Y).
## Узел Body дополнительно наклоняется по тангажу и крену под рельеф.
## Шесть ног (WalkerLeg) шагают походкой-треногой и сами решают IK.
## Будущие модули крепятся к Body/ModuleMount — см. attach_module().

signal foot_impact(strength: float)

## Раскладка ног: [крепление бедра в системе корпуса, точка покоя стопы (X, Z), группа треноги].
## Тренога A (0): левая передняя, правая средняя, левая задняя.
## Тренога B (1): правая передняя, левая средняя, правая задняя.
const LEG_LAYOUT := [
	[Vector3(-2.9, -0.6, -4.0), Vector2(-7.5, -8.0), 0],  # 0 — левая передняя
	[Vector3(2.9, -0.6, -4.0), Vector2(7.5, -8.0), 1],    # 1 — правая передняя
	[Vector3(-3.2, -0.6, 0.0), Vector2(-9.0, 0.0), 1],    # 2 — левая средняя
	[Vector3(3.2, -0.6, 0.0), Vector2(9.0, 0.0), 0],      # 3 — правая средняя
	[Vector3(-2.9, -0.6, 4.0), Vector2(-7.5, 8.0), 0],    # 4 — левая задняя
	[Vector3(2.9, -0.6, 4.0), Vector2(7.5, 8.0), 1],      # 5 — правая задняя
]
const FRONT_BACK_SPAN := 16.0
const LEFT_RIGHT_SPAN := 16.0
## Примерный радиус от центра до стоп — для оценки скорости стоп при повороте.
const FOOT_RADIUS := 9.0

@export_group("Движение")
@export var walk_speed: float = 3.5
@export var sprint_speed: float = 6.0
@export var reverse_speed: float = 2.0
## Разгон, м/с². Маленькое значение = тяжёлый инерционный ход.
@export var acceleration: float = 0.8
@export var braking: float = 1.5
@export var turn_speed_deg: float = 18.0
@export var turn_acceleration_deg: float = 16.0

@export_group("Корпус и ноги")
@export var ride_height: float = 6.5
@export var thigh_length: float = 6.5
@export var shin_length: float = 8.0
@export var max_tilt_deg: float = 15.0
@export var tilt_smoothing: float = 2.5
@export var height_smoothing: float = 3.0

@export_group("Топливо")
@export var fuel_per_meter: float = 0.12
@export var sprint_fuel_multiplier: float = 2.5
@export var turn_fuel_per_second: float = 0.1

var terrain: TerrainManager
var legs: Array[WalkerLeg] = []
## Текущая скорость вдоль курса, м/с (отрицательная — задний ход).
var speed: float = 0.0
## Текущая угловая скорость поворота, рад/с.
var turn_rate: float = 0.0
## Курс, рад (0 — смотрим в -Z).
var heading: float = 0.0
var velocity: Vector3 = Vector3.ZERO
var distance_travelled: float = 0.0
var is_sprinting: bool = false

var _planar_pos: Vector3 = Vector3.ZERO
var _body_height: float = 0.0
var _pitch: float = 0.0
var _roll: float = 0.0
var _accel_smoothed: float = 0.0
var _last_group: int = 1
var _initialized: bool = false
var _materials: Dictionary = {}
var _exhausts: Array[CPUParticles3D] = []

@onready var body: Node3D = $Body
@onready var legs_root: Node3D = $Legs
@onready var module_mount: Marker3D = $Body/ModuleMount
@onready var fuel: Fuel = $Fuel


func _ready() -> void:
	_materials = _create_materials()
	_build_body()
	_create_legs()


## Вызывается из main.gd, когда мир готов: ставит ноги на землю.
func setup(p_terrain: TerrainManager) -> void:
	terrain = p_terrain
	_planar_pos = Vector3(global_position.x, 0.0, global_position.z)
	heading = global_rotation.y
	for leg in legs:
		leg.terrain = terrain
		leg.place_foot(_rest_point(leg, _planar_pos, heading, true))
	_update_body_pose(0.0, true)
	var body_xf := body.global_transform
	for leg in legs:
		leg.solve(body_xf, heading)
	_initialized = true


func _process(delta: float) -> void:
	if not _initialized:
		return
	delta = minf(delta, 0.05)
	_update_motion(delta)
	_update_gait()
	for leg in legs:
		leg.tick(delta)
	_update_body_pose(delta, false)
	var body_xf := body.global_transform
	for leg in legs:
		leg.solve(body_xf, heading)
	_update_exhaust()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("refuel"):
		fuel.refill()


## Точка на спине для будущих модулей (турели, склады, постройки).
func get_module_mount() -> Node3D:
	return module_mount


func attach_module(module: Node3D, local_offset: Vector3 = Vector3.ZERO) -> void:
	module_mount.add_child(module)
	module.position = local_offset


# --- Движение ----------------------------------------------------------------

func _update_motion(delta: float) -> void:
	var throttle := Input.get_axis("move_backward", "move_forward")
	var steer := Input.get_axis("turn_right", "turn_left")
	var has_fuel := not fuel.is_empty()

	is_sprinting = has_fuel and throttle > 0.1 and Input.is_action_pressed("sprint")
	var max_speed := sprint_speed if is_sprinting else walk_speed
	if throttle < 0.0:
		max_speed = reverse_speed
	var target_speed := throttle * max_speed if has_fuel else 0.0

	# Тяжёлый разгон и торможение.
	var accelerating := absf(target_speed) > absf(speed) and target_speed * speed >= 0.0
	var rate := acceleration if accelerating else braking
	var previous_speed := speed
	speed = move_toward(speed, target_speed, rate * delta)
	if delta > 0.0:
		_accel_smoothed = lerpf(_accel_smoothed, (speed - previous_speed) / delta, 1.0 - exp(-3.0 * delta))

	# Плавный поворот.
	var max_turn := deg_to_rad(turn_speed_deg) * (0.8 if is_sprinting else 1.0)
	var target_turn := steer * max_turn if has_fuel else 0.0
	turn_rate = move_toward(turn_rate, target_turn, deg_to_rad(turn_acceleration_deg) * delta)
	heading = wrapf(heading + turn_rate * delta, -PI, PI)

	var forward := Vector3(-sin(heading), 0.0, -cos(heading))
	velocity = forward * speed
	_planar_pos += velocity * delta
	distance_travelled += absf(speed) * delta

	# Расход топлива: пропорционален пройденному пути, форсаж — дороже.
	var multiplier := sprint_fuel_multiplier if is_sprinting else 1.0
	var use := absf(speed) * delta * fuel_per_meter * multiplier
	use += absf(turn_rate) / maxf(deg_to_rad(turn_speed_deg), 0.001) * turn_fuel_per_second * delta
	fuel.consume(use)


# --- Походка -----------------------------------------------------------------

func _update_gait() -> void:
	var foot_speed := absf(speed) + absf(turn_rate) * FOOT_RADIUS
	var speed_t := clampf(foot_speed / sprint_speed, 0.0, 1.0)
	# Чем быстрее идём, тем длиннее и быстрее шаг.
	var threshold := clampf(0.8 + foot_speed * 0.75, 1.0, 4.2)
	if foot_speed < 0.1:
		threshold = 0.45  # стоим — ноги аккуратно «подбираются» к точкам покоя
	var duration := lerpf(1.0, 0.55, speed_t)
	var lift := 0.9 + threshold * 0.35

	var count := legs.size()
	var errors := PackedFloat32Array()
	var targets := PackedVector3Array()
	errors.resize(count)
	targets.resize(count)
	for i in count:
		var leg := legs[i]
		errors[i] = leg.horizontal_error(_rest_point(leg, _planar_pos, heading, false))
		targets[i] = _step_target(leg, duration)
		if leg.is_stepping and leg.step_progress < 0.5:
			leg.retarget(targets[i])

	# Состояние групп треноги.
	var group_error := PackedFloat32Array([0.0, 0.0])
	var group_busy: Array[bool] = [false, false]
	var group_early: Array[bool] = [false, false]
	for i in count:
		var leg := legs[i]
		var g := leg.gait_group
		if leg.is_stepping:
			group_busy[g] = true
			if leg.step_progress < 0.5:
				group_early[g] = true
		else:
			group_error[g] = maxf(group_error[g], errors[i])

	# Группа может шагнуть, если сама стоит, а другая уже прошла половину шага.
	var chosen := -1
	for g in 2:
		if group_busy[g] or group_early[1 - g]:
			continue
		if group_error[g] <= threshold:
			continue
		if chosen == -1 or g != _last_group:
			chosen = g
	if chosen != -1:
		for i in count:
			var leg := legs[i]
			if leg.gait_group == chosen and not leg.is_stepping and errors[i] > 0.15:
				leg.begin_step(targets[i], duration, lift)
		_last_group = chosen

	# Аварийный шаг: нога слишком отстала (резкий разворот) — шагает вне очереди.
	var stepping := 0
	for leg in legs:
		if leg.is_stepping:
			stepping += 1
	for i in count:
		if stepping >= 3:
			break
		var leg := legs[i]
		if not leg.is_stepping and errors[i] > threshold * 1.8 + 0.6:
			leg.begin_step(targets[i], duration * 0.8, lift)
			stepping += 1


## Точка покоя стопы для заданного положения и курса шагохода.
func _rest_point(leg: WalkerLeg, planar_pos: Vector3, yaw: float, on_ground: bool) -> Vector3:
	var p := planar_pos + Basis(Vector3.UP, yaw) * leg.rest_local
	p.y = terrain.get_height(p.x, p.z) if on_ground else 0.0
	return p


## Куда поставить ногу: точка покоя к моменту приземления + вынос вперёд по ходу движения.
func _step_target(leg: WalkerLeg, duration: float) -> Vector3:
	var future_heading := heading + turn_rate * duration
	var future_pos := _planar_pos + velocity * duration
	var rest := _rest_point(leg, future_pos, future_heading, false)
	var radial := rest - future_pos
	var point_velocity := velocity + Vector3.UP.cross(radial) * turn_rate
	var target := rest + point_velocity * duration * 0.6
	target.y = terrain.get_height(target.x, target.z)
	return target


# --- Корпус ------------------------------------------------------------------

func _update_body_pose(delta: float, snap: bool) -> void:
	var ys := PackedFloat32Array()
	var sum := 0.0
	for leg in legs:
		var y := leg.get_support_point().y
		ys.append(y)
		sum += y
	var avg := sum / float(legs.size())
	var front := (ys[0] + ys[1]) * 0.5
	var back := (ys[4] + ys[5]) * 0.5
	var left := (ys[0] + ys[2] + ys[4]) / 3.0
	var right := (ys[1] + ys[3] + ys[5]) / 3.0

	var limit := deg_to_rad(max_tilt_deg)
	# Наклон по рельефу + инерция: при разгоне нос чуть задирается, в повороте корпус кренится.
	var target_pitch := atan2(front - back, FRONT_BACK_SPAN) + clampf(_accel_smoothed * 0.04, -0.06, 0.06)
	var target_roll := atan2(right - left, LEFT_RIGHT_SPAN) - turn_rate * speed * 0.04
	target_pitch = clampf(target_pitch, -limit, limit)
	target_roll = clampf(target_roll, -limit, limit)

	# Лёгкое проседание, когда ноги в воздухе.
	var stepping_lift := 0.0
	for leg in legs:
		if leg.is_stepping:
			stepping_lift += sin(leg.step_progress * PI)
	var center_ground := terrain.get_height(_planar_pos.x, _planar_pos.z)
	var target_height := maxf(avg + ride_height, center_ground + ride_height * 0.6) - stepping_lift * 0.07

	if snap:
		_pitch = target_pitch
		_roll = target_roll
		_body_height = target_height
	else:
		var kt := 1.0 - exp(-tilt_smoothing * delta)
		var kh := 1.0 - exp(-height_smoothing * delta)
		_pitch = lerpf(_pitch, target_pitch, kt)
		_roll = lerpf(_roll, target_roll, kt)
		_body_height = lerpf(_body_height, target_height, kh)

	global_transform = Transform3D(Basis(Vector3.UP, heading), Vector3(_planar_pos.x, _body_height, _planar_pos.z))
	body.transform = Transform3D(Basis.from_euler(Vector3(_pitch, 0.0, _roll)), Vector3.ZERO)


func _on_foot_planted(_leg: WalkerLeg, _foot_pos: Vector3, strength: float) -> void:
	foot_impact.emit(strength * (1.25 if is_sprinting else 1.0))


func _update_exhaust() -> void:
	var active := absf(speed) > 0.3 or absf(turn_rate) > 0.05
	for e in _exhausts:
		e.emitting = active


# --- Построение --------------------------------------------------------------

func _create_materials() -> Dictionary:
	var dust := LowPoly.make_particle_material()
	var smoke := LowPoly.make_particle_material()
	return {
		"hull": LowPoly.make_material(Color(0.80, 0.47, 0.22), 0.75, 0.25),
		"hull_light": LowPoly.make_material(Color(0.90, 0.62, 0.36), 0.8, 0.2),
		"accent": LowPoly.make_material(Color(0.60, 0.29, 0.15), 0.85, 0.2),
		"frame": LowPoly.make_material(Color(0.45, 0.27, 0.17), 0.8, 0.3),
		"joint": LowPoly.make_material(Color(0.20, 0.15, 0.12), 0.7, 0.4),
		"dark": LowPoly.make_material(Color(0.16, 0.12, 0.10), 0.8, 0.3),
		"metal": LowPoly.make_material(Color(0.68, 0.60, 0.50), 0.45, 0.6),
		"glass": LowPoly.make_emissive(Color(1.0, 0.72, 0.38), 2.5),
		"lamp": LowPoly.make_emissive(Color(1.0, 0.85, 0.6), 4.0),
		"beacon": LowPoly.make_emissive(Color(1.0, 0.3, 0.1), 5.0),
		"dust": dust,
		"smoke": smoke,
	}


func _create_legs() -> void:
	for i in LEG_LAYOUT.size():
		var data: Array = LEG_LAYOUT[i]
		var hip: Vector3 = data[0]
		var rest: Vector2 = data[1]
		var gait: int = data[2]
		var leg := WalkerLeg.new()
		leg.name = "Leg%d" % i
		leg.hip_local = hip
		leg.rest_local = Vector3(rest.x, 0.0, rest.y)
		leg.gait_group = gait
		leg.thigh_length = thigh_length
		leg.shin_length = shin_length
		leg.materials = _materials
		legs_root.add_child(leg)
		leg.foot_planted.connect(_on_foot_planted)
		legs.append(leg)


func _build_body() -> void:
	# Основной корпус и днище.
	_part(_box(Vector3(6.6, 2.2, 11.0)), Vector3(0.0, 0.0, 0.0), "hull")
	_part(_box(Vector3(4.8, 1.4, 8.5)), Vector3(0.0, -1.6, 0.3), "dark")
	_part(_box(Vector3(4.4, 1.8, 2.0)), Vector3(0.0, -0.2, -6.5), "hull")
	# Боковые бронеплиты.
	for sx in [-1.0, 1.0]:
		var s: float = sx
		_part(_box(Vector3(0.4, 1.6, 9.0)), Vector3(3.4 * s, 0.2, 0.0), "accent")
		# Трубы вдоль бортов.
		_part(LowPoly.flat_cylinder(0.22, 8.0, 6), Vector3(3.75 * s, 0.9, 1.0), "metal", Vector3(90.0, 0.0, 0.0))

	# Кабина с наклонным носом.
	_part(_box(Vector3(4.4, 2.6, 3.8)), Vector3(0.0, 2.0, -3.4), "hull_light")
	_part(_box(Vector3(3.0, 0.4, 2.4)), Vector3(0.0, 3.5, -3.4), "dark")
	var nose := PrismMesh.new()
	nose.size = Vector3(2.2, 2.6, 4.4)
	nose.left_to_right = 1.0
	_part(nose, Vector3(0.0, 2.0, -6.4), "hull_light", Vector3(0.0, -90.0, 0.0))
	# Окна: полоса на наклонной плоскости носа и боковые окна.
	_part(_box(Vector3(3.6, 1.0, 0.12)), Vector3(0.0, 2.31, -6.24), "glass", Vector3(40.2, 0.0, 0.0))
	for sx in [-1.0, 1.0]:
		var s: float = sx
		_part(_box(Vector3(0.12, 0.5, 2.6)), Vector3(2.21 * s, 2.5, -3.4), "glass")
		# Фары.
		_part(_box(Vector3(0.7, 0.4, 0.12)), Vector3(1.5 * s, -0.2, -7.52), "lamp")
	# Антенна с маячком.
	_part(_box(Vector3(0.08, 3.0, 0.08)), Vector3(1.6, 5.0, -3.8), "metal")
	_part(_box(Vector3(0.25, 0.25, 0.25)), Vector3(1.6, 6.55, -3.8), "beacon")

	# Платформа на спине — сюда позже встанут модули.
	_part(_box(Vector3(7.4, 0.35, 6.4)), Vector3(0.0, 1.3, 2.4), "accent")
	for sx in [-1.0, 1.0]:
		var s: float = sx
		for k in 5:
			_part(_box(Vector3(0.18, 0.9, 0.18)), Vector3(3.55 * s, 1.9, -0.5 + float(k) * 1.45), "dark")
		_part(_box(Vector3(0.12, 0.12, 6.2)), Vector3(3.55 * s, 2.3, 2.4), "metal")
	_part(_box(Vector3(7.2, 0.12, 0.12)), Vector3(0.0, 2.3, 5.5), "metal")

	# Выхлопные трубы и задний топливный бак.
	for sx in [-1.0, 1.0]:
		var s: float = sx
		_part(LowPoly.flat_cylinder(0.38, 3.4, 6), Vector3(1.6 * s, 2.8, -1.0), "dark")
		_part(LowPoly.flat_cylinder(0.5, 0.3, 6), Vector3(1.6 * s, 4.5, -1.0), "metal")
		var exhaust := _create_exhaust_emitter()
		exhaust.position = Vector3(1.6 * s, 4.7, -1.0)
		body.add_child(exhaust)
		_exhausts.append(exhaust)
	_part(LowPoly.flat_cylinder(0.85, 5.0, 8), Vector3(0.0, 0.0, 6.3), "hull_light", Vector3(0.0, 0.0, 90.0))
	_part(_box(Vector3(5.4, 0.3, 0.5)), Vector3(0.0, 0.0, 6.3), "dark")

	# Фара-прожектор.
	var spot := SpotLight3D.new()
	spot.name = "Headlight"
	spot.position = Vector3(0.0, -0.2, -7.7)
	spot.rotation_degrees = Vector3(-12.0, 0.0, 0.0)
	spot.light_color = Color(1.0, 0.85, 0.6)
	spot.light_energy = 2.0
	spot.spot_range = 45.0
	spot.spot_angle = 35.0
	spot.shadow_enabled = false
	body.add_child(spot)


func _part(mesh: Mesh, pos: Vector3, mat_key: String, rot_deg: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	var mat: Material = _materials.get(mat_key, null)
	mi.material_override = mat
	mi.position = pos
	mi.rotation_degrees = rot_deg
	body.add_child(mi)
	return mi


static func _box(size: Vector3) -> BoxMesh:
	var box := BoxMesh.new()
	box.size = size
	return box


func _create_exhaust_emitter() -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.name = "Exhaust"
	p.emitting = false
	p.amount = 24
	p.lifetime = 2.5
	p.local_coords = false
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mesh := BoxMesh.new()
	mesh.size = Vector3(0.5, 0.5, 0.5)
	mesh.material = _materials["smoke"]
	p.mesh = mesh
	p.direction = Vector3.UP
	p.spread = 12.0
	p.initial_velocity_min = 2.5
	p.initial_velocity_max = 4.0
	p.gravity = Vector3(0.0, 0.6, 0.0)
	p.damping_min = 0.5
	p.damping_max = 1.0
	p.scale_amount_min = 0.7
	p.scale_amount_max = 1.4
	var curve := Curve.new()
	curve.add_point(Vector2(0.0, 0.3))
	curve.add_point(Vector2(1.0, 1.0))
	p.scale_amount_curve = curve
	var gradient := Gradient.new()
	gradient.offsets = PackedFloat32Array([0.0, 1.0])
	gradient.colors = PackedColorArray([Color(0.30, 0.26, 0.23, 0.7), Color(0.55, 0.48, 0.42, 0.0)])
	p.color_ramp = gradient
	return p
