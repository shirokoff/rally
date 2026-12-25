extends Node
## Game flow: menu, countdown, stage, results, input, co-driver, settings, and the test script runner (--  "script=demo;wait 5;shot a;quit").
enum Phase { MENU, COUNTDOWN, RACING, FINISHED, RETIRED }
const RIVALS: Array[String] = ["A. LINDQVIST", "M. DUVAL", "T. HAAPALA", "R. OKAFOR"]; const PACES: Array[float] = [1.035, 1.07, 1.115, 1.19]; const MENU_DIST := 5750.0
var car: RallyCar; var world: World; var fx: RallyFX; var view: SubViewport; var small: SubViewport; var screen: ColorRect; var hud: Hud; var voice: AudioStreamPlayer
var phase := Phase.MENU; var paused := false; var auto := true; var voice_on := true; var demo := false; var show_hud := true; var pad := false
var time := 0.0; var penalty := 0.0; var count := 0.0; var best := 0.0; var split_show := 0.0; var split_delta := 0.0; var has_split := false; var new_best := false; var msg := 0.0; var msg_text := ""; var fade := 1.0; var gfx := 2; var menu_sel := 0; var next_split := 0; var next_note := 0; var cam_pref := 0
var _bench := PackedFloat32Array(); var _my := PackedFloat32Array(); var _best_splits := PackedFloat32Array(); var _queue: Array[String] = []; var _driver := Driver.new(); var _demo_pace := .95; var _crash_said := -9.0; var _punct := false; var _last_count := 9; var _end_t := 0.0; var _flip := 0.0
var _script: PackedStringArray = []; var _wait := 0.0; var _scripted := false; var _keys := Driver.Keys.new(); var _steer := 0.0; var _bot := Driver.KeyBot.new(); var _bot_pace := 0.0; var _mouse := Vector2.ZERO; var _wheel := 0; var _shift := 0; var _nav := false; var _down := {}
var _have_ev := false; var _frame := 0; var _scale := .67; var _last_cam := Vector3.INF

func _ready() -> void:
	for a in OS.get_cmdline_user_args(): if a.begins_with("script="): _script = a.substr(7).split(";", false); _scripted = true; _wait = 1.5
	process_mode = Node.PROCESS_MODE_ALWAYS; pad = on_deck(); DisplayServer.window_set_title("Apex Rally"); if not _scripted: Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	view = SubViewport.new(); view.own_world_3d = true; view.use_hdr_2d = true; view.render_target_update_mode = SubViewport.UPDATE_ALWAYS; view.positional_shadow_atlas_size = 0; view.audio_listener_enable_3d = false; view.process_mode = Node.PROCESS_MODE_PAUSABLE; add_child(view)
	world = World.new(); view.add_child(world); world.build(); fx = RallyFX.new(); view.add_child(fx); fx.setup(world); car = RallyCar.new(); view.add_child(car); car.setup(world, fx); car.set_mirror_world(view)
	small = SubViewport.new(); small.size = Vector2i(64, 36); small.use_hdr_2d = true; small.disable_3d = true; small.render_target_update_mode = SubViewport.UPDATE_ALWAYS; add_child(small); var q := ColorRect.new(); q.size = Vector2(64, 36); q.material = World.smat("small", { "view": view.get_texture() }); small.add_child(q)
	screen = ColorRect.new(); screen.set_anchors_preset(Control.PRESET_FULL_RECT); screen.material = World.smat("post", { "view": view.get_texture(), "small": small.get_texture(), "adapted": _ev_tex }); screen.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(screen); hud = Hud.new(); hud.set_anchors_preset(Control.PRESET_FULL_RECT); add_child(hud); hud.setup(self)
	voice = AudioStreamPlayer.new(); voice.volume_db = 2; add_child(voice); for x in FileAccess.get_file_as_string("res://data/bench.txt").split("\n", false): _bench.append(float(x))
	get_window().size_changed.connect(_resize); _load(); _resize(); menu(); _keep_fullscreen()
## macOS sometimes drops the switch to full screen while the game is loading and leaves a small window, so look again a few times and repeat it
func _keep_fullscreen() -> void:
	for a in OS.get_cmdline_args(): if a in ["--windowed", "-w", "--resolution"]: return
	for i in 4:
		await get_tree().create_timer(1.0, true, false, true).timeout
		var w := get_window(); if w.size == DisplayServer.screen_get_size(w.current_screen): continue
		print("RALLY window was %s mode %d, switching to full screen again" % [w.size, w.mode]); w.mode = Window.MODE_WINDOWED; await get_tree().process_frame; await get_tree().process_frame; w.mode = Window.MODE_FULLSCREEN
static func on_deck() -> bool: return OS.get_environment("SteamDeck") == "1" or "deck" in OS.get_cmdline_user_args()
func _resize() -> void: var s := get_window().size; view.size = Vector2i(maxi(s.x, 64), maxi(s.y, 64))
# ------------------------------------------------------------------------------------------------ settings
func _load() -> void:
	if on_deck(): gfx = 3
	var c := ConfigFile.new(); if c.load("user://apex.cfg") == OK and not _scripted: best = c.get_value("rally", "best", 0.0); cam_pref = c.get_value("rally", "cam", 0); gfx = clampi(c.get_value("rally", "gfx", gfx), 0, 3); auto = c.get_value("rally", "auto", true); voice_on = c.get_value("rally", "voice", true); _best_splits = c.get_value("rally", "splits", PackedFloat32Array())
	apply_gfx()
func _save() -> void:
	if _scripted: return
	var c := ConfigFile.new(); for k in [["best", best], ["cam", cam_pref], ["gfx", gfx], ["auto", auto], ["voice", voice_on], ["splits", _best_splits]]: c.set_value("rally", k[0], k[1])
	c.save("user://apex.cfg")
func apply_gfx() -> void:
	_scale = [.50, .57, .67, .60][gfx]; view.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2; view.scaling_3d_scale = _scale; view.fsr_sharpness = 1.0; var e := world.env
	e.ssao_enabled = gfx == 2 or gfx == 1; e.ssao_radius = 1.2; e.ssao_intensity = 1.6; e.ssao_light_affect = 0.0; world.set_puddles(gfx == 1 or gfx == 2); e.glow_enabled = true; e.glow_normalized = false; e.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE; e.glow_hdr_threshold = 0; e.glow_bloom = 1; e.glow_hdr_luminance_cap = 1000; e.glow_intensity = 1; e.glow_strength = 1; var gl := [.02, .03, .018, .014, .008, .009, .012]; for i in 7: e.set_glow_level(i, gl[i])
	RenderingServer.directional_shadow_atlas_set_size([2048, 4096, 4096, 2048][gfx], true); RenderingServer.directional_soft_shadow_filter_set_quality([1, 2, 3, 1][gfx] as RenderingServer.ShadowQuality); var se: float = [70, 90, 120, 60][gfx]; world.sun.directional_shadow_max_distance = se; RenderingServer.global_shader_parameter_set("g_shadow_end", se); world.veg.lod = [1.8, 1.3, 1.0, 2.0][gfx]; RenderingServer.global_shader_parameter_set("g_lod", world.veg.lod)
# ------------------------------------------------------------------------------------------------ input
func _input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and not _scripted: _mouse += e.relative
	elif e is InputEventMouseButton and e.pressed and not _scripted: _wheel += int(e.button_index == MOUSE_BUTTON_WHEEL_UP) - int(e.button_index == MOUSE_BUTTON_WHEEL_DOWN)
	elif e is InputEventKey and e.pressed and not e.echo: _key(e.physical_keycode)
	elif e is InputEventJoypadButton and e.pressed: _button(e.button_index)
func _in_menu() -> bool: return phase == Phase.MENU or paused or phase >= Phase.FINISHED
func _key(k: Key) -> void:
	if k in [KEY_ENTER, KEY_W, KEY_S, KEY_UP, KEY_DOWN]: pad = false
	if k == KEY_ESCAPE: back(); return
	if _in_menu():
		if k in [KEY_UP, KEY_W]: menu_move(-1)
		elif k in [KEY_DOWN, KEY_S]: menu_move(1)
		elif k in [KEY_ENTER, KEY_KP_ENTER, KEY_SPACE]: select()
		return
	match k:
		KEY_C: next_cam()
		KEY_R, KEY_BACKSPACE: reset_car()
		KEY_H: show_hud = not show_hud
		KEY_T: auto = not auto
		KEY_E: _shift = 1
		KEY_Q: _shift = -1
func _button(b: JoyButton) -> void:
	pad = true; if b == JOY_BUTTON_START: back(); return
	if _in_menu():
		if b == JOY_BUTTON_DPAD_UP: menu_move(-1)
		elif b == JOY_BUTTON_DPAD_DOWN: menu_move(1)
		elif b == JOY_BUTTON_A: select()
		return
	match b:
		JOY_BUTTON_Y: next_cam()
		JOY_BUTTON_BACK: reset_car()
		JOY_BUTTON_RIGHT_SHOULDER: _shift = 1
		JOY_BUTTON_LEFT_SHOULDER: _shift = -1
func _held(ks: Array) -> float:
	for k in ks: if Input.is_physical_key_pressed(k) or _down.has(k): return 1.0
	return 0.0
static func _stick(v: float) -> float: return 0.0 if absf(v) < .18 else signf(v) * pow((absf(v) - .18) / .82, 2)
func _controls(dt: float) -> RallySim.Controls:
	var c := RallySim.Controls.new(); var j := 0; var js := Input.get_connected_joypads(); if js.size(): j = js[0]
	var ny := Input.get_joy_axis(j, JOY_AXIS_LEFT_Y); if absf(ny) < .3: _nav = false
	elif _in_menu() and not _nav and absf(ny) > .6: _nav = true; pad = true; menu_move(1 if ny > 0 else -1)
	if _in_menu(): _mouse = Vector2.ZERO; _wheel = 0; return c
	car.look_back = _held([KEY_B]) > 0 or Input.is_joy_button_pressed(j, JOY_BUTTON_RIGHT_STICK); var rx := _stick(Input.get_joy_axis(j, JOY_AXIS_RIGHT_X)); var ry := -_stick(Input.get_joy_axis(j, JOY_AXIS_RIGHT_Y)); var ms := .168 / DisplayServer.screen_get_scale()
	car.look(_mouse.x * ms + rx * 190 * dt, -_mouse.y * ms * .8 + ry * 110 * dt, _wheel, rx != 0 or ry != 0, dt); _mouse = Vector2.ZERO; _wheel = 0
	var ps := Input.get_joy_axis(j, JOY_AXIS_LEFT_X); var pt := Input.get_joy_axis(j, JOY_AXIS_TRIGGER_RIGHT); var pb := Input.get_joy_axis(j, JOY_AXIS_TRIGGER_LEFT); var ks := _held([KEY_D, KEY_RIGHT]) - _held([KEY_A, KEY_LEFT]); var kt := _held([KEY_W, KEY_UP]); var kb := _held([KEY_S, KEY_DOWN])
	if absf(ps) > .12 or pt > .05 or pb > .05: pad = true
	elif ks != 0 or kt > 0 or kb > 0: pad = false
	if pad: _steer += (signf(ps) * pow(clampf((absf(ps) - .10) / .88, 0, 1), 1.5) - _steer) * clampf(dt * 16, 0, 1); c.steer = _steer; c.throttle = pt; c.brake = pb; var sh := clampf(car.rumble(), 0, 1); Input.start_joy_vibration(j, sh * .6, sh, .06)
	else: _keys.update(ks, kt, kb, car.velocity().length(), dt); c.steer = _keys.steer; c.throttle = _keys.thr; c.brake = _keys.brk
	c.hand = 1.0 if _held([KEY_SPACE]) > 0 or Input.is_joy_button_pressed(j, JOY_BUTTON_B) else 0.0; c.auto = auto; c.shift = _shift; _shift = 0; return c
func _key_bot(dt: float) -> void:
	if _bot_pace <= 0 or phase != Phase.RACING: return
	_bot.d.pace = _bot_pace; _bot.update(car.sim, car.com(), car.rot(), car.velocity(), _keys.steer, dt); _down.clear(); if _bot.ks > 0: _down[KEY_D] = 1
	if _bot.ks < 0: _down[KEY_A] = 1
	if _bot.kt: _down[KEY_W] = 1
	if _bot.kb: _down[KEY_S] = 1
	if _bot.kh: _down[KEY_SPACE] = 1
# ------------------------------------------------------------------------------------------------ flow
func bench_at(d: float) -> float: var f := clampf(d / 20, 0, _bench.size() - 1.001); var i := int(f); return lerpf(_bench[i], _bench[i + 1], f - i)
func rival_time(i: int, d: float) -> float: return bench_at(d) * PACES[i] + 1.6 * sin(d / Stage.length * 9 + i * 2.1) * sin(PI * d / Stage.length)
func board() -> Array:
	var r: Array = []; var d := Stage.length if phase >= Phase.FINISHED or phase == Phase.MENU else clampf(car.sim.dist, 0, Stage.length); for i in 4: r.append({ "name": RIVALS[i], "time": rival_time(i, d), "me": false })
	if phase == Phase.MENU: if best > 0: r.append({ "name": "J. MARTIN", "time": best, "me": true })
	if phase != Phase.MENU: r.append({ "name": "J. MARTIN", "time": 1e6 if phase == Phase.RETIRED else time + penalty, "me": true })
	r.sort_custom(func(a, b): return a.time < b.time or (a.time == b.time and not a.me and b.me)); return r
func menu_items() -> Array:
	if paused: return ["RESUME", "RESTART STAGE", "MAIN MENU"]
	if phase >= Phase.FINISHED: return ["RESTART STAGE", "MAIN MENU"]
	return ["START STAGE", "WATCH AUTOPILOT", "CAMERA  " + ["CHASE", "HIGH", "COCKPIT", "BONNET"][cam_pref & 3], "GEARBOX  " + ("AUTO" if auto else "MANUAL"), "CO-DRIVER  " + ("ON" if voice_on else "OFF"), "GRAPHICS  " + ["FAST", "BALANCED", "ULTRA", "HANDHELD"][gfx], "QUIT"]
func menu_move(d: int) -> void: menu_sel = posmod(menu_sel + d, menu_items().size())
func select() -> void:
	if paused:
		var s := menu_sel; toggle_pause(); if s == 1: start_stage()
		if s == 2: menu()
		return
	if phase >= Phase.FINISHED:
		if _end_t < 1: return
		if menu_sel == 0: start_stage()
		else: menu()
		return
	match menu_sel:
		0: demo = false; start_stage()
		1: demo = true; start_stage()
		2: cam_pref = (cam_pref + 1) & 3; _save()
		3: auto = not auto; _save()
		4: voice_on = not voice_on; _save()
		5: gfx = (gfx + 1) & 3; apply_gfx(); _save()
		_: get_tree().quit()
func back() -> void:
	if phase == Phase.RACING or phase == Phase.COUNTDOWN: toggle_pause()
	elif phase >= Phase.FINISHED: menu()
func toggle_pause() -> void: paused = not paused; menu_sel = 0; get_tree().paused = paused; car.audio_on = not paused; if paused: car.synth.master = 0
func next_cam() -> void: cam_pref = (cam_pref + 1) & 3; car.set_cam(cam_pref as RallyCar.Cam); _save()
func menu() -> void:
	phase = Phase.MENU; menu_sel = 0; demo = false; _queue.clear(); fade = 1.35; car.repair(); car.place_at(MENU_DIST, 0, 24 + 34); var x := Stage.rot(0, 24, 0); var o := car.pos(); var p := o + x * Vector3(-6.40, -1.05, 0); var look := o + x * Vector3(3, -1.05, 1.18); p.z = Stage.height(p.x, p.y) + 1.78; car.menu_cam = Transform3D(Stage.look(look - p), p); car.set_cam(RallyCar.Cam.MENU); _have_ev = false
func start_stage() -> void:
	phase = Phase.COUNTDOWN; count = 5.6; _last_count = 6; time = 0; penalty = 0; next_split = 0; next_note = 1; _my.clear(); has_split = false; split_show = 0; new_best = false; _punct = false; _queue.clear(); voice.stop(); fade = 1.35; _flip = 0; _end_t = 0; _driver = Driver.new(); _driver.pace = _demo_pace; msg = 0; car.repair(); car.place_at(0); car.set_cam(cam_pref as RallyCar.Cam); say("n00"); _have_ev = false
func reset_car() -> void:
	if phase != Phase.RACING: return
	penalty += 5; msg = 2.5; msg_text = "RESET TO ROAD   +5.0"; fade = 1.35; car.place_at(clampf(car.sim.dist - 4, 0, Stage.length - 5)); for i in 4: car.hp.tyre[i] = 1
	_punct = false; say("reset", true)
func say(n: String, now := false) -> void:
	if now: _queue.clear(); voice.stop()
	_queue.append(n)
func finish(out: bool) -> void:
	phase = Phase.RETIRED if out else Phase.FINISHED; _end_t = 0; menu_sel = 0; car.orbit_t = deg_to_rad(RallyCar._yaw(car.rot().x) + 150); if not car.tv: car.set_cam(RallyCar.Cam.ORBIT)
	say("retire" if out else "finish", true); var t := time + penalty; if not out and not demo and _bot_pace <= 0 and (best <= 0 or t < best): best = t; new_best = true; _best_splits = _my.duplicate(); _save()
func _process(dt: float) -> void:
	_frame += 1; RenderingServer.global_shader_parameter_set("g_frame", float(_frame % 4096)); _run_script(dt); var inp := _controls(dt); car.stage_time = time + penalty; fade = maxf(0, fade - minf(dt, .05) * 1.6); msg -= dt
	if not paused:
		_key_bot(dt); _flow(dt, inp); car.update(dt)
	world.ground_view(car.camera); world.veg.update_view(car.camera, car.mirror_cam if car.cam == RallyCar.Cam.COCKPIT else null); _expose(dt)
func _flow(dt: float, inp: RallySim.Controls) -> void:
	var s := car.sim; var sp := car.velocity().length(); if demo: inp = _driver.drive(s, car.com(), Stage.gb(car.body.global_basis), car.velocity(), dt)
	if phase == Phase.COUNTDOWN:
		count -= dt; var c := ceili(count); if c < _last_count: _last_count = c; if c >= 1 and c <= 5: say("c%d" % c)
		inp.hold = true; if count <= 0: phase = Phase.RACING; say("go", true); msg = 1.2; msg_text = "GO!"
	elif phase == Phase.RACING:
		time += dt; split_show -= dt
		if next_split < Stage.splits.size() and s.dist >= Stage.splits[next_split]: var t := time + penalty; split_delta = t - (_best_splits[next_split] if next_split < _best_splits.size() else rival_time(0, Stage.splits[next_split])); _my.append(t); has_split = true; split_show = 5; next_split += 1; if next_note > 0: say("fast" if split_delta < 0 else "slow")
		while next_note < Stage.notes.size() and Stage.notes[next_note].start - s.dist < maxf(38, sp * 3.4 + 12):
			if Stage.notes[next_note].start > s.dist - 4: if _queue.size() > 1: _queue.pop_front()
			if Stage.notes[next_note].start > s.dist - 4: say("n%02d" % next_note)
			next_note += 1
		if car.crash.dv > 5 and car.clock - car.crash.time < .1 and car.clock - _crash_said > 6: _crash_said = car.clock; say("ouch1" if car.crash.dv > 9 else "ouch0", true)
		if not _punct: for t in car.hp.tyre: if t < 1: _punct = true; say("punct", true); msg = 3; msg_text = "PUNCTURE"; break
		_flip = _flip + dt if car.rot().z.z < .35 and sp < 3 else 0.0; if _flip > 2.2 or absf(s.lateral) > 55 or car.pos().z < -50: _flip = 0; reset_car()
		if car.retired: finish(true)
		elif s.dist >= Stage.length: finish(false)
	elif phase >= Phase.FINISHED:
		_end_t += dt; inp = RallySim.Controls.new(); inp.brake = .55 if sp > 1 else 1.0; if phase == Phase.FINISHED: inp.steer = _driver.drive(s, car.com(), Stage.gb(car.body.global_basis), car.velocity(), dt).steer
		if sp < 1.6: inp.hold = true
	else: inp = RallySim.Controls.new(); inp.hold = true
	car.input = inp
	if _queue.size() and not voice.playing: var n: String = _queue.pop_front(); if voice_on and ResourceLoader.exists("res://audio/%s.wav" % n): voice.stream = load("res://audio/%s.wav" % n); voice.play()
# ------------------------------------------------------------------------------------------------ exposure
## runs on the graphics card (exposure.glsl); nothing is read back, so a stalled frame cannot trip it up
var _ev_tex := Texture2DRD.new(); var _ev_rd := {}
func _expose(dt: float) -> void:
	var bias := -.45; if car.cam == RallyCar.Cam.MENU and not car.tv: bias = -1.15
	screen.material.set_shader_parameter("bias", bias); screen.material.set_shader_parameter("vignette", .4 + minf(car.velocity().length() / 160, .25))
	var jump := not _have_ev; if fade < 1.2: _have_ev = true
	RenderingServer.call_on_render_thread(_adapt.bind(minf(dt, .1), jump))
func _adapt(dt: float, jump: bool) -> void:
	var rd := RenderingServer.get_rendering_device(); var src := RenderingServer.texture_get_rd_texture(small.get_texture().get_rid()); if not src.is_valid(): return
	if _ev_rd.is_empty():
		var f := RDTextureFormat.new(); f.width = 1; f.height = 1; f.format = RenderingDevice.DATA_FORMAT_R32_SFLOAT; f.usage_bits = RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_STORAGE_BIT | RenderingDevice.TEXTURE_USAGE_CAN_UPDATE_BIT
		_ev_rd = { "tex": rd.texture_create(f, RDTextureView.new(), [PackedFloat32Array([-1.0]).to_byte_array()]), "shader": rd.shader_create_from_spirv(load("res://shaders/exposure.glsl").get_spirv()), "sampler": rd.sampler_create(RDSamplerState.new()) }; _ev_rd.pipe = rd.compute_pipeline_create(_ev_rd.shader); _ev_tex.texture_rd_rid = _ev_rd.tex; jump = true
	if _ev_rd.get("src") != src or not rd.uniform_set_is_valid(_ev_rd.uset):
		var a := RDUniform.new(); a.uniform_type = RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE; a.binding = 0; a.add_id(_ev_rd.sampler); a.add_id(src); var b := RDUniform.new(); b.uniform_type = RenderingDevice.UNIFORM_TYPE_IMAGE; b.binding = 1; b.add_id(_ev_rd.tex); _ev_rd.uset = rd.uniform_set_create([a, b], _ev_rd.shader, 0); _ev_rd.src = src
	var l := rd.compute_list_begin(); rd.compute_list_bind_compute_pipeline(l, _ev_rd.pipe); rd.compute_list_bind_uniform_set(l, _ev_rd.uset, 0); rd.compute_list_set_push_constant(l, PackedFloat32Array([dt, .32, 1.1, 1.0 if jump else 0.0]).to_byte_array(), 16); rd.compute_list_dispatch(l, 1, 1, 1); rd.compute_list_end()
func _exit_tree() -> void: RenderingServer.call_on_render_thread(_free_rd)
func _free_rd() -> void:
	var rd := RenderingServer.get_rendering_device(); _ev_tex.texture_rd_rid = RID(); for k in ["pipe", "shader", "sampler", "tex"]: if _ev_rd.has(k): rd.free_rid(_ev_rd[k])
	_ev_rd.clear()
# ------------------------------------------------------------------------------------------------ test script, same commands as the Unreal version
func _run_script(dt: float) -> void:
	if _script.is_empty(): return
	_wait -= dt; if _wait > 0: return
	var a := _script[0].strip_edges().split(" ", false); _script.remove_at(0); if a.is_empty(): return
	var f := func(i: int, d := 0.0) -> float: return float(a[i]) if a.size() > i else d
	match a[0]:
		"wait": _wait = f.call(1)
		"menu": car.tv = false; menu()
		"start": demo = false; start_stage()
		"demo": _demo_pace = f.call(1, .95); demo = true; start_stage(); count = .2
		"cam": car.tv = false; car.set_cam(int(f.call(1)) as RallyCar.Cam)
		"manual": demo = false
		"keybot": _bot_pace = f.call(1, .9)
		"key":
			if a.size() < 3 or f.call(2) > 0: _down[OS.find_keycode_from_string(a[1])] = 1; _key(OS.find_keycode_from_string(a[1]))
		"keyup": _down.erase(OS.find_keycode_from_string(a[1]))
		"go":
			var d: float = f.call(1); car.place_at(d, 0, -999, f.call(2)); time = bench_at(d) * 1.03; next_note = 0; while next_note < Stage.notes.size() and Stage.notes[next_note].start < d: next_note += 1
			next_split = 0; while next_split < Stage.splits.size() and Stage.splits[next_split] < d: next_split += 1
			_have_ev = false
		"tv": var t := Stage.tangent_at(f.call(1)); var p := Stage.point_at(f.call(1)) + Vector3.BACK.cross(t).normalized() * float(f.call(2)); p.z = Stage.height(p.x, p.y) + float(f.call(3, 1.5)); car.menu_cam.origin = p; car.tv_fov = f.call(4, 40.0); car.tv = true; car.set_cam(RallyCar.Cam.MENU)
		"view": car.tv = false; car.menu_cam = Transform3D(Stage.rot(f.call(4), f.call(3), 0), Stage.point_at(f.call(1)) + Vector3(0, 0, f.call(2) * .01)); car.set_cam(RallyCar.Cam.MENU)
		"hit": var p: Vector3 = Vector3(f.call(2), f.call(4), f.call(3)) * .01; car.apply_hit(f.call(1), car.xf * p, car.xf.basis * (Vector3(0, .6, 0) - p).normalized())
		"hud": show_hud = f.call(1) > 0
		"burst":      # speed without waiting for the display: frames are drawn but not shown
			for i in 20: RenderingServer.force_draw(false, .01)
			var t0 := Time.get_ticks_usec()
			for i in 150: RenderingServer.force_draw(false, .01)
			print("RALLY burst %s fps %.1f" % [a[1], 150e6 / (Time.get_ticks_usec() - t0)])
		"uncap": DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED); Engine.max_fps = 0
		"count": count = f.call(1); _last_count = ceili(count) + 1
		"gfx": gfx = clampi(int(f.call(1)), 0, 3); apply_gfx()
		"look": car.look(f.call(1), f.call(2), f.call(3), false, dt)
		"pick": menu_move(int(f.call(1)))
		"select": select()
		"back": back()
		"slow": Engine.time_scale = f.call(1, 1.0)
		"shot": _shot(a[1]); _wait = .3
		"raw": screen.material.set_shader_parameter("raw", f.call(1) > 0)
		"shq": RenderingServer.directional_soft_shadow_filter_set_quality(int(f.call(1)) as RenderingServer.ShadowQuality); RenderingServer.directional_shadow_atlas_set_size(int(f.call(2)), true); world.sun.light_angular_distance = f.call(3)
		"fsr": view.scaling_3d_mode = int(f.call(1)) as Viewport.Scaling3DMode; if f.call(2) > 0: view.scaling_3d_scale = f.call(2)
		"tune": RenderingServer.global_shader_parameter_set("g_tune", Vector4(f.call(1, 1.0), f.call(2, 1.0), f.call(3, 1.0), f.call(4, 1.0))); world.sun.light_energy = 13 * f.call(3, 1.0)
		"param": screen.material.set_shader_parameter(a[1], f.call(2))
		"hide":
			for l in world.veg.lists: if l.tag.begins_with(a[1]): l.node.visible = false
			if a[1] == "all": for l in world.veg.lists: l.node.visible = false
			if a[1] == "cast": for l in world.veg.lists: if l.cast: l.node.visible = false
			if a[1] == "shadow": world.sun.shadow_enabled = false
			if a[1] == "ssr": world.set_puddles(false)
			if a[1] == "ssao": world.env.ssao_enabled = false
			if a[1] == "glow": world.env.glow_enabled = false
			if a[1] == "heads": for h in car._heads: h.light_energy = 0
		"unhide":
			for l in world.veg.lists: l.node.visible = true
			world.sun.shadow_enabled = true; apply_gfx()
		"log": print("RALLY %s t%.2f d%.0f v%.0f lat%.1f z%.2f up%.2f fps %.0f struct %.2f eng %.2f gear%d rpm%.0f synth %.0f%%" % [a[1] if a.size() > 1 else "", time, car.sim.dist, car.kmh(), car.sim.lateral, car.pos().z - Stage.height(car.pos().x, car.pos().y), car.rot().z.z, Engine.get_frames_per_second(), car.structure, car.hp.engine, car.sim.gear, car.sim.rpm, car.synth.busy * 100])
		"counts": RenderingServer.call_on_render_thread(func(): for k in world.veg.counts().keys(): print("  ", k, " ", world.veg.counts()[k]))
		"perf": print("RALLY perf ", a[1] if a.size() > 1 else "", " fps ", Engine.get_frames_per_second(), " cpu ms ", snappedf(Performance.get_monitor(Performance.TIME_PROCESS) * 1000, .01), " physics ms ", snappedf(Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000, .01), " gpu ms ", snappedf(RenderingServer.viewport_get_measured_render_time_gpu(view.get_viewport_rid()), .01), " prims M ", snappedf(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, .01), " draws ", Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)); RenderingServer.viewport_set_measure_render_time(view.get_viewport_rid(), true)
		"audio": print("RALLY audio busy %.2f skips %d rate %d device %s window %s" % [car.synth.busy, car.synth._pb.get_skips(), AudioServer.get_mix_rate(), AudioServer.output_device, get_window().size])
		"rec":
			if f.call(1) > 0: car.synth.rec.clear(); car.synth.recording = true
			else:
				car.synth.recording = false; var o := FileAccess.open("res://tools/work/synth.f32", FileAccess.WRITE); var fl := PackedFloat32Array()
				for x in car.synth.rec: fl.append(x.x)
				o.store_buffer(fl.to_byte_array())
		"trace":
			if f.call(1) > 0: car.trace.clear(); car.tracing = true
			else: car.tracing = false; var o := FileAccess.open(a[2] if a.size() > 2 else "res://tools/work/trace.csv", FileAccess.WRITE); if o: o.store_string("\n".join(car.trace))
		"quit":
			if _shots > 0: _script.insert(0, "quit"); return
			get_tree().quit()
		_: print("RALLY unknown command ", a[0])
var _shots := 0
func _shot(n: String) -> void:
	_shots += 1
	await RenderingServer.frame_post_draw
	var path := n + ".png" if n.begins_with("/") else ProjectSettings.globalize_path("res://") + "tools/shots/%s.png" % n; DirAccess.make_dir_recursive_absolute(path.get_base_dir()); get_window().get_texture().get_image().save_png(path); _shots -= 1
