extends SceneTree
# godot --headless --path godot -s tools/simtest.gd -- pace : autopilot over the whole stage, pure maths, no collisions
func _init() -> void:
	Stage.load_all(); var a := OS.get_cmdline_user_args(); var s := RallySim.new(); var hp := RallySim.Health.new(); var d := Driver.new(); d.pace = float(a[0]) if a.size() else .95; var dt := 1.0 / 120; var p := Stage.point_at(0); var t := Stage.tangent_at(0); var r := Stage.make_xz(t, Stage.normal(p.x, p.y))
	var x := Vector3(p.x, p.y, Stage.height(p.x, p.y) + .03) + r.z * RallySim.CGZ; var v := Vector3.ZERO; var om := Vector3.ZERO; var tm := 0.0; var inp := RallySim.Controls.new(); var top := 0.0; var airm := 0.0; var latm := 0.0; var t0 := Time.get_ticks_usec(); var n := 0; var log: Array = []
	while s.dist < Stage.length and tm < 400:
		if n % 2 == 0: inp = d.drive(s, x, r, v, dt * 2)
		s.step(dt, x, r, v, om, inp, hp); v += (s.force / RallySim.MASS + Vector3(0, 0, -9.8)) * dt; var tl := s.torque * r; om += r * Vector3(tl.x / RallySim.IXX, tl.y / RallySim.IYY, tl.z / RallySim.IZZ) * dt; om *= 1 - .02 * dt; x += v * dt
		if om.length() > 1e-6: r = (Basis(om.normalized(), om.length() * dt) * r).orthonormalized()
		tm += dt; n += 1; top = maxf(top, v.length() * 3.6); airm = maxf(airm, s.air); latm = maxf(latm, absf(s.lateral)); if x.is_finite() == false or r.z.z < 0: print("upset at ", s.dist); break
		if n % 2400 == 0: log.append("%d:%d" % [int(tm), int(s.dist)])
	print("pace %.2f  time %.2f  dist %.0f  top %.0f km/h  air %.2f s  lateral %.1f m  %.0f us/step  %s" % [d.pace, tm, s.dist, top, airm, latm, (Time.get_ticks_usec() - t0) / float(n), " ".join(log)]); quit()
