class_name RallyFX
extends Node3D
## Dust, smoke, flying gravel and breakable roadside furniture. Puffs and stones are written once and then moved by their shaders.
const MAX_P := 520; const MAX_S := 700
var now := 0.0; var _p: MultiMesh; var _s: MultiMesh; var _pi := MAX_P; var _si := 0; var _pm: ShaderMaterial; var _sm: ShaderMaterial
var _items: Array[Dictionary] = []; var _cells := {}; var _flying: Array[int] = []
func setup(w: World) -> void:
	_pm = World.smat("dust", { "tex": World.tex("T_dust") }); _sm = World.smat("stone", { "tex_d": World.tex("T_rock_moss_set_02_D"), "tex_n": World.tex("T_rock_moss_set_02_N") }); var q := QuadMesh.new(); q.size = Vector2(1, 1)
	_p = _make(q, _pm, MAX_P, false); _s = _make(World.mesh("rock_s_2").duplicate(), _sm, MAX_S, true)
	for n in w.knock:
		var kg := 26.0 if n.contains("fence") else 13.0 if n.contains("chevron") else 18.0 if n.contains("marker") else 3.0; var i := 0
		for t in w.knock[n].items:
			var p: Vector3 = t * Vector3(1.5, 0, 0) if kg > 20 else t.origin; var c := Vector2i(floori(p.x / 10), floori(p.z / 10)); if not _cells.has(c): _cells[c] = []
			_cells[c].append(_items.size()); _items.append({ "mm": w.knock[n].mm, "i": i, "t0": t, "t": t, "v": Vector3.ZERO, "w": Vector3.ZERO, "kg": kg, "age": 0.0, "state": 0 }); i += 1
func _make(m: Mesh, mt: Material, n: int, sh: bool) -> MultiMesh:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true; mm.mesh = m; mm.instance_count = n; m.surface_set_material(0, mt); var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.custom_aabb = AABB(Vector3(-2000, -100, -2000), Vector3(4000, 1000, 4000)); mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if sh else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; add_child(mi)
	for i in n: mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3(0, -1000, 0))); mm.set_instance_custom_data(i, Color(0, 0, 0, 0))
	return mm
static func rnd3() -> Vector3: return Vector3(randfn(0, 1), randfn(0, 1), randfn(0, 1)).normalized()
## Godot space, metres. kind 0 dust, 1 steam
func dust(p: Vector3, v: Vector3, size: float, alpha: float, life: float, kind := 0) -> void:
	_pi = (_pi - 1 + MAX_P) % MAX_P; _p.set_instance_transform(_pi, Transform3D(Basis(v, Vector3(size, size * randf_range(3.2, 5), alpha), Vector3(kind, randf() * TAU, 0)), p)); _p.set_instance_custom_data(_pi, Color(life, now, randf_range(-.5, .5), randf()))
func stone(p: Vector3, v: Vector3, size: float) -> void:
	_si = (_si + 1) % MAX_S; var g := Stage.height(p.x, p.z); _s.set_instance_transform(_si, Transform3D(Basis(v, rnd3() * randf_range(4, 22), Vector3(g, size, 0)), p)); _s.set_instance_custom_data(_si, Color(randf_range(1.2, 3), now, 0, 0))
## returns the mass the car just hit and where (Godot space)
func knock(car: Transform3D, vel: Vector3) -> Array:
	var sum := 0.0; var at := Vector3.ZERO; if vel.length_squared() < 2.56: return [0.0, at]
	var c := car.origin; var q := Vector2i(floori(c.x / 10), floori(c.z / 10)); var inv := car.affine_inverse()
	for x in range(-1, 2): for y in range(-1, 2): for id in _cells.get(q + Vector2i(x, y), []):
		var n: Dictionary = _items[id]; if n.state: continue
		var fence: bool = n.kg > 20; var hit := false
		for k in (4 if fence else 1): var l: Vector3 = inv * (n.t * Vector3(k * .95, 0, 0)); if absf(l.x) < 2.12 and absf(l.z) < .97 and l.y > -1.4 and l.y < .9: hit = true; at = car * Vector3(l.x, .55, l.z); break
		if not hit: continue
		n.state = 1; n.age = 0.0; n.v = vel * randf_range(.55, .95) + Vector3(0, randf_range(1.8, 4.6), 0) + rnd3() * 1.3; n.w = Vector3.UP.cross(vel.normalized()) * randf_range(3, 9) + rnd3() * 3; _flying.append(id); sum += n.kg
	return [sum, at]
func restore() -> void:
	for n in _items: if n.state: n.state = 0; n.t = n.t0; n.mm.set_instance_transform(n.i, n.t0)
	_flying.clear()
func clear() -> void:
	for i in MAX_P: _p.set_instance_custom_data(i, Color(0, 0, 0, 0))
	for i in MAX_S: _s.set_instance_custom_data(i, Color(0, 0, 0, 0))
func _process(dt: float) -> void:
	now += dt; _pm.set_shader_parameter("now", now); _sm.set_shader_parameter("now", now); dt = minf(dt, .05)
	for k in range(_flying.size() - 1, -1, -1):
		var n: Dictionary = _items[_flying[k]]; n.age += dt; n.v.y -= 9.81 * dt; var p: Vector3 = n.t.origin + n.v * dt; var w: float = n.w.length(); var b: Basis = Basis(n.w / maxf(w, .01), w * dt) * n.t.basis if w > .01 else n.t.basis; var g := Stage.height(p.x, p.z) + .08
		if p.y < g: p.y = g; n.v = Vector3(n.v.x * .6, absf(n.v.y) * .28, n.v.z * .6); n.w *= .55
		n.t = Transform3D(b, p); n.mm.set_instance_transform(n.i, n.t); if n.age > 1.2 and n.v.length_squared() < .36: n.state = 2; _flying.remove_at(k)
