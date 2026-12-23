extends SceneTree
# Level 2 checks: the numbers Belfy senses (21 in v1, 31 in v2) and her box push-out must match Python (../../python/make_fixtures.py).
# Run: godot --headless --path sim/godot -s res://tests/test_obs.gd   (prints ALL PASS or FAIL, exit code 1 on FAIL)

const TOLERANCE := 0.0001
const HUD_BOTTOM := 0.13
const RESERVED := [17, 18, 19, 20, 21, 22, 23, 24, 28, 29, 30]
const ACTIONS := [Vector2(0, 0), Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)] # idle, forward, back, left, right as (push, turn)

const EXPECTED_CHECKS := 24
var fails := 0
var checks := 0


func check(ok: bool, what: String) -> void:
	checks += 1
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _init() -> void:
	OS.add_logger(preload("res://tests/crash_watch.gd").new(self))
	_run() # a coroutine: the room check waits a frame for the scene to be ready


func _run() -> void:
	var fixture = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/obs_cases.json"))
	if not (fixture is Dictionary and fixture.has_all(["layout", "cases", "rollouts", "rooms", "los"])):
		check(false, "fixtures/obs_cases.json is missing or broken, run make_fixtures.py in sim/python")
		quit(1)
		return
	var worst := 0.0
	for c in fixture.cases:
		var obs: PackedFloat32Array = BelfyObs.compute(_v(c.pos), c.heading, _v(c.vel), _v(c.goal), c.boxes)
		if obs.size() != c.obs.size():
			worst = INF
			continue
		for i in c.obs.size():
			worst = maxf(worst, absf(obs[i] - c.obs[i]))
	check(worst < TOLERANCE, "all %d cases match Python, worst gap %.6f" % [fixture.cases.size(), worst])

	var worst_v2 := 0.0
	var v2_cases := 0
	var reserved_zero := true
	for c in fixture.cases:
		var obs := BelfyObs.compute(_v(c.pos), c.heading, _v(c.vel), _v(c.goal), c.boxes, Vector2(4, 4), "v2", _seen_at(c.memory), c.memory.since, c.get("bump", 0.0))
		worst_v2 = maxf(worst_v2, _gap(obs, c.obs_v2))
		reserved_zero = reserved_zero and _reserved_zero(obs)
		v2_cases += 1
	for c in fixture.los:
		var obs := BelfyObs.compute(_v(c.pos), c.heading, _v(c.vel), _v(c.goal), c.boxes, Vector2(4, 4), "v2", _seen_at(c.memory), c.memory.since, c.get("bump", 0.0))
		worst_v2 = maxf(worst_v2, _gap(obs, c.obs_v2))
		reserved_zero = reserved_zero and _reserved_zero(obs)
		v2_cases += 1
	for room in fixture.rooms:
		for c in room.cases:
			var obs := BelfyObs.compute(_v(c.pos), c.heading, _v(c.vel), _v(c.goal), room.layout, _v(room.size), "v2", _seen_at(c.memory), c.memory.since)
			worst_v2 = maxf(worst_v2, _gap(obs, c.obs_v2))
			reserved_zero = reserved_zero and _reserved_zero(obs)
			v2_cases += 1
	check(v2_cases > 0 and worst_v2 < TOLERANCE, "all %d v2 cases (31 numbers each) match Python, worst gap %.6f" % [v2_cases, worst_v2])
	check(reserved_zero, "Godot gives exactly 0 for every reserved slot in all v2 cases")

	var worst_room := 0.0
	var room_cases := 0
	for room in fixture.rooms:
		for c in room.cases:
			room_cases += 1
			var obs: PackedFloat32Array = BelfyObs.compute(_v(c.pos), c.heading, _v(c.vel), _v(c.goal), room.layout, _v(room.size))
			worst_room = maxf(worst_room, _gap(obs, c.obs))
	check(room_cases > 0 and worst_room < TOLERANCE, "all %d cases in %d rectangular rooms match Python, worst gap %.6f" % [room_cases, fixture.rooms.size(), worst_room])

	for r in fixture.rollouts:
		var belfy := _new_belfy(fixture.layout)
		belfy.pos = _v(r.start.pos)
		belfy.heading = r.start.heading
		belfy.vel = _v(r.start.vel)
		for a in r.actions:
			belfy.step(ACTIONS[a].x, ACTIONS[a].y, 0.1)
		var gap := maxf(belfy.pos.distance_to(_v(r.end.pos)), belfy.vel.distance_to(_v(r.end.vel)))
		check(gap < TOLERANCE, "rollout %s ends where Python does, gap %.6f" % [r.name, gap])

	await _check_room(fixture.layout)
	await _check_rooms(fixture.rooms)

	if checks != EXPECTED_CHECKS:
		print("FAIL  ran %d checks, expected %d" % [checks, EXPECTED_CHECKS])
		fails += 1
	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails else 0)


func _gap(obs: PackedFloat32Array, want: Array) -> float:
	if obs.size() != want.size():
		return INF
	var worst := 0.0
	for i in want.size():
		worst = maxf(worst, absf(obs[i] - want[i]))
	return worst


func _ticks(main: Node3D, n: int) -> void:
	for _i in n * roundi(main.BRAIN_DT * Engine.physics_ticks_per_second):
		main._physics_process(0.0)


func _seen_at(memory: Dictionary):
	return null if memory.pos == null else _v(memory.pos)


func _reserved_zero(obs: PackedFloat32Array) -> bool:
	for i in RESERVED:
		if obs[i] != 0.0:
			return false
	return true


func _zeros(n: int) -> Array:
	var z := []
	z.resize(n)
	z.fill(0.0)
	return z


func _v(a: Array) -> Vector2:
	return Vector2(a[0], a[1])


func _new_belfy(boxes: Array) -> Node3D: # not in the tree: her fins are plain nodes, so step() runs without a scene
	var belfy: Node3D = preload("res://belfy.gd").new()
	belfy.fin_left = Node3D.new()
	belfy.fin_right = Node3D.new()
	belfy.boxes = boxes
	return belfy


func _check_room(layout: Array) -> void: # the real scene: where focused Belfy goes and where the nest lives
	BelfySave.path = "user://belfy_test_room_save.json"
	var main: Node3D = load("res://main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	main.state = BelfySave.fresh(main._now())
	main.vibe = "focused"
	main._physics_process(0.0)
	var desk: Vector2 = main.belfy.target
	var clear := true
	for b in layout:
		clear = clear and main.belfy.gap_to_box(b, desk) >= main.belfy.RADIUS
	check(clear and desk.x >= main.belfy.RADIUS and desk.x <= main.room_size - main.belfy.RADIUS and desk.y >= main.belfy.RADIUS and desk.y <= main.room_size - main.belfy.RADIUS, "the desk target %s clears every box by her radius and sits inside the walls" % desk)

	main.goal.position = Vector3(2.5, 0.01, -1.4) # in the 6 m room the boxes are gone, so this nest is allowed there
	main.room_size = 6.0
	main.room_size = 4.0
	check(main._clear_of_boxes(main._goal_pos()), "after the room goes 6 m then 4 m, the nest %s is %s m from every box" % [main._goal_pos(), main.BOX_CLEARANCE])

	var look := PackedFloat32Array()
	look.resize(main.brain.look_size)
	look.fill(1.0)
	main.brain.observe(look)
	check(main.brain._looks.has(1.0), "the brain has a look in its memory before a new nest")
	main._new_goal()
	check(not main.brain._looks.has(1.0), "a new nest resets the brain's last looks to zeros")

	var v2_path := "user://belfy_test_v2_brain.json"
	var file := FileAccess.open(v2_path, FileAccess.WRITE)
	file.store_string(JSON.stringify({"inputs": 124, "n_stack": 4, "senses": "v2", "look": 31, "layers": [{"w": range(5).map(func(_k): return _zeros(124)), "b": _zeros(5), "act": "none"}]}))
	file.close()
	check(main.brain.load(v2_path), "a v2 brain loads in the real scene")
	main.brain_on = true
	main.brain_frames = 0
	main._physics_process(0.0)
	var want := BelfyObs.compute(main.belfy.pos, main.belfy.heading, main.belfy.vel, main._goal_pos(), main.belfy.boxes, main.belfy.room, "v2")
	check(_gap(main.brain._looks.slice(93), Array(want)) < TOLERANCE, "the scene gives a v2 brain its v2 look")
	main.belfy.boxes = []
	main.belfy.pos = Vector2(1.0, 2.0)
	main.belfy.heading = 0.0
	main.belfy.vel = Vector2.ZERO
	main.goal.position = Vector3(3.0, 0.01, -2.0)
	main.nest_seen_at = null
	main.brain_frames = 0
	main._physics_process(0.0)
	main.belfy.boxes = [[1.8, 1.0, 2.2, 3.0]]
	_ticks(main, 2)
	var seen_look: PackedFloat32Array = main.brain._looks.slice(93)
	check(absf(seen_look[25]) < TOLERANCE and absf(seen_look[26] - 1.0) < TOLERANCE and absf(seen_look[27] - 2 * main.BRAIN_DT / 60.0) < TOLERANCE, "with a box in the way, the scene's brain remembers the nest ahead and counts 2 ticks since it was seen")
	main._new_goal()
	main.belfy.boxes = [[0.0, 0.0, 4.0, 4.0]]
	main.brain_frames = 0
	main._physics_process(0.0)
	check(_gap(main.brain._looks.slice(93 + 25, 93 + 28), [0.0, 0.0, 1.0]) < TOLERANCE, "a new nest wipes the nest memory")
	main.belfy.boxes = []
	main.belfy.pos = Vector2(1.0, 2.0)
	main.belfy.heading = PI
	main._forget_trip()
	main.brain_frames = 0
	var bumps := 0.0
	for i in 420:
		main._physics_process(0.0)
		if i % 6 == 0:
			bumps += main.brain._looks[93 + 15]
		main.belfy.step(1.0, 0.0, 1.0 / 60)
	check(bumps == 1.0 and main.brain._looks[93 + 16] > 0.1, "flying into a wall in the scene, her brain feels %d bump and then being stuck %.2f" % [bumps, main.brain._looks[93 + 16]])
	main._forget_trip()
	main.brain_frames = 0
	main._physics_process(0.0)
	check(main.brain._looks[93 + 15] == 0.0 and main.brain._looks[93 + 16] == 0.0, "a new trip forgets the bumps and being stuck")
	main.belfy.boxes = [[0.0, 0.0, 4.0, 4.0]]
	main.nest_seen_at = Vector2(3.0, 2.0)
	for _i in 2:
		var key := InputEventKey.new()
		key.keycode = KEY_B
		key.pressed = true
		main._unhandled_key_input(key)
	main._physics_process(0.0)
	check(main.brain_on and _gap(main.brain._looks.slice(93 + 25, 93 + 28), [0.0, 0.0, 1.0]) < TOLERANCE, "switching the brain off and on wipes the nest memory")
	DirAccess.remove_absolute(v2_path)
	main.brain_on = false
	main.brain.load(main.BRAIN_PATH)

	var before: Vector2 = main._goal_pos()
	main.belfy.boxes = [[0.0, 0.0, 4.0, 4.0]] # no spot is clear, so the retries run out
	main._new_goal()
	check(main._goal_pos() == before, "when no nest spot is clear, the old nest stays")
	DirAccess.remove_absolute(BelfySave.path)
	main.free()


func _check_rooms(rooms: Array) -> void:
	BelfySave.path = "user://belfy_test_rooms_save.json"
	var main: Node3D = load("res://main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	var ok := true
	for r in rooms:
		main.room_size = r.size[0]
		main.room_depth = r.size[1]
		var size := _v(r.size)
		var inside: bool = main.belfy.room == size and main.belfy.boxes == r.layout and main.desk.x <= size.x - main.belfy.RADIUS and main.desk.y <= size.y - main.belfy.RADIUS
		inside = inside and main._goal_pos().x <= size.x - main.NEST_MARGIN and main._goal_pos().y <= size.y - main.NEST_MARGIN
		ok = ok and inside
	check(ok, "each fixture room builds with its own size, boxes, desk and nest")
	var big: Vector2 = _v(rooms[-1].size)
	main.room_size = big.x
	main.room_depth = big.y
	main.belfy.boxes = []
	main.belfy.pos = Vector2(big.x - 0.2, big.y - 0.2)
	main.belfy.vel = Vector2(0.5, 0.5)
	main.belfy.step(0, 0, 0.1)
	check(main.belfy.pos.x <= big.x - main.belfy.RADIUS and main.belfy.pos.y <= big.y - main.belfy.RADIUS and main.belfy.pos.x > 4.0, "in a %s room she stops at its own far walls, not at 4 m" % big)
	main.room_size = 4.0
	main.room_depth = 4.0
	var before := Vector2(main.room_size, main.room_depth)
	var kept := true
	for bad in ["5", "axb", "6x", "-1x4", "0x4", "6x5x3", ""]:
		kept = kept and not main._set_room_from(bad) and Vector2(main.room_size, main.room_depth) == before
	check(kept and main._set_room_from("6x5") and main.room_size == 6.0 and main.room_depth == 5.0, "a bad --room value leaves the room alone and a good one sets it")
	var clear := true
	for room in [Vector2(3, 3), Vector2(3.4, 3.25)] + rooms.map(func(r): return _v(r.size)):
		main.room_size = room.x
		main.room_depth = room.y
		for spot in [Vector2(0.3, 0.3), room - Vector2(0.3, 0.3)]:
			main.belfy.pos = spot
			main.belfy.step(0, 0, 0)
			main._physics_process(5.0)
			clear = clear and main.camera.unproject_position(main.belfy.position).y / main.get_viewport().get_visible_rect().size.y > HUD_BOTTOM
	check(clear, "in every room she stays below the HUD text")
	DirAccess.remove_absolute(BelfySave.path)
	main.free()
