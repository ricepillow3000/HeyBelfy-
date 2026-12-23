extends SceneTree
# Every kind of saved trip opens: random trips with and without each thing we added to the file later.
# Run: godot --headless --path sim/godot -s res://tests/test_rules_trips.gd   (prints ALL PASS or FAIL, exit code 1 on FAIL)

const EXPECTED_CHECKS := 2
const SEED := 10000
const TRIPS := 120
const DOT_EVERY := 6
const COLORS: Array = preload("res://replay.gd").LEVEL_COLORS
const HOUSES := ["replay_home", "replay_people", "replay_walk"]
const ADDED_LATER := ["levels", "people", "walks"]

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
	dice.seed = SEED
	no_decor.source_code = "extends Node3D\nfunc build(_room, _boxes):\n\tpass"
	no_decor.reload()
	var broken := []
	for i in TRIPS:
		var trip := _trip(dice.randi_range(1, 40))
		await process_frame
		var why := _trouble(trip)
		if why != "":
			broken.append("trip %d with %s and %d steps: %s" % [i, trip.keys(), trip.path.size(), why])
	rule("any old or new trip opens, flies its path and drops the right dots", TRIPS, broken)
	broken = []
	for name in HOUSES:
		for kept in 1 << ADDED_LATER.size():
			var trip: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/%s.json" % name))
			for n in ADDED_LATER.size():
				if not kept >> n & 1 or (ADDED_LATER[n] == "walks" and not kept >> (n - 1) & 1):
					trip.erase(ADDED_LATER[n])
			trip.path = trip.path.slice(0, 20)
			await process_frame
			var why := _trouble(trip)
			if why != "":
				broken.append("%s with %s: %s" % [name, trip.keys(), why])
	rule("any old or new house trip opens too", HOUSES.size() << ADDED_LATER.size(), broken)
	if checks != EXPECTED_CHECKS:
		print("FAIL  ran %d checks, expected %d" % [checks, EXPECTED_CHECKS])
		fails += 1
	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails else 0)


func _trip(steps: int) -> Dictionary:
	var room := [snappedf(dice.randf_range(2.0, 12.0), 0.01), snappedf(dice.randf_range(2.0, 12.0), 0.01)]
	var spot := func(): return [dice.randf_range(0.3, room[0] - 0.3), dice.randf_range(0.3, room[1] - 0.3)]
	var trip := {"seed": dice.randi_range(0, 9999), "level": dice.randi_range(0, 10), "landed": dice.randf() < 0.5, "room": room, "nest": spot.call()}
	trip.boxes = range(dice.randi_range(0, 4)).map(func(_i):
		var at: Array = spot.call()
		return [at[0], at[1], at[0] + 0.25, at[1] + 0.25])
	trip.path = range(steps).map(func(_i): return spot.call() + [dice.randf_range(-7.0, 7.0)])
	if dice.randf() < 0.5:
		trip.levels = range(steps).map(func(_i): return dice.randi_range(-2, 2))
	if dice.randf() < 0.5:
		trip.speed = range(steps).map(func(_i): return dice.randf_range(0.0, 0.5))
	if dice.randf() < 0.5:
		trip.lidar_rays = dice.randi_range(1, 60)
		trip.lidar_range = dice.randf_range(0.5, 8.0)
	return trip


func _trouble(trip: Dictionary) -> String:
	var main: Node3D = load("res://main.tscn").instantiate()
	main.get_node("Decor").set_script(no_decor)
	main.replay = trip.duplicate(true)
	root.add_child(main)
	var players := main.get_children().filter(func(n): return n.get_script() == preload("res://replay.gd"))
	var why := "it did not open" if players.is_empty() else ""
	if why == "":
		players[0].set_physics_process(false)
		for _i in 2 * trip.path.size() + 2:
			players[0]._physics_process(1.0 / 60.0)
		why = _wrong(main, trip)
	main.free()
	return why


func _wrong(main: Node3D, trip: Dictionary) -> String:
	var end: Array = trip.path[-1]
	if main.belfy.pos.distance_to(Vector2(end[0], end[1])) > 0.001 or absf(main.belfy.heading - end[2]) > 0.001:
		return "she stopped at %s, not %s" % [main.belfy.pos, end]
	if main._goal_pos().distance_to(Vector2(trip.nest[0], trip.nest[1])) > 0.001:
		return "the nest is at %s, not %s" % [main._goal_pos(), trip.nest]
	if not main.mood_label.text.contains("home %d level %d" % [trip.seed, trip.level]):
		return "the words say '%s'" % main.mood_label.text
	if trip.has("shell") and main.get_node_or_null("House") == null:
		return "it has no house"
	var dots := main.find_children("TrailDot*", "MeshInstance3D", true, false)
	dots.sort_custom(func(a, b): return int(a.name.trim_prefix("TrailDot")) < int(b.name.trim_prefix("TrailDot")))
	var steps := range(0, trip.path.size(), DOT_EVERY)
	if dots.size() != steps.size():
		return "it has %d dots, not %d" % [dots.size(), steps.size()]
	for n in steps.size():
		var at: Array = trip.path[steps[n]]
		if Vector2(dots[n].position.x, -dots[n].position.z).distance_to(Vector2(at[0], at[1])) > 0.001:
			return "dot %d is at %s, not %s" % [n, dots[n].position, at]
		var since: Array = trip.get("levels", []).slice(maxi(steps[n] - DOT_EVERY + 1, 0), steps[n] + 1)
		var level := 0
		for strength in [-2, 2, -1, 1]:
			if since.any(func(v): return int(v) == strength):
				level = strength
				break
		if dots[n].mesh.material.albedo_color != COLORS[level + 2]:
			return "dot %d is %s, not the color for level %d" % [n, dots[n].mesh.material.albedo_color, level]
	return ""
