class_name LowPoly
extends RefCounted
## Утилиты для low-poly геометрии с плоским затенением (flat shading).
## Никаких внешних ассетов: всё строится кодом через SurfaceTool.

## Грани икосаэдра (индексы вершин), из него делаются камни.
const ICO_FACES := [
	Vector3i(0, 11, 5), Vector3i(0, 5, 1), Vector3i(0, 1, 7), Vector3i(0, 7, 10), Vector3i(0, 10, 11),
	Vector3i(1, 5, 9), Vector3i(5, 11, 4), Vector3i(11, 10, 2), Vector3i(10, 7, 6), Vector3i(7, 1, 8),
	Vector3i(3, 9, 4), Vector3i(3, 4, 2), Vector3i(3, 2, 6), Vector3i(3, 6, 8), Vector3i(3, 8, 9),
	Vector3i(4, 9, 5), Vector3i(2, 4, 11), Vector3i(6, 2, 10), Vector3i(8, 6, 7), Vector3i(9, 8, 1),
]


## Простой матовый материал.
static func make_material(color: Color, roughness: float = 0.9, metallic: float = 0.0) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = roughness
	mat.metallic = metallic
	return mat


## Светящийся материал (окна, фары) — даёт свечение через glow.
static func make_emissive(color: Color, energy: float) -> StandardMaterial3D:
	var mat := make_material(color, 0.35, 0.0)
	mat.emission_enabled = true
	mat.emission = color
	mat.emission_energy_multiplier = energy
	return mat


## Полупрозрачный материал для частиц: цвет берётся из вершин (color_ramp частиц).
static func make_particle_material() -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color.WHITE
	mat.vertex_color_use_as_albedo = true
	mat.vertex_color_is_srgb = true
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.roughness = 1.0
	return mat


## Добавляет треугольник с нормалью грани. Порядок вершин исправляется так,
## чтобы нормаль смотрела наружу от точки inside (обход по часовой — лицевая сторона в Godot).
static func add_flat_triangle(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, inside: Vector3) -> void:
	var n := (c - a).cross(b - a)
	if n.length_squared() < 0.0000001:
		return
	if n.dot((a + b + c) / 3.0 - inside) < 0.0:
		var tmp := b
		b = c
		c = tmp
		n = -n
	n = n.normalized()
	st.set_normal(n)
	st.add_vertex(a)
	st.set_normal(n)
	st.add_vertex(b)
	st.set_normal(n)
	st.add_vertex(c)


## Гранёный цилиндр вдоль оси Y с центром в нуле (трубы, баки).
static func flat_cylinder(radius: float, height: float, sides: int = 6) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var half := height * 0.5
	var top_center := Vector3(0.0, half, 0.0)
	var bottom_center := Vector3(0.0, -half, 0.0)
	for i in sides:
		var a0 := TAU * float(i) / float(sides)
		var a1 := TAU * float(i + 1) / float(sides)
		var b0 := Vector3(cos(a0) * radius, -half, sin(a0) * radius)
		var b1 := Vector3(cos(a1) * radius, -half, sin(a1) * radius)
		var t0 := Vector3(b0.x, half, b0.z)
		var t1 := Vector3(b1.x, half, b1.z)
		add_flat_triangle(st, b0, b1, t1, Vector3.ZERO)
		add_flat_triangle(st, b0, t1, t0, Vector3.ZERO)
		add_flat_triangle(st, top_center, t0, t1, Vector3.ZERO)
		add_flat_triangle(st, bottom_center, b1, b0, Vector3.ZERO)
	return st.commit()


## Случайный гранёный камень: искажённый икосаэдр, слегка приплюснутый, с плоским низом.
static func rock_mesh(rng: RandomNumberGenerator) -> ArrayMesh:
	var t := (1.0 + sqrt(5.0)) * 0.5
	var base := [
		Vector3(-1.0, t, 0.0), Vector3(1.0, t, 0.0), Vector3(-1.0, -t, 0.0), Vector3(1.0, -t, 0.0),
		Vector3(0.0, -1.0, t), Vector3(0.0, 1.0, t), Vector3(0.0, -1.0, -t), Vector3(0.0, 1.0, -t),
		Vector3(t, 0.0, -1.0), Vector3(t, 0.0, 1.0), Vector3(-t, 0.0, -1.0), Vector3(-t, 0.0, 1.0),
	]
	var points := PackedVector3Array()
	for v in base:
		var dir: Vector3 = v
		var p := dir.normalized() * rng.randf_range(0.75, 1.15)
		p.y *= 0.7
		p.y = maxf(p.y, -0.35)
		points.append(p)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for f in ICO_FACES:
		var face: Vector3i = f
		add_flat_triangle(st, points[face.x], points[face.y], points[face.z], Vector3.ZERO)
	return st.commit()
