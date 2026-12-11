extends SceneTree
# Level 2 checks: the 21 numbers Belfy senses and her box push-out must match Python (../../python/make_fixtures.py).
# Run: godot --headless --path sim/godot -s res://tests/test_obs.gd   (prints ALL PASS or FAIL, exit code 1 on FAIL)

const TOLERANCE := 0.0001
const ACTIONS := [Vector2(0, 0), Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)] # idle, forward, back, left, right as (push, turn)

var fails := 0


func check(ok: bool, what: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _init() -> void:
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
