class_name CameraRig
extends Node3D
## Камера от третьего лица: орбита вокруг шагохода мышью (курсор захвачен),
## колесо — зум, Esc — освободить курсор, клик ЛКМ — снова захватить.
## Тряска камеры при касании ногой земли (add_impact / add_trauma).

@export var mouse_sensitivity: float = 0.0025
@export var start_distance: float = 34.0
@export var min_distance: float = 14.0
@export var max_distance: float = 90.0
@export var zoom_step: float = 4.0
@export var zoom_smoothing: float = 8.0
@export var follow_smoothing: float = 5.0
@export var pivot_height: float = 3.0
@export var start_pitch_deg: float = -22.0
@export var min_pitch_deg: float = -80.0
@export var max_pitch_deg: float = 5.0
## Поворачивать камеру вместе с шагоходом, когда он меняет курс.
@export var follow_target_rotation: bool = true
## Минимальная высота камеры над землёй.
@export var ground_clearance: float = 2.0

@export_group("Тряска")
@export var shake_offset: float = 0.9
@export var shake_roll_deg: float = 1.2
@export var trauma_decay: float = 1.6
@export var impact_trauma: float = 0.2

var target: Node3D
var terrain: TerrainManager

var _yaw: float = 0.0
var _pitch: float = 0.0
var _distance: float = 34.0
var _target_distance: float = 34.0
var _pivot: Vector3 = Vector3.ZERO
var _last_target_yaw: float = 0.0
var _trauma: float = 0.0
var _time: float = 0.0
var _noise := FastNoiseLite.new()

@onready var camera: Camera3D = $Camera3D


func _ready() -> void:
	# Камера обновляется после шагохода, чтобы не было дрожания.
	process_priority = 100
	_pitch = deg_to_rad(start_pitch_deg)
	_distance = start_distance
	_target_distance = start_distance
	_noise.seed = 4242
	_noise.frequency = 0.5
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func setup(p_target: Node3D, p_terrain: TerrainManager) -> void:
	target = p_target
	terrain = p_terrain
	_last_target_yaw = target.global_rotation.y
	_yaw = _last_target_yaw
	_pivot = target.global_position + Vector3.UP * pivot_height
	_update_transform()


## Удар ноги о землю (strength 0..~1.25).
func add_impact(strength: float) -> void:
	add_trauma(strength * impact_trauma)


func add_trauma(amount: float) -> void:
	_trauma = clampf(_trauma + amount, 0.0, 1.0)


func _unhandled_input(event: InputEvent) -> void:
	var motion := event as InputEventMouseMotion
	if motion != null:
		if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
			_yaw -= motion.relative.x * mouse_sensitivity
			_pitch = clampf(_pitch - motion.relative.y * mouse_sensitivity, deg_to_rad(min_pitch_deg), deg_to_rad(max_pitch_deg))
		return

	var button := event as InputEventMouseButton
	if button != null:
		if button.pressed:
			match button.button_index:
				MOUSE_BUTTON_WHEEL_UP:
					_target_distance = maxf(min_distance, _target_distance - zoom_step)
				MOUSE_BUTTON_WHEEL_DOWN:
					_target_distance = minf(max_distance, _target_distance + zoom_step)
				MOUSE_BUTTON_LEFT:
					if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
						Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		return

	if event.is_action_pressed("release_mouse"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _process(delta: float) -> void:
	if target == null or not is_instance_valid(target):
		return
	_time += delta

	if follow_target_rotation:
		var target_yaw := target.global_rotation.y
		_yaw += wrapf(target_yaw - _last_target_yaw, -PI, PI)
		_last_target_yaw = target_yaw

	var desired_pivot := target.global_position + Vector3.UP * pivot_height
	_pivot = _pivot.lerp(desired_pivot, 1.0 - exp(-follow_smoothing * delta))
	_distance = lerpf(_distance, _target_distance, 1.0 - exp(-zoom_smoothing * delta))
	_update_transform()
	_update_shake(delta)


func _update_transform() -> void:
	var offset := Basis.from_euler(Vector3(_pitch, _yaw, 0.0)) * Vector3(0.0, 0.0, _distance)
	var cam_pos := _pivot + offset
	if terrain != null:
		var min_y := terrain.get_height(cam_pos.x, cam_pos.z) + ground_clearance
		if cam_pos.y < min_y:
			cam_pos.y = min_y
	global_transform = Transform3D(_look_basis(_pivot - cam_pos), cam_pos)


func _update_shake(delta: float) -> void:
	_trauma = maxf(_trauma - trauma_decay * delta, 0.0)
	var s := _trauma * _trauma
	var t := _time * 25.0
	camera.h_offset = _noise.get_noise_2d(t, 0.0) * shake_offset * s
	camera.v_offset = _noise.get_noise_2d(0.0, t) * shake_offset * s
	camera.rotation.z = deg_to_rad(shake_roll_deg) * s * _noise.get_noise_2d(t, 100.0)


static func _look_basis(direction: Vector3) -> Basis:
	if direction.length_squared() < 0.000001:
		return Basis()
	var z := -direction.normalized()
	var x := Vector3.UP.cross(z)
	if x.length_squared() < 0.000001:
		x = Vector3.RIGHT
	x = x.normalized()
	var y := z.cross(x)
	return Basis(x, y, z)
