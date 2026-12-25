class_name Driver
## Pace-note following autopilot: menu driving, benchmark times and automated tests.
var pace := .9; var steer_f := 0.0
func drive(sim: RallySim, x: Vector3, r: Basis, v: Vector3, dt: float) -> RallySim.Controls:
	var inp := RallySim.Controls.new(); var sp := v.length(); var vt := 60.0; var mu := .82 * pace; var d := 0.0
	while d < 150:
		var q := sim.dist + d + 2; var kv := (Stage.point_at(q + 5).z - 2 * Stage.point_at(q).z + Stage.point_at(q - 5).z) / 25.0; var lift := maxf(-kv, 0)      # crests: do not fly into the next corner
		var vc := minf(sqrt(mu * 9.81 / maxf(absf(Stage.curv[Stage.sample(q)]) + mu * lift, .0009)), sqrt(12 * pace / lift) if lift > .002 else 60.0); vt = minf(vt, sqrt(vc * vc + 2 * 5.6 * pace * d)); d += 3
	var l := (Stage.point_at(sim.dist + 5 + sp * .42) - x) * r; var ang := atan2(l.y, l.x); var fast := clampf((sp - 4) / 22.0, 0, 1); var rng := lerpf(RallySim.MAX_STEER, RallySim.PEAK_ANGLE * 1.12, pow(fast, .6))
	steer_f += ((ang * 1.7 - .10 * v.dot(r.y) / maxf(sp, 4)) / rng - steer_f) * minf(1, dt * 14); inp.steer = clampf(steer_f, -1, 1)
	var slip := absf(sim.slip_angle); var e := vt - sp; inp.throttle = clampf(e * .45 + .25, 0, 1) * clampf(1.35 - slip * 1.6, .3, 1); inp.brake = clampf(-e * .28 - .1, 0, 1)
	if 1 / maxf(1e-3, absf(Stage.curv[Stage.sample(sim.dist + 6)])) < 19 and sp > 10 and slip < .35: inp.hand = .8
	return inp

## Turns on/off keys into a hand on the wheel.
class Keys:
	var steer := 0.0; var thr := 0.0; var brk := 0.0
	func update(ks: float, kt: float, kb: float, speed: float, dt: float) -> void:
		var f := clampf(speed / 34, 0, 1); var i := lerpf(4.6, 2.4, f); var o := lerpf(5.0, 3.2, f)
		# the first part of the travel is quick, the last part takes a held key: taps give small corrections, holding gives full lock
		var rate := o * (.45 + .55 * absf(steer)) if ks == 0 else i + o if ks * steer < 0 else i * lerpf(1.15, .55, absf(steer))
		steer = move_toward(steer, ks, dt * rate); thr = move_toward(thr, kt, dt * (6.5 if kt > thr else 10.0)); brk = move_toward(brk, kb, dt * (4.5 if kb > brk else 12.0))
## A test player that can only hold or release W A S D, deciding about as often as a person does.
class KeyBot:
	var d := Driver.new(); var t := 0.0; var ks := 0; var kt := false; var kb := false; var kh := false
	func update(sim: RallySim, x: Vector3, r: Basis, v: Vector3, held: float, dt: float) -> void:
		var a := d.drive(sim, x, r, v, dt); t -= dt; if t > 0: return
		t = .08; var e := a.steer - held; ks = 1 if e > .16 else -1 if e < -.16 else int(signf(a.steer)) if absf(a.steer) > .22 and a.steer * held > 0 and e * a.steer > -.03 else 0; kb = a.brake > .3; kt = not kb and a.throttle > .42; kh = a.hand > .5
