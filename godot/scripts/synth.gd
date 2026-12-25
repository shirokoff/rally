class_name Synth
extends AudioStreamPlayer
## Fully synthesised car: exhaust pulses, straight-cut gears, turbo, anti-lag, gravel, wind and impacts. Runs on its own thread.
const SR := 24000.0
var rpm := 1500.0; var load := 0.0; var boost := 0.0; var slide := 0.0; var speed := 0.0; var ground := 1.0; var loose := .6; var inside := 0.0; var damage := 0.0; var master := 0.0; var flat_ := 0.0; var impact := 0.0; var shift := 0
var busy := 0.0; var recording := false; var rec := PackedVector2Array(); var _run := true; var _th := Thread.new(); var _pb: AudioStreamGeneratorPlayback; var _y1 := PackedFloat64Array(); var _y2 := PackedFloat64Array(); var _ca := PackedFloat64Array(); var _cb := PackedFloat64Array(); var _g := PackedFloat64Array(); var _s := {}
func _ready() -> void:
	var g := AudioStreamGenerator.new(); g.mix_rate = SR; g.buffer_length = .09; stream = g; process_mode = Node.PROCESS_MODE_ALWAYS; playback_type = AudioServer.PLAYBACK_TYPE_STREAM; play(); _pb = get_stream_playback()
	for f in [[92, 2.2], [215, 3.0], [470, 3.5], [1150, 3.0], [330, 14.0], [870, 18.0], [1930, 16.0], [780, 1.2], [2600, 1.6]]: var r := exp(-PI * f[0] / f[1] / SR); _ca.append(2 * r * cos(TAU * f[0] / SR)); _cb.append(-r * r); _g.append(1 - r); _y1.append(0); _y2.append(0)
	_s = { "ph": 0.0, "turb": 0.0, "gear": 0.0, "r": 1500.0, "l": 0.0, "b": 0.0, "s": 0.0, "v": 0.0, "g": 1.0, "m": 0.0, "i": 0.0, "d": 0.0, "pulse": 0.0, "pop": 0.0, "hit": 0.0, "lg": 0.0, "lg2": 0.0, "lw": 0.0, "li": 0.0, "hl": 0.0, "tick": 0.0, "dc": 0.0, "dcx": 0.0, "fp": 0.0, "bov": 0.0, "pl": 0.0, "cyl": 0, "sh": 0 }; _th.start(_loop)
func _exit_tree() -> void: _run = false; _th.wait_to_finish()
func _loop() -> void:
	while _run:
		if _pb and _pb.get_frames_available() >= 480: var t := Time.get_ticks_usec(); var b := _make(480); _pb.push_buffer(b); busy = busy * .95 + (Time.get_ticks_usec() - t) / 1e6 / (480 / SR) * .05; if recording: rec.append_array(b)
		else: OS.delay_msec(3)
const CYL: Array[float] = [1.0, .82, .94, .74]
func _make(num: int) -> PackedVector2Array:
	var out := PackedVector2Array(); out.resize(num); var q := _s; var y1 := _y1; var y2 := _y2; var ca := _ca; var cb := _cb; var gg := _g; var up := 48000.0 / SR      # decays below were tuned per sample at 48 kHz
	var k := 1 - exp(-1 / (SR * .018)); var ph: float = q.ph; var turb: float = q.turb; var gear: float = q.gear; var r: float = q.r; var l: float = q.l; var b: float = q.b; var s: float = q.s; var v: float = q.v; var g: float = q.g; var m: float = q.m; var inn: float = q.i; var d: float = q.d; var pulse: float = q.pulse; var pop: float = q.pop; var hit: float = q.hit; var lg: float = q.lg; var lg2: float = q.lg2; var lw: float = q.lw; var li: float = q.li; var hl: float = q.hl; var tick: float = q.tick; var dc: float = q.dc; var dcx: float = q.dcx; var fp: float = q.fp; var bov: float = q.bov; var pl: float = q.pl; var cyl: int = q.cyl
	var tr := rpm; var tl := load; var tb := boost; var ts := slide; var tv := speed; var tg := ground; var tm := master; var ti := inside; var td := damage; var tlo := loose; var tf := flat_; if impact > 0: hit = maxf(hit, minf(impact, 1.6)); impact = 0
	if shift != q.sh: q.sh = shift; pop = 1
	var kp := pow(.9988, up); var kt := pow(.9955, up); var kh := pow(.99985, up); var kb := pow(.99982, up); var kpl := pow(.9999, up); var kdc := pow(.9985, up); var a1 := minf(1, .045 * up); var a2 := minf(1, .05 * up); var a3 := .02 * up; var a4 := minf(1, .16 * up)
	for n in num:
		r += (tr - r) * k; l += (tl - l) * k; b += (tb - b) * k * .25; s += (ts - s) * k * .5; v += (tv - v) * k; g += (tg - g) * k; m += (tm - m) * k * .2; inn += (ti - inn) * k; d += (td - d) * k; var nz := randf() * 2 - 1; var rn := r / 7600
		# exhaust: four uneven pulses per two revolutions, rung through pipe resonances
		ph += r / 60 * 2 / SR
		if ph >= 1: ph -= 1; cyl = (cyl + 1) & 3; if l < .12 and r > 3300 and randf() > .86: pop = maxf(pop, .5 + .5 * randf())
		if ph < r / 60 * 2 / SR: pulse = 0.0 if d > .35 and randf() * 2 - 1 < d * .5 - .45 else CYL[cyl] * (.86 + .14 * (randf() * 2 - 1))
		var e := pulse * exp(-ph * (9 - 4 * l)) * sin(PI * minf(1, ph * 7)); var raw := (e - .22) * (.35 + .65 * l) + e * nz * (.10 + .28 * l)
		var o0 := raw * gg[0] + ca[0] * y1[0] + cb[0] * y2[0]; y2[0] = y1[0]; y1[0] = o0; var in1 := raw + nz * pop * .22 if pop > .01 else raw; var o1 := in1 * gg[1] + ca[1] * y1[1] + cb[1] * y2[1]; y2[1] = y1[1]; y1[1] = o1; var o2 := raw * gg[2] + ca[2] * y1[2] + cb[2] * y2[2]; y2[2] = y1[2]; y1[2] = o2; var o3 := raw * gg[3] + ca[3] * y1[3] + cb[3] * y2[3]; y2[3] = y1[3]; y1[3] = o3
		var x := o0 * 5.2 * (1 - .4 * rn) + o1 * 5 + o2 * 5.2 * (.5 + rn) + o3 * 4.6 * rn * (.4 + l) + raw * .32; pop *= kp; if pop > .01: x += nz * pop * pop * .55
		x = tanh(x * (1.5 + 1.2 * l)) * (.40 + .30 * l + .16 * rn)
		# gears and turbo
		gear += v * 13.2 / SR; if gear >= 1: gear -= 1
		var sg := sin(TAU * gear); var y := x * (1 - .28 * inn) + (sg + .8 * sg * cos(TAU * gear)) * minf(v / 45, 1) * (.018 + .05 * l) * (.5 + 1.2 * inn); turb += (3200 + 7800 * b) / SR; if turb >= 1: turb -= 1
		if pl > .5 and tl < .2 and b > .5: bov = b; pl = 0
		pl = maxf(pl * kpl, 1.0 if tl > .5 else 0.0); bov *= kb; y += sin(TAU * turb) * b * b * .022; if bov > .02: y += nz * bov * bov * .07 * (.6 + .4 * sin(bov * 420))
		# gravel under the arches: rumble, spray and single stones
		lg += (nz - lg) * a1; lg2 += (lg - lg2) * a2; var sp := minf(v / 32, 1.3); if randf() < .00055 * up * sp * (1 + 2 * s): tick = .35 + .65 * randf()
		tick *= kt; var g0 := nz * gg[7] + ca[7] * y1[7] + cb[7] * y2[7]; y2[7] = y1[7]; y1[7] = g0; var g1 := nz * gg[8] + ca[8] * y1[8] + cb[8] * y2[8]; y2[8] = y1[8]; y1[8] = g1; var gr := g * (lg2 * 7.5 * sp + g0 * (.55 * sp + 1.5 * s) * tlo + g1 * (.12 * sp + .75 * s) * tlo + nz * tick * tick * .28)
		lw += (nz - lw) * (a3 + .05 * up * sp); y += gr * (.62 + .23 * inn) + lw * v * v * .00034; if tf > 0: fp += v / 2.04 / SR; fp -= floorf(fp); y += tf * g * exp(-fp * 14) * lg * 5 * minf(1, v / 6)
		# impacts: thump, sheet metal, debris
		hit *= kh
		if hit > .005: hl += (nz - hl) * a3; var h2 := hit * hit; var ih := nz * h2; var m0 := ih * gg[4] + ca[4] * y1[4] + cb[4] * y2[4]; y2[4] = y1[4]; y1[4] = m0; var m1 := ih * gg[5] + ca[5] * y1[5] + cb[5] * y2[5]; y2[5] = y1[5]; y1[5] = m1; var m2 := ih * gg[6] + ca[6] * y1[6] + cb[6] * y2[6]; y2[6] = y1[6]; y1[6] = m2; y += (hl * 9 * h2 + m0 * 5 + m1 * 4 + m2 * 3 + ih * h2 * .25) * .8; if hit < .35: hit *= .9994
		li += (y - li) * a4; y = lerpf(y, li * 1.35, inn * .7); dc = y - dcx + kdc * dc; dcx = y; var o := tanh(dc * .85) * m * .62; var w := (randf() * 2 - 1) * gr * .10 * m; out[n] = Vector2(o + w, o - w)
	q.ph = ph; q.turb = turb; q.gear = gear; q.r = r; q.l = l; q.b = b; q.s = s; q.v = v; q.g = g; q.m = m; q.i = inn; q.d = d; q.pulse = pulse; q.pop = pop; q.hit = hit; q.lg = lg; q.lg2 = lg2; q.lw = lw; q.li = li; q.hl = hl; q.tick = tick; q.dc = dc; q.dcx = dcx; q.fp = fp; q.bov = bov; q.pl = pl; q.cyl = cyl; _y1 = y1; _y2 = y2; return out
