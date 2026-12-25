class_name RallySim
## Raycast-suspension AWD rally car. Pure maths: give it a rigid body state, get back force and torque. Stage axes, SI units.

const MASS := 1300.0; const IXX := 520.0; const IYY := 1750.0; const IZZ := 1950.0
const AXF := 1.29; const AXR := -1.28; const TRACK := .815; const RADIUS := .325; const CGZ := .46; const TRAVEL := .27; const MOUNTZ := .498
const SPRING_F := 34000.0; const SPRING_R := 31000.0; const BUMP := 2600.0; const REBOUND := 3900.0; const ARB_F := 9000.0; const ARB_R := 13000.0
const WHEEL_I := 1.25; const PEAK_SLIP := .13; const PEAK_ANGLE := .19; const SHAPE_C := 1.36        # gravel: broad peak, keeps ~85 % when sliding
const GEARS: Array[float] = [-14.0, 14.2, 10.0, 7.45, 5.85, 4.75]                                     # index 0 = reverse
const REDLINE := 7600.0; const IDLE := 1500.0; const PEAK_TORQUE := 440.0; const SHIFT_TIME := .09
const BRAKE_F := 1750.0; const BRAKE_R := 1300.0; const HAND_BRAKE := 2900.0; const MAX_STEER := .62; const DRAG_A := .62
const ASSIST_TURN := 1.05; const ASSIST_SLIDE := .22; const ASSIST_YAW := 4.0; const ASSIST_MAX := 6.0; const ASSIST_ALIGN := .62       # sim-cade help
const RPM2RAD := PI / 30.0
const TORQUE_X: Array[float] = [0, 1500, 2500, 3500, 4500, 5500, 6500, 7600, 8200]; const TORQUE_Y: Array[float] = [.35, .45, .72, .97, 1.0, .97, .87, .72, .3]

## what the driver asks for
class Controls:
	var throttle := 0.0; var brake := 0.0; var steer := 0.0; var hand := 0.0; var shift := 0; var auto := true; var hold := false; var assist := true
## mechanical condition, 1 = perfect. Written by the damage system, read by the sim
class Health:
	var engine := 1.0; var turbo := 1.0; var gearbox := 1.0; var brakes := 1.0; var steering := 1.0; var cooling := 1.0
	var susp: PackedFloat64Array = [1, 1, 1, 1]; var tyre: PackedFloat64Array = [1, 1, 1, 1]; var toe: PackedFloat64Array = [0, 0, 0, 0]
class Wheel:
	var omega := 0.0; var comp := 0.0; var load := 0.0; var slip_x := 0.0; var slip_y := 0.0; var slide := 0.0; var steer := 0.0; var ground := false; var loose := 0.0; var road := true; var contact := Vector3.ZERO
	# scratch for the current step
	var len := 0.0; var fz := 0.0; var n := Vector3.UP; var fd := Vector3.ZERO; var rd := Vector3.ZERO; var fsum := Vector3.ZERO; var vl := 0.0; var vs := 0.0; var mu := 1.0; var drag := 0.0; var prev := -1.0

var down := 1.15
var w: Array[Wheel] = [Wheel.new(), Wheel.new(), Wheel.new(), Wheel.new()]      # FL FR RL RR
var rpm := 1500.0; var boost := 0.0; var steer := 0.0; var shift_t := 0.0; var speed_fwd := 0.0; var load := 0.0; var slip_angle := 0.0; var air := 0.0; var last_air := 0.0; var lateral := 0.0; var dist := 0.0; var abs_on := false; var gear := 1; var track := -1
var force := Vector3.ZERO; var torque := Vector3.ZERO; var frame := 0

func reset() -> void:
	w = [Wheel.new(), Wheel.new(), Wheel.new(), Wheel.new()]; rpm = 1500; boost = 0; steer = 0; shift_t = 0; speed_fwd = 0; load = 0; slip_angle = 0; air = 0; last_air = 0; lateral = 0; dist = 0; abs_on = false; gear = 1; track = -1
static func torque_curve(r: float) -> float:
	# restricted 1.6 turbo: thin below 2500, flat and strong 3500-6000, tailing off to the limiter
	for i in range(1, 9): if r < TORQUE_X[i]: return lerpf(TORQUE_Y[i - 1], TORQUE_Y[i], (r - TORQUE_X[i - 1]) / (TORQUE_X[i] - TORQUE_X[i - 1]))
	return .1
static func hub_local(i: int, ln: float) -> Vector3: return Vector3(AXF if i < 2 else AXR, TRACK if i & 1 else -TRACK, MOUNTZ - CGZ - ln)

## marches down the strut to the ground; fills the wheel's length, contact point, normal and surface
static func contact(i: int, c: Wheel, x: Vector3, r: Basis, idx: int) -> bool:
	var up := r.z; var top := x + r * hub_local(i, 0); c.len = TRAVEL; if up.z < .25: return false
	var lo := Stage.locate(top.x, top.y, maxi(idx, 0)); var l := absf(lo.x); var hw := Stage.width[Stage.sample(lo.y)] * .5; var rough: float
	if l < hw + .15:      # swept wheel tracks grip better than the loose gravel between and beside them
		var q := (l - .85) / .45; var swept := exp(-q * q); var edge := clampf((l - hw + 1.1) / 1.1, 0, 1); c.mu = 1.0 + .05 * swept - .13 * edge; c.drag = .012 + .02 * edge; rough = .007 + .010 * edge; c.loose = .55 + .45 * edge; c.road = true
	else: var t := clampf((l - hw) / 2.0, 0, 1); c.mu = lerpf(.84, .66, t); c.drag = lerpf(.04, .11, t); rough = lerpf(.018, .040, t); c.loose = .8 - .3 * t; c.road = false
	var d := TRAVEL + RADIUS
	for k in 4: var p := top - up * d; d += (p.z - Stage.rough_height(p.x, p.y, rough)) / up.z * .92
	var pt := top - up * d; c.contact = pt; c.n = Stage.normal(pt.x, pt.y); var hub := d - RADIUS; if hub >= TRAVEL: return false
	c.len = maxf(hub, -.10); return true

## x = centre of mass, r = orientation, v/om = velocities, all in stage axes. Results in force and torque
func step(dt: float, x: Vector3, r: Basis, v: Vector3, om: Vector3, inp: Controls, hp: Health) -> void:
	force = Vector3.ZERO; torque = Vector3.ZERO; frame += 1
	var fw := r.x; var rt := r.y; var up := r.z; var speed := v.length(); var vx := v.dot(fw); var vy := v.dot(rt); var yaw_r := om.dot(up)
	track = Stage.nearest(x.x, x.y, track); var lo := Stage.locate(x.x, x.y, track); lateral = lo.x; dist = lo.y; speed_fwd = vx; slip_angle = atan2(vy, absf(vx)) if speed > 2.5 else 0.0
	# ---- steering: input asks for tyre slip around the direction the front axle is really travelling, so slides are held, not fought
	var beta := atan2(vy + yaw_r * AXF, maxf(absf(vx), 3.0)) if speed > 3 else 0.0; var fast := clampf((speed - 4) / 22.0, 0, 1)
	var rng := lerpf(MAX_STEER, PEAK_ANGLE * 1.12, pow(fast, .6)); var align := (ASSIST_ALIGN if inp.assist else .35) * clampf((vx - 3) / 6.0, 0, 1)
	var want := clampf(inp.steer * rng + align * clampf(beta, -.6, .6), -MAX_STEER, MAX_STEER); steer += clampf(want - steer, -5.5 * dt, 5.5 * dt)
	var lame := 1 - hp.steering; var steer_now := steer * (1 - .3 * lame) + lame * .035 * sin(dist * .9)
	# ---- suspension
	var ground := 0; for i in 4: w[i].ground = contact(i, w[i], x, r, track)
	for i in 4:
		var c := w[i]; var f := i < 2; var k := (SPRING_F if f else SPRING_R) * lerpf(.45, 1, hp.susp[i]); if c.prev < 0: c.prev = c.len
		var comp := TRAVEL - c.len; var rate := clampf((c.prev - c.len) / dt, -6, 6); c.prev = c.len; c.comp = comp / TRAVEL; c.load = 0; c.slide = 0; c.fz = 0; c.fsum = Vector3.ZERO; if not c.ground: continue
		ground += 1; var stop := maxf(0, comp - TRAVEL * .82)
		var fz := k * comp + 260000.0 * stop + (BUMP * minf(rate, 1) + BUMP * .45 * maxf(rate - 1, 0) if rate > 0 else REBOUND * rate) * lerpf(.4, 1, hp.susp[i]) + (ARB_F if f else ARB_R) * (comp - (TRAVEL - w[i ^ 1].len))
		c.fz = clampf(fz, 0, 26000); c.load = c.fz
		c.steer = (steer_now * (1.05 if ((i & 1) == 1) == (steer_now > 0) else .95) if f else 0.0) + hp.toe[i]
		var d := r * Vector3(cos(c.steer), sin(c.steer), 0); c.fd = (d - c.n * d.dot(c.n)).normalized(); c.rd = c.n.cross(c.fd); var vp := v + om.cross(c.contact - x); c.vl = vp.dot(c.fd); c.vs = vp.dot(c.rd)
	air = 0.0 if ground else air + dt; if not ground: last_air = air
	# ---- gearbox
	var wavg := (w[0].omega + w[1].omega + w[2].omega + w[3].omega) * .25; var rev := inp.auto and inp.brake > .1 and inp.throttle < .1 and vx < 1.2 and not inp.hold; var thr := inp.throttle; var brk := inp.brake
	if inp.auto and gear == 0:
		if inp.throttle > .1 and vx > -1.5: gear = 1
		else: thr = inp.brake; brk = inp.throttle
	elif rev: gear = 0; thr = inp.brake; brk = 0
	if shift_t > 0: shift_t -= dt
	elif gear > 0 or not inp.auto:
		var ng := gear; var r0 := absf(maxf(vx, 0) / RADIUS * GEARS[gear]) / RPM2RAD
		if inp.auto:
			if r0 > lerpf(5600, REDLINE - 350, thr) and ng < 5 and ground > 1: ng += 1
			elif ng > 1 and r0 * GEARS[ng - 1] / GEARS[ng] < lerpf(3900, 5900, maxf(thr, brk)): ng -= 1
		elif inp.shift: ng = clampi(ng + inp.shift, 0, 5)
		if ng != gear: gear = ng; shift_t = SHIFT_TIME * (1 + 3.5 * (1 - hp.gearbox))
	var ratio := GEARS[gear]; var wheel_rpm := absf(wavg * ratio) / RPM2RAD; var launch := lerpf(IDLE, 4300, thr)
	var target := lerpf(IDLE, 5600, thr) + 350 * sin(dist + frame * .25) * thr if inp.hold else maxf(wheel_rpm, launch if gear <= 1 else IDLE); rpm += (target - rpm) * minf(1, dt * (7 if inp.hold else 24))
	var overheat := lerpf(.55, 1, hp.cooling); var cut := shift_t > 0 or wheel_rpm > REDLINE
	boost += ((clampf((rpm - 1800) / 1800.0, .25, 1) * thr if thr > .1 else .3) * hp.turbo - boost) * dt * (5.0 if thr > .1 else 2.0)
	var eng := 0.0 if cut or inp.hold else thr * PEAK_TORQUE * torque_curve(rpm) * (.55 + .45 * boost) * lerpf(.35, 1, hp.engine) * overheat; load = 0.0 if cut else thr
	var drive := eng * ratio * .88; if thr < .05 and not cut and wheel_rpm > IDLE: drive -= signf(wavg) * absf(ratio) * 38.0      # engine braking
	# ---- tyres and driveline, sub-stepped because wheels are light
	var hs := dt / 4; var hb := inp.hand > .1; abs_on = false; var bb := tan(PI / (2 * SHAPE_C)); var brakes := lerpf(.3, 1, hp.brakes)
	for k in 4:
		var af := (w[0].omega + w[1].omega) * .5; var ar := (w[2].omega + w[3].omega) * .5; var lock := 0.0 if hb else clampf((af - ar) * 60, -900, 900)
		for i in 4:
			var c := w[i]; var f := i < 2; var tq := (drive * .5 if f else 0.0) if hb else drive * (.235 if f else .265); tq += (-lock if f else lock) * .5 + clampf((w[i ^ 1].omega - c.omega) * (14.0 if f else 26.0), -500, 500)
			var fx := 0.0; var fy := 0.0; var slope := 0.0; var rr := RADIUS * lerpf(.86, 1, hp.tyre[i])
			if c.ground and c.fz > 1:
				var den := maxf(absf(c.vl), 2.5); var spin := c.omega * rr - c.vl; var sx := spin / den / PEAK_SLIP; var sy := -c.vs / den / PEAK_ANGLE; var rho := sqrt(sx * sx + sy * sy) + 1e-5
				var m := c.mu * (1.05 - .05 * c.fz / 3300.0) * lerpf(.52, 1, hp.tyre[i]) * (1.02 if f else 1.0) * c.fz * sin(SHAPE_C * atan(bb * rho))
				fx = m * sx / rho; fy = m * sy / rho; slope = m / rho / PEAK_SLIP * rr / den; c.slip_x = sx; c.slip_y = sy; c.slide = maxf(c.slide, clampf(rho - .7, 0, 3) * minf(1, maxf(absf(c.vs), absf(spin)) / 3.0))
			var br := brk * (BRAKE_F if f else BRAKE_R) * brakes + (HAND_BRAKE * inp.hand if hb and not f else 0.0) + (4000.0 if inp.hold else 0.0)
			if inp.assist and not hb and brk > 0 and c.slip_x < -1.5 and c.vl > 4: br *= .30; abs_on = true      # gravel ABS: lets the wheel dig in, not lock
			if c.ground: br += c.drag * c.fz * rr
			c.omega += hs * (tq - fx * rr) / (WHEEL_I + hs * rr * slope); var stop := br * hs / WHEEL_I; c.omega = 0.0 if absf(c.omega) <= stop else c.omega - signf(c.omega) * stop; c.omega = clampf(c.omega, -90, 230)
			c.fsum += (c.fd * fx + c.rd * fy) * .25
	for c in w: if c.ground:
		var nf := c.n * c.fz; force += c.fsum + nf; var arm := c.contact - x; torque += arm.cross(nf) + (arm + up * CGZ * .42).cross(c.fsum)      # roll centres: keeps the lean but not the rollovers
	# ---- aero, resistance, assists
	force -= v * speed * DRAG_A; if ground: force -= up * down * vx * vx
	if ground >= 2:
		force -= v.normalized() * minf(speed, 1) * 90
		if inp.assist:      # the wheel asks for a rate of turn; yaw is nudged towards it and wide slides are gathered up. Loose on the handbrake
			var go := clampf((vx - 3) / 6, 0, 1); var rmax := minf(1.9, ASSIST_TURN * 9.81 / maxf(vx, 3)); var ex := slip_angle - clampf(slip_angle, -ASSIST_SLIDE, ASSIST_SLIDE)
			var des := inp.steer * rmax * hp.steering + 1.6 * clampf(ex, -.7, .7); torque += up * clampf((des - yaw_r) * ASSIST_YAW, -ASSIST_MAX, ASSIST_MAX) * IZZ * go * (.12 if hb else 1.0) * (ground / 4.0)
		var side := Vector3(rt.x, rt.y, 0); var lean := asin(clampf(rt.z - (-(w[0].n.dot(side)) if w[0].ground else 0.0), -1, 1)); var over := lean - clampf(lean, -.14, .14)      # a hand under the low side before it tips
		if inp.assist and absf(over) > 0 and absf(over) < .8: torque += fw * IXX * (-over * 55 - om.dot(fw) * 6)
	elif ground == 0: var l := om * r; torque -= r * Vector3(l.x * IXX * 1.6, l.y * IYY * 1.3, l.z * IZZ * .5)
	if (inp.hold or (brk > .5 and speed < .6)) and ground: force -= (v - up * v.dot(up)) * MASS * 14; var gt := Vector3(0, 0, -9.81 * MASS); gt -= w[0].n * gt.dot(w[0].n); force -= gt; torque -= up * yaw_r * IZZ * 10
