extends Node
# Debug only. main.gd adds this node only when you start Godot with --demo=NAME, never in normal play.
# It presses the same keys you would, counts physics frames (no clock), saves pictures to sim/runs/ and quits.
# Run: godot --path sim/godot -- --demo=hug
# Steps: "T" taps a key, "W+" holds it, "W-" lets go, a number waits that many frames (60 = 1 second), "shot" saves a picture.
# "closeup" / "wide": camera near her in a 3/4 view, and back to the room view.
# "gallery" (for the waitlist site, see ../tools/make_gallery.sh): the brain flies her through the room to her bed a few times with a following camera and no HUD.
# "viewer" (windowed, add --resolution 1366x768): key 2 must show "you look: tired", and she must be 120 to 200 px wide with her bed in view.
# "fly" (the brain demo): her trained brain flies her to a fixed nest from 5 fixed starts and prints how many steps each took.

const DEMOS := {
	"cheerful": [120, "shot"],
	"boxes": [60, "shot"],
	"tsundere4": ["T", "T", "T", "T", 240, "shot"],
	"tsundere5": ["T", "T", "T", "T", "T", 240, "shot"],
	"nudge": ["2", 420, "shot"],
	"hug": ["3", 420, "shot"],
	"takeover": ["3", 420, "W+", 90, "shot", "W-", 300, "shot"],
	"brain": ["B", "fly"],
	"gallery": ["B", "gallery"],
	"viewer": ["2", 5, "shot", "viewer"],
	"body": [30, "closeup", 2, "shot", "wide", "B", 150, "shot"],
}
const BRAIN_NEST := Vector2(3.2, 2.0)
const BRAIN_STARTS := [[Vector2(0.5, 0.6), 0.0], [Vector2(3.4, 3.4), PI], [Vector2(1.0, 3.4), -PI / 2], [Vector2(3.5, 0.5), 2.0], [Vector2(1.8, 2.2), 0.0]] # [spot, heading], all clear of the boxes
const MAX_BRAIN_STEPS := 400 # the same limit as Python's MAX_STEPS
const MID_FLIGHT_STEP := 15
const GALLERY_FLIGHTS := [[Vector2(1.6, 1.0), 0.0], [Vector2(1.8, 2.2), 0.0], [Vector2(3.5, 0.9), 2.0]] # the first goes round a box
const GALLERY_MAX_SECONDS := 19.0 # a safety stop, counted in physics frames like everything here
const GALLERY_HOLD := 45 # frames she keeps hovering on the bed before the cut
const GALLERY_FADE := 12 # frames to fade out, and again to fade in
const GALLERY_CAM := Vector3(1.0, 0.28, 0.6) # in front of her, to her side, and above her (meters): about eye height
const GALLERY_CAM_EASE := 3.0 # how fast the camera catches up, per second
const GALLERY_TURN_EASE := 1.0 # how fast the camera swings round when she turns

var demo_name := ""
var shots := 0
var home := Transform3D.IDENTITY # the room camera, while a closeup is on
var exit_code := 0 # 1 when a demo check failed
var cam_angle := 0.0 # the way the camera thinks she faces, eased
var cam_zoom := 1.0 # 1 far, less when she is landing
var fade: ColorRect
var frames := 0 # physics frames of the gallery movie so far


func _ready() -> void:
	if demo_name not in DEMOS:
		printerr("No demo called '%s'. Try one of: %s" % [demo_name, ", ".join(DEMOS.keys())])
		get_tree().quit(1)
		return
	seed(1) # same nest spot every run, so pictures are comparable
	await get_tree().physics_frame # let main.gd finish loading her mood first
	for step in DEMOS[demo_name]:
		if step is int:
			for i in step:
				await get_tree().physics_frame
		elif step == "shot":
			await _shot()
		elif step == "closeup" or step == "wide":
			_camera(step == "closeup")
		elif step == "fly":
			await _fly()
		elif step == "gallery":
			await _gallery()
		elif step == "viewer":
			_viewer()
		else:
			_key(step)
			await get_tree().physics_frame
	get_tree().quit(exit_code)


func _shot() -> void:
	await RenderingServer.frame_post_draw
	shots += 1
	var file := ProjectSettings.globalize_path("res://").path_join("../runs/%s_%d.png" % [demo_name, shots])
	var made := DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var saved := get_viewport().get_texture().get_image().save_png(file) if made == OK else made
	if saved != OK:
		printerr("FAIL could not save " + file.simplify_path())
		exit_code = 1
		return
	print("saved " + file.simplify_path())


func _camera(close: bool) -> void:
	var main = get_parent()
	main.follow_cam = not close
	if close:
		home = main.camera.transform
		main.camera.look_at_from_position(main.belfy.position + Vector3(0.6, 0.3, 0.5), main.belfy.position)
	else:
		main.camera.transform = home


func _viewer() -> void:
	var main = get_parent()
	var cam: Camera3D = main.camera
	var left := INF
	var right := -INF
	for part in main.belfy.find_children("*", "MeshInstance3D", true, false):
		var box: AABB = part.global_transform * part.get_aabb()
		for i in 8:
			var x := cam.unproject_position(box.get_endpoint(i)).x
			left = minf(left, x)
			right = maxf(right, x)
	var width := right - left
	var look: String = main.mood_label.text
	var ok_key := "you look: tired" in look
	var ok_width := width >= 120.0 and width <= 200.0
	var ok_bed := cam.is_position_in_frustum(main.goal.global_position)
	print("%s HUD after key 2: %s" % ["PASS" if ok_key else "FAIL", look])
	print("%s width %.0f px (want 120 to 200) at %s" % ["PASS" if ok_width else "FAIL", width, get_viewport().get_visible_rect().size])
	print("%s her bed is in view" % ("PASS" if ok_bed else "FAIL"))
	if not (ok_key and ok_width and ok_bed):
		exit_code = 1
	print("ALL PASS" if exit_code == 0 else "FAIL")


func _fly() -> void:
	var main = get_parent()
	if not main.brain_ok:
		printerr("FAIL brain did not load")
		exit_code = 1
		return
	while not main.brain_on: # the B key press arrives a frame later
		await get_tree().physics_frame
	main.vibe = "focused" # so main.gd leaves the nest alone when she lands (we count first)
	main.goal.position = Vector3(BRAIN_NEST.x, 0.01, -BRAIN_NEST.y)
	var per_step := roundi(main.BRAIN_DT * Engine.physics_ticks_per_second)
	var fails := 0
	for i in BRAIN_STARTS.size():
		_place(BRAIN_STARTS[i][0], BRAIN_STARTS[i][1])
		var mid := i == 0
		while not main.landed() and main.brain_frames < MAX_BRAIN_STEPS * per_step:
			await get_tree().physics_frame
			if mid and main.brain_frames >= MID_FLIGHT_STEP * per_step:
				mid = false
				await _shot()
		var steps := ceili(main.brain_frames / float(per_step))
		var ok: bool = main.landed() and steps <= MAX_BRAIN_STEPS
		print("PASS start %d: landed after %d steps" % [i + 1, steps] if ok else "FAIL start %d: did not land in %d steps" % [i + 1, MAX_BRAIN_STEPS])
		fails += int(not ok)
	await _shot()
	if fails:
		exit_code = 1
	print("ALL PASS" if exit_code == 0 else "FAIL, see above")


func _place(spot: Vector2, heading: float) -> void:
	var main = get_parent()
	main.belfy.pos = spot
	main.belfy.vel = Vector2.ZERO
	main.belfy.heading = heading
	main.belfy.step(0, 0, 0) # draw her at the start
	main.brain_frames = 0 # her first pick comes at once


func _gallery() -> void:
	var main = get_parent()
	if not main.brain_ok:
		printerr("FAIL brain did not load")
		exit_code = 1
		return
	while not main.brain_on:
		await get_tree().physics_frame
	main.vibe = "focused" # so main.gd leaves the nest alone
	main.follow_cam = false
	_gallery_look()
	main.goal.position = Vector3(BRAIN_NEST.x, 0.01, -BRAIN_NEST.y)
	var sharpest := 0.0
	var turn_frame := 0
	var last_heading := 0.0
	var mid_frame := 0
	var land_frame := 0
	for i in GALLERY_FLIGHTS.size():
		_place(GALLERY_FLIGHTS[i][0], GALLERY_FLIGHTS[i][1])
		cam_angle = GALLERY_FLIGHTS[i][1]
		cam_zoom = 1.0
		_follow(1.0) # the camera starts at her side, no swoop across the room
		await _fade(0.0)
		var held := 0
		while frames < GALLERY_MAX_SECONDS * Engine.physics_ticks_per_second and held < GALLERY_HOLD:
			await _tick()
			held += int(main.landed())
			if i == 0: # the turn round the box: where she swings her heading the most
				var swing := absf(angle_difference(last_heading, main.belfy.heading))
				if swing > sharpest and main.brain_frames > MID_FLIGHT_STEP * main.BRAIN_DT * Engine.physics_ticks_per_second: # not the first spin
					sharpest = swing
					turn_frame = frames
				last_heading = main.belfy.heading
			elif i == 1 and mid_frame == 0 and main.brain_frames >= MID_FLIGHT_STEP * 2 * main.BRAIN_DT * Engine.physics_ticks_per_second:
				mid_frame = frames
		land_frame = frames - held
		if held < GALLERY_HOLD:
			printerr("FAIL flight %d never landed" % (i + 1))
			exit_code = 1
		if i < GALLERY_FLIGHTS.size() - 1:
			await _fade(1.0)
	for pair in [["still_1", mid_frame], ["still_2", turn_frame], ["still_3", land_frame]]:
		print("%s %.2f" % [pair[0], pair[1] / float(Engine.physics_ticks_per_second)]) # seconds into the movie, for make_gallery.sh
	print("movie seconds %.2f" % (frames / float(Engine.physics_ticks_per_second)))


func _tick() -> void: # one physics frame: the clock of the movie
	await get_tree().physics_frame
	frames += 1
	_follow(1.0 / Engine.physics_ticks_per_second)


func _gallery_look() -> void: # soft light, a calm blue world, no HUD
	var main = get_parent()
	main.get_node("HUD").visible = false
	main.you.visible = false
	var env: Environment = main.get_node("WorldEnvironment").environment
	var sky := ProceduralSkyMaterial.new() # a soft blue gradient
	sky.sky_top_color = Color(0.5, 0.7, 0.93)
	sky.sky_horizon_color = Color(0.86, 0.93, 1.0)
	sky.ground_horizon_color = Color(0.86, 0.93, 1.0)
	sky.ground_bottom_color = Color(0.6, 0.76, 0.92)
	env.sky = Sky.new()
	env.sky.sky_material = sky
	env.background_mode = Environment.BG_SKY
	env.glow_enabled = true # a subtle glow (SSAO needs Forward+, this project is Compatibility)
	env.glow_intensity = 0.25
	env.glow_bloom = 0.05
	get_viewport().msaa_3d = Viewport.MSAA_4X
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.86, 0.92, 1.0)
	env.ambient_light_energy = 0.5
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var sun: DirectionalLight3D = main.get_node("Sun")
	sun.light_color = Color(1.0, 0.95, 0.88)
	sun.light_energy = 0.45
	sun.light_angular_distance = 2.5 # a big soft sun: soft shadow edges
	sun.shadow_blur = 2.0
	sun.rotation_degrees = Vector3(-50, -35, 0)
	var floor_mat := StandardMaterial3D.new()
	floor_mat.albedo_color = Color(0.36, 0.52, 0.74)
	floor_mat.roughness = 0.3 # a little glossy
	floor_mat.clearcoat_enabled = true
	floor_mat.clearcoat = 0.4
	floor_mat.clearcoat_roughness = 0.3
	main.get_node("Floor").set_surface_override_material(0, floor_mat)
	var bed := StandardMaterial3D.new()
	bed.albedo_color = Color(0.9, 0.62, 0.6)
	main.goal.set_surface_override_material(0, bed)
	main.camera.fov = 42.0
	var pastels := [Color(0.72, 0.85, 1.0), Color(1.0, 0.95, 0.82)] # sky blue and cream
	for i in main.boxes_node.get_child_count():
		var box_mat := StandardMaterial3D.new()
		box_mat.albedo_color = pastels[i % 2]
		box_mat.roughness = 0.6
		box_mat.emission_enabled = true # a little glow so the shaded sides stay pastel
		box_mat.emission = pastels[i % 2] * 0.25
		main.boxes_node.get_child(i).mesh.material = box_mat
	fade = ColorRect.new()
	fade.color = Color(0.62, 0.78, 0.94) # fades into the sky color
	fade.set_anchors_preset(Control.PRESET_FULL_RECT)
	var layer := CanvasLayer.new()
	layer.layer = 10
	layer.add_child(fade)
	main.add_child(layer)


func _fade(to: float) -> void: # frame-counted fade of the screen cover: 1 is covered
	var from := fade.modulate.a
	for i in range(1, GALLERY_FADE + 1):
		await _tick()
		fade.modulate.a = lerpf(from, to, i / float(GALLERY_FADE))


func _clear_view(at: Vector3, ahead: Vector3, side: Vector3) -> Vector3: # the first camera spot where no box is in the way
	var tries := [Vector3(1, 1, 1), Vector3(1, 1, -1), Vector3(0.5, 1.5, 1), Vector3(0.5, 3, 1), Vector3(0, 6, 0)] # ahead, up and side scales
	var spot := at
	for t in tries:
		spot = at + (ahead * GALLERY_CAM.x * t.x + side * GALLERY_CAM.z * t.z) * cam_zoom + Vector3(0, GALLERY_CAM.y * t.y, 0)
		var blocked := false
		for box in get_parent().boxes_node.get_children():
			var size: Vector3 = box.mesh.size
			var area := AABB(box.position - size / 2, size).grow(0.03)
			blocked = blocked or area.has_point(spot) or area.intersects_segment(spot, at)
		if not blocked:
			return spot
	return spot


func _follow(dt: float) -> void: # the camera eases after her at a close 3/4 angle, and comes closer as she lands
	var main = get_parent()
	var belfy: Node3D = main.belfy
	cam_angle = lerp_angle(cam_angle, belfy.heading, minf(GALLERY_TURN_EASE * dt, 1.0))
	var landing := smoothstep(1.0, 0.25, belfy.pos.distance_to(main._goal_pos()))
	cam_zoom = lerpf(cam_zoom, 1.0 - 0.35 * landing, minf(2.0 * dt, 1.0))
	var ahead := Vector3(cos(cam_angle), 0, -sin(cam_angle))
	var side := Vector3(sin(cam_angle), 0, cos(cam_angle))
	var want := _clear_view(belfy.position, ahead, side)
	var cam: Camera3D = main.camera
	cam.position = want if dt >= 1.0 else cam.position.lerp(want, minf(GALLERY_CAM_EASE * dt, 1.0))
	cam.look_at(belfy.position + Vector3(0, 0.03, 0) - ahead * 0.05)


func _key(step: String) -> void:
	var event := InputEventKey.new()
	event.keycode = OS.find_keycode_from_string(step.trim_suffix("+").trim_suffix("-"))
	event.pressed = not step.ends_with("-")
	Input.parse_input_event(event)
	if not step.ends_with("+") and not step.ends_with("-"): # a tap: press, then let go
		var up := event.duplicate()
		up.pressed = false
		Input.parse_input_event(up)
