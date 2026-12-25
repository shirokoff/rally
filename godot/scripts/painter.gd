class_name Painter
## Small vector drawing kit for the HUD: shapes are collected per layer and sent to the renderer in few batches. Units are design units.
enum F { SEMI, BOLD, MED, ITAL }
const WH := Color(1, 1, 1, 1); const RED := Color(.62, .008, .014); const REDL := Color(1, .035, .04); const DIM := Color(.62, .64, .66); const DARK := Color(.006, .007, .008, .72); const DARK2 := Color(.012, .013, .015, .80); const YEL := Color(1, .62, .05)
static var _files: Array[FontFile] = []; static var _spaced := {}
var ci: CanvasItem; var l := 0; var s := 1.0; var a := 1.0; var off := Vector2.ZERO; var _lay := {}
static func al(c: Color, k: float) -> Color: return Color(c.r, c.g, c.b, c.a * k)
static func font(f: int, px := 0.0, track := 0.0) -> Font:
	if _files.is_empty(): for n in ["BarlowSemiCondensed-SemiBold", "BarlowSemiCondensed-Bold", "BarlowSemiCondensed-Medium", "Barlow-BlackItalic"]: _files.append(load("res://fonts/%s.ttf" % n))
	if track == 0: return _files[f]
	var k := Vector3(f, roundf(px), track); if not _spaced.has(k): var v := FontVariation.new(); v.base_font = _files[f]; v.spacing_glyph = roundi(track * px / 1000); _spaced[k] = v
	return _spaced[k]
static func width(t: String, f: int, px: float) -> float: return font(f).get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, roundi(px * 2)).x * .5
func begin(c: CanvasItem, scale: float) -> void: ci = c; s = scale; l = 0; a = 1; _lay.clear()
func _get_layer(k: int) -> Array:
	if not _lay.has(k): _lay[k] = [PackedVector2Array(), PackedColorArray(), PackedInt32Array(), [], []]
	return _lay[k]
func text(t: String, x: float, y: float, px: float, c := WH, f := F.SEMI, al_ := 0.0, track := 0.0) -> void: if t != "": _get_layer(l + 1)[4].append([t, x, y, px, al(c, a), f, al_, track])
func poly(p: PackedVector2Array, c: Color, cs: Array = []) -> void:
	var q := _get_layer(l); var b: int = q[0].size(); var sc := al(c, a).linear_to_srgb()
	for i in p.size(): q[0].append(p[i] * s + off); q[1].append(sc if cs.is_empty() else al(cs[i], a).linear_to_srgb())
	for i in range(2, p.size()): q[2].append(b); q[2].append(b + i - 1); q[2].append(b + i)
func rect(x: float, y: float, w: float, h: float, c: Color) -> void: poly([Vector2(x, y), Vector2(x + w, y), Vector2(x + w, y + h), Vector2(x, y + h)], c)
func line(p: PackedVector2Array, c: Color, t: float) -> void:
	var o := PackedVector2Array(); for q in p: o.append(q * s + off)
	_get_layer(l)[3].append([o, al(c, a).linear_to_srgb(), t * s])
func arc(c: Vector2, r0: float, r1: float, a0: float, a1: float, co: Color, n := 48) -> void:
	var q := _get_layer(l); var b: int = q[0].size(); var sc := al(co, a).linear_to_srgb()
	for k in n + 1: var d := Vector2.from_angle(deg_to_rad(lerpf(a0, a1, float(k) / n))); q[0].append((c + d * r0) * s + off); q[0].append((c + d * r1) * s + off); q[1].append(sc); q[1].append(sc)
	for k in n: var o := b + k * 2; for i in [0, 1, 3, 0, 3, 2]: q[2].append(o + i)
	if absf(a1 - a0) < 359 or r1 > 20: for r in [r0, r1]: if r > 0: var e := PackedVector2Array(); for k in n + 1: e.append((c + Vector2.from_angle(deg_to_rad(lerpf(a0, a1, float(k) / n))) * r) * s + off)
func flush() -> void:
	var ks := _lay.keys(); ks.sort()
	for k in ks:
		var q: Array = _lay[k]; if q[2].size(): RenderingServer.canvas_item_add_triangle_array(ci.get_canvas_item(), q[2], q[0], q[1])
		for e in q[3]: ci.draw_polyline(e[0], e[1], e[2], true)
		for t in q[4]:
			var px := roundi(t[3] * s); var f := font(t[5], t[3] * s, t[7]); var w := f.get_string_size(t[0], HORIZONTAL_ALIGNMENT_LEFT, -1, px).x; var asc := f.get_ascent(px); var hgt := asc + f.get_descent(px); ci.draw_string(f, Vector2(t[1] * s - w * t[6], t[2] * s - hgt * .5 + asc) + off, t[0], HORIZONTAL_ALIGNMENT_LEFT, -1, px, t[4].linear_to_srgb())
static func clock(t: float) -> String:
	if t > 9e5: return "DNF"
	var ms := roundi(maxf(t, 0) * 1000); return "%02d:%02d.%03d" % [ms / 60000, ms / 1000 % 60, ms % 1000]
static func note_text(n: Dictionary) -> String:
	if n.crest: return "Jump" if n.jump else "Crest"
	var d := "Right" if n.dir > 0 else "Left"; return "Hairpin " + d if n.sev == 0 else "%s %d" % [d, n.sev]
func arrow(c: Vector2, sz: float, n: Dictionary, co: Color) -> void:
	var p := PackedVector2Array()
	if n.crest: for k in 13: var x := k / 6.0 - 1; p.append(c + Vector2(x * sz, -exp(-4 * x * x) * sz * .9 + sz * .4))
	if n.crest: line(p, co, 6); return
	var turn := 175.0 if n.sev == 0 else lerpf(120, 30, (n.sev - 1) / 5.0); var d: float = n.dir; var q := c + Vector2(-d * sz * .5, sz); p.append(q); q.y -= sz * .8; p.append(q); var an := 0.0; var st := sz * (.19 if n.sev == 0 else .15)
	for k in 10: an += turn / 10; q += Vector2(sin(deg_to_rad(an)) * d, -cos(deg_to_rad(an))) * st; p.append(q)
	var dv := Vector2(sin(deg_to_rad(an)) * d, -cos(deg_to_rad(an))); var nn := Vector2(-dv.y, dv.x); line(p, co, 7); poly([q + dv * sz * .62, q + nn * sz * .42, q - nn * sz * .42], co)
