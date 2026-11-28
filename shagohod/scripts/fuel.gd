class_name Fuel
extends Node
## Топливный бак шагохода. Отдельный компонент, чтобы позже его могли
## пополнять модули, бочки на карте, торговцы и т.п.

signal fuel_changed(current: float, maximum: float)
signal depleted
signal refilled

@export var capacity: float = 100.0
@export_range(0.0, 1.0) var start_ratio: float = 1.0

var amount: float = 0.0


func _ready() -> void:
	amount = capacity * start_ratio
	fuel_changed.emit(amount, capacity)


## Тратит топливо. Возвращает, сколько реально списано.
func consume(value: float) -> float:
	if value <= 0.0 or amount <= 0.0:
		return 0.0
	var used := minf(value, amount)
	amount -= used
	if amount <= 0.0001:
		amount = 0.0
	fuel_changed.emit(amount, capacity)
	if amount <= 0.0:
		depleted.emit()
	return used


## Добавляет топливо (не больше вместимости).
func add(value: float) -> void:
	if value <= 0.0:
		return
	amount = minf(amount + value, capacity)
	fuel_changed.emit(amount, capacity)


## Полная заправка.
func refill() -> void:
	amount = capacity
	fuel_changed.emit(amount, capacity)
	refilled.emit()


func is_empty() -> bool:
	return amount <= 0.0


func get_ratio() -> float:
	if capacity <= 0.0:
		return 0.0
	return amount / capacity
