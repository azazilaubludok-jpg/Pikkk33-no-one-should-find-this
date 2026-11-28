class_name Hud
extends CanvasLayer
## Простой HUD: топливо, скорость, пройденное расстояние, подсказки.

const LOW_FUEL_RATIO := 0.2

var walker: Walker

@onready var fuel_label: Label = $Panel/VBox/FuelLabel
@onready var fuel_bar: ProgressBar = $Panel/VBox/FuelBar
@onready var speed_label: Label = $Panel/VBox/SpeedLabel
@onready var distance_label: Label = $Panel/VBox/DistanceLabel
@onready var status_label: Label = $Panel/VBox/StatusLabel


func _ready() -> void:
	status_label.visible = false


func bind_walker(p_walker: Walker) -> void:
	walker = p_walker
	var fuel := walker.fuel
	fuel.fuel_changed.connect(_on_fuel_changed)
	_on_fuel_changed(fuel.amount, fuel.capacity)


func _process(_delta: float) -> void:
	if walker == null:
		return
	var v := absf(walker.speed)
	var text := "Скорость: %.1f м/с  (%d км/ч)" % [v, roundi(v * 3.6)]
	if walker.speed < -0.05:
		text += "  · задний ход"
	elif walker.is_sprinting:
		text += "  · ФОРСАЖ"
	speed_label.text = text
	distance_label.text = "Пройдено: " + _format_distance(walker.distance_travelled)


func _on_fuel_changed(current: float, maximum: float) -> void:
	var ratio := current / maximum if maximum > 0.0 else 0.0
	fuel_bar.value = ratio * 100.0
	fuel_label.text = "Топливо: %d%%" % roundi(ratio * 100.0)
	fuel_bar.modulate = Color(1.0, 0.45, 0.35) if ratio < LOW_FUEL_RATIO else Color.WHITE
	status_label.visible = current <= 0.0


static func _format_distance(meters: float) -> String:
	if meters < 1000.0:
		return "%d м" % roundi(meters)
	return "%.2f км" % (meters / 1000.0)
