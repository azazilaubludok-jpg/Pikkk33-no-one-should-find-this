class_name WalkerLeg
extends Node3D
## Одна нога шагохода: бедро + голень, собственная двухзвенная IK,
## шаг по дуге к новой точке и облачко пыли при касании земли.
##
## Все визуальные части — top_level-узлы в мировых координатах:
## стопа стоит на земле независимо от движения корпуса.

signal foot_planted(leg: WalkerLeg, foot_pos: Vector3, strength: float)

## Точка крепления бедра в системе координат корпуса (Body).
var hip_local: Vector3 = Vector3.ZERO
## Точка покоя стопы относительно центра шагохода (только X и Z, без наклона корпуса).
var rest_local: Vector3 = Vector3.ZERO
## Группа треноги (0 или 1). Ноги одной группы шагают вместе.
var gait_group: int = 0
var thigh_length: float = 6.5
var shin_length: float = 8.0
## Материалы, общие для всего шагохода (ключи: frame, joint, metal, accent, dust).
var materials: Dictionary = {}
var terrain: TerrainManager

## Текущая точка опоры (где стопа стоит или куда приземлится).
var foot_position: Vector3 = Vector3.ZERO
var is_stepping: bool = false
var step_progress: float = 0.0

var _step_from := Vector3.ZERO
var _step_to := Vector3.ZERO
var _step_duration := 0.8
var _step_height := 1.5
var _foot_current := Vector3.ZERO

var _hip_node: Node3D
var _thigh_node: Node3D
var _knee_node: Node3D
var _shin_node: Node3D
var _foot_node: Node3D
var _dust: CPUParticles3D


func _ready() -> void:
	_build_visuals()


# --- Логика шага -------------------------------------------------------------

func place_foot(pos: Vector3) -> void:
	foot_position = pos
	_foot_current = pos
	is_stepping = false
	step_progress = 0.0


## Горизонтальное расстояние от стопы до её точки покоя.
func horizontal_error(rest_world: Vector3) -> float:
	return Vector2(foot_position.x - rest_world.x, foot_position.z - rest_world.z).length()


func begin_step(target: Vector3, duration: float, height: float) -> void:
	if is_stepping:
		return
	is_stepping = true
	step_progress = 0.0
	_step_from = foot_position
	_step_to = target
	_step_duration = maxf(duration, 0.1)
	_step_height = height


## Корректирует цель шага на лету (если шагоход повернул во время шага).
func retarget(target: Vector3) -> void:
	if is_stepping:
		_step_to = target


## Точка опоры без подъёма ноги — используется для расчёта высоты и наклона корпуса.
func get_support_point() -> Vector3:
	if not is_stepping:
		return foot_position
	return _step_from.lerp(_step_to, _ease(step_progress))


func tick(delta: float) -> void:
	if not is_stepping:
		_foot_current = foot_position
		return
	step_progress = minf(step_progress + delta / _step_duration, 1.0)
	var t := step_progress
	var p := _step_from.lerp(_step_to, _ease(t))
	var ground := p.y
	if terrain != null:
		ground = maxf(p.y, terrain.get_height(p.x, p.z))
	p.y = ground + sin(t * PI) * _step_height
	_foot_current = p
	if step_progress >= 1.0:
		is_stepping = false
		var dist := Vector2(_step_to.x - _step_from.x, _step_to.z - _step_from.z).length()
		foot_position = _step_to
		_foot_current = foot_position
		_emit_dust()
		foot_planted.emit(self, foot_position, clampf(dist / 4.0, 0.25, 1.0))


# --- IK и отрисовка ----------------------------------------------------------

## Двухзвенная IK: по положению бедра и стопы находит колено и выставляет сегменты.
func solve(body_xf: Transform3D, yaw: float) -> void:
	if _thigh_node == null:
		return
	var a := thigh_length
	var b := shin_length
	var hip := body_xf * hip_local
	var to_foot := _foot_current - hip
	var dist := to_foot.length()
	var dir := Vector3.DOWN
	if dist > 0.001:
		dir = to_foot / dist
	dist = clampf(dist, absf(a - b) + 0.05, a + b - 0.05)

	# Колено выгибается вверх и наружу, как у насекомого.
	var outward := Vector3(rest_local.x, 0.0, rest_local.z)
	if outward.length_squared() > 0.0001:
		outward = outward.normalized()
	var pole := body_xf.basis * (outward * 0.6 + Vector3.UP)
	var bend := pole - dir * pole.dot(dir)
	if bend.length_squared() < 0.0001:
		bend = body_xf.basis.y
	bend = bend.normalized()

	# Теорема косинусов: угол между направлением на стопу и бедром.
	var cos_a := clampf((a * a + dist * dist - b * b) / (2.0 * a * dist), -1.0, 1.0)
	var sin_a := sqrt(maxf(0.0, 1.0 - cos_a * cos_a))
	var knee := hip + dir * (a * cos_a) + bend * (a * sin_a)
	var foot := hip + dir * dist
	var side_axis := dir.cross(bend).normalized()

	var thigh_basis := _segment_basis(knee - hip, side_axis)
	_hip_node.global_transform = Transform3D(body_xf.basis.orthonormalized(), hip)
	_thigh_node.global_transform = Transform3D(thigh_basis, hip)
	_knee_node.global_transform = Transform3D(thigh_basis, knee)
	_shin_node.global_transform = Transform3D(_segment_basis(foot - knee, side_axis), knee)
	_foot_node.global_transform = Transform3D(Basis(Vector3.UP, yaw), foot)


## Базис сегмента: локальная -Z смотрит вдоль сегмента, +Y — «вверх» в плоскости ноги.
static func _segment_basis(segment: Vector3, side_axis: Vector3) -> Basis:
	if segment.length_squared() < 0.000001:
		return Basis()
	var z := -segment.normalized()
	var up := side_axis.cross(-z)
	if up.dot(Vector3.UP) < 0.0:
		up = -up
	var x := up.cross(z)
	if x.length_squared() < 0.000001:
		return Basis()
	x = x.normalized()
	var y := z.cross(x)
	return Basis(x, y, z)


static func _ease(t: float) -> float:
	return t * t * (3.0 - 2.0 * t)


func _emit_dust() -> void:
	if _dust == null:
		return
	_dust.global_position = foot_position + Vector3.UP * 0.3
	_dust.restart()


# --- Построение геометрии ----------------------------------------------------

func _build_visuals() -> void:
	var frame := _mat("frame")
	var joint := _mat("joint")
	var metal := _mat("metal")
	var accent := _mat("accent")

	_hip_node = _make_pivot("Hip")
	_add_mesh(_hip_node, _box(Vector3(1.8, 1.8, 1.8)), Vector3.ZERO, joint)

	_thigh_node = _make_pivot("Thigh")
	_add_mesh(_thigh_node, _box(Vector3(1.0, 1.3, thigh_length)), Vector3(0.0, 0.0, -thigh_length * 0.5), frame)
	_add_mesh(_thigh_node, _box(Vector3(0.4, 0.4, thigh_length * 0.7)), Vector3(0.0, 0.85, -thigh_length * 0.5), metal)
	_add_mesh(_thigh_node, _box(Vector3(1.2, 0.3, thigh_length * 0.5)), Vector3(0.0, -0.75, -thigh_length * 0.45), accent)

	_knee_node = _make_pivot("Knee")
	_add_mesh(_knee_node, _box(Vector3(1.6, 1.6, 1.6)), Vector3.ZERO, joint)

	_shin_node = _make_pivot("Shin")
	_add_mesh(_shin_node, _box(Vector3(0.85, 1.0, shin_length * 0.8)), Vector3(0.0, 0.0, -shin_length * 0.4), frame)
	_add_mesh(_shin_node, _box(Vector3(0.3, 0.3, shin_length * 0.6)), Vector3(0.0, 0.65, -shin_length * 0.4), metal)
	_add_mesh(_shin_node, _box(Vector3(0.55, 0.6, shin_length * 0.25)), Vector3(0.0, 0.0, -shin_length * 0.875), metal)

	_foot_node = _make_pivot("Foot")
	_add_mesh(_foot_node, _box(Vector3(2.0, 0.45, 2.0)), Vector3(0.0, 0.22, 0.0), joint)
	_add_mesh(_foot_node, _box(Vector3(1.2, 0.6, 1.2)), Vector3(0.0, 0.7, 0.0), frame)

	_dust = create_dust_emitter(_mat("dust"))
	_dust.name = "Dust"
	add_child(_dust)


func _mat(key: String) -> Material:
	var m: Material = materials.get(key, null)
	return m


func _make_pivot(node_name: String) -> Node3D:
	var n := Node3D.new()
	n.name = node_name
	n.top_level = true
	add_child(n)
	return n


func _add_mesh(parent: Node3D, mesh: Mesh, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	return mi


static func _box(size: Vector3) -> BoxMesh:
	var box := BoxMesh.new()
	box.size = size
	return box


## Одноразовый выброс пыли из маленьких кубиков (перезапускается при каждом касании).
static func create_dust_emitter(material: Material) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.emitting = false
	p.one_shot = true
	p.amount = 28
	p.lifetime = 1.8
	p.explosiveness = 0.95
	p.randomness = 0.4
	p.local_coords = false
	p.top_level = true
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	var mesh := BoxMesh.new()
	mesh.size = Vector3(0.6, 0.6, 0.6)
	mesh.material = material
	p.mesh = mesh

	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = 1.0
	p.direction = Vector3.UP
	p.spread = 75.0
	p.initial_velocity_min = 2.0
	p.initial_velocity_max = 5.0
	p.gravity = Vector3(0.0, -1.5, 0.0)
	p.damping_min = 2.0
	p.damping_max = 3.5
	p.scale_amount_min = 0.6
	p.scale_amount_max = 1.6

	var curve := Curve.new()
	curve.add_point(Vector2(0.0, 0.4))
	curve.add_point(Vector2(0.3, 1.0))
	curve.add_point(Vector2(1.0, 0.8))
	p.scale_amount_curve = curve

	var gradient := Gradient.new()
	gradient.offsets = PackedFloat32Array([0.0, 0.6, 1.0])
	gradient.colors = PackedColorArray([
		Color(0.92, 0.74, 0.52, 0.85),
		Color(0.86, 0.66, 0.45, 0.45),
		Color(0.80, 0.60, 0.42, 0.0),
	])
	p.color_ramp = gradient
	return p
