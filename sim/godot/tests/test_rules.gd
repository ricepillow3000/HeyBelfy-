extends SceneTree
# Rules from bugs we fixed: many random cases each, and the first case that breaks a rule is printed.
# Run: godot --headless --path sim/godot -s res://tests/test_rules.gd   (prints ALL PASS or FAIL, exit code 1 on FAIL)

const EXPECTED_CHECKS := 15
const SEED := 10000
const CLOSE := 0.00002
const RADIUS := 0.30
const WIDE_ENOUGH := 90.0
const SMOOTH := 0.035
const NEEDED := ["Body", "FinL", "FinR"]
const FACE := ["EyeL", "EyeR", "CheekL", "CheekR"]
const BRAIN_FILE := "user://rules_brain.json"

var fails := 0
var checks := 0
var dice := RandomNumberGenerator.new()
var no_decor := GDScript.new()


func check(ok: bool, what: String) -> void:
	checks += 1
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func rule(what: String, tried: int, broken: Array) -> void:
	check(tried > 0 and broken.is_empty(), "%s (%d cases%s)" % [what, tried, "" if broken.is_empty() else ", %d broke it, first: %s" % [broken.size(), broken[0]]])


func _initialize() -> void:
	OS.add_logger(preload("res://tests/crash_watch.gd").new(self))
	await process_frame
	seed(SEED)
	BelfySave.path = "user://belfy_rules_save.json"
	root.size = Vector2i(1152, 648)
	no_decor.source_code = "extends Node3D\nfunc build(_room, _boxes):\n\tpass"
	no_decor.reload()
	var cases = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/rule_cases.json"))
	for step in [_moves.bind(cases.moves), _brains.bind(cases.brains), _feels.bind(cases.feels), _new_nests, _rooms, _close_view, _random_boxes, _rays, _bodies]:
		step.call()
		await process_frame
	DirAccess.remove_absolute(BelfySave.path)
	if checks != EXPECTED_CHECKS:
		print("FAIL  ran %d checks, expected %d" % [checks, EXPECTED_CHECKS])
		fails += 1
	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails else 0)


func _moves(cases: Array) -> void:
	var broken := []
	for i in cases.size():
		var start: Dictionary = cases[i].start
		for k in BelfyBrain.MOVES.size():
			var belfy: Node3D = preload("res://belfy.gd").new()
			belfy.fin_left = Node3D.new()
			belfy.fin_right = Node3D.new()
			belfy.boxes = start.boxes
			belfy.room = _v(start.room)
			belfy.pos = _v(start.pos)
			belfy.heading = start.heading
			belfy.vel = _v(start.vel)
			belfy.step(BelfyBrain.MOVES[k].x, BelfyBrain.MOVES[k].y, 0.1)
			var want: Dictionary = cases[i].after[k]
			var off: float = [belfy.pos.distance_to(_v(want.pos)), belfy.vel.distance_to(_v(want.vel)), absf(belfy.heading - want.heading)].max()
			if off > CLOSE:
				broken.append("start %d move %d is %.6f off, from %s" % [i, k, off, start])
			belfy.fin_left.free()
			belfy.fin_right.free()
			belfy.free()
	rule("from any start, all 5 moves move her like Python", cases.size() * BelfyBrain.MOVES.size(), broken)


func _brains(cases: Array) -> void:
	var broken := []
	var tried := 0
	for i in cases.size():
		var file := FileAccess.open(BRAIN_FILE, FileAccess.WRITE)
		file.store_string(JSON.stringify(cases[i].brain))
		file.close()
		var brain := BelfyBrain.new()
		if not brain.load(BRAIN_FILE):
			broken.append("brain %d does not load" % i)
			continue
		for n in cases[i].trip.size():
			tried += 1
			var step: Dictionary = cases[i].trip[n]
			var seen := brain.observe(PackedFloat32Array(step.look))
			var scores := brain.scores(seen)
			var off := 0.0
			for k in scores.size():
				off = maxf(off, absf(scores[k] - step.scores[k]))
			if off > CLOSE or brain.pick(seen) != int(step.pick):
				broken.append("brain %d look %d picks %d, Python picks %d, scores %.6f off" % [i, n, brain.pick(seen), step.pick, off])
	DirAccess.remove_absolute(BRAIN_FILE)
	rule("any little brain scores and picks like Python", tried, broken)


func _feels(cases: Array) -> void:
	var broken := []
	var bumps := 0
	var stuck := 0
	var steps := 0
	var belfy: Node3D = preload("res://belfy.gd").new()
	belfy.fin_left = Node3D.new()
	belfy.fin_right = Node3D.new()
	for i in cases.size():
		var start: Dictionary = cases[i].start
		belfy.boxes = start.boxes
		belfy.room = _v(start.room)
		belfy.pos = _v(start.pos)
		belfy.heading = start.heading
		belfy.vel = _v(start.vel)
		belfy.forget_feelings()
		belfy.feel()
		for n in cases[i].actions.size():
			steps += 1
			var move: Vector2 = BelfyBrain.MOVES[cases[i].actions[n]]
			belfy.step(move.x, move.y, 0.1)
			belfy.feel()
			bumps += int(cases[i].bump[n])
			stuck += int(cases[i].stuck[n] > 0)
			if belfy.bump != cases[i].bump[n] or absf(belfy.stuck - cases[i].stuck[n]) > CLOSE:
				broken.append("trip %d step %d at %s: bump %s stuck %.2f, Python feels bump %s stuck %.2f" % [i, n, belfy.pos, belfy.bump, belfy.stuck, cases[i].bump[n], cases[i].stuck[n]])
	belfy.fin_left.free()
	belfy.fin_right.free()
	belfy.free()
	rule("she feels every bump and being stuck like Python, trip after trip", steps, broken)
	check(bumps > 100 and stuck > 500, "those trips really hit things and get stuck (%d bumps, %d stuck looks)" % [bumps, stuck])


func _new_nests() -> void:
	var main := _main()
	var broken := []
	var tried := 0
	dice.seed = SEED
	for i in 300:
		main.state = BelfySave.fresh(main._now())
		main.vibe = ""
		main.brain_on = false
		var look := PackedFloat32Array()
		look.resize(main.brain.look_size)
		look.fill(dice.randf_range(0.1, 1.0))
		for _n in dice.randi_range(1, 5):
			main.brain.observe(look)
		var before: Vector2 = main._goal_pos()
		main.nest_seen_at = before
		main.nest_since = dice.randf_range(0.0, 60.0)
		var way: String = ["key R", "landing", "room size", "room depth"][dice.randi_range(0, 3)]
		var was := Vector2(main.room_size, main.room_depth)
		match way:
			"key R":
				var key := InputEventKey.new()
				key.keycode = KEY_R
				key.pressed = true
				main._unhandled_key_input(key)
			"landing":
				main.belfy.pos = before
				main.belfy.vel = Vector2.ZERO
				main._physics_process(0.0)
			"room size":
				main.room_size = _half_steps()
			"room depth":
				main.room_depth = _half_steps()
		if main._goal_pos() == before:
			continue
		tried += 1
		if Array(main.brain._looks).any(func(v): return v != 0.0) or main.nest_seen_at != null:
			broken.append("case %d, %s, room %s to %s: the nest went from %s to %s but she remembers it at %s" % [i, way, was, Vector2(main.room_size, main.room_depth), before, main._goal_pos(), main.nest_seen_at])
	main.free()
	rule("any new nest empties her looks and her nest memory", tried, broken)


func _rooms() -> void:
	var main := _main()
	var layouts: Array = JSON.parse_string(FileAccess.get_file_as_string(main.LAYOUT_PATH)).rooms.map(func(r): return _v(r.size))
	layouts.append(Vector2(4, 4))
	var broken := []
	dice.seed = SEED
	var tried := 150
	for i in tried:
		var room: Vector2 = layouts[dice.randi_range(0, layouts.size() - 1)] if i % 2 else Vector2(_half_steps(), _half_steps())
		main.goal.position = Vector3(dice.randf_range(0.5, room.x - 0.5), 0.01, -dice.randf_range(0.5, room.y - 0.5))
		main.room_size = room.x
		main.room_depth = room.y
		var nest: Vector2 = main._goal_pos()
		var gap: float = _gap(main.belfy.boxes, nest)
		var desk_gap: float = _gap(main.belfy.boxes, main.desk)
		if gap < main.BOX_CLEARANCE - 0.00001 or desk_gap < RADIUS or not _fits(main.desk, room) or not _fits(nest, room):
			broken.append("room %s: nest %s is %.2f m and desk %s is %.2f m from a box" % [room, nest, gap, main.desk, desk_gap])
	main.free()
	rule("in any room the desk and the nest clear every box and the walls", tried, broken)


func _close_view() -> void:
	var main := _main()
	var decor: Node3D = preload("res://decor.gd").new()
	root.add_child(decor)
	var small := []
	var hidden := []
	var lost := []
	var jumpy := []
	var ticks := 0
	dice.seed = SEED
	var tried := 320
	for i in tried:
		var room := Vector2(_half_steps(), _half_steps())
		main.room_size = room.x
		main.room_depth = room.y
		main.vibe = "focused"
		main.belfy.boxes = _boxes(room, dice.randi_range(1, 5))
		decor.build(room, main.belfy.boxes)
		main.camera.things.assign([decor])
		main.goal.position = Vector3(dice.randf_range(0.5, room.x - 0.5), 0.01, -dice.randf_range(0.5, room.y - 0.5))
		main.belfy.pos = _spot(room, main.belfy.boxes, i % 2 == 0)
		main.belfy.vel = Vector2.ZERO
		main.belfy.heading = dice.randf_range(-PI, PI)
		for _t in 240:
			main._physics_process(1.0 / 60)
		var move := Vector2.ZERO
		for t in 60:
			if t % 20 == 0:
				move = BelfyBrain.MOVES[dice.randi_range(0, 4)]
			main.belfy.step(move.x, move.y, 1.0 / 60)
			var eye: Vector3 = main.camera.position
			main._physics_process(1.0 / 60)
			ticks += 1
			if main.camera.position.distance_to(eye) > SMOOTH:
				jumpy.append("room %s: the view jumps %.3f m in one frame" % [room, main.camera.position.distance_to(eye)])
		var where := "case %d, room %s, spot %s, boxes %s" % [i, room, main.belfy.pos, main.belfy.boxes]
		var edges := _edges(main)
		var wide: float = main.camera.unproject_position(edges[1]).x - main.camera.unproject_position(edges[0]).x
		if wide < WIDE_ENOUGH:
			small.append("%s: she is %.0f pixels wide" % [where, wide])
		var cover := _cover(decor, main.camera.position, edges)
		if cover != "":
			hidden.append("%s: %s is in front of her" % [where, cover])
		var why := _lost(main, edges)
		if why != "":
			lost.append("%s, nest %s: %s" % [where, main._goal_pos(), why])
	main.free()
	decor.free()
	rule("in any room, at any spot, she is at least %d pixels wide" % WIDE_ENOUGH, tried, small)
	rule("no wall or furniture hides her", tried, hidden)
	rule("she is on the screen, and so is a sign to her nest", tried, lost)
	rule("the view follows her without a jump", ticks, jumpy)


func _spot(room: Vector2, boxes: Array, by_a_box: bool) -> Vector2:
	var spot := room / 2
	for _n in 300:
		spot = Vector2(dice.randf_range(RADIUS, room.x - RADIUS), dice.randf_range(RADIUS, room.y - RADIUS))
		if by_a_box:
			var b: Array = boxes[dice.randi_range(0, boxes.size() - 1)]
			var side := spot.clamp(Vector2(b[0], b[1]), Vector2(b[2], b[3]))
			spot = side + (spot - side).normalized() * RADIUS
		if _fits(spot, room) and _gap(boxes, spot) > RADIUS - 0.001:
			return spot
	return spot


func _edges(main: Node3D) -> PackedVector3Array:
	var found := PackedVector3Array()
	var pixels := PackedVector2Array()
	for part in main.belfy.find_children("*", "MeshInstance3D", true, false):
		for corner in part.mesh.get_faces():
			var at: Vector3 = part.global_transform * corner
			var pixel: Vector2 = main.camera.unproject_position(at)
			if found.is_empty():
				for _k in 4:
					found.append(at)
					pixels.append(pixel)
			for k in 4:
				var further := pixel[k / 2] < pixels[k][k / 2] if k % 2 == 0 else pixel[k / 2] > pixels[k][k / 2]
				if further:
					found[k] = at
					pixels[k] = pixel
	return found


func _cover(decor: Node3D, eye: Vector3, edges: PackedVector3Array) -> String:
	for part in decor.find_children("*", "MeshInstance3D", true, false):
		if part.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY or not part.is_visible_in_tree():
			continue
		var back: Transform3D = part.global_transform.affine_inverse()
		var solid: TriangleMesh = part.mesh.generate_triangle_mesh()
		for edge in edges:
			if solid.intersect_segment(back * eye, back * edge):
				return "%s of %s" % [part.name, part.get_parent().name]
	return ""


func _lost(main: Node3D, edges: PackedVector3Array) -> String:
	var screen := Rect2(Vector2.ZERO, main.get_viewport().get_visible_rect().size)
	for edge in edges:
		if main.camera.is_position_behind(edge) or not screen.has_point(main.camera.unproject_position(edge)):
			return "she is off the screen"
	var sign_: Node2D = main.get_node_or_null("HUD/NestSign")
	if sign_ == null or not sign_.visible or not screen.has_point(sign_.position):
		return "no sign to her nest"
	var nest: Vector3 = main.goal.position
	if not main.camera.is_position_behind(nest) and screen.has_point(main.camera.unproject_position(nest)):
		var off: float = sign_.position.distance_to(main.camera.unproject_position(nest))
		return "" if off < 200.0 else "the nest is on the screen but its sign is %.0f pixels away" % off
	var right: float = main.camera.global_basis.x.dot(nest - main.camera.global_position)
	var aim := sign_.position.x - screen.get_center().x
	return "" if absf(right) < 0.3 or right * aim > 0.0 else "the nest is %.1f m to one side but the sign is %.0f pixels to the other" % [right, aim]


func _random_boxes() -> void:
	var main := _main()
	var broken := []
	var tried := 0
	dice.seed = SEED
	for i in 250:
		main.room_size = dice.randf_range(2.0, 5.0)
		main.room_depth = dice.randf_range(2.0, 5.0)
		var room := Vector2(main.room_size, main.room_depth)
		var boxes := _boxes(room, dice.randi_range(1, 4))
		main.belfy.boxes = boxes
		if not _has_nest_spot(main, room):
			continue
		tried += 1
		main._new_goal()
		main._pick_desk()
		var nest_gap := _gap(boxes, main._goal_pos())
		var desk_gap := _gap(boxes, main.desk)
		if nest_gap < main.BOX_CLEARANCE - 0.00001 or desk_gap < RADIUS - 0.00001 or not _fits(main.desk, room):
			broken.append("case %d, room %s, boxes %s: nest %s is %.2f m and desk %s is %.2f m from a box" % [i, room, boxes, main._goal_pos(), nest_gap, main.desk, desk_gap])
	main.free()
	rule("with any boxes the desk and the nest clear every box", tried, broken)


func _rays() -> void:
	var main := _main()
	var belfy: Node3D = main.belfy
	var view := LidarView.new()
	view.show_rays = true
	belfy.add_child(view)
	var broken := []
	var tried := 0
	dice.seed = SEED
	for i in 200:
		var room := Vector2(dice.randf_range(2.0, 12.0), dice.randf_range(2.0, 12.0))
		belfy.room = room
		belfy.boxes = _boxes(room, dice.randi_range(0, 5))
		belfy.pos = Vector2(dice.randf_range(RADIUS, room.x - RADIUS), dice.randf_range(RADIUS, room.y - RADIUS))
		if _gap(belfy.boxes, belfy.pos) < 0.05:
			continue
		belfy.heading = dice.randf_range(-7.0, 7.0)
		belfy.nudge = dice.randf()
		belfy._show(dice.randf(), dice.randf_range(-1.0, 1.0))
		view.num_rays = dice.randi_range(1, 60)
		view.max_range = dice.randf_range(0.5, 8.0)
		view._process(0.0)
		var ends: PackedVector3Array = view.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		for k in view.num_rays:
			tried += 1
			var from: Vector3 = view.global_transform * ends[2 * k]
			var to: Vector3 = view.global_transform * ends[2 * k + 1]
			var why := _ray_trouble(belfy, view, k, Vector2(from.x, -from.z), Vector2(to.x, -to.z))
			if why != "":
				broken.append("case %d ray %d of %d from %s: %s" % [i, k, view.num_rays, belfy.pos, why])
	main.free()
	rule("every ray starts at her, ends where its reading says and stops at the first wall or box", tried, broken)


func _ray_trouble(belfy: Node3D, view: LidarView, k: int, from: Vector2, to: Vector2) -> String:
	if from.distance_to(belfy.pos) > 0.001:
		return "it starts at %s" % from
	var tip: Vector2 = belfy.pos + Vector2.from_angle(belfy.heading + TAU * k / view.num_rays) * view.readings[k] * view.max_range
	if to.distance_to(tip) > 0.001:
		return "it ends at %s, its reading says %s" % [to, tip]
	var long := from.distance_to(to)
	for n in int(long / 0.05):
		var spot := from.move_toward(to, n * 0.05)
		if _gap(belfy.boxes, spot) == 0.0:
			return "it goes through a box at %s" % spot
	var wall: float = [to.x, to.y, belfy.room.x - to.x, belfy.room.y - to.y].min()
	if wall < -0.001:
		return "it goes through a wall to %s" % to
	if long < view.max_range - 0.001 and minf(wall, _gap(belfy.boxes, to)) > 0.001:
		return "it stops in the open at %s" % to
	return ""


func _bodies() -> void:
	var broken := []
	var plain := 0
	dice.seed = SEED
	var parts := NEEDED + FACE
	var tried := 1 << parts.size()
	for kept in tried:
		var names := range(parts.size()).filter(func(n): return kept >> n & 1).map(func(n): return parts[n])
		var path := _save_model(names, kept)
		var main: Node = load("res://main.tscn").instantiate()
		main.get_node("Decor").set_script(no_decor)
		main.get_node("Belfy").body_path = path
		root.add_child(main)
		var belfy: Node3D = main.get_node("Belfy")
		var body: MeshInstance3D = belfy.find_child("Body", true, false)
		var is_plain: bool = body != null and body.mesh != null
		var should: bool = not NEEDED.all(func(p): return p in names)
		plain += int(is_plain)
		belfy.step(1.0, 1.0, 0.1)
		if body == null or is_plain != should or belfy.fin_left == null or belfy.fin_right == null or belfy.time == 0.0:
			broken.append("a model with only %s: plain body %s, wanted %s" % [names, is_plain, should])
		main.free()
		DirAccess.remove_absolute(path)
	rule("a model with its body or a fin missing is never worn", tried, broken)
	check(plain == tried - (1 << FACE.size()), "all the other models are worn (%d plain bodies)" % plain)
	broken = []
	for i in 20:
		var path := "user://rules_junk_%d.tscn" % i
		var file := FileAccess.open(path, FileAccess.WRITE)
		file.store_string(FileAccess.get_file_as_string("res://main.tscn").left(dice.randi_range(0, 60)))
		file.close()
		var belfy: Node3D = load("res://main.tscn").instantiate().get_node("Belfy")
		belfy.body_path = path
		belfy.get_parent().get_node("Decor").set_script(no_decor)
		root.add_child(belfy.get_parent())
		if belfy.fin_right == null or belfy.find_child("Body", true, false).mesh == null:
			broken.append("junk file %d" % i)
		belfy.get_parent().free()
		DirAccess.remove_absolute(path)
	rule("a cut off model file leaves her the plain body", 20, broken)


func _save_model(names: Array, n: int) -> String:
	var model := Node3D.new()
	for part in names:
		var node := MeshInstance3D.new()
		node.name = part
		model.add_child(node)
		node.owner = model
	var scene := PackedScene.new()
	scene.pack(model)
	model.free()
	var path := "user://rules_model_%d.tscn" % n
	ResourceSaver.save(scene, path)
	return path


func _main() -> Node3D:
	var main: Node3D = load("res://main.tscn").instantiate()
	main.get_node("Decor").set_script(no_decor)
	root.add_child(main)
	main.set_physics_process(false)
	return main


func _boxes(room: Vector2, n: int) -> Array:
	return range(n).map(func(_i):
		var at := Vector2(dice.randf_range(0.0, room.x - 0.2), dice.randf_range(0.0, room.y - 0.2))
		return [at.x, at.y, minf(at.x + dice.randf_range(0.2, 2.5), room.x), minf(at.y + dice.randf_range(0.2, 2.5), room.y)])


func _has_nest_spot(main: Node3D, room: Vector2) -> bool:
	var spots := 0
	for x in range(5, int(room.x * 10) - 4):
		for y in range(5, int(room.y * 10) - 4):
			spots += int(_gap(main.belfy.boxes, Vector2(x, y) / 10) > main.BOX_CLEARANCE)
	return spots > 0.03 * room.x * room.y * 100


func _gap(boxes: Array, p: Vector2) -> float:
	var nearest := INF
	for b in boxes:
		nearest = minf(nearest, p.distance_to(p.clamp(Vector2(b[0], b[1]), Vector2(b[2], b[3]))))
	return nearest


func _fits(p: Vector2, room: Vector2) -> bool:
	return p.x >= RADIUS - 0.00001 and p.y >= RADIUS - 0.00001 and p.x <= room.x - RADIUS + 0.00001 and p.y <= room.y - RADIUS + 0.00001


func _half_steps() -> float:
	return dice.randi_range(4, 20) / 2.0


func _v(a: Array) -> Vector2:
	return Vector2(a[0], a[1])
