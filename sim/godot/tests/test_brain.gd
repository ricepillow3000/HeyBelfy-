extends SceneTree
# Brain check: Godot's forward pass must pick the same move as Python on every fixture case (../../python/make_fixtures.py).
# Run: godot --headless --path sim/godot -s res://tests/test_brain.gd   (prints ALL PASS or FAIL, exit code 1 on FAIL)

const BRAIN := "res://brain/belfy_brain.json"
const OLD_BRAIN := "user://old_13_input_brain.json"
const STACK_BRAIN := "user://stack_brain.json"

const TOLERANCE := 0.00001

const EXPECTED_CHECKS := 19 # a check that never ran, after a script error, must fail the run too
var fails := 0
var checks := 0


func check(ok: bool, what: String) -> void:
	checks += 1
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _init() -> void:
	OS.add_logger(preload("res://tests/crash_watch.gd").new(self))
	var fixture = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/obs_cases.json"))
	if not (fixture is Dictionary and fixture.has_all(["cases", "random", "moves", "layout"])):
		check(false, "fixtures/obs_cases.json is missing or broken, run make_fixtures.py in sim/python")
		quit(1)
		return
	var brain := BelfyBrain.new()
	if not brain.load(BRAIN):
		check(false, "the brain loads from " + BRAIN + ", run export_brain.py in sim/python")
		quit(1)
		return
	var wrong := 0
	var worst := 0.0
	for c in fixture.cases:
		brain.reset() # every case is the first look of a trip
		var obs := brain.observe(BelfyObs.compute(_v(c.pos), c.heading, _v(c.vel), _v(c.goal), c.boxes))
		wrong += int(brain.pick(obs) != int(c.action))
		worst = maxf(worst, _gap(brain.scores(obs), c.scores))
	check(wrong == 0, "Godot picks Python's move on all %d cases (%d differ)" % [fixture.cases.size(), wrong])
	check(worst < TOLERANCE, "case scores match Python, worst gap %.7f" % worst)

	wrong = 0
	worst = 0.0
	for r in fixture.random:
		var obs := PackedFloat32Array(r.obs)
		wrong += int(brain.pick(obs) != int(r.action))
		worst = maxf(worst, _gap(brain.scores(obs), r.scores))
	check(wrong == 0, "Godot picks Python's move on all %d random inputs (%d differ)" % [fixture.random.size(), wrong])
	check(worst < TOLERANCE, "random input scores match Python, worst gap %.7f" % worst)

	var start = fixture.moves.start
	for k in BelfyBrain.MOVES.size(): # each move number must move her like Python's step
		var belfy := _new_belfy(fixture.layout)
		belfy.pos = _v(start.pos)
		belfy.heading = start.heading
		belfy.vel = _v(start.vel)
		belfy.step(BelfyBrain.MOVES[k].x, BelfyBrain.MOVES[k].y, 0.1)
		var after = fixture.moves.after[k]
		var off := maxf(belfy.pos.distance_to(_v(after.pos)), maxf(belfy.vel.distance_to(_v(after.vel)), absf(belfy.heading - after.heading)))
		check(off < TOLERANCE, "move %d moves her like Python, gap %.7f" % [k, off])

	_check_stack(fixture)

	var file := FileAccess.open(OLD_BRAIN, FileAccess.WRITE) # a brain from the old 13 number room
	file.store_string(JSON.stringify({"inputs": 13, "layers": [{"w": [[0.0]], "b": [0.0], "act": "none"}]}))
	file.close()
	check(not BelfyBrain.new().load(OLD_BRAIN), "a 13 input brain is refused")
	DirAccess.remove_absolute(OLD_BRAIN)
	check(not BelfyBrain.new().load("res://brain/missing.json"), "a missing file is refused")

	if checks != EXPECTED_CHECKS:
		print("FAIL  ran %d checks, expected %d" % [checks, EXPECTED_CHECKS])
		fails += 1
	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails else 0)


func _check_stack(fixture: Dictionary) -> void: # the last 4 looks, oldest first, zeros at the start of a trip, like SB3's VecFrameStack
	if not fixture.has("stack"):
		check(false, "fixtures/obs_cases.json has no stack section, run make_fixtures.py in sim/python")
		return
	var st = fixture.stack
	var file := FileAccess.open(STACK_BRAIN, FileAccess.WRITE)
	file.store_string(JSON.stringify(st.brain))
	file.close()
	var brain := BelfyBrain.new()
	check(brain.load(STACK_BRAIN) and brain.n_stack == 4, "a brain that says n_stack 4 loads and keeps 4 looks")
	for trip in 2: # the second trip starts fresh after reset(), with no look left over from the first
		brain.reset()
		var wrong := 0
		var worst := 0.0
		for i in st.obs.size():
			var input := brain.observe(PackedFloat32Array(st.obs[i]))
			worst = maxf(worst, _gap(input, st.inputs[i]))
			wrong += int(brain.pick(input) != int(st.picks[i]))
		check(worst < TOLERANCE, "trip %d: the stacked inputs match SB3, worst gap %.7f" % [trip + 1, worst])
		check(wrong == 0, "trip %d: Godot picks Python's move at all %d steps (%d differ)" % [trip + 1, st.obs.size(), wrong])
	file = FileAccess.open(STACK_BRAIN, FileAccess.WRITE) # a plain 21 input brain still works, one look
	file.store_string(JSON.stringify({"inputs": 21, "layers": [{"w": [_zeros(21), _zeros(21), _zeros(21), _zeros(21), _zeros(21)], "b": _zeros(5), "act": "none"}]}))
	file.close()
	var one := BelfyBrain.new()
	var same := PackedFloat32Array(st.obs[0])
	check(one.load(STACK_BRAIN) and one.n_stack == 1 and one.observe(same) == same, "a 21 input brain still loads and sees just the latest look")
	file = FileAccess.open(STACK_BRAIN, FileAccess.WRITE)
	file.store_string(JSON.stringify({"inputs": 124, "n_stack": 4, "senses": "v2", "look": 31, "layers": [{"w": range(5).map(func(_k): return _zeros(124)), "b": _zeros(5), "act": "none"}]}))
	file.close()
	var v2 := BelfyBrain.new()
	var ok := v2.load(STACK_BRAIN)
	var look := PackedFloat32Array()
	look.resize(31)
	check(ok and v2.senses == "v2" and v2.look_size == 31 and v2.n_stack == 4 and v2.observe(look).size() == 124, "a v2 brain loads with its 31 number looks and says senses v2")
	var short := PackedFloat32Array()
	short.resize(21)
	v2.observe(short)
	check(v2._looks.size() == 124, "a 21 number look given to a v2 brain is refused and its input stays 124 numbers")
	DirAccess.remove_absolute(STACK_BRAIN)


func _zeros(n: int) -> Array:
	var z := []
	z.resize(n)
	z.fill(0.0)
	return z


func _gap(got, want: Array) -> float:
	var worst := 0.0
	for i in want.size():
		worst = maxf(worst, absf(got[i] - want[i]))
	return worst


func _new_belfy(boxes: Array) -> Node3D: # not in the tree: her fins are plain nodes, so step() runs without a scene
	var belfy: Node3D = preload("res://belfy.gd").new()
	belfy.fin_left = Node3D.new()
	belfy.fin_right = Node3D.new()
	belfy.boxes = boxes
	return belfy


func _v(a: Array) -> Vector2:
	return Vector2(a[0], a[1])
