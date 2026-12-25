class_name RallyCar
extends Node3D
## The car: a rigid body driven by RallySim, body panels that dent, flap and tear off, wheels, cameras, and what it throws up.
## Logic is in stage axes (x forward, y right, z up) and metres; nodes are in Godot space.

enum Cam { CHASE, HIGH, COCKPIT, BONNET, NUM, MENU, ORBIT }
class BodyPanel:
	var name := ""; var node: MeshInstance3D; var tough := 0.0; var center := Vector3.ZERO; var hinge := Vector3.ZERO; var hurt := 0.0; var off := false; var rest := false; var vel := Vector3.ZERO; var spin := Vector3.ZERO
	var fresh: Array = []; var arr: Array = []; var weld: Array = []; var welds: PackedInt32Array = []; var mats: Array = []; var bound := AABB()

var world: World; var fx: RallyFX; var synth: Synth; var body: HullBody; var hull: Node3D; var trunk: Node3D; var camera: Camera3D
var sim := RallySim.new(); var input := RallySim.Controls.new(); var hp := RallySim.Health.new(); var structure := 1.0; var retired := false; var dirt := .35
var crash := { "dv": 0.0, "at": Vector3.ZERO, "time": -10.0 }; var clock := 0.0; var stage_time := 0.0; var audio_on := true; var vol := 1.0; var look_back := false; var placed := false
var cam := Cam.CHASE; var menu_cam := Transform3D(); var tv := false; var tv_fov := 40.0; var orbit_t := 0.0; var film := {}
var look_yaw := 0.0; var look_pitch := 0.0; var zoom := 1.0; var zoom_to := 1.0; var look_lag := .24
var trace: PackedStringArray = []; var tracing := false
var _panels: Array[BodyPanel] = []; var _wheels: Array[MeshInstance3D] = []; var _brakes: Array[MeshInstance3D] = []; var _inside: Array[Node3D] = []; var _chassis: MeshInstance3D; var _lamps: MeshInstance3D; var _steering: Node3D; var _paint: ShaderMaterial; var _tail: ShaderMaterial; var _heads: Array[SpotLight3D] = []; var _cabin: OmniLight3D; var _mirror: SubViewport; var mirror_cam: Camera3D; var _dash: Dash
var _place := {}; var _t0 := Transform3D(); var _t1 := Transform3D(); var _v := Vector3.ZERO; var _noise := FastNoiseLite.new(); var _dents: Array = []; var _job := -1; var _job_out: Array = []
var _cam_p := Vector3.ZERO; var _cam_dir := Vector3.RIGHT; var _fov := 70.0; var _shake := 0.0; var _spin: PackedFloat64Array = [0, 0, 0, 0]; var _emit: PackedFloat64Array = [0, 0, 0, 0]; var _last_gear := 1; var _prev_air := 0.0; var _steam := 0.0; var _lat_g := 0.0; var _long_g := 0.0; var _prev_v := Vector3.ZERO; var _tick := 0; var _aim_z := 0.0; var _aim_v := 0.0
var _look_to := Vector2.ZERO; var _look_vel := Vector2.ZERO; var _looking := false; var _nudge := Vector2.ZERO; var _look_idle := 99.0; var _look_ret := 0.0; var _look_clear := 1.0; var _zoom_vel := 0.0
var xf := Transform3D()      # where the car is shown this frame (Godot space)

func _mesh(n: String, par: Node3D, inside := false) -> MeshInstance3D:
	var m := MeshInstance3D.new(); m.mesh = world.dressed(n, { "HeadLamp": world.mat("HeadLamp"), "TailLamp": _tail, "DashScreen": _dash_mat, "Mirror": _mirror_mat, "CarPaint": _paint }); m.gi_mode = GeometryInstance3D.GI_MODE_DISABLED; par.add_child(m); if inside: _inside.append(m); m.visible = false
	return m
var _dash_mat: ShaderMaterial; var _mirror_mat: ShaderMaterial
func setup(w: World, f: RallyFX) -> void:
	world = w; fx = f; process_priority = 0; physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; _noise.noise_type = FastNoiseLite.TYPE_PERLIN; _noise.frequency = 1; _noise.fractal_type = FastNoiseLite.FRACTAL_NONE
	_paint = World.smat("paint", { "livery": World.tex("T_livery"), "livery_mask": World.tex("T_livery_mask") }); _tail = world.mat("TailLamp").duplicate(); _dash = Dash.new(); add_child(_dash); _dash_mat = World.smat("screen", { "tex": _dash.get_texture() })
	_mirror = SubViewport.new(); _mirror.size = Vector2i(384, 120); _mirror.use_hdr_2d = true; _mirror.render_target_update_mode = SubViewport.UPDATE_DISABLED; _mirror.positional_shadow_atlas_size = 0; add_child(_mirror); mirror_cam = Camera3D.new(); mirror_cam.keep_aspect = Camera3D.KEEP_WIDTH; mirror_cam.fov = 44; mirror_cam.near = .1; mirror_cam.far = 9000; _mirror.add_child(mirror_cam); _mirror_mat = World.smat("mirror", { "tex": _mirror.get_texture() })
	hull = Node3D.new(); add_child(hull); trunk = Node3D.new(); hull.add_child(trunk); camera = Camera3D.new(); camera.keep_aspect = Camera3D.KEEP_WIDTH; camera.near = .08; camera.far = 20000; add_child(camera); camera.make_current()
	for p in [["body", 0], ["bonnet", 15], ["bumper_f", 10], ["bumper_r", 10], ["door_l", 17], ["door_r", 17], ["fender_l", 0], ["fender_r", 0], ["wing", 12], ["mirror_l", 3.5], ["mirror_r", 3.5]]: _panel(p[0], p[1])
	_chassis = _mesh("chassis", trunk); _lamps = _mesh("lamps", trunk); for i in 4: _wheels.append(_mesh("wheel", hull)); _brakes.append(_mesh("brake", hull))
	_mesh("cockpit", trunk, true); _mesh("mirror_glass", trunk, true); _steering = _mesh("steering", trunk, true); _steering.position = Vector3(.22, .835, -.36); _mesh("hand_l", _steering, true); _mesh("hand_r", _steering, true)
	_cabin = OmniLight3D.new(); _cabin.position = Vector3(-.26, 1.26, .02); _cabin.light_energy = 5.5; _cabin.omni_range = 2.2; _cabin.omni_attenuation = 2; _cabin.light_specular = .25; _cabin.light_color = Color(1, .86, .70).linear_to_srgb(); _cabin.visible = false; trunk.add_child(_cabin)
	for s in [-1, 1]: var l := SpotLight3D.new(); l.transform = Transform3D(Stage.gb(Stage.rot(-4, s * 3, 0)) * Basis(Vector3.UP, -PI / 2), Vector3(2.12, .70, s * .60)); l.light_energy = 90; l.spot_range = 50; l.spot_attenuation = 2; l.spot_angle = 32; l.spot_angle_attenuation = .45; l.light_color = Color(1, .93, .82).linear_to_srgb(); l.light_cull_mask = 1; trunk.add_child(l); _heads.append(l)
	_make_body(); synth = Synth.new(); add_child(synth); set_cam(Cam.CHASE)
func set_mirror_world(vp: Viewport) -> void: _mirror.world_3d = vp.world_3d
func _panel(n: String, tough: float) -> void:
	var p := BodyPanel.new(); p.name = n; p.tough = tough; var m := World.mesh(n); p.bound = m.get_aabb(); p.center = p.bound.get_center(); p.node = MeshInstance3D.new(); trunk.add_child(p.node)
	for s in m.get_surface_count():
		var a := m.surface_get_arrays(s); var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]; var c := PackedColorArray(); c.resize(v.size()); c.fill(Color(0, 0, 0, 1)); a[Mesh.ARRAY_COLOR] = c; var map := {}; var wl := PackedInt32Array(); wl.resize(v.size())
		for i in v.size(): var k := Vector3i((v[i] * 4000).round()); if not map.has(k): map[k] = map.size()
		for i in v.size(): wl[i] = map[Vector3i((v[i] * 4000).round())]
		p.fresh.append(a); p.weld.append(wl); p.welds.append(map.size()); var sn := m.surface_get_name(s); p.mats.append(_paint if sn == "CarPaint" else world.mat(sn))
	p.arr = p.fresh.duplicate(true); p.hinge = Vector3(1, .92, 0) if n == "bonnet" else Vector3(-1.5, 1.2, 0) if n == "wing" else p.center; _panels.append(p); _upload(p)
func _upload(p: BodyPanel) -> void:
	var m := ArrayMesh.new(); for s in p.arr.size(): m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, p.arr[s]); m.surface_set_material(s, p.mats[s])
	p.node.mesh = m
func _make_body() -> void:
	body = HullBody.new(); body.car = self; body.mass = RallySim.MASS; body.custom_integrator = true; body.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM; body.center_of_mass = Vector3(0, RallySim.CGZ, 0); body.inertia = Vector3(RallySim.IXX, RallySim.IZZ, RallySim.IYY); body.can_sleep = false; body.continuous_cd = true; body.contact_monitor = true; body.max_contacts_reported = 12; body.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var pm := PhysicsMaterial.new(); pm.friction = .32; pm.bounce = .08; body.physics_material_override = pm; body.collision_layer = 4; body.collision_mask = 1; var a := World.mesh("collision").surface_get_arrays(0); var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]; var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]; var par: Array[int] = []; var ids := {}; var id := PackedInt32Array()
	for q in v: var k := Vector3i((q * 2000).round()); if not ids.has(k): ids[k] = ids.size(); par.append(par.size())
	for q in v: id.append(ids[Vector3i((q * 2000).round())])
	var root := func(x: int) -> int:
		while par[x] != x: x = par[x]
		return x
	for t in range(0, ix.size(), 3): var r: int = root.call(id[ix[t]]); par[root.call(id[ix[t + 1]])] = r; par[root.call(id[ix[t + 2]])] = root.call(r)
	var pcs := {}; for i in v.size(): var r: int = root.call(id[i]); if not pcs.has(r): pcs[r] = PackedVector3Array()
	for i in v.size(): pcs[root.call(id[i])].append(v[i])
	for k in pcs: if pcs[k].size() >= 4: var c := CollisionShape3D.new(); var s := ConvexPolygonShape3D.new(); s.points = pcs[k]; s.margin = .01; c.shape = s; body.add_child(c)
	add_child(body)
class HullBody extends RigidBody3D:
	var car: RallyCar
	func _integrate_forces(s: PhysicsDirectBodyState3D) -> void: car.physics(s)
func physics(s: PhysicsDirectBodyState3D) -> void:
	if not _place.is_empty(): s.transform = _place.t; s.linear_velocity = Stage.g(_place.v); s.angular_velocity = Vector3.ZERO; _t0 = s.transform; _t1 = _t0; _v = _place.v; _place = {}; sim.reset(); return
	_t0 = _t1; _t1 = s.transform; if not placed: s.linear_velocity = Vector3.ZERO; s.angular_velocity = Vector3.ZERO; return
	var r := Stage.gb(s.transform.basis); var x := Stage.g(s.transform * Vector3(0, RallySim.CGZ, 0)); var v := Stage.g(s.linear_velocity); var om := -Stage.g(s.angular_velocity); var dt := s.step
	if s.get_contact_count():
		var j := Vector3.ZERO; var best := 0.0; var at := Vector3.ZERO; var nm := Vector3.UP
		for i in s.get_contact_count(): var q := s.get_contact_impulse(i); j += q; if q.length() >= best: best = q.length(); at = s.get_contact_collider_position(i); nm = s.get_contact_local_normal(i)
		if clock - crash.time >= .12 and j.length() / RallySim.MASS >= .9: apply_hit(j.length() / RallySim.MASS, at, nm)
	if x.is_finite() and x.z > Stage.height(x.x, x.y) - 1.5:
		sim.step(dt, x, r, v, om, input, hp); input.shift = 0; var tl := sim.torque * r; v += sim.force * (dt / RallySim.MASS); om += r * Vector3(tl.x / RallySim.IXX, tl.y / RallySim.IYY, tl.z / RallySim.IZZ) * dt
	v.z -= 9.8 * dt; om *= 1 - .02 * dt; s.linear_velocity = Stage.g(v); s.angular_velocity = -Stage.g(om); _v = v

func velocity() -> Vector3: return _v      # stage axes
func kmh() -> float: return _v.length() * 3.6
func pos() -> Vector3: return Stage.g(xf.origin)
func rot() -> Basis: return Stage.gb(xf.basis)
func com() -> Vector3: return Stage.g(_t1 * Vector3(0, RallySim.CGZ, 0))
func place_at(d: float, lateral := 0.0, yaw := -999.0, speed := 0.0) -> void:
	var p := Stage.point_at(d); var t := Stage.rot(0, yaw, 0).x if yaw > -900 else Stage.tangent_at(d); var q := p + Vector3.BACK.cross(t).normalized() * lateral; q.z = Stage.height(q.x, q.y) + .03; var b := Stage.gb(Stage.make_xz(t, Stage.normal(q.x, q.y)))
	_place = { "t": Transform3D(b, Stage.g(q)), "v": t * speed }; xf = _place.t; _t0 = xf; _t1 = xf; _v = _place.v; sim.reset(); sim.dist = d; world.ground_near(xf.origin); _cam_dir = t; look_reset(); _cam_p = q - t * 6 + Vector3(0, 0, 2.2); _prev_v = _place.v; _prev_air = 0; crash.time = clock; crash.dv = 0.0; placed = true; _aim_z = q.z; _aim_v = 0
func repair() -> void:
	_finish_dents(true); hp = RallySim.Health.new(); structure = 1; retired = false; dirt = .35; sim.down = 1.15
	for p in _panels:
		p.arr = p.fresh.duplicate(true); p.hurt = 0; p.rest = false; if p.off: p.off = false; p.node.reparent(trunk, false)
		p.node.transform = Transform3D.IDENTITY; _upload(p)
	_paint.set_shader_parameter("crack", 0.0); _lamps.visible = true; fx.clear(); fx.restore(); set_cam(cam, false)
# ------------------------------------------------------------------------------------------------ damage
## dv = change of speed in m/s, place and direction in Godot space
func apply_hit(dv: float, wp: Vector3, wn: Vector3) -> void:
	if dv < .9: return
	var inv := _t1.affine_inverse(); var l := inv * wp; var d := (_t1.basis.transposed() * wn).normalized(); if d.dot(Vector3(0, .6, 0) - l) < 0: d = -d
	print("RALLY hit %.1f m/s at (%.0f, %.0f, %.0f)" % [dv, l.x * 100, l.z * 100, l.y * 100]); crash = { "dv": dv, "at": l, "time": clock }; _shake = minf(1.6, _shake + dv * .13); synth.impact = clampf(.28 + dv * .085, 0, 1.5)
	var depth := clampf((dv - .8) * 2.3, 0, 26) * .01; var rad := (26 + dv * 4.2) * .01; var e := maxf(0, dv - 2.2); if depth > .002: _dents.append([l, d, depth, rad])
	for p in _panels:
		if p.off or p.tough <= 0: continue
		p.hurt += dv * (1 - clampf((p.center.distance_to(l) - .45) / .95, 0, 1)); if p.name == "wing" and l.y > 1.25: p.hurt += dv
		if p.hurt > p.tough: _detach(p, _t1.basis * d * dv * .4)
	# what the hit broke, by where it landed
	var front := clampf((l.x - .9) / .7, 0, 1); var rear := clampf((-l.x - 1.2) / .6, 0, 1); var low := clampf((.7 - l.y) / .4, 0, 1)
	hp.cooling = maxf(0, hp.cooling - e * .045 * front); hp.engine = maxf(.12, hp.engine - e * .018 * front); hp.turbo = maxf(.2, hp.turbo - e * .020 * front); hp.gearbox = maxf(.15, hp.gearbox - e * .016 * (low * .6 + rear)); hp.brakes = maxf(.35, hp.brakes - e * .008); structure = maxf(0, structure - maxf(0, dv - 5) * .026)
	for i in 4:
		var n := 1 - clampf((Vector3(1.29 if i < 2 else -1.28, .33, .88 if i & 1 else -.88).distance_to(l) - .25) / .65, 0, 1); if n <= 0: continue
		hp.susp[i] = maxf(.1, hp.susp[i] - e * .055 * n); if i < 2: hp.steering = maxf(.25, hp.steering - e * .032 * n)
		hp.toe[i] = clampf(hp.toe[i] + e * .0045 * n * (1 if randf() > .5 else -1), -.075, .075); if hp.tyre[i] >= 1 and e * n > 3.5 and randf() < e * n * .055: hp.tyre[i] = 0
	if l.x > 1.7 and dv > 7: _lamps.visible = false
	if dv > 4.5 and (l.y > .85 or dv > 9): _paint.set_shader_parameter("crack", 1.0)
	if dv > 21 or structure <= 0: retired = true
	for i in mini(26, int(dv * 3)): fx.stone(wp, Stage.g(_v) * .5 + RallyFX.rnd3() * 2.6 + Vector3(0, 2, 0), randf_range(.02, .05)); if i % 3 == 0: fx.dust(wp, RallyFX.rnd3() * 1.6, .45, .4, 1.4)
## denting twenty thousand points takes a few milliseconds, so it runs beside the game and the new shape is swapped in when it is done
func _finish_dents(drop := false) -> void:
	if _job >= 0 and (drop or WorkerThreadPool.is_task_completed(_job)):
		WorkerThreadPool.wait_for_task_completion(_job); _job = -1; if not drop: for p in _job_out: _upload(p)
	if drop: _dents.clear()
	elif _job < 0 and _dents.size(): var d := _dents; _dents = []; _job_out = []; _job = WorkerThreadPool.add_task(_dent_all.bind(d, _panels.filter(func(p): return not p.off)), true)
func _dent_all(ds: Array, ps: Array) -> void: for p in ps: for d in ds: if _dent(p, d[0], d[1], d[2], d[3]) and not _job_out.has(p): _job_out.append(p)
func _hash(p: Vector3, s: float) -> float: return _noise.get_noise_3d(p.x / s, p.z / s, p.y / s) * 1.4
static func _weld_normals(v: PackedVector3Array, ix: PackedInt32Array, wl: PackedInt32Array, n: int) -> PackedVector3Array:
	var o := PackedVector3Array(); o.resize(n)
	for i in range(0, ix.size(), 3): var a := ix[i]; var b := ix[i + 1]; var c := ix[i + 2]; var k := (v[c] - v[a]).cross(v[b] - v[a]); o[wl[a]] += k; o[wl[b]] += k; o[wl[c]] += k
	for i in n: o[i] = o[i].normalized()
	return o
func _dent(p: BodyPanel, l: Vector3, d: Vector3, depth: float, rad: float) -> bool:
	if not p.bound.grow(rad + .1).has_point(l): return false
	var any := false
	for s in p.arr.size():
		var a: Array = p.arr[s]; var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]; var hits := PackedInt32Array(); var r2 := rad * rad; for i in v.size(): if v[i].distance_squared_to(l) < r2: hits.append(i)
		if hits.is_empty(): continue
		var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]; var v0: PackedVector3Array = p.fresh[s][Mesh.ARRAY_VERTEX]; var c: PackedColorArray = a[Mesh.ARRAY_COLOR]; var nn: PackedVector3Array = a[Mesh.ARRAY_NORMAL]; var old := _weld_normals(v, ix, p.weld[s], p.welds[s])
		for i in hits:
			var q := v[i].distance_squared_to(l) / r2; var w := (1 - q) * (1 - q); var p0 := v0[i] * 100; var j := Vector3(_hash(p0, 9), _hash(p0 + Vector3(7, 21, 60), 9), _hash(p0 + Vector3(40, 3, 9), 9))
			var m := v[i] + d * depth * w * (.72 + .75 * _hash(p0, 17)) + j * depth * .42 * w; v[i] = v0[i] + (m - v0[i]).limit_length(.34); c[i].r = minf(1, c[i].r + w * depth * 100 * 15 / 255)      # push in, then crumple
		var new := _weld_normals(v, ix, p.weld[s], p.welds[s])
		for i in v.size(): var w: int = p.weld[s][i]; var dn := new[w] - old[w]; if dn.length_squared() > 1e-6: nn[i] = (nn[i] + dn * (-1.0 if nn[i].dot(old[w]) < 0 else 1.0)).normalized()
		a[Mesh.ARRAY_VERTEX] = v; a[Mesh.ARRAY_NORMAL] = nn; a[Mesh.ARRAY_COLOR] = c; any = true
	return any
func _detach(p: BodyPanel, kick: Vector3) -> void:
	p.off = true; p.rest = false; p.node.visible = true; p.node.reparent(self, true); p.vel = Stage.g(_v) * .82 + kick + Vector3(0, 2.3, 0) + RallyFX.rnd3() * .9; p.spin = RallyFX.rnd3() * randf_range(2, 7); p.node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON; if p.name == "wing": sim.down = .35
	print("RALLY lost ", p.name)
# ------------------------------------------------------------------------------------------------ per frame
func update(dt: float) -> void:
	if not placed: return
	clock += dt; var f := Engine.get_physics_interpolation_fraction(); xf = _t0.interpolate_with(_t1, f); hull.transform = xf; RenderingServer.global_shader_parameter_set("g_car", xf.affine_inverse()); _finish_dents(); world.ground_near(xf.origin)
	var sp := _v.length(); var acc := (_v - _prev_v) / maxf(dt, .004); _prev_v = _v; var k := minf(1, dt * 7); var r := rot(); _lat_g += (clampf(acc.dot(r.y), -14, 14) - _lat_g) * k; _long_g += (clampf(acc.dot(r.x), -14, 14) - _long_g) * k
	if _prev_air > .22 and sim.air <= 0:
		var h := clampf(_prev_air, 0, 1.5); _shake += h * .9; synth.impact = .25 + h * .5; if _prev_air > .75: for i in 4: hp.susp[i] = maxf(.1, hp.susp[i] - (_prev_air - .75) * .22)
		for i in 14: fx.dust(xf.origin + RallyFX.rnd3() * 1.1, Stage.g(_v) * .3 + RallyFX.rnd3() * 2, .7, .45, 1.8)
	_prev_air = sim.air; if hp.cooling < .55 and sp > 1: hp.engine = maxf(.12, hp.engine - dt * (.55 - hp.cooling) * .006)      # a holed radiator slowly cooks the engine
	if cam != Cam.MENU or tv:
		var q := fx.knock(xf, Stage.g(_v)); if q[0] > 0: body.linear_velocity *= 1 - minf(q[0], 40) / 1300 * .8; apply_hit(minf(4.5, .9 + sp * q[0] * .0045), q[1], -Stage.g(_v).normalized())
	dirt = minf(1, dirt + dt * sp * .00012); _paint.set_shader_parameter("dirt", dirt); _visuals(dt, sp); _throw(dt, sp); _camera(dt, sp); _sound(sp)
func _visuals(dt: float, sp: float) -> void:
	var c := Stage.g(xf * Vector3(0, RallySim.CGZ, 0)); var r := rot(); var tmp := RallySim.Wheel.new()
	for i in 4:
		RallySim.contact(i, tmp, c, r, sim.track); _spin[i] = fmod(_spin[i] + sim.w[i].omega * dt, TAU); var right := i & 1; var l := RallySim.hub_local(i, tmp.len) + Vector3(0, 0, RallySim.CGZ - (1 - hp.tyre[i]) * .045); var camber := deg_to_rad((1.0 if right else -1.0) * (1.2 + (1 - hp.susp[i]) * 9))
		# the same turns as in Unreal; mirrored axes flip the sign of every angle
		var b := Basis(Vector3.UP, -sim.w[i].steer) * Basis(Vector3.RIGHT, -camber); var side := Basis(Vector3.UP, PI) if right else Basis.IDENTITY; _wheels[i].transform = Transform3D(b * Basis(Vector3.BACK, -_spin[i]) * side, Stage.g(l)); _brakes[i].transform = Transform3D(b * side, Stage.g(l))
	for p in _panels:
		if not p.off:      # damaged panels work loose and flap before they go
			var loose := clampf((p.hurt / p.tough - .45) / .55, 0, 1) if p.tough > 0 else 0.0; if loose <= 0: continue
			var fl := loose * minf(sp / 18, 1.4) * (.6 + .4 * sin(clock * 31 + p.center.x * 100)); var q: Basis
			if p.name == "bonnet": q = Stage.rot(fl * 16, 0, 0)
			elif p.name.begins_with("bumper"): q = Stage.rot(-loose * 2, 0, loose * 5 + fl * 2.5)
			elif p.name == "wing": q = Stage.rot(-fl * 5, 0, loose * 6)
			else: q = Stage.rot(0, (1 if p.center.z > 0 else -1) * fl * 7, 0)
			q = Stage.gb(q); p.node.transform = Transform3D(q, p.hinge - q * p.hinge)
		elif not p.rest:
			p.vel.y -= 9.81 * dt; var ce := p.node.global_transform * p.center; var n := ce + p.vel * dt; var w := p.spin.length(); var q := Basis(p.spin / maxf(w, .01), w * dt) * p.node.global_basis if w > .01 else p.node.global_basis; var g := Stage.height(n.x, n.z) + .14
			if n.y < g: n.y = g; p.vel = Vector3(p.vel.x * .72, absf(p.vel.y) * .3, p.vel.z * .72); p.spin *= .6; if p.vel.length() < .7: p.rest = true
			p.node.global_transform = Transform3D(q.orthonormalized(), n - q * p.center)
	trunk.basis = Stage.gb(Stage.rot(clampf(_long_g * .06, -.8, .8), 0, -clampf(_lat_g * .10, -1.2, 1.2))); _steering.basis = Stage.gb(Stage.rot(-20, 0, 0)) * Basis(Vector3.RIGHT, sim.steer / RallySim.MAX_STEER * 1.75)
	_tail.set_shader_parameter("glow", 26.0 if input.brake > .05 else 3.5); for l in _heads: l.visible = _lamps.visible
	if cam == Cam.COCKPIT:
		if _tick % 3 == 0: _dash.show_data({ "rpm": sim.rpm, "boost": sim.boost * 1.5, "brake": input.brake, "water": 91 + (1 - hp.cooling) * 38, "km": maxf(0, sim.dist) * .001, "tyre": (hp.tyre[0] + hp.tyre[1] + hp.tyre[2] + hp.tyre[3]) * .25, "steer": hp.steering, "engine": hp.engine, "gear": sim.gear, "speed": roundi(sp * 3.6), "time": stage_time })
		_tick += 1; if _tick % 4 == 0: mirror_cam.global_transform = trunk.global_transform * Transform3D(Stage.gb(Stage.rot(-3, 180, 0)) * Basis(Vector3.UP, -PI / 2), Vector3(-2.05, 1.18, 0)); _mirror.render_target_update_mode = SubViewport.UPDATE_ONCE
func _throw(dt: float, sp: float) -> void:
	if dt > .2: return
	var v := Stage.g(_v); var f := xf.basis.x; var rt := xf.basis.z
	for i in 4:
		var w := sim.w[i]; if not w.ground: continue
		var sl := clampf(w.slide, 0, 2.5); _emit[i] += ((clampf(sp / 26, 0, 1.4) * (9 if i < 2 else 30) if sp > 4 else 0.0) + sl * (24 if w.road else 12)) * dt; var p := Stage.g(w.contact); var spin := clampf(w.omega * RallySim.RADIUS - sp, 0, 12)
		while _emit[i] > 1: _emit[i] -= 1; fx.dust(p + Vector3(randf_range(-.18, .18), .14, randf_range(-.18, .18)) - v * randf() * dt, v * .52 - f * spin * .4 + Vector3(randf_range(-.7, .7), randf_range(.3, 1.3), randf_range(-.7, .7)), randf_range(.6, 1.15) * (1 + sl * .25), (.75 if w.road else .28) * clampf(.45 + sl * .4 + sp / 60, 0, 1.1), randf_range(1.5, 3.4))
		if sp > 5 or sl > .5:
			for k in int((sp * .45 + sl * 26 + spin * 5) * w.loose * (.45 if i < 2 else 1.0) * dt + randf()): var up := randf_range(.12, .55); fx.stone(p + Vector3(0, .06, 0), v * .55 + (-f * (1 - up) + Vector3(0, up, 0)) * (sp * .22 + sl * 2.6 + spin * .8) * randf_range(.5, 1.1) + rt * ((1 if i & 1 else -1) * randf_range(-.4, 1.6)), randf_range(.013, .046))
	_steam -= dt; if hp.cooling < .55 and _steam < 0: _steam = .07; fx.dust(xf * Vector3(1.5, .92, randf_range(-.4, .4)), v * .8 + Vector3(0, 1.6, 0), .4, lerpf(.55, .12, hp.cooling / .55), 1.5, 1)
func _sound(sp: float) -> void:
	var sl := 0.0; var g := 0; var lo := 0.0; for w in sim.w: sl += minf(w.slide, 1.5) * .3; g += int(w.ground); lo += w.loose * .25
	synth.rpm = sim.rpm; synth.load = sim.load; synth.boost = sim.boost; synth.slide = minf(sl, 1.2); synth.speed = sp; synth.ground = g / 4.0; synth.loose = .4 + lo * .8; synth.inside = 1.0 if cam == Cam.COCKPIT else 0.0; synth.damage = 1 - hp.engine; synth.flat_ = 1 - minf(minf(hp.tyre[0], hp.tyre[1]), minf(hp.tyre[2], hp.tyre[3])); synth.master = vol * ((.75 if tv else .25) if cam == Cam.MENU else 1.0) if audio_on else 0.0; if sim.gear != _last_gear: _last_gear = sim.gear; synth.shift += 1
func rumble() -> float: return minf(1, _shake * .8 + sim.w[2].slide * .12 + (0.0 if sim.w[0].road else .25))
func set_cam(c: Cam, cut := true) -> void:
	look_reset(); cam = c; var inn := c == Cam.COCKPIT; for i in _inside: i.visible = inn
	_cabin.visible = inn; _paint.set_shader_parameter("coat", .06 if inn else 1.0); _paint.set_shader_parameter("lift", .16 if inn else 0.0); # the outside is gone altogether, so the sun reaches the cabin
	for p in _panels: p.node.visible = p.off or not inn or p.name in ["bonnet", "fender_l", "fender_r"]
	_chassis.visible = not inn; _lamps.transparency = 1.0 if inn else 0.0; if cut: _cam_dir = rot().x; _cam_p = pos() - _cam_dir * 5.5 + Vector3(0, 0, 2)
func look_reset() -> void: look_yaw = 0; look_pitch = 0; _look_ret = 0; _look_to = Vector2.ZERO; _look_vel = Vector2.ZERO; _look_idle = 99; _looking = false; _nudge = Vector2.ZERO
## mouse or right stick, degrees (up = look up) and zoom notches; the view glides back by itself once the car moves
func look(yaw: float, pitch: float, notches: float, stick: bool, dt: float) -> void:
	if notches != 0: zoom_to = clampf(zoom_to * pow(.88, notches), .5, 2)
	_nudge = _nudge * exp(-dt * 5) + Vector2(yaw, pitch); if yaw == 0 and pitch == 0: return
	if not _looking and not stick and _nudge.length() < 2.5: return      # a knocked mouse shouldn't swing the view
	_looking = true; _look_idle = 0; _look_ret = 0; _look_to.x += yaw; _look_to.y = clampf(_look_to.y + pitch, -75, 45)
	if cam == Cam.COCKPIT: _look_to = Vector2(clampf(_look_to.x, -80, 80), clampf(_look_to.y, -35, 25))
	elif cam == Cam.BONNET: _look_to = Vector2(clampf(_look_to.x, -100, 100), clampf(_look_to.y, -20, 40))
## critically damped spring: gathers speed, trails the target and settles without overshoot, the same at any frame rate. Returns [value, speed]
static func swing(x, to, v, lag: float, dt: float) -> Array: var w := 2 / maxf(lag, .01); var e := exp(-w * dt); var d = x - to; var k = (v + d * w) * dt; return [to + (d + k) * e, (v - k * w) * e]
func _look_update(dt: float, sp: float) -> void:
	var z := swing(zoom, zoom_to, _zoom_vel, look_lag * 1.2, dt); zoom = z[0]; _zoom_vel = z[1]; if not _looking: return
	if look_back: look_reset(); return
	_look_idle += dt; var q := clampf((sp - 3) / 14, 0, 1)      # 0 at walking pace, 1 from 60 km/h: the faster, the sooner and quicker it comes back
	if sp < 2.5 or _look_idle < lerpf(1.5, .6, q): _look_ret = 0
	else:
		if _look_ret == 0: var turns := 360 * roundf(_look_to.x / 360); _look_to.x -= turns; look_yaw -= turns      # take the short way home
		_look_ret = minf(1, _look_ret + dt * 1.8); _look_to *= exp(-dt * lerpf(2.4, 5, q) * _look_ret * _look_ret)
	var l := swing(Vector2(look_yaw, look_pitch), _look_to, _look_vel, look_lag * (.7 if cam == Cam.COCKPIT or cam == Cam.BONNET else 1.0), dt); look_yaw = l[0].x; look_pitch = l[0].y; _look_vel = l[1]
	if _look_ret > 0 and l[0].length() < .1 and _look_to.length() < .1: look_reset()
static func _yaw(v: Vector3) -> float: return rad_to_deg(atan2(v.y, v.x))
## swing the chase view round the car by the look angles; with no look and no zoom it leaves the view as it was
func _orbit(p: Vector3, b: Basis, lc: Vector3, ahead: Vector3, roll: float, dt: float) -> Array:
	var k := smoothstep(0, 1, maxf(absf(wrapf(look_yaw, -180, 180)) / 45, absf(look_pitch) / 25)); if not _looking and absf(zoom - 1) < .002: _look_clear = 1; return [p, b]
	var piv := lc + Vector3(0, 0, .7); var o := p - piv; var d := o.length() * zoom; var el := rad_to_deg(asin(clampf(o.z / o.length(), -1, 1))); _look_to.y = clampf(_look_to.y, el - 80, el + 5); look_pitch = clampf(look_pitch, el - 80, el + 5); var dir := Stage.rot(el - look_pitch, _yaw(o) + look_yaw, 0).x; p = piv + dir * d; var free := 1.0
	var q := PhysicsShapeQueryParameters3D.new(); var s := SphereShape3D.new(); s.radius = .18; q.shape = s; q.collision_mask = 3; q.transform.origin = Stage.g(piv + dir * 1.5); q.motion = Stage.g(dir * maxf(d - 1.5, .01)); var hit := get_world_3d().direct_space_state.cast_motion(q); if hit.size() and hit[0] < 1: free = clampf((1.5 + hit[0] * (d - 1.5) - .1) / d, .3, 1)
	for i in range(1, 17): var t := i / 16.0; var x := piv + dir * d * t; if t * d > 2.2 and x.z < Stage.height(x.x, x.y) + .25: free = minf(free, maxf(.3, t - 1 / 16.0)); break
	_look_clear += (free - _look_clear) * clampf(dt * (14 if free < _look_clear else 3), 0, 1); p = piv + dir * d * lerpf(1, _look_clear, k); p.z = maxf(p.z, Stage.height(p.x, p.y) + lerpf(.6, .32, k)); return [p, Stage.look(ahead.lerp(lc + Vector3(0, 0, .6), k) - p, roll)]
func _n1(x: float) -> float: return _noise.get_noise_1d(x) * 1.4
func _camera(dt: float, sp: float) -> void:
	var lc := pos(); var r := rot(); var fw := r.x; _look_update(dt, sp); _shake = maxf(0, _shake - dt * (1.4 + _shake * 2)); var p := Vector3.ZERO; var b := Basis.IDENTITY; var f := 70.0; var buzz := (.1 if sim.air > 0 else 1.0) * clampf(sp / 40, 0, 1); var sh := Vector3(_n1(clock * 17), _n1(clock * 19 + 40), _n1(clock * 23 + 90))
	match cam:
		Cam.MENU:
			p = menu_cam.origin
			if tv: b = Stage.look(lc + Vector3(0, 0, .3) - p); b = b * Stage.rot(.10 * sin(clock * 2.1), .14 * sin(clock * 1.7), 0); f = tv_fov
			else: p.z += .03 * sin(clock * .4); b = menu_cam.basis * Stage.rot(.12 * sin(clock * .31), .25 * sin(clock * .23), 0); f = 56
		Cam.ORBIT: orbit_t += dt * .28; p = lc + Vector3(cos(orbit_t) * 6.2, sin(orbit_t) * 6.2, 1.9); p.z = maxf(p.z, Stage.height(p.x, p.y) + .7); b = Stage.look(lc + Vector3(0, 0, .7) - p); f = 52
		Cam.COCKPIT: var t := trunk.global_transform; p = Stage.g(t * Vector3(-.42 - _long_g * .0045, 1.105 + sh.z * buzz * .009 + _shake * sh.x * .05, -.36 - _lat_g * .0038)); b = Stage.gb(t.basis) * Stage.rot(-1 + sh.x * buzz * .35 + look_pitch, 180.0 if look_back else 3 + sim.steer * 9 + look_yaw, -_lat_g * .10 + sh.y * (buzz * .3 + _shake * 3)); f = 78 + sp * .10
		Cam.BONNET: p = Stage.g(xf * Vector3(.72, 1.22 + sh.z * buzz * .008, 0)); b = r * Stage.rot(-4 + sh.x * buzz * .4 + look_pitch, 180.0 if look_back else look_yaw, sh.y * _shake * 3); f = 76 + sp * .22
		_:      # chase: follows the direction of travel, so slides show the side of the car
			var hi := cam == Cam.HIGH; var d := fw.lerp(_v.normalized(), clampf((sp - 4) / 10, 0, .52)) if sp > 4 else fw; if _v.dot(fw) < -2: d = fw
			d.z *= .55; d = d.normalized(); if look_back: d = -fw
			_cam_dir = (_cam_dir + (d - _cam_dir) * clampf(dt * (30 if look_back else 5.2), 0, 1)).normalized(); var dist := (9.0 if hi else 5.6) + sp * .017 - _long_g * .035; var want := lc - _cam_dir * dist + Vector3(0, 0, 4.8 if hi else 1.96); var az := _cam_p.z + (want.z - _cam_p.z) * (1 - exp(-dt * 9)); _cam_p = Vector3(want.x, want.y, want.z if absf(az - want.z) > 2 else az); _cam_p.z = maxf(_cam_p.z, Stage.height(_cam_p.x, _cam_p.y) + .6)
			p = _cam_p + sh * (buzz * .013 + _shake * .16); var a := swing(_aim_z, lc.z, _aim_v, .16, dt); _aim_z = a[0]; _aim_v = a[1]; if absf(_aim_z - lc.z) > 1.2: _aim_z = lc.z; _aim_v = 0      # the view rides over bumps instead of nodding at each one
			var ahead := Vector3(lc.x, lc.y, _aim_z) + _cam_dir * (2.6 if hi else 2.1) + Vector3(0, 0, .6 if hi else .92); var roll := sh.y * _shake * 1.6; b = Stage.look(ahead - p, roll); var o := _orbit(p, b, lc, ahead, roll, dt); p = o[0]; b = o[1]; f = (60 if hi else 66) + minf(sp * .42, 17)
	_fov += (f - _fov) * clampf(dt * (100 if cam >= Cam.MENU else 5), 0, 1); camera.global_transform = Transform3D(Stage.gb(b) * Basis(Vector3.UP, -PI / 2), Stage.g(p)); camera.fov = _fov
	if tracing: trace.append("%.6f,%.6f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.3f" % [clock, dt, lc.x, lc.y, lc.z, p.x, p.y, p.z, sp])
