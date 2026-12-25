class_name World
extends Node3D
## Builds the stage: ground, road, hills, lake, sky, plants, props and everything solid.

var veg: Veg; var sun: DirectionalLight3D; var env: Environment; var knock := {}      # breakable props: name -> { mm, items }
var _mats := {}; var _ground: MultiMesh; var _ground_at := Vector3.INF; var _patches := {}; var _patch_body: StaticBody3D; var _tex := {}; var _statics: Array[RID] = []; var _shapes: Array = []
const IDENT := Vector3.ONE

static var _unpacked := {}
static func tex(n: String) -> Texture2D: return picture("res://tex/%s.png" % n)
## a texture, from the packed copy in the built app
static func picture(path: String) -> Texture2D:
	var z := "res://packed/%s.z" % path.get_file()
	if not FileAccess.file_exists(z): return load(path)
	if not _unpacked.has(path):
		var b := Stage.unpack(z); var im := Image.create_from_data(b.decode_u16(40), b.decode_u16(42), b.decode_u32(44) > 0, b.decode_u32(48) as Image.Format, b.slice(52)); _unpacked[path] = ImageTexture.create_from_image(im)
	return _unpacked[path]
static func shader(n: String) -> Shader: return load("res://shaders/%s.gdshader" % n)
static func mesh(n: String) -> ArrayMesh: return load("res://meshes/%s.res" % n)
static func smat(sh: String, p: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = shader(sh); for k in p: m.set_shader_parameter(k, p[k])
	return m
const FLAT := { "Black": [[.010, .010, .011], .55, 0], "Carbon": [[.014, .014, .015], .32, 0], "Mesh": [[.005, .005, .005], .8, 0], "Alloy": [[.55, .55, .56], .32, 1], "RedPart": [[.50, .012, .014], .42, 0], "BluePart": [[.015, .06, .38], .42, 0], "Rubber": [[.012, .011, .010], .9, 0], "Tyre": [[.020, .017, .014], .92, 0], "Rim": [[.62, .60, .57], .38, 0], "Disc": [[.25, .24, .23], .3, 1], "Engine": [[.06, .06, .06], .5, 1], "Chrome": [[.7, .7, .7], .06, 1], "LampHousing": [[.006, .006, .007], .08, 0],
	"Stitch": [[.030, .029, .027], .9, 0], "Chrome2": [[.035, .035, .036], .28, 0], "Cage": [[.60, .585, .55], .40, 0], "Screen": [[.002, .002, .003], .15, 0], "Screen2": [[.004, .012, .010], .15, 0], "Glove": [[.020, .020, .022], .8, 0], "GloveWhite": [[.55, .55, .55], .8, 0], "Suit": [[.030, .030, .036], .9, 0], "Wood": [[.11, .080, .052], .9, 0], "Orange": [[.60, .16, .02], .8, 0], "White": [[.55, .54, .50], .8, 0], "Denim": [[.035, .055, .11], .9, 0], "Skin": [[.42, .23, .15], .6, 0], "Shade": [[.01, .01, .01], 1.0, 0] }
## material for a named slot of a mesh, shared by everything that uses it
func mat(n: String) -> ShaderMaterial:
	if _mats.has(n): return _mats[n]
	var m: ShaderMaterial
	if FLAT.has(n): var f: Array = FLAT[n]; m = smat("flat", { "color": Vector3(f[0][0], f[0][1], f[0][2]), "rough": f[1], "metal": float(f[2]) })
	elif n == "HeadLamp": m = smat("flat", { "color": Vector3(1, .95, .85), "rough": .15, "glow": 14.0 })
	elif n == "TailLamp": m = smat("flat", { "color": Vector3(.75, .010, .008), "rough": .15, "glow": 3.5 })
	elif n.begins_with("S_"): m = smat("flat", { "tex_d": tex(n), "color": IDENT * .85, "rough": .62, "spec": .3 })
	elif n == "Trim": m = smat("trim", {})
	elif n == "Suede": m = smat("trim", { "rough": .96, "dust": .25, "color": Vector3(.036, .033, .030) })
	else:
		var kinds: Dictionary = _tex.kinds
		if kinds.get(n, "") == "leaf":
			var gr := n.contains("grass"); m = smat("plant", { "tex_d": tex("T_%s_D" % n), "tex_n": tex("T_%s_N" % n), "tint_a": Vector3(.62, .80, .36) if gr else Vector3(.70, .98, .46), "tint_b": Vector3(1.05, .92, .38) if gr else Vector3(1.35, .92, .32), "trans": Vector3(1.3, 1.35, .40) })
		elif kinds.has(n):
			var rock := n.contains("rock") or n.contains("boulder") or n.contains("mountain"); m = smat("solid", { "tex_d": tex("T_%s_D" % n), "tex_n": tex("T_%s_N" % n), "ground_d": tex("T_forrest_ground_01_D"), "moss": 1.0 if rock else .55 if n.contains("dead_tree") or n.contains("stump") else 0.0, "tint": Vector3(.80, .78, .72) if rock else Vector3(1, .92, .84) })
		else: push_warning("no material for " + n); m = smat("flat", {})
	_mats[n] = m; return m
func dressed(n: String, over := {}) -> ArrayMesh:
	var m := mesh(n)
	for i in m.get_surface_count(): var s := m.surface_get_name(i); m.surface_set_material(i, over[s] if over.has(s) else mat(s))
	return m
func _raw(file: String, w: int, fmt: int, mip := false) -> ImageTexture:
	var im := Image.create_from_data(w, w, false, fmt as Image.Format, Stage.bytes(file)); if mip: im.generate_mipmaps()
	return ImageTexture.create_from_image(im)

var _road: ShaderMaterial; var _puddles: ShaderMaterial
func build() -> void:
	Stage.load_all(); _tex.kinds = JSON.parse_string(FileAccess.get_file_as_string("res://data/nature_materials.json")); var n := Stage.n
	_tex.height = ImageTexture.create_from_image(Image.create_from_data(n, n, false, Image.FORMAT_R16, Stage.bytes("ground.bin"))); _tex.weights = _raw("weights.bin", n, Image.FORMAT_RGBA8, true); _tex.normals = _raw("normal.bin", n, Image.FORMAT_RG8, true); _tex.shade = _raw("shade.bin", 2016, Image.FORMAT_RGH); _tex.far = _raw("shade_far.bin", 1024, Image.FORMAT_RH); _tex.light = _raw("light.bin", 2016, Image.FORMAT_RG8)
	for k in [["g_noise", tex("T_noise")], ["g_shade", _tex.shade], ["g_shade_far", _tex.far], ["g_light", _tex.light]]: RenderingServer.global_shader_parameter_set(k[0], k[1])
	_light(); _land(); _plants(); _props(); _solid()
func _light() -> void:
	sun = DirectionalLight3D.new(); sun.light_color = Color8(255, 204, 142); sun.light_energy = 13.0; sun.light_angular_distance = 0.0; sun.shadow_enabled = true; sun.look_at_from_position(Vector3(.860653, .258819, .438524), Vector3.ZERO); sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS; sun.directional_shadow_split_1 = .07; sun.directional_shadow_split_2 = .2; sun.directional_shadow_split_3 = .5; sun.directional_shadow_blend_splits = true; sun.directional_shadow_max_distance = 110; sun.directional_shadow_fade_start = .85; sun.directional_shadow_pancake_size = 150; sun.shadow_bias = .04; sun.shadow_normal_bias = 1.2; sun.shadow_blur = 1.0; add_child(sun)
	env = Environment.new(); env.background_mode = Environment.BG_SKY; var sk := Sky.new(); sk.sky_material = smat("sky", { "pano": picture("res://sky/sky_8k.hdr") }); sk.radiance_size = Sky.RADIANCE_SIZE_256; sk.process_mode = Sky.PROCESS_MODE_QUALITY; env.sky = sk; env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY; env.tonemap_mode = Environment.TONE_MAPPER_LINEAR; env.tonemap_exposure = 1.0 / 128; env.fog_enabled = false
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)
func _land() -> void:
	# ground: one square of 64 x 64 quads drawn at several sizes around the camera
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var q := 64
	for y in q + 1: for x in q + 1: st.set_color(Color(0, 0, 0)); st.add_vertex(Vector3(x, 0, y))
	for y in q: for x in q: var o := y * (q + 1) + x; for i in [o, o + 1, o + q + 2, o, o + q + 2, o + q + 1]: st.add_index(i)
	var edge: Array = []; for i in q: edge.append_array([[i, 0, i + 1, 0], [q, i, q, i + 1], [q - i, q, q - i - 1, q], [0, q - i, 0, q - i - 1]])
	var c := (q + 1) * (q + 1)
	for e in edge:      # skirts hide the seams between sizes
		for v in [[e[0], e[1], 0], [e[2], e[3], 0], [e[2], e[3], 1], [e[0], e[1], 1]]: st.set_color(Color(v[2], 0, 0)); st.add_vertex(Vector3(v[0], 0, v[1]))
		for i in [0, 2, 1, 0, 3, 2]: st.add_index(c + i)
		c += 4
	var m := st.commit(); var gm := smat("terrain", { "height_map": _tex.height, "weights": _tex.weights, "normals": _tex.normals, "zrange": Vector2(Stage.zmin, Stage.zmax), "ground_d": tex("T_forrest_ground_01_D"), "ground_n": tex("T_forrest_ground_01_N"), "rock_d": tex("T_mossy_rock_D"), "rock_n": tex("T_mossy_rock_N"), "dirt_d": tex("T_road_loose_D"), "dirt_n": tex("T_road_loose_N") }); m.surface_set_material(0, gm)
	_ground = MultiMesh.new(); _ground.transform_format = MultiMesh.TRANSFORM_3D; _ground.mesh = m; _ground.instance_count = 600; var mi := MultiMeshInstance3D.new(); mi.multimesh = _ground; mi.custom_aabb = AABB(Vector3(-2000, -100, -2000), Vector3(4000, 1000, 4000)); mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(mi)      # hills throw their shadows through the baked map
	var road := smat("road", { "loose_d": tex("T_road_loose_D"), "loose_n": tex("T_road_loose_N"), "line_d": tex("T_road_line_D"), "line_n": tex("T_road_line_N") })
	_road = road; _puddles = smat("puddles", { "loose_d": tex("T_road_loose_D"), "hills": _tex.height, "zrange": Vector2(Stage.zmin, Stage.zmax), "pano": picture("res://sky/sky_8k.hdr") })
	for k in [["road", road, 274], ["backdrop", smat("backdrop", {}), 100], ["tapes", mat("S_tape"), 59]]:
		for i in k[2]: var r := MeshInstance3D.new(); r.mesh = load("res://meshes/%s/%03d.res" % [k[0], i]); r.material_override = k[1]; r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if k[0] == "tapes" else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; r.lod_bias = 2.0 if k[0] == "road" else 1.0; add_child(r)
	var w := MeshInstance3D.new(); var pl := PlaneMesh.new(); pl.size = Vector2(24000, 24000); w.mesh = pl; w.position.y = Stage.lake; w.material_override = smat("water", { "tex_n": tex("T_water_N") }); w.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(w)
## real reflections in puddles, or only the sky
func set_puddles(on: bool) -> void: _road.next_pass = _puddles if on else null; RenderingServer.global_shader_parameter_set("g_puddles", 1.0 if on else 0.0)
func _plants() -> void:
	veg = Veg.new(); add_child(veg); veg.set_ground(_tex.height, _tex.weights, _tex.normals); var inf: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/impostors.json")); var twig := { "tex_d": tex("T_fir_tree_01_twig_D"), "tex_n": tex("T_fir_tree_01_twig_N") }; var bark := { "tex_d": tex("T_fir_tree_01_bark_D"), "tex_n": tex("T_fir_tree_01_bark_N") }
	for k in "abcd":
		var det := ["fir_" + k, "fir_%s_near" % k]; var lo := ["fir_%s_lo" % k]; if k == "b": lo.append("fir_far")
		veg.source("det_" + k, det); veg.source("lo_" + k, lo); var top: float = inf["fir_%s_lo" % k].top; var zc := top * .5 - .12; var rad := top * .56 + 1.5
		var fm := func(name: String, near: bool, mid: bool) -> ArrayMesh:
			var p := { "zc": zc, "is_near": near, "is_mid": mid, "crown": float(inf["fir_%s_lo" % k].half) }; return dressed(name, { "fir_tree_01_twig": smat("fir", twig.merged(p)), "fir_tree_01_bark": smat("bark", bark.merged(p)) })
		var cd := func(name: String) -> ArrayMesh:
			var m := mesh("imp_" + name); m.surface_set_material(0, smat("fir_card", { "tex_d": tex("T_imp_%s_D" % name), "tex_o": tex("T_imp_%s_O" % name), "half_w": inf[name].half, "crown": inf[name].half, "zc": zc })); return m
		var n := "fir_" + k
		veg.add("det_" + k, fm.call(n, true, false), 0, 20.5, zc, rad, 400, 0, false); veg.add("det_" + k, fm.call(n + "_mid", false, true), 13.5, 95, zc, rad, 2500, 0, false); veg.add("det_" + k, cd.call(n + "_mid"), 53, 6000, zc, rad, 20000, 0, false)
		veg.add("lo_" + k, fm.call(n + "_lo", false, false), 0, 95, zc, rad, 4000, 0, false); veg.add("lo_" + k, cd.call(n + "_lo"), 53, 6000, zc, rad, 40000, 0, false)
		var cast := { "fir_tree_01_twig": smat("cast_leaf", { "tex_d": twig.tex_d }), "fir_tree_01_bark": mat("Shade") }; var cl: ArrayMesh = mesh(n + "_lo").duplicate(); for i in cl.get_surface_count(): cl.surface_set_material(i, cast[cl.surface_get_name(i)])
		var cc: ArrayMesh = mesh("imp_%s_lo" % n).duplicate(); cc.surface_set_material(0, smat("cast_card", { "tex_d": tex("T_imp_%s_lo_D" % n), "half_w": inf[n + "_lo"].half }))
		for s in ["det_", "lo_"]: veg.add(s + k, cl, 0, 42, zc, rad, 900, 3, false); veg.add(s + k, cc, 42, 210, zc, rad, 9000, 3, false)
	#            levels with the distance each one ends at, middle, radius, shadow reach
	var P := { "fern": [[["fern", 9], ["fern_1", 28], ["fern_2", 90]], .15, .8, 22, 12000], "shrub_a": [[["shrub_a", 14], ["shrub_a_1", 45], ["shrub_a_2", 130]], .6, 1.1, 60, 5000], "shrub_b": [[["shrub_b", 10], ["shrub_b_1", 30], ["shrub_b_2", 90]], .15, .9, 25, 5000], "nettle": [[["nettle_1", 14], ["nettle_2", 60]], .2, .7, 0, 2000], "flower": [[["flower", 8], ["flower_1", 22], ["flower_2", 50]], .1, .6, 0, 2000],
		"rock_s": [[["rock_s", 10], ["rock_s_1", 35], ["rock_s_2", 110]], .2, .8, 45, 4000], "rock_m": [[["rock_m", 25], ["rock_m_1", 80], ["rock_m_2", 300]], .5, 1.2, 130, 1500], "boulder": [[["boulder", 35], ["boulder_1", 110], ["boulder_2", 3000]], .6, 2.1, 160, 650], "log": [[["log", 25], ["log_1", 220]], .1, 1.7, 60, 260], "stump": [[["stump", 20], ["stump_1", 70], ["stump_2", 200]], .3, 1.0, 60, 420], "branch": [[["branch", 14], ["branch_1", 80]], .1, 1.0, 0, 2200],
		"cliff_a": [[["cliff_a", 70], ["cliff_a_1", 220], ["cliff_a_2", 4000]], 4.5, 8.0, 260, 100], "cliff_b": [[["cliff_b", 70], ["cliff_b_1", 220], ["cliff_b_2", 4000]], 2.0, 7.5, 260, 110], "cliff_c": [[["cliff_c", 70], ["cliff_c_1", 220], ["cliff_c_2", 4000]], 2.0, 6.5, 260, 110], "gravel_road": [[["gravel", 14], ["gravel_1", 50]], .0, .8, 0, 12000] }
	_mats["rock_moss_set_02_g"] = smat("solid", { "tex_d": tex("T_rock_moss_set_02_D"), "tex_n": tex("T_rock_moss_set_02_N"), "tint": Vector3(.92, .92, .88) }); var gr := { "rock_moss_set_02": _mats["rock_moss_set_02_g"] }
	for k in P:
		veg.source(k, [k]); var near := 0.0; var a: Array = P[k]; var last: float = a[0][-1][1]
		for v in a[0]: veg.add(k, dressed(v[0], gr if k == "gravel_road" else {}), near, v[1], a[1], a[2], a[4], 0, v[1] == last and last < 1000); near = v[1]
		if a[3] > 0: veg.add(k, dressed(a[0][-1][0]), 0, a[3], a[1], a[2], 1500, 3, false)
	# ground cover, with the densities of the Unreal grass types (per 100 m2 on grass, dirt, forest floor)
	var big := Vector2(.8, 1.65); var kind := 0
	for g in [["grass_a", Vector3(130, 60, 0)], ["grass_b", Vector3(100, 45, 55)], ["grass_c", Vector3(70, 42, 30)]]:
		var e := [0.0, 5.0, 15.0, 32.0, 62.0]; var sh := [[1.0, 1.0], [1.0, .9], [.9, .7], [.7, .35]]; var cap := [900, 6000, 16000, 34000]
		for i in 4: veg.add_grass(kind, dressed(g[0] if i == 0 else "%s_%d" % [g[0], i]), g[1], e[i], e[i + 1], sh[i][0], sh[i][1], big, 62, cap[i])
		kind += 1
	for g in [["fern", Vector3(14, 0, 26), 62.0, ["fern", "fern_1", "fern_2"]], ["flower", Vector3(5, 0, 0), 62.0, ["flower", "flower_1", "flower_2"]], ["nettle", Vector3(0, 0, 6), 55.0, ["nettle_1", "nettle_2", "nettle_2"]]]:
		var e := [0.0, 7.0, 22.0, g[2]]; var cap := [900, 4000, 9000]
		for i in 3: veg.add_grass(kind, dressed(g[3][i]), g[1], e[i], e[i + 1], 1.0, 1.0 if i < 2 else .8, big, g[2], cap[i])
		kind += 1
	for i in 2: veg.add_grass(kind, dressed(["gravel", "gravel_1"][i], gr), Vector3(0, 120, 0), [0.0, 12.0][i], [12.0, 34.0][i], 1.0, 1.0, Vector2(.7, 1.5), 34, 6000)
func _props() -> void:
	for f in DirAccess.get_files_at("res://data"):
		if not f.begins_with("prop_"): continue
		var n := f.get_basename(); var d := FileAccess.get_file_as_bytes("res://data/" + f).to_float32_array(); var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = dressed(n); mm.instance_count = d.size() / 8; var items: Array[Transform3D] = []
		for i in mm.instance_count: var o := i * 8; var t := Transform3D(Basis(Quaternion(d[o + 4], d[o + 5], d[o + 6], d[o + 7])).scaled(Vector3.ONE * d[o + 3]), Vector3(d[o], d[o + 1], d[o + 2])); mm.set_instance_transform(i, t); items.append(t)
		var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; add_child(mi); if n.contains("chevron") or n.contains("marker") or n.contains("flag") or n.contains("fence") or n.contains("tpost"): knock[n] = { "mm": mm, "items": items }
		if n.contains("gate_"): for t in items: _gate(n, t)
func _gate(n: String, t: Transform3D) -> void:
	     # only the camera feels the gates, the car passes them
	var b := StaticBody3D.new(); b.collision_layer = 2; b.collision_mask = 0; b.transform = t; var c := CollisionShape3D.new(); c.shape = mesh(n).create_trimesh_shape(); b.add_child(c); add_child(b)
func _hull(n: String) -> Shape3D:
	var v := mesh(n).get_faces(); var pts := PackedVector3Array(); var seen := {}
	for k in 42:
		var z := 1 - 2 * (k + .5) / 42; var r := sqrt(1 - z * z); var a := k * 2.39996; var d := Vector3(r * cos(a), z, r * sin(a)); var best := -1e9; var q := Vector3.ZERO
		for i in range(0, v.size(), 7): var s := v[i].dot(d); if s > best: best = s; q = v[i]
		if not seen.has(q): seen[q] = true; pts.append(q)
	var c := ConvexPolygonShape3D.new(); c.points = pts; return c
func _solid() -> void:
	var space := get_world_3d().space; var S := { "fir_a_near": [.26, 9.0], "fir_b_near": [.22, 8.0], "fir_c_near": [.22, 8.0], "stump": [.40, .90], "rock_m": "rock_m_1", "boulder": "boulder_1", "log": "log_1", "cliff_a": "cliff_a_2", "cliff_b": "cliff_b_2", "cliff_c": "cliff_c_2" }; var cells := {}
	for k in S:
		var sh: Shape3D; var lift := 0.0; var cap: bool = S[k] is Array
		if cap: lift = S[k][1] * .5
		else: sh = _hull(S[k]); _shapes.append(sh)
		var d := FileAccess.get_file_as_bytes("res://data/%s.bin" % k).to_float32_array()
		for o in range(0, d.size(), 8):
			var sc := d[o + 3]; var t := Transform3D(Basis(Quaternion(d[o + 4], d[o + 5], d[o + 6], d[o + 7])), Vector3(d[o], d[o + 1], d[o + 2])); var one: Shape3D
			if cap: one = CapsuleShape3D.new(); one.radius = S[k][0] * sc; one.height = S[k][1] * sc + 2 * one.radius; t = t.translated_local(Vector3(0, lift * sc, 0))
			else:
				one = ConvexPolygonShape3D.new(); var p: PackedVector3Array = sh.points.duplicate(); for i in p.size(): p[i] *= sc
				one.points = p
			_shapes.append(one); var c := Vector2i(floori(d[o] / 40), floori(d[o + 2] / 40))
			if not cells.has(c): var b := PhysicsServer3D.body_create(); PhysicsServer3D.body_set_mode(b, PhysicsServer3D.BODY_MODE_STATIC); PhysicsServer3D.body_set_space(b, space); PhysicsServer3D.body_set_collision_layer(b, 1); cells[c] = b; _statics.append(b)
			PhysicsServer3D.body_add_shape(cells[c], one.get_rid(), t)
	_patch_body = StaticBody3D.new(); add_child(_patch_body)
func _exit_tree() -> void: for b in _statics: PhysicsServer3D.free_rid(b)
## solid ground exists only near the car: 48 m squares
func ground_near(p: Vector3) -> void:
	var c := Vector2i(floori((p.x + Stage.half) / 48), floori((p.z + Stage.half) / 48)); var q := Stage.cell
	for k in _patches.keys(): if absi(k.x - c.x) > 2 or absi(k.y - c.y) > 2: _patches[k].queue_free(); _patches.erase(k)
	for y in range(-1, 2): for x in range(-1, 2):
		var k := c + Vector2i(x, y); if _patches.has(k) or k.x < 0 or k.y < 0 or k.x > 62 or k.y > 62: continue
		var s := HeightMapShape3D.new(); s.map_width = 65; s.map_depth = 65; var d := PackedFloat32Array(); d.resize(65 * 65)
		for j in 65: for i in 65: d[j * 65 + i] = (Stage.zmin + Stage.h.decode_u16((mini(k.y * 64 + j, Stage.n - 1) * Stage.n + mini(k.x * 64 + i, Stage.n - 1)) * 2) * Stage.kz) / q
		s.map_data = d; var n := CollisionShape3D.new(); n.shape = s; n.scale = Vector3.ONE * q; n.position = Vector3(k.x * 48 - Stage.half + 24, 0, k.y * 48 - Stage.half + 24); _patch_body.add_child(n); _patches[k] = n
## picks the ground squares for a camera position
var _tiles: Array[Transform3D] = []; var _balls: Array[Vector4] = []; var _shown := PackedInt32Array()
## which ground pieces exist changes every few metres; which of them are in view is checked every frame
func ground_view(cam: Camera3D) -> void:
	var p := cam.global_position
	if p.distance_to(_ground_at) >= 3:
		_ground_at = p; _tiles.clear(); _balls.clear(); _shown = PackedInt32Array(); var todo: Array[Vector3] = [Vector3(0, 0, 64)]
		while todo.size():      # x, y of the corner in samples, size in quads per 64
			var a: Vector3 = todo.pop_back(); var s := a.z * 64 * Stage.cell; var x := a.x * Stage.cell - Stage.half; var y := a.y * Stage.cell - Stage.half; if x >= Stage.half or y >= Stage.half: continue
			var d := Vector2(maxf(maxf(x - p.x, p.x - x - s), 0), maxf(maxf(y - p.z, p.z - y - s), 0)).length()
			if a.z > 1 and d < s * 1.35: for k in 4: todo.append(Vector3(a.x + (k & 1) * a.z * 32, a.y + (k >> 1) * a.z * 32, a.z * .5))
			else: var c := a.z * Stage.cell; var h := Stage.height(x + s * .5, y + s * .5); _tiles.append(Transform3D(Basis.from_scale(Vector3(c, c, c)), Vector3(x, 0, y))); _balls.append(Vector4(x + s * .5, h, y + s * .5, s * .95 + 6))
	var pl := cam.get_frustum(); var now := PackedInt32Array()
	for i in _balls.size():
		var b := _balls[i]; var c := Vector3(b.x, b.y, b.z); var ok := true
		for q in pl: if q.distance_to(c) > b.w: ok = false; break
		if ok and now.size() < _ground.instance_count: now.append(i)
	if now == _shown: return
	_shown = now; for i in now.size(): _ground.set_instance_transform(i, _tiles[now[i]])
	_ground.visible_instance_count = now.size()
