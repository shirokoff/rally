class_name Hud
extends Control
## Whole interface, drawn as vectors in a 2048 x 1152 design space.
var game; var p := Painter.new(); var _map := PackedVector2Array(); var t := 0.0
func setup(g) -> void:
	game = g; mouse_filter = Control.MOUSE_FILTER_IGNORE; var lo := Vector2.INF; var hi := -Vector2.INF
	for i in range(0, Stage.points.size(), 12): var q := Vector2(Stage.points[i].y, -Stage.points[i].x); _map.append(q); lo = lo.min(q); hi = hi.max(q)
	var k := minf(262 / (hi.x - lo.x), 172 / (hi.y - lo.y)); for i in _map.size(): _map[i] = (_map[i] - (lo + hi) * .5) * k
func _process(dt: float) -> void: t += dt; queue_redraw()
func _draw() -> void: if game and game.car: p.begin(self, size.y / 1152); _paint(); p.flush()
func _logo(x: float, y: float, k: float) -> void:
	p.text("APEX", x, y, 128 * k, Painter.WH, Painter.F.ITAL, 0, -10); var w := Painter.width("APEX", Painter.F.ITAL, 128 * k) * .985; p.poly([Vector2(x - 14 * k, y + 50 * k), Vector2(x + 30 * k, y + 22 * k), Vector2(x + w * .47, y - 6 * k), Vector2(x + w * .43, y + 6 * k), Vector2(x + 40 * k, y + 34 * k)], Painter.REDL); p.poly([Vector2(x + w * .70, y + k), Vector2(x + w * .86, y - 24 * k), Vector2(x + w + 24 * k, y - 56 * k), Vector2(x + w * .90, y - 10 * k)], Painter.REDL)
	p.text("RALLY", x + w * .5, y + 82 * k, 52 * k, Painter.WH, Painter.F.MED, .5, 34); p.text("MOUNTAIN STAGES", x + w * .5, y + 128 * k, 19 * k, Painter.WH, Painter.F.SEMI, .5, 33)
func _key(k: String, s: String, x: float, y: float) -> float:
	x -= Painter.width(s, 0, 30); p.text(s, x, y, 30); var w := Painter.width(k, 0, 22) + 18; x -= w + 14; p.rect(x, y - 17, w, 34, Color(.88, .88, .86, .95)); p.text(k, x + w / 2, y, 22, Color(.02, .02, .02), Painter.F.BOLD, .5); return x - 34
func _menu(x: float, y: float) -> void:
	var it: Array = game.menu_items()
	for i in it.size():
		var sel: bool = i == game.menu_sel
		if sel: p.poly([Vector2(x - 22, y - 23), Vector2(x + 330, y - 23), Vector2(x + 330, y + 23), Vector2(x - 22, y + 23)], Painter.WH, [Color(1, 1, 1, .97), Color(1, 1, 1, .18), Color(1, 1, 1, .18), Color(1, 1, 1, .97)]); p.rect(x - 24, y - 23, 7, 46, Painter.REDL)
		p.text(it[i], x, y, 30, Color(.015, .015, .02) if sel else Painter.WH); y += 54
static func _health(v: float) -> Color: return Color(.55, .57, .6, .9) if v > .85 else Color(1, .55, .04) if v > .5 else Painter.REDL
func _paint() -> void:
	var g = game; var car: RallyCar = g.car; var P := g.Phase as Dictionary; var ph: int = g.phase; var pad: bool = g.pad; if (ph == P.MENU or car.tv) and not g.show_hud: return
	var r := size.x / p.s; var bt := 1152.0; var wh := Painter.WH; var redl := Painter.REDL; var dim := Painter.DIM; var dark := Painter.DARK; var dark2 := Painter.DARK2; var yel := Painter.YEL; var F := Painter.F; var dist := car.sim.dist
	if ph == P.MENU:
		p.poly([Vector2(0, 0), Vector2(760, 0), Vector2(560, bt), Vector2(0, bt)], wh, [Color(0, 0, 0, .5), Color(0, 0, 0, 0), Color(0, 0, 0, 0), Color(0, 0, 0, .5)]); _logo(78, 158, 1); _menu(87, 376); p.l += 2
		p.rect(r - 454, 34, 350, 62, dark); p.rect(r - 454, 34, 5, 62, redl); p.text("J. MARTIN", r - 434, 51, 23); p.text("Personal best  " + Painter.clock(g.best) if g.best > 0 else "No time set yet", r - 434, 78, 20, dim); p.text("#27", r - 118, 65, 34, yel, F.ITAL, 1)
		var y := 150.0; p.rect(r - 454, y - 22, 350, 36, dark2); p.text("%s  %s   TARGET TIMES" % [Stage.code, Stage.name], r - 440, y - 4, 21); var k := 1
		for b in g.board(): y += 36; p.rect(r - 454, y - 20, 350, 33, Painter.al(Painter.RED, .8) if b.me else dark); p.text(str(k), r - 436, y - 3, 20, dim); p.text(b.name, r - 404, y - 3, 21); p.text(Painter.clock(b.time), r - 116, y - 3, 21, wh, F.SEMI, 1); k += 1
		p.rect(28, 1082, 74, 45, Color(.12, .12, .12, .75)); p.rect(28, 1082, 3, 45, redl); p.text("SS07", 66, 1105, 25, wh, F.SEMI, .5); p.text("RIDGE CLIMB  -  GRAVEL  -  GOLDEN HOUR", 118, 1105, 30); var x := _key("A" if pad else "Enter", "SELECT", r - 78, 1095); _key("D-pad" if pad else "W/S", "MOVE", x, 1095); p.text("v0.1  GODOT ENGINE 4", r - 28, 1139, 17, dim, F.MED, 1)
	elif g.show_hud:
		# ---- stage and map
		p.poly([Vector2(55, 38), Vector2(402, 38), Vector2(395, 96), Vector2(318, 172), Vector2(55, 172)], dark); p.line([Vector2(56, 74), Vector2(56, 47), Vector2(64, 39), Vector2(116, 39)], wh, 4); p.text(Stage.code, 74, 74, 57, wh, F.BOLD); p.poly([Vector2(218, 64), Vector2(262, 43), Vector2(240, 64), Vector2(252, 63), Vector2(226, 70)], redl); p.text(Stage.name, 74, 120, 29); p.line([Vector2(56, 140), Vector2(345, 140)], Color(1, 1, 1, .15), 1); p.poly([Vector2(74, 163), Vector2(82, 150), Vector2(87, 157), Vector2(91, 151), Vector2(97, 163)], wh); p.text("%.2f km" % (Stage.length / 1000), 103, 157, 21)
		p.poly([Vector2(55, 181), Vector2(370, 181), Vector2(370, 318), Vector2(380, 330), Vector2(380, 402), Vector2(322, 449), Vector2(55, 449)], dark); p.line([Vector2(56, 194), Vector2(64, 183)], wh, 3); p.text("TIME", 74, 200, 21); p.text(Painter.clock(g.time + g.penalty), 273, 200, 22, wh, F.SEMI, 1); p.text("SPLIT", 74, 224, 21); p.text("%+.3f" % g.split_delta if g.has_split else "--.---", 273, 224, 22, dim if not g.has_split else redl if g.split_delta > 0 else Color(.12, .85, .25), F.SEMI, 1)
		var ln := PackedVector2Array(); for q in _map: ln.append(q + Vector2(216, 328))
		var cur := clampi(int((dist + Stage.lead) / 12), 0, ln.size() - 1); p.line(ln, Color(0, 0, 0, .6), 10); p.line(ln, Color(1, 1, 1, .42), 3.2); if cur > 1: p.line(ln.slice(0, cur + 1), wh, 4.2)
		p.l += 1; p.arc(ln[cur], 0, 8, 0, 360, redl, 16); p.arc(ln[cur], 7, 9.5, 0, 360, wh, 16); p.l -= 1
		var pr := clampf(dist / Stage.length, 0, 1); p.rect(69, 430, 238, 4, Color(1, 1, 1, .22)); p.rect(69, 429, 238 * pr, 6, wh); p.arc(Vector2(69 + 238 * pr, 432), 0, 7, 0, 360, wh, 16); for x in Stage.splits: p.rect(69 + 238 * x / Stage.length, 424, 2, 16, redl)
		# ---- next pace note
		var n := 0; var N := Stage.notes; while n < N.size() and N[n].end < dist: n += 1
		var cx := r / 2 - 217
		if n < N.size() and ph == P.RACING:
			var q := N[n]; var d := maxf(0, q.start - dist); var hard: bool = not q.crest and q.sev <= 3; p.poly([Vector2(cx, 41), Vector2(cx + 428, 41), Vector2(cx + 428, 86), Vector2(cx + 396, 129), Vector2(cx + 23, 129), Vector2(cx, 104)], dark); p.line([Vector2(cx + 1, 42), Vector2(cx + 1, 104), Vector2(cx + 24, 128), Vector2(cx + 24 + 370 * clampf(1 - d / 200, 0, 1), 128)], redl if hard else wh, 4)
			p.arrow(Vector2(cx + 54, 84), 24, q, Color(1, .25, .2) if hard else wh); p.text(Painter.note_text(q), cx + 100, 72, 40); p.text("%d m" % (roundi(d / 5) * 5) if d > 1 else "NOW", cx + 414, 65, 30, wh, F.SEMI, 1); p.text(q.mod.to_upper() if q.mod != "" else "INTO " + Painter.note_text(N[n + 1]).to_upper() if n + 1 < N.size() and N[n + 1].start - q.end < 35 else "", cx + 101, 106, 23, yel)
		# ---- leaderboard
		var y := 51.0; var x := r - 433; p.rect(x, 36, 378, 31, dark2); p.text(Stage.code + ("   AUTOPILOT" if g.demo else ""), x + 13, y, 22); var k := 1
		for b in g.board():
			y += 34; p.rect(x, y - 14, 378, 31, dark); if b.me: p.rect(x, y - 14, 38, 31, wh); p.rect(x - 2, y - 14, 4, 31, redl); p.rect(x + 38, y + 14, 340, 3, redl)
			p.text(str(k), x + 20, y + 2, 20, Color(0, 0, 0) if b.me else wh, F.SEMI, .5); p.poly([Vector2(x + 57, y - 5), Vector2(x + 71, y - 7), Vector2(x + 68, y + 1), Vector2(x + 62, y + 2), Vector2(x + 60, y + 9), Vector2(x + 56, y + 9)], wh if b.me else redl); p.text(b.name, x + 77, y + 2, 21); p.text(Painter.clock(b.time), x + 367, y + 2, 21, wh, F.SEMI, 1); k += 1
		# ---- co-driver list
		if ph == P.RACING or ph == P.COUNTDOWN:
			p.poly([Vector2(55, 968), Vector2(68, 953), Vector2(324, 953), Vector2(324, 1094), Vector2(55, 1094)], dark); p.line([Vector2(56, 968), Vector2(69, 954)], wh, 3); p.text("CO-DRIVER", 76, 967, 19)
			for i in 3:
				if n + i >= N.size(): break
				var yy := 998 + i * 37.0; var q := N[n + i]; p.line([Vector2(56, yy - 18), Vector2(323, yy - 18)], Color(1, 1, 1, .13), 1); if i == 0: p.line([Vector2(76, yy - 7), Vector2(69, yy), Vector2(76, yy + 7)], wh, 3)
				p.text(Painter.note_text(q), 88, yy, 24, dim if i == 2 else wh); p.text(str(roundi(maxf(0, q.start - dist) / 10) * 10) if i == 0 else str(roundi((q.start - N[n + i - 1].end) / 10) * 10) if q.mod == "" else q.mod, 311, yy, 22, dim if i == 2 else wh, F.SEMI, 1)
		# ---- dial
		var D := Vector2(r - 215, 941); var a0 := 137.0; var a1 := 403.0; var am := 270.0; var rl := clampf(car.sim.rpm / 8000, 0, 1); var an := lerpf(a0, a1, rl); p.arc(D, 0, 158, 0, 360, Color(0, 0, 0, .52), 60); p.arc(D, 118, 136, a0, a1, Color(.13, .14, .15, .85)); p.arc(D, 118, 136, am, a1, Color(.18, .004, .006, .95)); if rl > .5: p.arc(D, 116, 138, am, an, wh if rl > .92 and fmod(t, .12) < .06 else redl)
		p.arc(D, 144, 152, a0, am, Color(.35, .36, .38, .7)); p.arc(D, 144, 152, am, a1, redl)
		for i in 41: var d := Vector2.from_angle(deg_to_rad(lerpf(a0, a1, i / 40.0))); p.line([D + d * (129 if i % 5 else 122), D + d * 137], Color(1, 1, 1, .5 if i % 5 else .95), 1.2 if i % 5 else 2.5)
		var dn := Vector2.from_angle(deg_to_rad(an)); p.line([D + dn * 100, D + dn * 140], wh, 4); p.text(str(roundi(car.kmh())), D.x, D.y - 22, 84, wh, F.BOLD, .5); p.text("km/h", D.x, D.y + 30, 25, wh, F.MED, .5); var gb: PackedVector2Array = [Vector2(D.x - 28, D.y + 56), Vector2(D.x + 34, D.y + 56), Vector2(D.x + 28, D.y + 106), Vector2(D.x - 34, D.y + 106)]; p.poly(gb, Color(0, 0, 0, .8)); gb.append(gb[0]); p.line(gb, wh, 2.5); p.text("R" if car.sim.gear == 0 else str(car.sim.gear), D.x, D.y + 81, 40, wh, F.BOLD, .5)
		# ---- boost strip and lamps
		x = r - 472; y = 1057; p.poly([Vector2(x, y), Vector2(x + 392, y), Vector2(x + 378, y + 46), Vector2(x, y + 46)], dark); p.text("ABS", x + 38, y + 23, 20, yel if car.sim.abs_on else dim, F.BOLD, .5)
		for i in 14: var bx := x + 90 + i * 16; p.poly([Vector2(bx + 9, y + 11), Vector2(bx + 21, y + 11), Vector2(bx + 12, y + 36), Vector2(bx, y + 36)], (wh if i < 2 else redl) if i < car.sim.boost * 14 else Color(.12, .12, .13, .8))
		p.text("BOOST", x + 345, y + 23, 18, dim, F.SEMI, .5)
		# ---- damage: only shown once something is broken
		var H := car.hp; var worst := minf(minf(minf(H.engine, H.steering), minf(H.gearbox, H.cooling)), car.structure); for i in 4: worst = minf(worst, minf(H.susp[i], H.tyre[i]))
		if worst < .86 and ph == P.RACING:
			x = 350; y = 953; p.poly([Vector2(x, y), Vector2(x + 236, y), Vector2(x + 236, y + 126), Vector2(x + 222, y + 141), Vector2(x, y + 141)], dark); var o := Vector2(x + 52, y + 71); var bc := _health(car.structure); p.line([o + Vector2(-19, 46), o + Vector2(-21, -30), o + Vector2(-13, -50), o + Vector2(13, -50), o + Vector2(21, -30), o + Vector2(19, 46), o + Vector2(-19, 46)], bc, 3); p.rect(o.x - 12, o.y - 40, 24, 20, Painter.al(_health(minf(H.engine, H.cooling)), .85)); p.line([o + Vector2(-15, -8), o + Vector2(15, -8), o + Vector2(12, 28), o + Vector2(-12, 28), o + Vector2(-15, -8)], Painter.al(bc, .7), 2)
			for i in 4: p.rect(o.x + (22 if i & 1 else -32), o.y + (-37 if i < 2 else 17), 10, 23, _health(minf(H.susp[i], H.tyre[i])))
			var yy := y + 19; for w in [["ENGINE", H.engine], ["COOLING", H.cooling], ["STEERING", H.steering], ["GEARBOX", H.gearbox], ["CHASSIS", car.structure]]: p.text(w[0], x + 100, yy, 17, dim); p.rect(x + 172, yy - 3, 52, 6, Color(.1, .1, .1)); p.rect(x + 172, yy - 3, 52 * w[1], 6, _health(w[1])); yy += 26
		if g.split_show > 0: var a := minf(1, g.split_show); p.rect(r / 2 - 150, 160, 300, 62, Painter.al(Painter.RED if g.split_delta > 0 else Color(.01, .30, .06), .85 * a)); p.text("SPLIT %d" % g.next_split, r / 2 - 130, 191, 26, Color(1, 1, 1, a)); p.text("%+.2f" % g.split_delta, r / 2 + 132, 191, 40, Color(1, 1, 1, a), F.BOLD, 1)
		if ph == P.COUNTDOWN:
			var c := clampi(ceili(g.count), 1, 5); p.text(str(c), r / 2, 400, 230, Color(1, 1, 1, .95), F.ITAL, .5); for i in 5: p.rect(r / 2 - 170 + i * 70, 540, 58, 14, redl if i < 6 - c else Color(.1, .1, .1, .7))
			p.text("RT / LT  throttle, brake     L stick  steer     B  handbrake     Y  camera     R stick  look     View  reset (+5s)" if pad else "W/S  throttle, brake     A/D  steer     SPACE  handbrake     C  camera     MOUSE  look     R  reset (+5s)", r / 2, 600, 24, Color(1, 1, 1, .85), F.SEMI, .5)
		if g.msg > 0: p.text(g.msg_text, r / 2, 330, 74, Color(1, 1, 1, minf(1, g.msg * 2)), F.ITAL, .5)
		if not g.paused and ph < P.FINISHED: _key("Menu" if pad else "Esc", "PAUSE", r - 32, 1134)
	if g.paused or ph >= P.FINISHED:
		p.l += 5; if g.paused: p.rect(0, 0, r, bt, Color(0, 0, 0, .45))
		var x := r / 2 - 330; var y := 330.0; p.poly([Vector2(x, y), Vector2(x + 660, y), Vector2(x + 660, y + 420), Vector2(x + 625, y + 455), Vector2(x, y + 455)], Color(.006, .007, .008, .88)); p.rect(x, y, 6, 455, redl); p.l += 1; p.text("PAUSED" if g.paused else "RETIRED" if ph == P.RETIRED else "STAGE COMPLETE", x + 36, y + 56, 62, wh, F.ITAL)
		if not g.paused:
			var fin: bool = ph == P.FINISHED; var ps := 1
			for b in g.board():
				if b.me: break
				ps += 1
			p.text(Painter.clock(g.time + g.penalty) if fin else "Terminal damage", x + 36, y + 125, 54, wh if fin else redl, F.BOLD); if fin: p.text("P%d" % ps, x + 620, y + 125, 74, yel if ps == 1 else wh, F.ITAL, 1)
			p.text(("NEW PERSONAL BEST" if g.new_best else "Includes %.0f s of penalties" % g.penalty if g.penalty > 0 else "Best  " + Painter.clock(g.best)) if fin else "%.1f km of %.2f km" % [dist / 1000, Stage.length / 1000], x + 38, y + 176, 26, yel if g.new_best else dim)
		else: p.text("Y camera    LB/RB shift    press R stick to look back    View reset" if pad else "C camera    T auto/manual, Q/E shift    B look back    H hide HUD", x + 38, y + 120, 24, dim)
		_menu(x + 60, y + 260); p.l += 2
	if g.fade > 0: p.l += 4; p.rect(0, 0, r, bt, Color(0, 0, 0, minf(1, g.fade * 1.3)))
