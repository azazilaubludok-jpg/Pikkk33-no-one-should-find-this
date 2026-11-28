class_name TerrainManager
extends Node3D
## Бесконечная процедурная пустыня.
## Создаёт чанки (TerrainChunk) вокруг цели (шагохода), удаляет дальние
## и отдаёт точную высоту поверхности в любой точке мира через get_height(x, z).

signal chunk_loaded(coord: Vector2i)
signal chunk_unloaded(coord: Vector2i)

const SAND_LOW := Color(0.80, 0.55, 0.33)
const SAND_HIGH := Color(0.94, 0.72, 0.48)
const ROCK_LIGHT := Color(0.63, 0.39, 0.26)
const ROCK_DARK := Color(0.47, 0.28, 0.19)

@export_group("Мир")
@export var world_seed: int = 7331
## Размер чанка в метрах.
@export var chunk_size: float = 64.0
## Количество клеток сетки по стороне чанка (64 / 16 = 4 м на клетку — крупные low-poly грани).
@export var cells_per_chunk: int = 16
## Радиус видимости в чанках.
@export var view_distance: int = 4
## Сколько чанков строить за кадр (чтобы не было подвисаний).
@export var chunks_per_frame: int = 2
## Вокруг этого узла генерируется мир (назначается из main.gd).
@export var target: Node3D

@export_group("Рельеф")
@export var hill_height: float = 9.0
@export var dune_height: float = 6.0
@export var ripple_height: float = 0.45
@export var plateau_height: float = 11.0
@export var spire_height: float = 9.0
## Чем выше порог, тем реже скалы и плато.
@export_range(-1.0, 1.0) var rock_threshold: float = 0.38
## Радиус вокруг старта без скал.
@export var safe_radius: float = 90.0

@export_group("Декорации")
@export_range(0.0, 1.0) var ruin_chance: float = 0.14
@export var rocks_per_chunk_min: int = 2
@export var rocks_per_chunk_max: int = 6

var terrain_material: StandardMaterial3D
var rock_meshes: Array[ArrayMesh] = []
var rock_materials: Array[StandardMaterial3D] = []
var ruin_materials: Array[StandardMaterial3D] = []
var ruin_box: BoxMesh

var _noise_hills := FastNoiseLite.new()
var _noise_dunes := FastNoiseLite.new()
var _noise_ripples := FastNoiseLite.new()
var _noise_rocks := FastNoiseLite.new()
var _noise_detail := FastNoiseLite.new()

var _chunks: Dictionary = {}  # Vector2i -> TerrainChunk
var _queue: Array[Vector2i] = []
var _center := Vector2i(2147483647, 2147483647)


func _ready() -> void:
	_setup_noise()
	_setup_resources()


func _process(_delta: float) -> void:
	if target == null or not is_instance_valid(target):
		return
	var center := world_to_chunk(target.global_position)
	if center != _center:
		_center = center
		_refresh_around(center)
	var built := 0
	while built < chunks_per_frame and not _queue.is_empty():
		var coord: Vector2i = _queue.pop_front()
		if _chunks.has(coord) or not _in_range(coord, _center, float(view_distance)):
			continue
		_create_chunk(coord)
		built += 1


# --- Публичное API -----------------------------------------------------------

## Синхронно строит чанки вокруг точки (используется при старте, чтобы не было пустоты).
func generate_around(world_pos: Vector3, radius: int) -> void:
	var center := world_to_chunk(world_pos)
	for dz in range(-radius, radius + 1):
		for dx in range(-radius, radius + 1):
			var coord := Vector2i(center.x + dx, center.y + dz)
			if not _chunks.has(coord) and _in_range(coord, center, float(radius)):
				_create_chunk(coord)


func world_to_chunk(world_pos: Vector3) -> Vector2i:
	return Vector2i(floori(world_pos.x / chunk_size), floori(world_pos.z / chunk_size))


func get_cell_size() -> float:
	return chunk_size / float(cells_per_chunk)


func is_chunk_loaded(coord: Vector2i) -> bool:
	return _chunks.has(coord)


## Высота поверхности ровно такая, как у треугольников меша (а не «сырой» шум),
## поэтому стопы шагохода стоят точно на земле.
func get_height(x: float, z: float) -> float:
	var s := get_cell_size()
	var gx := x / s
	var gz := z / s
	var ix := floorf(gx)
	var iz := floorf(gz)
	var fx := gx - ix
	var fz := gz - iz
	var x0 := ix * s
	var z0 := iz * s
	var h00 := sample_height(x0, z0)
	var h11 := sample_height(x0 + s, z0 + s)
	if fx >= fz:
		# Треугольник (p00, p10, p11)
		var h10 := sample_height(x0 + s, z0)
		return h00 + (h10 - h00) * fx + (h11 - h10) * fz
	# Треугольник (p00, p11, p01)
	var h01 := sample_height(x0, z0 + s)
	return h00 + (h01 - h00) * fz + (h11 - h01) * fx


## Нормаль поверхности (по конечным разностям).
func get_normal(x: float, z: float) -> Vector3:
	var e := 0.5
	var hl := get_height(x - e, z)
	var hr := get_height(x + e, z)
	var hd := get_height(x, z - e)
	var hu := get_height(x, z + e)
	return Vector3(hl - hr, 2.0 * e, hd - hu).normalized()


## «Сырая» высота из шума в узлах сетки: холмы + дюны + рябь + редкие скалы и плато.
func sample_height(x: float, z: float) -> float:
	var hills := _noise_hills.get_noise_2d(x, z) * hill_height
	# Дюны вытянуты поперёк «ветра»: поворачиваем и растягиваем координаты.
	var u := x * 0.8253 + z * 0.5646
	var v := -x * 0.5646 + z * 0.8253
	var dune_noise := _noise_dunes.get_noise_2d(u * 0.45, v)
	var ridge := 1.0 - absf(dune_noise)
	var dunes := ridge * ridge * dune_height
	var ripples := _noise_ripples.get_noise_2d(x, z) * ripple_height
	var h := hills + dunes + ripples

	var r := _noise_rocks.get_noise_2d(x, z)
	var rock := _rock_mask(r, x, z)
	if rock > 0.0:
		var detail := _noise_detail.get_noise_2d(x, z)
		var spire := smoothstep(rock_threshold + 0.14, rock_threshold + 0.24, r)
		var top := hills + plateau_height + detail * 1.2 + spire * (spire_height + detail * 4.0)
		h = lerpf(h, maxf(h, top), rock)
	return h


## 0..1 — насколько точка относится к скалам/плато.
func rock_factor(x: float, z: float) -> float:
	return _rock_mask(_noise_rocks.get_noise_2d(x, z), x, z)


## Цвет грани: песок светлее на гребнях, темнее в низинах; крутые склоны и плато — камень.
func terrain_color(world_pos: Vector3, normal: Vector3) -> Color:
	var slope := 1.0 - normal.y
	var h01 := clampf((world_pos.y + 8.0) / 24.0, 0.0, 1.0)
	var col := SAND_LOW.lerp(SAND_HIGH, h01)
	var jitter := _hash01(world_pos.x, world_pos.z)
	var rockiness := clampf(smoothstep(0.12, 0.32, slope) + rock_factor(world_pos.x, world_pos.z) * 0.85, 0.0, 1.0)
	col = col.lerp(ROCK_LIGHT.lerp(ROCK_DARK, jitter), rockiness)
	col = col * (0.95 + 0.1 * jitter)
	col.a = 1.0
	return col


# --- Внутреннее --------------------------------------------------------------

func _rock_mask(r: float, x: float, z: float) -> float:
	var mask := smoothstep(rock_threshold, rock_threshold + 0.08, r)
	if mask <= 0.0:
		return 0.0
	var dist := sqrt(x * x + z * z)
	return mask * smoothstep(safe_radius, safe_radius * 1.6, dist)


func _hash01(x: float, z: float) -> float:
	return fposmod(sin(x * 12.9898 + z * 78.233) * 43758.5453, 1.0)


func _setup_noise() -> void:
	_noise_hills.seed = world_seed
	_noise_hills.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_noise_hills.frequency = 0.0018
	_noise_hills.fractal_type = FastNoiseLite.FRACTAL_FBM
	_noise_hills.fractal_octaves = 3

	_noise_dunes.seed = world_seed + 1
	_noise_dunes.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_noise_dunes.frequency = 0.011
	_noise_dunes.fractal_type = FastNoiseLite.FRACTAL_FBM
	_noise_dunes.fractal_octaves = 2
	_noise_dunes.domain_warp_enabled = true
	_noise_dunes.domain_warp_amplitude = 18.0
	_noise_dunes.domain_warp_frequency = 0.01

	_noise_ripples.seed = world_seed + 2
	_noise_ripples.noise_type = FastNoiseLite.TYPE_PERLIN
	_noise_ripples.frequency = 0.06
	_noise_ripples.fractal_type = FastNoiseLite.FRACTAL_NONE

	_noise_rocks.seed = world_seed + 3
	_noise_rocks.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_noise_rocks.frequency = 0.0045
	_noise_rocks.fractal_type = FastNoiseLite.FRACTAL_FBM
	_noise_rocks.fractal_octaves = 2

	_noise_detail.seed = world_seed + 4
	_noise_detail.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_noise_detail.frequency = 0.05
	_noise_detail.fractal_type = FastNoiseLite.FRACTAL_FBM
	_noise_detail.fractal_octaves = 2


func _setup_resources() -> void:
	terrain_material = StandardMaterial3D.new()
	terrain_material.albedo_color = Color.WHITE
	terrain_material.vertex_color_use_as_albedo = true
	terrain_material.vertex_color_is_srgb = true
	terrain_material.roughness = 1.0
	terrain_material.metallic_specular = 0.2

	rock_materials.append(LowPoly.make_material(Color(0.62, 0.39, 0.26), 1.0))
	rock_materials.append(LowPoly.make_material(Color(0.50, 0.31, 0.21), 1.0))
	rock_materials.append(LowPoly.make_material(Color(0.70, 0.48, 0.32), 1.0))

	ruin_materials.append(LowPoly.make_material(Color(0.82, 0.60, 0.41), 1.0))
	ruin_materials.append(LowPoly.make_material(Color(0.68, 0.47, 0.33), 1.0))

	ruin_box = BoxMesh.new()
	ruin_box.size = Vector3.ONE

	var rng := RandomNumberGenerator.new()
	rng.seed = world_seed
	for i in 8:
		rock_meshes.append(LowPoly.rock_mesh(rng))


func _in_range(coord: Vector2i, center: Vector2i, radius: float) -> bool:
	var d := coord - center
	return float(d.x * d.x + d.y * d.y) <= (radius + 0.5) * (radius + 0.5)


func _refresh_around(center: Vector2i) -> void:
	# Ставим в очередь недостающие чанки, ближайшие — первыми.
	for dz in range(-view_distance, view_distance + 1):
		for dx in range(-view_distance, view_distance + 1):
			var coord := Vector2i(center.x + dx, center.y + dz)
			if _in_range(coord, center, float(view_distance)) and not _chunks.has(coord) and not _queue.has(coord):
				_queue.append(coord)
	_queue.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return (a - center).length_squared() < (b - center).length_squared())

	# Удаляем далёкие чанки (с запасом в один чанк, чтобы не мигали на границе).
	for key in _chunks.keys():
		var coord: Vector2i = key
		if not _in_range(coord, center, float(view_distance) + 1.0):
			var chunk: TerrainChunk = _chunks[coord]
			_chunks.erase(coord)
			chunk.queue_free()
			chunk_unloaded.emit(coord)


func _create_chunk(coord: Vector2i) -> void:
	var chunk := TerrainChunk.new()
	chunk.name = "Chunk_%d_%d" % [coord.x, coord.y]
	chunk.build(self, coord)
	add_child(chunk)
	_chunks[coord] = chunk
	chunk_loaded.emit(coord)
