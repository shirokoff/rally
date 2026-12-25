class_name Veg
extends Node3D
## Draws everything that is scattered over the stage. A compute shader looks at every tree, plant and stone each frame and fills the lists the
## renderer draws, one list per detail level, so the processor never touches them.

class List:
	var mm: MultiMesh; var node: MultiMeshInstance3D; var src := RID(); var count := 0; var push: PackedByteArray; var groups := Vector2i.ONE; var grass := false; var uset := RID(); var cmd := RID(); var surfaces := 1; var cast := false; var tag := ""; var far := 0.0
var lists: Array[List] = []; var sources := {}
var _rd: RenderingDevice; var _cull := RID(); var _grass := RID(); var _pc := RID(); var _pg := RID(); var _frame := RID(); var _ready_rd := false; var _tex: Array = []; var _samplers: Array = []
var plant_scale := 1.0

func source(n: String, files: Array) -> void:
	var b := PackedByteArray(); for f in files: b.append_array(FileAccess.get_file_as_bytes("res://data/%s.bin" % f))
	sources[n] = { "bytes": b, "count": b.size() / 32, "rid": RID() }
func _node(mesh: Mesh, cap: int, cast: int) -> List:
	var l := List.new(); l.mm = MultiMesh.new(); l.mm.transform_format = MultiMesh.TRANSFORM_3D; l.mm.mesh = mesh; l.surfaces = mesh.get_surface_count(); l.node = MultiMeshInstance3D.new(); l.node.multimesh = l.mm; l.node.cast_shadow = cast as GeometryInstance3D.ShadowCastingSetting; l.node.custom_aabb = AABB(Vector3(-4000, -200, -4000), Vector3(8000, 3000, 8000)); l.node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	RenderingServer.multimesh_allocate_data(l.mm.get_rid(), cap, RenderingServer.MULTIMESH_TRANSFORM_3D, false, false, true); l.cast = cast == 3; add_child(l.node); lists.append(l); return l
## mesh drawn for `src` between two distances. mid/radius describe the instance at scale 1
func add(src: String, mesh: Mesh, near: float, far: float, mid: float, radius: float, cap: int, cast := 0, shrink := true) -> List:
	var n: int = sources[src].count; cap = mini(cap, n); var l := _node(mesh, cap, cast); l.count = n; l.tag = src; l.far = far; var p := PackedByteArray(); p.resize(32); p.encode_float(0, near); p.encode_float(4, far); p.encode_float(8, mid); p.encode_float(12, radius); p.encode_u32(16, n); p.encode_u32(20, cap); p.encode_u32(24, l.surfaces); p.encode_u32(28, (0 if cast == 3 else 1) | (2 if shrink else 0)); l.push = p; l.groups = Vector2i((n + 63) / 64, 1); return l
## ground cover: dens = plants per 100 m2 on grass, dirt and forest floor
func add_grass(kind: int, mesh: Mesh, dens: Vector3, near: float, far: float, share0: float, share1: float, size: Vector2, cull: float, cap: int) -> List:
	var l := _node(mesh, cap, 0); l.grass = true; l.tag = "grass"; l.far = far; var top := maxf(dens.x, maxf(dens.y, dens.z)); var space := 1 / sqrt(top / 100); var reach := minf(cull, far * 1.14); var n := int(ceil(reach * 2 / space / 8)); l.groups = Vector2i(n, n)
	var p := PackedFloat32Array([dens.x / top, dens.y / top, dens.z / top, 0, near, far, share0, share1, size.x, size.y, .75, 0]).to_byte_array(); var t := PackedByteArray(); t.resize(32); t.encode_u32(0, cap); t.encode_u32(4, kind); t.encode_float(8, space); t.encode_float(12, Stage.zmin); t.encode_float(16, Stage.zmax - Stage.zmin); t.encode_float(20, cull); p.append_array(t); l.push = p; return l
var lod := 1.0
func set_ground(height: Texture2D, weights: Texture2D, normals: Texture2D) -> void: _tex = [height, weights, normals]
func update_view(cam: Camera3D, mirror: Camera3D = null) -> void:
	var f := PackedFloat32Array(); for pl in cam.get_frustum(): f.append_array([pl.normal.x, pl.normal.y, pl.normal.z, pl.d])
	var c := cam.global_position; f.append_array([c.x, c.y, c.z, lod + (16.0 if mirror else 0.0)])
	for pl in (mirror if mirror else cam).get_frustum(): f.append_array([pl.normal.x, pl.normal.y, pl.normal.z, pl.d])
	RenderingServer.call_on_render_thread(_run.bind(f.to_byte_array()))
func _u(type: int, b: int, ids: Array) -> RDUniform:
	var u := RDUniform.new(); u.uniform_type = type as RenderingDevice.UniformType; u.binding = b; for i in ids: u.add_id(i)
	return u
func _setup() -> void:
	_rd = RenderingServer.get_rendering_device(); _cull = _rd.shader_create_from_spirv(load("res://shaders/cull.glsl").get_spirv()); _grass = _rd.shader_create_from_spirv(load("res://shaders/grass.glsl").get_spirv()); _pc = _rd.compute_pipeline_create(_cull); _pg = _rd.compute_pipeline_create(_grass); _frame = _rd.uniform_buffer_create(208)
	for k in sources: sources[k].rid = _rd.storage_buffer_create(sources[k].bytes.size(), sources[k].bytes); sources[k].bytes = PackedByteArray()
	var near := RDSamplerState.new(); var lin := RDSamplerState.new(); lin.min_filter = RenderingDevice.SAMPLER_FILTER_LINEAR; lin.mag_filter = RenderingDevice.SAMPLER_FILTER_LINEAR; _samplers = [_rd.sampler_create(near), _rd.sampler_create(lin)]; var S := RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER; var T := RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE; var tr := _tex.map(func(t): return RenderingServer.texture_get_rd_texture(t.get_rid()))
	for l in lists:
		l.cmd = RenderingServer.multimesh_get_command_buffer_rd_rid(l.mm.get_rid()); var o := RenderingServer.multimesh_get_buffer_rd_rid(l.mm.get_rid()); var us := [_u(RenderingDevice.UNIFORM_TYPE_UNIFORM_BUFFER, 1, [_frame]), _u(S, 2, [o]), _u(S, 3, [l.cmd])]
		if l.grass: us.append_array([_u(T, 0, [_samplers[0], tr[0]]), _u(T, 4, [_samplers[1], tr[1]]), _u(T, 5, [_samplers[1], tr[2]])]); l.uset = _rd.uniform_set_create(us, _grass, 0)
		else: us.append(_u(S, 0, [sources[l.tag].rid])); l.uset = _rd.uniform_set_create(us, _cull, 0)
	_ready_rd = true
func _run(frame: PackedByteArray) -> void:
	if not _ready_rd: _setup()
	_rd.buffer_update(_frame, 0, 208, frame); var z := PackedByteArray([0, 0, 0, 0])
	for l in lists: for s in l.surfaces: _rd.buffer_update(l.cmd, s * 20 + 4, 4, z)
	var cl := _rd.compute_list_begin()
	for g in [false, true]:
		_rd.compute_list_bind_compute_pipeline(cl, _pg if g else _pc)
		for l in lists: if l.grass == g and l.node.visible: _rd.compute_list_bind_uniform_set(cl, l.uset, 0); _rd.compute_list_set_push_constant(cl, l.push, l.push.size()); _rd.compute_list_dispatch(cl, l.groups.x, l.groups.y, 1)
	_rd.compute_list_end()
func counts() -> Dictionary:
	     # slow, for tests only
	var o := {}
	for l in lists: var d := _rd.buffer_get_data(l.cmd); o["%s %s %s" % [l.tag, l.mm.mesh.resource_path.get_file().get_basename(), "cast" if l.cast else ""]] = [d.decode_u32(4), d.decode_u32(0) / 3]
	return o
