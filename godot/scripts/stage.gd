class_name Stage
## Stage data shared by physics, HUD, audio and effects. Everything here uses stage axes in metres: x forward/east, y right/south, z up.
## Godot space is the same with y and z swapped: see g().

static var points: PackedVector3Array; static var width: PackedFloat32Array; static var bank: PackedFloat32Array; static var curv: PackedFloat32Array
static var notes: Array[Dictionary] = []; static var splits: PackedFloat32Array; static var name := ""; static var code := ""; static var length := 1.0; static var lead := 0.0; static var lake := 0.0
static var n := 0; static var cell := 1.0; static var half := 0.0; static var zmin := 0.0; static var zmax := 1.0
static var h: PackedByteArray; static var kz := 0.0; static var ic := 1.0; static var valid := false

static func g(v: Vector3) -> Vector3: return Vector3(v.x, v.z, v.y)
## rotation in stage axes (columns = forward, right, up) <-> Godot basis
static func gb(b: Basis) -> Basis: return Basis(g(b.x), g(b.z), g(b.y))
## yaw, pitch, roll in degrees the way Unreal defines them, as a stage-axes rotation
static func rot(pitch: float, yaw: float, roll: float) -> Basis:
	var p := deg_to_rad(pitch); var y := deg_to_rad(yaw); var r := deg_to_rad(roll); var sp := sin(p); var cp := cos(p); var sy := sin(y); var cy := cos(y); var sr := sin(r); var cr := cos(r)
	return Basis(Vector3(cp * cy, cp * sy, sp), Vector3(sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp), Vector3(-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp))
## frame whose x axis is `x`, with z as near to `up` as possible
static func make_xz(x: Vector3, up: Vector3) -> Basis:
	x = x.normalized(); if absf(x.dot(up.normalized())) > .9999: up = Vector3(1, 0, 0)
	var y := up.cross(x).normalized(); return Basis(x, y, x.cross(y))
static func look(dir: Vector3, roll := 0.0) -> Basis:
	var d := dir.normalized(); return rot(rad_to_deg(atan2(d.z, Vector2(d.x, d.y).length())), rad_to_deg(atan2(d.y, d.x)), roll)

## a file from data/. The built app holds the big ones packed (tools/pack.gd): same bytes, smaller
static func bytes(file: String) -> PackedByteArray:
	if FileAccess.file_exists("res://data/" + file): return FileAccess.get_file_as_bytes("res://data/" + file)
	var p := "res://packed/" + file
	if FileAccess.file_exists(p + ".pic"): var im := Image.new(); im.load_png_from_buffer(FileAccess.get_file_as_bytes(p + ".pic")); return im.get_data()
	return unpack(p + ".z")
static func unpack(path: String) -> PackedByteArray:
	var f := FileAccess.open(path, FileAccess.READ); var size := f.get_64(); return f.get_buffer(f.get_length() - 8).decompress(size, FileAccess.COMPRESSION_ZSTD)
static func load_all() -> void:
	if valid: return
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/stage.json"))
	name = j.name; code = j.code; length = j.length; lead = j.lead; lake = j.lake; n = int(j.n); cell = j.cell; half = j.half; zmin = j.zmin; zmax = j.zmax; kz = (zmax - zmin) / 65535.0; ic = 1.0 / cell
	for a in j.points: points.append(Vector3(a[0], a[1], a[2])); width.append(a[3]); bank.append(a[4]); curv.append(a[5] / 1000.0)
	for v in j.splits: splits.append(v)
	for o in j.notes: notes.append({ "start": float(o.s), "end": float(o.e), "dir": int(o.dir), "sev": int(o.sev), "mod": str(o.mod), "crest": false, "jump": false })
	for o in j.crests: notes.append({ "start": float(o.s), "end": float(o.s) + 12, "dir": 0, "sev": 9, "mod": "", "crest": true, "jump": bool(o.jump) })
	notes.sort_custom(func(a, b): return a.start < b.start)
	h = bytes("height.bin"); valid = h.size() == n * n * 2
	if not valid: push_error("height.bin missing or wrong size")

static func height(x: float, y: float) -> float:
	var fx := clampf((x + half) * ic, 0.0, n - 1.001); var fy := clampf((y + half) * ic, 0.0, n - 1.001); var ix := int(fx); var iy := int(fy); var u := fx - ix; var v := fy - iy; var o := (iy * n + ix) * 2; var q := o + n * 2
	var a := h.decode_u16(o); var d := h.decode_u16(q + 2)
	if u > v: var b := h.decode_u16(o + 2); return zmin + (a + (b - a) * u + (d - b) * v) * kz      # quads are split corner to corner
	var c := h.decode_u16(q); return zmin + (a + (d - c) * u + (c - a) * v) * kz
static func normal(x: float, y: float) -> Vector3:
	return Vector3(height(x - .35, y) - height(x + .35, y), height(x, y - .35) - height(x, y + .35), .7).normalized()
static func rough_height(x: float, y: float, rough: float) -> float:
	return height(x, y) + rough * (.7 * sin(x * 3.1 + 1.7 * sin(y * 1.9)) * sin(y * 2.7 + 1.3 * sin(x * 1.3)) + .3 * sin(x * 7.9 + y * 3.3) * sin(y * 8.7 - x * 2.1))
static func nearest(x: float, y: float, hint: int) -> int:
	var lo := 0; var hi := points.size() - 1
	if hint >= 0: lo = maxi(0, hint - 25); hi = mini(hi, hint + 25)
	var best := lo; var bd := 1e18
	for i in range(lo, hi + 1):
		var p := points[i]; var dx := p.x - x; var dy := p.y - y; var d := dx * dx + dy * dy
		if d < bd: bd = d; best = i
	return best
## x = signed offset from the centre line (right positive), y = stage distance
static func locate(x: float, y: float, i: int) -> Vector2:
	var a := points[maxi(i - 1, 0)]; var b := points[mini(i + 1, points.size() - 1)]; var p := points[i]; var t := Vector2(b.x - a.x, b.y - a.y).normalized(); var ox := x - p.x; var oy := y - p.y
	return Vector2(t.x * oy - t.y * ox, i - lead + clampf(t.x * ox + t.y * oy, -1.0, 1.0))
static func sample(d: float) -> int: return clampi(roundi(d + lead), 0, points.size() - 1)
static func point_at(d: float) -> Vector3:
	var f := clampf(d + lead, 0.0, points.size() - 1.001); var i := int(f); return points[i].lerp(points[i + 1], f - i)
static func tangent_at(d: float) -> Vector3: return (point_at(d + 1.5) - point_at(d - 1.5)).normalized()
