extends SceneTree
# Opening the simulator puts Belfy in the real apartment, and a saved flight there keeps her big and in view.
# Run: godot --headless --path sim/godot -s res://tests/test_home.gd   (prints ALL PASS or FAIL, exit code 1 on FAIL)

const EXPECTED_CHECKS := 14
const SEED := 10000
const WIDE_ENOUGH := 90.0
const EVERY := 10
const TICK := 1.0 / 60
const Body := preload("res://belfy.gd")

var fails := 0
var checks := 0
var dice := RandomNumberGenerator.new()
var ear := Ear.new()
var solids := {}


class Ear extends Logger:
	var heard: Array[String] = []

	func _log_error(_function: String, _file: String, _line: int, code: String, rationale: String, _editor_notify: bool, _error_type: int, _backtraces: Array[ScriptBacktrace]) -> void:
		heard.append(code + rationale)


func check(ok: bool, what: String) -> void:
	checks += 1
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func rule(what: String, tried: int, broken: Array) -> void:
	check(tried > 0 and broken.is_empty(), "%s (%d cases%s)" % [what, tried, "" if broken.is_empty() else ", %d broke it, first: %s" % [broken.size(), broken[0]]])


func _initialize() -> void:
	OS.add_logger(preload("res://tests/crash_watch.gd").new(self))
	OS.add_logger(ear)
	await process_frame
	root.size = Vector2i(1152, 648)
	dice.seed = SEED
	BelfySave.path = "user://belfy_home_save.json"
	await _live()
	await _flight()
	DirAccess.remove_absolute(BelfySave.path)
	if checks != EXPECTED_CHECKS:
		print("FAIL  ran %d checks, expected %d" % [checks, EXPECTED_CHECKS])
		fails += 1
	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails else 0)


func _live() -> void:
	var home: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/real_site85_10aa8e7b.json"))
	var main: Node3D = load(ProjectSettings.get_setting("application/run/main_scene")).instantiate()
	root.add_child(main)
	main.set_physics_process(false)
	main.belfy.set_physics_process(false)
	await process_frame
	var belfy: Node3D = main.belfy
	var nest := Vector2(home.nest[0], home.nest[1])
	check(main.has_node("House") and belfy.boxes == home.boxes and belfy.room == Vector2(home.size[0], home.size[1]), "it opens the real apartment, and she feels all its walls and furniture (%d of %d)" % [belfy.boxes.size(), home.boxes.size()])
	check(main._goal_pos().distance_to(nest) < 0.001 and _gap(belfy.boxes, belfy.pos) >= belfy.RADIUS, "her nest is where the apartment has it, and she starts in the open")
	check(_gap(belfy.boxes, main.desk) >= belfy.RADIUS and _gap(belfy.boxes, main.by_you) >= belfy.RADIUS if "by_you" in main else false, "the spots she goes to when you study or need a hug are in the open")
	var inside := []
	var bumps := 0
	for trip in 40:
		_put(main, home)
		belfy.forget_feelings()
		for step in 80:
			belfy.step(1.0, dice.randf_range(-0.3, 0.3), 0.1)
			belfy.feel()
			bumps += int(belfy.bump)
			if _gap(belfy.boxes, belfy.pos) < belfy.RADIUS - 0.0001:
				inside.append("trip %d step %d at %s" % [trip, step, belfy.pos])
	rule("she never flies through a wall or a solid piece", 40 * 80, inside)
	check(bumps > 20, "she feels it when she bumps into them (%d bumps)" % bumps)
	var bad := []
	for i in 60:
		_put(main, home)
		belfy._show(0.0, 0.0)
		for _t in 240:
			main._physics_process(TICK)
		var why := _view_trouble(main)
		if why != "":
			bad.append("at %s: %s" % [belfy.pos, why])
	rule("anywhere at home she is at least %d pixels wide and nothing hides her" % WIDE_ENOUGH, 60, bad)
	belfy.pos = nest
	belfy.vel = Vector2.ZERO
	main._physics_process(TICK)
	check(main._goal_pos().distance_to(nest) < 0.001, "her nest at home stays put when she lands")
	main.brain_on = true
	main._physics_process(TICK)
	check(main.mood_label.text.contains("small empty room"), "with her brain on, the screen says it only learned in a small empty room")
	main.brain_on = false
	_check_words(main, "live")
	belfy.pos = Vector2(home.near[0], home.near[1])
	belfy.vel = Vector2.ZERO
	for _t in 1200:
		main._physics_process(TICK)
		belfy._physics_process(TICK)
	check(belfy.pos.distance_to(main.by_you if "by_you" in main else Vector2.INF) < 0.3, "left alone at home she floats over to the person")
	main.free()


func _flight() -> void:
	ear.heard.clear()
	var main: Node3D = load("res://main.tscn").instantiate()
	main.replay = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/replay_real.json"))
	var nest: Array = main.replay.nest
	main.replay.boxes.append([nest[0] - 0.1, nest[1] - 0.1, nest[0] + 0.1, nest[1] + 0.1])
	root.add_child(main)
	check(not ear.heard.any(func(e): return e.contains("desk")), "a saved flight with someone standing at her nest opens without a word about a desk")
	var player = main.get_children().filter(func(n): return n.get_script() == preload("res://replay.gd"))[0]
	player.set_physics_process(false)
	main.set_physics_process(false)
	var last: int = main.replay.path.size() - 1
	var bad := []
	var next := 0
	while next <= last:
		var step := int(player.at)
		player._physics_process(TICK)
		if step >= next:
			var why := _view_trouble(main)
			if why != "":
				bad.append("step %d: %s" % [step, why])
			next += EVERY
	rule("at every %dth step of the real flight she is at least %d pixels wide and nothing hides her" % [EVERY, WIDE_ENOUGH], next / EVERY, bad)
	check(main.nest_sign.visible, "a sign points to her nest in the flight too")
	_check_words(main, "flight")
	main.free()


func _put(main: Node3D, home: Dictionary) -> void:
	while true:
		var spot := Vector2(dice.randf_range(0.3, home.size[0] - 0.3), dice.randf_range(0.3, home.size[1] - 0.3))
		if _gap(home.boxes, spot) >= 0.3001:
			main.belfy.pos = spot
			main.belfy.vel = Vector2.ZERO
			main.belfy.heading = dice.randf_range(-PI, PI)
			return


func _gap(boxes: Array, p: Vector2) -> float:
	return boxes.reduce(func(m, b): return minf(m, Body.gap_to_box(b, p)), INF)


func _view_trouble(main: Node3D) -> String:
	var screen := Rect2(Vector2.ZERO, main.get_viewport().get_visible_rect().size)
	var eye: Vector3 = main.camera.global_position
	var skin := PackedVector3Array()
	for part in main.belfy.find_children("*", "MeshInstance3D", true, false):
		if part is LidarView:
			continue
		var faces: PackedVector3Array = part.mesh.get_faces()
		for i in range(0, faces.size(), maxi(1, faces.size() / 40)):
			skin.append(part.global_transform * faces[i])
	var left := INF
	var right := -INF
	for at in skin:
		var pixel: Vector2 = main.camera.unproject_position(at)
		if main.camera.is_position_behind(at) or not screen.has_point(pixel):
			return "she is off the screen"
		left = minf(left, pixel.x)
		right = maxf(right, pixel.x)
	if right - left < WIDE_ENOUGH:
		return "she is %.0f pixels wide" % (right - left)
	for mesh in main.find_children("*", "MeshInstance3D", true, false):
		if main.belfy.is_ancestor_of(mesh) or not mesh.is_visible_in_tree() or mesh.mesh == null:
			continue
		var around: AABB = mesh.global_transform * mesh.get_aabb()
		if around.grow(0.4).intersects_segment(eye, main.belfy.global_position) == null:
			continue
		var back: Transform3D = mesh.global_transform.affine_inverse()
		var from := back * eye
		if not solids.has(mesh.mesh):
			solids[mesh.mesh] = mesh.mesh.generate_triangle_mesh()
		if solids[mesh.mesh] == null:
			continue
		for at in skin:
			if solids[mesh.mesh].intersect_segment(from, back * at):
				return "%s of %s is in front of her" % [mesh.name, mesh.get_parent().name]
	return ""


func _check_words(main: Node3D, when: String) -> void:
	var words: Array = main.get_node("HUD").find_children("*", "Label", false, false).filter(func(l): return l.is_visible_in_tree() and l.text != "")
	var screen := Rect2(Vector2.ZERO, main.get_viewport().get_visible_rect().size)
	var cramped := []
	for i in words.size():
		var spot: Rect2 = words[i].get_global_rect()
		if not screen.encloses(spot) or not words[i].get_theme_stylebox("normal") is StyleBoxFlat or spot.size.y > 0.15 * screen.size.y:
			cramped.append(words[i].name)
		for j in i:
			if spot.intersects(words[j].get_global_rect()):
				cramped.append("%s on %s" % [words[i].name, words[j].name])
	check(words.size() > 0 and cramped.is_empty(), "%s: all words sit on their own dark strip, small and apart (%s)" % [when, ", ".join(cramped)])
