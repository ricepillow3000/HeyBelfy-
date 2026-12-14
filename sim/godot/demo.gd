extends Node
# Debug only. main.gd adds this node only when you start Godot with --demo=NAME, never in normal play.
# It presses the same keys you would, counts physics frames (no clock), saves pictures to sim/runs/ and quits.
# Run: godot --path sim/godot -- --demo=hug
# Steps: "T" taps a key, "W+" holds it, "W-" lets go, a number waits that many frames (60 = 1 second), "shot" saves a picture.
# "closeup" / "wide": camera near her in a 3/4 view, and back to the room view.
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
	"home": [60, "shot"],
	"homedesk": [60, "desk", 2, "shot"],
	"body": [30, "closeup", 2, "shot", "wide", "B", 150, "shot"],
}
const BRAIN_NEST := Vector2(3.2, 2.0)
const BRAIN_STARTS := [[Vector2(0.5, 0.6), 0.0], [Vector2(3.4, 3.4), PI], [Vector2(1.0, 3.4), -PI / 2], [Vector2(3.5, 0.5), 2.0], [Vector2(1.8, 2.2), 0.0]] # [spot, heading], all clear of the boxes
const MAX_BRAIN_STEPS := 400 # the same limit as Python's MAX_STEPS
const MID_FLIGHT_STEP := 15

var demo_name := ""
var shots := 0
var home := Transform3D.IDENTITY # the room camera, while a closeup is on
var exit_code := 0 # 1 when a demo check failed


func _ready() -> void:
	if demo_name not in DEMOS:
		printerr("No demo called '%s'. Try one of: %s" % [demo_name, ", ".join(DEMOS.keys())])
		get_tree().quit(1)
		return
	if demo_name == "homedesk" and get_parent().home.is_empty():
		printerr("FAIL the homedesk demo needs a home, add -- --home=1:5")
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
		elif step == "desk":
			_desk_view()
		elif step == "fly":
			await _fly()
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
	if close:
		home = main.camera.transform
		main.camera.look_at_from_position(main.belfy.position + Vector3(0.6, 0.3, 0.5), main.belfy.position)
	else:
		main.camera.transform = home


func _desk_view() -> void:
	var main = get_parent()
	var f: Array = main.home.furniture
	var desk: Node3D = main.get_node("Decor/Piece%d" % f.find_custom(func(x): return x.type == "desk"))
	main.camera.look_at_from_position(desk.position + Vector3(0.9, 1.1, 1.6), desk.position + Vector3(0, 0.75, 0))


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
		main.belfy.pos = BRAIN_STARTS[i][0]
		main.belfy.vel = Vector2.ZERO
		main.belfy.heading = BRAIN_STARTS[i][1]
		main.belfy.step(0, 0, 0) # draw her at the start
		main.brain.reset() # every start is a new trip
		main.brain_frames = 0 # her first pick comes at once
		if not Array(main.brain._looks).all(func(v): return v == 0.0): # a new trip starts with empty looks, like Python's reset
			printerr("FAIL start %d: her looks were not empty" % (i + 1))
			fails += 1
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


func _key(step: String) -> void:
	var event := InputEventKey.new()
	event.keycode = OS.find_keycode_from_string(step.trim_suffix("+").trim_suffix("-"))
	event.pressed = not step.ends_with("-")
	Input.parse_input_event(event)
	if not step.ends_with("+") and not step.ends_with("-"): # a tap: press, then let go
		var up := event.duplicate()
		up.pressed = false
		Input.parse_input_event(up)
