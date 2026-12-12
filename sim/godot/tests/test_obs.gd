extends SceneTree
# Level 2 checks: the 21 numbers Belfy senses and her box push-out must match Python (../../python/make_fixtures.py).
# Run: godot --headless --path sim/godot -s res://tests/test_obs.gd   (prints ALL PASS or FAIL, exit code 1 on FAIL)

const TOLERANCE := 0.0001
const ACTIONS := [Vector2(0, 0), Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)] # idle, forward, back, left, right as (push, turn)

const EXPECTED_CHECKS := 10 # a check that never ran, after a script error, must fail the run too
var fails := 0
var checks := 0


func check(ok: bool, what: String) -> void:
	checks += 1
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _init() -> void:
	_run() # a coroutine: the room check waits a frame for the scene to be ready


func _run() -> void:
	var fixture = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/obs_cases.json"))
	if not (fixture is Dictionary and fixture.has_all(["layout", "cases", "rollouts"])):
		check(false, "fixtures/obs_cases.json is missing or broken, run make_fixtures.py in sim/python")
		quit(1)
		return
	var worst := 0.0
	for c in fixture.cases:
		var obs: PackedFloat32Array = BelfyObs.compute(_v(c.pos), c.heading, _v(c.vel), _v(c.goal), c.boxes)
		if obs.size() != 21:
			worst = INF
			continue
		for i in 21:
			worst = maxf(worst, absf(obs[i] - c.obs[i]))
	check(worst < TOLERANCE, "all %d cases match Python, worst gap %.6f" % [fixture.cases.size(), worst])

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

	if checks != EXPECTED_CHECKS:
		print("FAIL  ran %d checks, expected %d" % [checks, EXPECTED_CHECKS])
		fails += 1
	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails else 0)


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
	look.resize(BelfyBrain.LOOK)
	look.fill(1.0)
	main.brain.observe(look)
	check(main.brain._looks.has(1.0), "the brain has a look in its memory before a new nest")
	main._new_goal()
	check(not main.brain._looks.has(1.0), "a new nest resets the brain's last looks to zeros")

	var before: Vector2 = main._goal_pos()
	main.belfy.boxes = [[0.0, 0.0, 4.0, 4.0]] # no spot is clear, so the retries run out
	main._new_goal()
	check(main._goal_pos() == before, "when no nest spot is clear, the old nest stays")
	DirAccess.remove_absolute(BelfySave.path)
	main.free()
