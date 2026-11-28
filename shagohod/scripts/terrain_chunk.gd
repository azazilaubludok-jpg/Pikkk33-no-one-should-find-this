class_name TerrainChunk
extends StaticBody3D
## Один квадрат пустыни: low-poly меш с плоским затенением, коллизия и декорации
## (камни и руины). Создаётся и удаляется TerrainManager.

var coord: Vector2i = Vector2i.ZERO

# Временные буферы геометрии (Packed-массивы передаются по значению,
# поэтому храним их в полях, а не передаём в функции).
var _verts := PackedVector3Array()
var _normals := PackedVector3Array()
var _colors := PackedColorArray()


func build(manager: TerrainManager, p_coord: Vector2i) -> void:
	coord = p_coord
	var size := manager.chunk_size
	var cells := manager.cells_per_chunk
	var step := size / float(cells)
	var origin := Vector3(float(coord.x) * size, 0.0, float(coord.y) * size)
	position = origin

	# 1. Высоты в узлах сетки (в мировых координатах — соседние чанки совпадают по краям).
	var stride := cells + 1
	var heights := PackedFloat32Array()
	heights.resize(stride * stride)
	for j in stride:
		for i in stride:
			heights[j * stride + i] = manager.sample_height(origin.x + float(i) * step, origin.z + float(j) * step)

	# 2. Треугольники. У каждой грани свои вершины и своя нормаль — это и есть flat shading.
	for j in cells:
		for i in cells:
			var x0 := float(i) * step
			var x1 := float(i + 1) * step
			var z0 := float(j) * step
			var z1 := float(j + 1) * step
			var p00 := Vector3(x0, heights[j * stride + i], z0)
			var p10 := Vector3(x1, heights[j * stride + i + 1], z0)
			var p01 := Vector3(x0, heights[(j + 1) * stride + i], z1)
			var p11 := Vector3(x1, heights[(j + 1) * stride + i + 1], z1)
			# Та же диагональ, что и в TerrainManager.get_height().
			_add_face(manager, origin, p00, p10, p11)
			_add_face(manager, origin, p00, p11, p01)

	# 3. Меш.
	var mesh_instance := MeshInstance3D.new()
	mesh_instance.name = "Mesh"
	mesh_instance.mesh = _build_mesh(manager.terrain_material)
	add_child(mesh_instance)

	# 4. Коллизия (точно повторяет меш).
	var shape := ConcavePolygonShape3D.new()
	shape.backface_collision = true
	shape.set_faces(_verts)
	var collision := CollisionShape3D.new()
	collision.name = "Collision"
	collision.shape = shape
	add_child(collision)

	# 5. Декорации.
	_spawn_decorations(manager, origin)

	_verts = PackedVector3Array()
	_normals = PackedVector3Array()
	_colors = PackedColorArray()


func _add_face(manager: TerrainManager, origin: Vector3, a: Vector3, b: Vector3, c: Vector3) -> void:
	var n := (c - a).cross(b - a)
	if n.y < 0.0:
		# Лицевая сторона в Godot — обход по часовой стрелке; нормаль должна смотреть вверх.
		var tmp := b
		b = c
		c = tmp
		n = -n
	n = n.normalized()
	var centroid := (a + b + c) / 3.0 + origin
	var col := manager.terrain_color(centroid, n)
	_verts.append(a)
	_verts.append(b)
	_verts.append(c)
	for k in 3:
		_normals.append(n)
		_colors.append(col)


func _build_mesh(material: Material) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = _verts
	arrays[Mesh.ARRAY_NORMAL] = _normals
	arrays[Mesh.ARRAY_COLOR] = _colors
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.surface_set_material(0, material)
	return mesh


# --- Декорации ---------------------------------------------------------------

func _spawn_decorations(manager: TerrainManager, origin: Vector3) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(Vector3i(coord.x, coord.y, manager.world_seed))
	var size := manager.chunk_size

	# Камни: небольшие группы, в скалистых местах — больше.
	var rocky := manager.rock_factor(origin.x + size * 0.5, origin.z + size * 0.5)
	var groups := rng.randi_range(manager.rocks_per_chunk_min, manager.rocks_per_chunk_max) + int(rocky * 6.0)
	for g in groups:
		var gx := rng.randf_range(2.0, size - 2.0)
		var gz := rng.randf_range(2.0, size - 2.0)
		var in_group := rng.randi_range(1, 3)
		for k in in_group:
			var px := clampf(gx + rng.randf_range(-3.0, 3.0), 0.0, size)
			var pz := clampf(gz + rng.randf_range(-3.0, 3.0), 0.0, size)
			var s := rng.randf_range(0.5, 1.6)
			if k == 0:
				s *= rng.randf_range(1.0, 2.2)
			_place_rock(manager, rng, origin, Vector3(px, 0.0, pz), s)

	# Руины встречаются редко.
	if rng.randf() < manager.ruin_chance:
		_spawn_ruin(manager, rng, origin)


func _place_rock(manager: TerrainManager, rng: RandomNumberGenerator, origin: Vector3, local_pos: Vector3, s: float) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = manager.rock_meshes[rng.randi() % manager.rock_meshes.size()]
	mi.material_override = manager.rock_materials[rng.randi() % manager.rock_materials.size()]
	var gy := manager.get_height(origin.x + local_pos.x, origin.z + local_pos.z)
	mi.position = Vector3(local_pos.x, gy - s * 0.2, local_pos.z)
	mi.rotation = Vector3(rng.randf_range(-0.25, 0.25), rng.randf_range(0.0, TAU), rng.randf_range(-0.25, 0.25))
	mi.scale = Vector3(s * rng.randf_range(0.8, 1.5), s * rng.randf_range(0.6, 1.2), s * rng.randf_range(0.8, 1.5))
	add_child(mi)


## Блок руин: base — высота низа блока над землёй (отрицательная — утоплен в песок).
func _place_block(manager: TerrainManager, origin: Vector3, local_pos: Vector3, block_size: Vector3, rot: Vector3, base: float, mat: Material) -> void:
	var gy := manager.get_height(origin.x + local_pos.x, origin.z + local_pos.z)
	var mi := MeshInstance3D.new()
	mi.mesh = manager.ruin_box
	mi.material_override = mat
	mi.position = Vector3(local_pos.x, gy + base + block_size.y * 0.5, local_pos.z)
	mi.rotation = rot
	mi.scale = block_size
	add_child(mi)


func _spawn_ruin(manager: TerrainManager, rng: RandomNumberGenerator, origin: Vector3) -> void:
	var size := manager.chunk_size
	var cx := rng.randf_range(14.0, size - 14.0)
	var cz := rng.randf_range(14.0, size - 14.0)
	var wx := origin.x + cx
	var wz := origin.z + cz
	# Руины ставим только на относительно ровном песке.
	if manager.get_normal(wx, wz).y < 0.9 or manager.rock_factor(wx, wz) > 0.1:
		return
	var center := Vector3(cx, 0.0, cz)
	var yaw := rng.randf_range(0.0, TAU)
	var basis_yaw := Basis(Vector3.UP, yaw)
	var rot := Vector3(0.0, yaw, 0.0)
	var mat: Material = manager.ruin_materials[rng.randi() % manager.ruin_materials.size()]

	var style := rng.randi_range(0, 2)
	match style:
		0:
			# Колоннада: ряд колонн, часть обломана.
			var count := rng.randi_range(3, 6)
			var spacing := rng.randf_range(3.5, 5.0)
			for p in count:
				var along := (float(p) - float(count - 1) * 0.5) * spacing
				var pos := center + basis_yaw * Vector3(along, 0.0, 0.0)
				var h := rng.randf_range(4.0, 8.0)
				if rng.randf() < 0.35:
					h *= rng.randf_range(0.25, 0.5)
				_place_block(manager, origin, pos, Vector3(1.3, h, 1.3), rot, -0.5, mat)
				if h > 4.0:
					_place_block(manager, origin, pos, Vector3(1.9, 0.5, 1.9), rot, h - 0.5, mat)
		1:
			# Остатки стен прямоугольного строения с проломами.
			var half := rng.randf_range(4.0, 7.0)
			for side in 4:
				if rng.randf() < 0.3:
					continue
				var along_x := side == 0 or side == 3
				var side_offset := Vector3.ZERO
				match side:
					0:
						side_offset = Vector3(0.0, 0.0, -half)
					1:
						side_offset = Vector3(-half, 0.0, 0.0)
					2:
						side_offset = Vector3(half, 0.0, 0.0)
					_:
						side_offset = Vector3(0.0, 0.0, half)
				var seg_count := rng.randi_range(2, 4)
				var seg_len := half * 2.0 / float(seg_count)
				for k in seg_count:
					if rng.randf() < 0.25:
						continue
					var t := (float(k) + 0.5) * seg_len - half
					var local := side_offset + (Vector3(t, 0.0, 0.0) if along_x else Vector3(0.0, 0.0, t))
					var h := rng.randf_range(1.0, 4.5)
					var block := Vector3(seg_len * 0.95, h, 0.9) if along_x else Vector3(0.9, h, seg_len * 0.95)
					_place_block(manager, origin, center + basis_yaw * local, block, rot, -0.4, mat)
		_:
			# Арка: две колонны и перемычка.
			var span := rng.randf_range(4.0, 6.0)
			var h := rng.randf_range(5.0, 8.0)
			for k in 2:
				var sgn := -1.0 if k == 0 else 1.0
				var pos := center + basis_yaw * Vector3(span * 0.5 * sgn, 0.0, 0.0)
				_place_block(manager, origin, pos, Vector3(1.5, h, 1.5), rot, -0.5, mat)
			_place_block(manager, origin, center, Vector3(span + 2.2, 1.1, 1.7), rot, h - 0.5, mat)

	# Обломки вокруг.
	var debris := rng.randi_range(3, 7)
	for k in debris:
		var off := Vector3(rng.randf_range(-9.0, 9.0), 0.0, rng.randf_range(-9.0, 9.0))
		var s := rng.randf_range(0.6, 1.8)
		var tilt := Vector3(rng.randf_range(-0.4, 0.4), rng.randf_range(0.0, TAU), rng.randf_range(-0.4, 0.4))
		_place_block(manager, origin, center + off, Vector3(s * rng.randf_range(1.0, 2.2), s, s), tilt, -0.3 * s, mat)
