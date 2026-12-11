extends SceneTree
# Brain check: Godot's forward pass must pick the same move as Python on every fixture case (../../python/make_fixtures.py).
# Run: godot --headless --path sim/godot -s res://tests/test_brain.gd   (prints ALL PASS or FAIL, exit code 1 on FAIL)

const BRAIN := "res://brain/belfy_brain.json"
const OLD_BRAIN := "user://old_13_input_brain.json"

var fails := 0


func check(ok: bool, what: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _init() -> void:
	var fixture = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/obs_cases.json"))
	if not (fixture is Dictionary and fixture.has("cases")):
		check(false, "fixtures/obs_cases.json is missing or broken, run make_fixtures.py in sim/python")
		quit(1)
		return
	var brain := BelfyBrain.new()
	if not brain.load(BRAIN):
		check(false, "the brain loads from " + BRAIN + ", run export_brain.py in sim/python")
		quit(1)
		return
	var wrong := 0
	for c in fixture.cases:
		var obs := BelfyObs.compute(_v(c.pos), c.heading, _v(c.vel), _v(c.goal), c.boxes)
		wrong += int(brain.pick(obs) != int(c.action))
	check(wrong == 0, "Godot picks Python's move on all %d cases (%d differ)" % [fixture.cases.size(), wrong])

	var file := FileAccess.open(OLD_BRAIN, FileAccess.WRITE) # a brain from the old 13 number room
	file.store_string(JSON.stringify({"inputs": 13, "layers": [{"w": [[0.0]], "b": [0.0], "act": "none"}]}))
	file.close()
	check(not BelfyBrain.new().load(OLD_BRAIN), "a 13 input brain is refused")
	DirAccess.remove_absolute(OLD_BRAIN)
	check(not BelfyBrain.new().load("res://brain/missing.json"), "a missing file is refused")

	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails else 0)


func _v(a: Array) -> Vector2:
	return Vector2(a[0], a[1])
