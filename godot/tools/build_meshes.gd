extends SceneTree
# godot --headless --path godot -s tools/build_meshes.gd -- nature|car|cut|plants : source models -> meshes/*.res with detail levels
const SRC := "res://../Build_Data/"
# wanted triangle counts of the extra detail levels, written as name_1, name_2 ...
const LEVELS := { "fern": [3199], "flower": [2884], "nettle": [6000], "shrub_a": [7590], "shrub_b": [9000], "gravel": [500, 120], "rock_s": [2500, 500, 90], "rock_m": [10589, 2500, 500], "boulder": [10996, 2600, 500], "branch": [5000, 1200, 300], "log": [9000, 2000, 400], "stump": [9000, 2000, 400], "cliff_a": [60000, 14000, 3000], "cliff_b": [60000, 14000, 3000], "cliff_c": [20174, 6000, 1500] }
const PLANTS := { "grass_a": [1900, 700, 130, 40], "grass_b": [1900, 700, 130, 40], "grass_c": [1900, 700, 130, 40], "nettle": [0, 1400, 350], "shrub_b": [0, 1500, 350], "shrub_a": [0, 1800, 420], "fern": [0, 1100, 280], "flower": [0, 900, 220] }
func _init() -> void:
	for a in OS.get_cmdline_user_args():
		if a == "nature": _glbs("meshes", true)
		elif a == "car": _glbs("car", false)
		elif a == "cut": for n in ["road", "tapes", "backdrop"]: _cut(n)
		elif a == "plants": _plants()
	quit()
func _compact(arr: Array, idx: PackedInt32Array) -> Array:
	var map := {}; var out: Array = []; out.resize(Mesh.ARRAY_MAX); var ni := PackedInt32Array(); ni.resize(idx.size()); var src := PackedInt32Array()
	for i in idx.size():
		var v := idx[i]
		if not map.has(v): map[v] = src.size(); src.append(v)
		ni[i] = map[v]
	for k in Mesh.ARRAY_MAX:
		var a = arr[k]
		if a == null or k == Mesh.ARRAY_INDEX: continue
		var b = a.duplicate(); var st: int = a.size() / arr[Mesh.ARRAY_VERTEX].size(); b.resize(src.size() * st)
		for i in src.size(): for j in st: b[i * st + j] = a[src[i] * st + j]
		out[k] = b
	out[Mesh.ARRAY_INDEX] = ni; return out
func _pick(im: ImporterMesh, s: int, want: int) -> PackedInt32Array:
	var best: PackedInt32Array = im.get_surface_arrays(s)[Mesh.ARRAY_INDEX]
	for l in im.get_surface_lod_count(s):
		var i := im.get_surface_lod_indices(s, l)
		if absf(log(i.size() / 3.0 / want)) < absf(log(best.size() / 3.0 / want)): best = i
	return best
func _glb(path: String) -> ImporterMesh:
	var d := GLTFDocument.new(); var st := GLTFState.new(); d.append_from_file(ProjectSettings.globalize_path("res://") + "../Build_Data/" + path, st, 8); return st.meshes[0].mesh
func _save(m: Mesh, n: String) -> void: ResourceSaver.save(m, "res://meshes/%s.res" % n, ResourceSaver.FLAG_COMPRESS)
func _solo(im: ImporterMesh, wants: Array) -> ArrayMesh:      # one level of a mesh as a mesh of its own
	var out := ArrayMesh.new()
	for s in im.get_surface_count():
		var a := im.get_surface_arrays(s); var i: PackedInt32Array = a[Mesh.ARRAY_INDEX] if wants[s] <= 0 else _pick(im, s, wants[s]); out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, _compact(a, i)); out.surface_set_name(s, im.get_surface_material(s).resource_name if im.get_surface_material(s) else im.get_surface_name(s))
	return out
func _glbs(dir: String, nature: bool) -> void:
	for f in DirAccess.get_files_at(ProjectSettings.globalize_path("res://") + "../Build_Data/" + dir):
		if not f.ends_with(".glb"): continue
		var n := f.get_basename(); if n in ["road", "tapes", "backdrop"] or n.begins_with("grass_"): continue
		var im := _glb(dir + "/" + f); var log := n + ":"
		var w: Array = LEVELS.get(n, [0]); if w.size() > 1: im.generate_lods(25, 60, [])
		for k in w.size():
			var wants: Array = []; for s in im.get_surface_count(): wants.append(w[k] if w.size() > 1 else 0)
			var m := _solo(im, wants); _save(m, n if k == 0 else "%s_%d" % [n, k]); log += " %d" % (m.surface_get_array_index_len(0) / 3)
		print(log)
func _read(f: FileAccess) -> Array:
	var nv := f.get_32(); var ni := f.get_32(); var fl := f.get_32(); var a: Array = []; a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = f.get_buffer(nv * 12).to_vector3_array(); a[Mesh.ARRAY_NORMAL] = f.get_buffer(nv * 12).to_vector3_array()
	if fl & 1: a[Mesh.ARRAY_TEX_UV] = f.get_buffer(nv * 8).to_vector2_array()
	if fl & 2:
		var b := f.get_buffer(nv * 4); var c := PackedColorArray(); c.resize(nv)
		for i in nv: c[i] = Color8(b[i * 4], b[i * 4 + 1], b[i * 4 + 2], b[i * 4 + 3])
		a[Mesh.ARRAY_COLOR] = c
	var ix := f.get_buffer(ni * 4).to_int32_array()
	for i in range(0, ix.size(), 3): var t := ix[i + 1]; ix[i + 1] = ix[i + 2]; ix[i + 2] = t      # glTF winds the other way round
	a[Mesh.ARRAY_INDEX] = ix; return a
func _cut(n: String) -> void:
	var f := FileAccess.open("res://tools/work/%s.cut" % n, FileAccess.READ); var k := 0; DirAccess.make_dir_recursive_absolute("res://meshes/" + n)
	while f.get_position() < f.get_length():
		var im := ImporterMesh.new(); im.add_surface(Mesh.PRIMITIVE_TRIANGLES, _read(f), [], {}, null, n)
		if n != "tapes": im.generate_lods(30, 60, [])
		_save(im.get_mesh(), "%s/%03d" % [n, k]); k += 1
	print(n, " ", k)
func _plants() -> void:
	for n in PLANTS:
		for k in PLANTS[n].size():
			var want: int = PLANTS[n][k]; var im: ImporterMesh; if want == 0: continue
			if k == 0: im = _glb("meshes/%s.glb" % n)
			else:
				im = ImporterMesh.new(); var f := FileAccess.open("res://tools/work/%s_%d.cut" % [n, k], FileAccess.READ); var a := _read(f); var st := SurfaceTool.new(); st.create_from_arrays(a); st.generate_tangents(); var mat := StandardMaterial3D.new(); mat.resource_name = _glb("meshes/%s.glb" % n).get_surface_material(0).resource_name; im.add_surface(Mesh.PRIMITIVE_TRIANGLES, st.commit_to_arrays(), [], {}, mat, "x")
			im.generate_lods(25, 60, []); var m := _solo(im, [want]); _save(m, n if k == 0 else "%s_%d" % [n, k]); print(n, " ", k, " ", m.surface_get_array_index_len(0) / 3)
