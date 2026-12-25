extends SceneTree
# writes packed/: textures and big data files squeezed without loss, for tools/build_mac.sh
func put(name: String, b: PackedByteArray) -> void:
	var f := FileAccess.open("res://packed/%s.z" % name, FileAccess.WRITE); f.store_64(b.size()); f.store_buffer(b.compress(FileAccess.COMPRESSION_ZSTD))
func _init() -> void:
	var list: Array = ["res://sky/sky_8k.hdr"]; for f in DirAccess.get_files_at("res://tex"): if f.ends_with(".png") and f != "T_noise.png": list.append("res://tex/" + f)
	var raw := 0
	for p in list:
		var c := ConfigFile.new(); c.load(p + ".import"); var src: String = c.get_value("remap", "path.s3tc", c.get_value("remap", "path.bptc", ""))
		if src == "": push_error("not GPU compressed: " + p); continue
		var b := FileAccess.get_file_as_bytes(src); var im := Image.create_from_data(b.decode_u16(40), b.decode_u16(42), b.decode_u32(44) > 0, b.decode_u32(48) as Image.Format, b.slice(52)); assert(not im.is_empty()); raw += b.size(); put(p.get_file(), b)
	for f in ["shade.bin", "light.bin"]: put(f, FileAccess.get_file_as_bytes("res://data/" + f))
	for f in [["height.bin", Image.FORMAT_LA8], ["ground.bin", Image.FORMAT_LA8], ["normal.bin", Image.FORMAT_LA8], ["weights.bin", Image.FORMAT_RGBA8]]:
		var b := FileAccess.get_file_as_bytes("res://data/" + f[0]); var png := Image.create_from_data(4033, 4033, false, f[1], b).save_png_to_buffer(); var t := Image.new(); t.load_png_from_buffer(png)
		if t.get_data() != b: push_error("does not come back the same: " + f[0]); put(f[0], b); continue
		var o := FileAccess.open("res://packed/%s.pic" % f[0], FileAccess.WRITE); o.store_buffer(png)
	print("packed ", list.size(), " textures, ", raw / 1000000, " MB before"); quit()
