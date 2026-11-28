extends Node3D
## Точка входа: связывает мир, шагоход, камеру и HUD.

## Запасная раскладка клавиш: если в project.godot чего-то нет, действие создаётся здесь.
## Используются физические коды клавиш — управление работает и в русской раскладке.
const DEFAULT_ACTIONS := {
	"move_forward": [KEY_W, KEY_UP],
	"move_backward": [KEY_S, KEY_DOWN],
	"turn_left": [KEY_A, KEY_LEFT],
	"turn_right": [KEY_D, KEY_RIGHT],
	"sprint": [KEY_SHIFT],
	"refuel": [KEY_R],
	"release_mouse": [KEY_ESCAPE],
}

@onready var terrain: TerrainManager = $TerrainManager
@onready var walker: Walker = $Walker
@onready var camera_rig: CameraRig = $CameraRig
@onready var hud: Hud = $HUD


func _ready() -> void:
	ensure_input_actions()
	terrain.target = walker
	# Ближайшие чанки строим сразу, остальные догрузятся в фоне по несколько за кадр.
	terrain.generate_around(walker.global_position, 2)
	walker.setup(terrain)
	camera_rig.setup(walker, terrain)
	walker.foot_impact.connect(camera_rig.add_impact)
	hud.bind_walker(walker)


func _unhandled_input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if key != null and key.pressed and not key.echo and key.physical_keycode == KEY_F11:
		var mode := DisplayServer.window_get_mode()
		if mode == DisplayServer.WINDOW_MODE_FULLSCREEN or mode == DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
		else:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)


static func ensure_input_actions() -> void:
	for action in DEFAULT_ACTIONS:
		if InputMap.has_action(action):
			continue
		InputMap.add_action(action)
		for keycode in DEFAULT_ACTIONS[action]:
			var ev := InputEventKey.new()
			ev.physical_keycode = keycode
			InputMap.action_add_event(action, ev)
