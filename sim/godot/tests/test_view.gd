extends SceneTree

const EXPECTED_CHECKS := 19
const SEED := 10000
const TICK := 1.0 / 60
const FLIGHTS := {"replay_real": 10, "replay_real_site210": 5}
const ROOMS := 10
const LOOKS := 80
const TICKS_APART := 90
const STEEP := 45.0
const SIDE_ON := 110.0
const MOST := 0.8
const JUMP := 0.05
const SPIN := 2.0
const CALM_PAINT := 0.45

var fails := 0
var checks := 0
var dice := RandomNumberGenerator.new()
var look := preload("res://tests/look.gd").new()
var bad: Array[String] = []
var steep: Array[String] = []
var jumpy: Array[String] = []
var faces := 0
var looks := 0
var frames := 0
var eye := Transform3D.IDENTITY


func check(ok: bool, what: String) -> void:
	checks += 1
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func rule(what: String, tried: int, broken: Array) -> void:
	check(tried >= LOOKS and broken.is_empty(), "%s (%d cases%s)" % [what, tried, "" if broken.is_empty() else ", %d broke it, first: %s" % [broken.size(), broken[0]]])


func _initialize() -> void:
	OS.add_logger(preload("res://tests/crash_watch.gd").new(self))
	await process_frame
	root.size = Vector2i(1152, 648)
	dice.seed = SEED
	seed(SEED)
	BelfySave.path = "user://belfy_view_save.json"
	for flight in FLIGHTS:
		_fly(flight, FLIGHTS[flight])
		await process_frame
	_plain_rooms()
	await process_frame
	_keys()
	await process_frame
	_table()
	DirAccess.remove_absolute(BelfySave.path)
	if checks != EXPECTED_CHECKS:
		print("FAIL  ran %d checks, expected %d" % [checks, EXPECTED_CHECKS])
		fails += 1
	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails else 0)


func _fly(flight: String, every: int) -> void:
	_fresh()
	var main := _open(flight)
	var player := _player(main)
	var last: int = main.replay.path.size() - 1
	var next := 0
	eye = main.camera.global_transform
	while player.at < last:
		var step := int(player.at)
		player._physics_process(TICK)
		_frame(main, "step %d" % step)
		if step >= next:
			_look(main, "step %d" % step)
			next += every
	_verdict(flight)
	main.free()


func _plain_rooms() -> void:
	_fresh()
	var main: Node3D = load("res://main.tscn").instantiate()
	root.add_child(main)
	main.set_physics_process(false)
	main.belfy.set_physics_process(false)
	for i in ROOMS:
		main.room_size = dice.randi_range(5, 20) / 2.0
		main.room_depth = dice.randi_range(5, 20) / 2.0
		main.belfy.boxes = []
		for _n in 3:
			var corner := Vector2(dice.randf_range(0.0, main.room_size - 0.8), dice.randf_range(0.0, main.room_depth - 0.8))
			var box := Rect2(corner, Vector2(dice.randf_range(0.4, 0.8), dice.randf_range(0.4, 0.8)))
			if not box.grow(0.5).has_point(main.belfy.pos):
				main.belfy.boxes.append([box.position.x, box.position.y, box.end.x, box.end.y])
		main.get_node("Decor").build(Vector2(main.room_size, main.room_depth), main.belfy.boxes)
		main._new_goal()
		main.brain_on = main.brain_ok
		main.belfy.brain_on = main.brain_ok
		main.look_at_her()
		eye = main.camera.global_transform
		var where := "room %.1f x %.1f" % [main.room_size, main.room_depth]
		for t in TICKS_APART * LOOKS / ROOMS:
			main._physics_process(TICK)
			main.belfy._physics_process(TICK)
			_frame(main, where)
			if t % TICKS_APART == TICKS_APART - 1:
				_look(main, "%s at %s" % [where, main.belfy.pos])
	_verdict("%d plain rooms" % ROOMS)
	main.free()


func _keys() -> void:
	var main := _open("replay_real")
	_player(main)._physics_process(TICK)
	var rays: LidarView = main.belfy.get_node("LidarView")
	var was := rays.show_rays
	check(not was, "a saved flight opens without the red sight lines")
	_press(KEY_L)
	check(rays.show_rays and not was, "key L shows them")
	var low := look.tilt(main)
	_press(KEY_V)
	check(low < STEEP and look.tilt(main) > 60.0 and look.trouble(main) == "", "key V looks at her from above (from %.0f to %.0f degrees) %s" % [low, look.tilt(main), look.trouble(main)])
	_press(KEY_V)
	check(low < STEEP and absf(look.tilt(main) - low) < 0.1 and look.trouble(main) == "", "key V again goes back to her face %s" % look.trouble(main))
	var help: Label = main.get_node("HUD/Help")
	check(help.is_visible_in_tree() and help.text.contains("L:") and help.text.contains("V:") and not help.text.contains("W /"), "a saved flight lists only the keys that work there")
	main.free()


func _table() -> void:
	var main := _open("replay_real")
	var table: Node3D = main.get_node("House").find_children("Piece*_coffee_table", "", false, false)[0]
	var mesh: MeshInstance3D = table.find_children("*", "MeshInstance3D", true, false)[0]
	var skin: BaseMaterial3D = mesh.get_active_material(0)
	var paint := skin.albedo_texture.get_image().get_pixel(750, 430) * skin.albedo_color
	check(paint.s < CALM_PAINT and paint.v < 0.65, "the coffee table is a calm old paint, not aquarium blue (strength %.2f, brightness %.2f)" % [paint.s, paint.v])
	var sun: DirectionalLight3D = main.get_node("House/Sun")
	var air: Environment = main.get_node("House/Mood").environment
	var on_top: float = sun.light_energy * sun.global_basis.z.y
	var share := on_top / (on_top + air.ambient_light_energy) * sun.shadow_opacity
	check(share < 0.15, "shadows on the floor are soft: they take away under a sixth of the light (%.2f)" % share)
	main.free()


func _open(flight: String) -> Node3D:
	var main: Node3D = load("res://main.tscn").instantiate()
	main.replay = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/%s.json" % flight))
	root.add_child(main)
	_player(main).set_physics_process(false)
	main.set_physics_process(false)
	return main


func _player(main: Node3D) -> Node:
	return main.get_children().filter(func(n): return n.get_script() == preload("res://replay.gd"))[0]


func _press(key: Key) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.pressed = true
	root.push_input(event)


func _fresh() -> void:
	bad = []
	steep = []
	jumpy = []
	faces = 0
	looks = 0
	frames = 0


func _frame(main: Node3D, when: String) -> void:
	var now: Transform3D = main.camera.global_transform
	var moved := now.origin.distance_to(eye.origin)
	var spun := rad_to_deg(now.basis.get_rotation_quaternion().angle_to(eye.basis.get_rotation_quaternion()))
	frames += 1
	if moved > JUMP or spun > SPIN:
		jumpy.append("%s: %.3f m and %.1f degrees in one frame" % [when, moved, spun])
	eye = now


func _look(main: Node3D, when: String) -> void:
	looks += 1
	var why := look.trouble(main)
	if why != "":
		bad.append("%s: %s" % [when, why])
	var tilt := look.tilt(main)
	if tilt > STEEP:
		steep.append("%s: %.0f degrees" % [when, tilt])
	elif look.turned_away(main) <= SIDE_ON:
		faces += 1


func _verdict(what: String) -> void:
	rule("%s: nothing hides her and she is at least %d pixels wide" % [what, look.WIDE_ENOUGH], looks, bad)
	rule("%s: the camera looks across at her, not down" % what, looks, steep)
	check(faces >= MOST * looks, "%s: you see her face or side in most looks (%d of %d)" % [what, faces, looks])
	rule("%s: the camera never jumps" % what, frames, jumpy)
