class_name Dash
extends SubViewport
## In-car displays, painted into one texture: driver display on top, co-driver screen below.
class Face extends Control:
	var d := {}; var p := Painter.new()
	func _draw() -> void: if not d.is_empty(): p.begin(self, 1); paint(); p.flush()
	func row(x: float, y: float, k: String, v: String, c: Color, bar: float) -> void: p.text(k, x, y - 13, 19, Painter.DIM, Painter.F.BOLD); p.text(v, x + 212, y - 9, 34, c, Painter.F.BOLD, 1); p.rect(x, y + 13, 212, 7, Color(.10, .10, .11)); p.rect(x, y + 13, 212 * clampf(bar, 0, 1), 7, c)
	func paint() -> void:
		var wh := Painter.WH; var red := Painter.RED; var redl := Painter.REDL; var dim := Painter.DIM; var gn := Color(.05, .75, .16); var gy := Color(.10, .10, .11); var orr := Color(1, .30, .02); var bo := Painter.F.BOLD; p.rect(0, 0, 768, 768, Color(.0015, .0015, .002))
		var rp := clampf(d.rpm / 7600, 0, 1); for i in 24: p.rect(60 + i * 27, 22, 24, 34, (wh if rp > .93 else redl if i > 18 else Color(.95, .06, .03) if i > 12 else red) if rp * 24 > i else Color(.05, .05, .055, .5))
		p.text("RPM", 384, 72, 20, dim, bo, .5); p.rect(20, 88, 728, 2, red); p.text("R" if d.gear == 0 else str(d.gear), 384, 166, 158, wh, bo, .5); p.rect(286, 246, 196, 96, Color(.055, .055, .06)); p.rect(286, 246, 196, 3, dim); p.text(str(d.speed), 384, 290, 70, wh, bo, .5); p.text("KM/H", 384, 329, 18, dim, bo, .5)
		row(26, 122, "WATER", str(int(d.water)), redl if d.water > 112 else wh, d.water / 130); row(26, 182, "OIL", "%.1f" % (1.2 + rp * 3.6), wh, .2 + rp * .7); row(26, 242, "BOOST", "%.2f" % d.boost, orr, d.boost / 1.6); row(26, 302, "BRAKE", str(int(d.brake * 100)), redl, d.brake)
		row(530, 122, "STAGE", "%.2f" % d.km, wh, d.km / 6.42); row(530, 182, "TYRES", str(int(d.tyre * 100)), redl if d.tyre < .5 else gn, d.tyre); row(530, 242, "STEER", str(int(d.steer * 100)), redl if d.steer < .6 else gn, d.steer); row(530, 302, "ENGINE", str(int(d.engine * 100)), redl if d.engine < .6 else gn, d.engine)
		p.rect(20, 354, 728, 3, red); var y := 400.0; p.rect(0, y, 768, 368, Color(.004, .005, .007)); p.rect(0, y, 768, 52, red); p.text("SS07  RIDGE CLIMB", 24, y + 27, 32, wh, bo); p.text("%.2f KM" % d.km, 744, y + 27, 32, wh, bo, 1); p.text(Painter.clock(d.time), 384, y + 320, 60, wh, bo, .5)
		var di: float = d.km * 1000
		for n in Stage.notes: if n.start > di - 5: p.arrow(Vector2(110, y + 160), 66, n, wh); p.text(Painter.note_text(n), 226, y + 130, 78, wh, bo); p.text("%d m" % (int(maxf(0, n.start - di) / 5) * 5), 226, y + 210, 62, Painter.YEL, bo); p.rect(24, y + 262, 720, 14, gy); p.rect(24, y + 262, 720 * (1 - clampf((n.start - di) / 200, 0, 1)), 14, gn); break
var _face := Face.new()
func _init() -> void: size = Vector2i(768, 768); disable_3d = true; render_target_update_mode = SubViewport.UPDATE_DISABLED; _face.size = Vector2(768, 768); add_child(_face)
func show_data(d: Dictionary) -> void: _face.d = d; _face.queue_redraw(); render_target_update_mode = SubViewport.UPDATE_ONCE
