extends SceneTree
# A saved trip from the Python sim builds its house in Godot and moves Belfy along her real path.
# Run: godot --headless --path sim/godot -s res://tests/test_replay.gd   (prints ALL PASS or FAIL, exit code 1 on FAIL)

var fails := 0


func check(ok: bool, what: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _init() -> void:
	_run()


func _run() -> void:
	var trip = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/replay_case.json"))
	var main = load("res://main.tscn").instantiate()
	main.replay = trip
	root.add_child(main)
	await process_frame
	check(main.room_size == 6.0 and main.room_depth == 5.0, "the room is the trip's house size")
	check(main.belfy.boxes == trip.boxes, "her walls and furniture are the trip's boxes")
	check(main.boxes_node.get_child_count() == trip.boxes.size(), "every box is drawn")
	check(Vector2(main.goal.position.x, -main.goal.position.z).distance_to(Vector2(5, 4)) < 0.01, "the nest is where the trip put it")
	for i in 60:
		await physics_frame
	check(main.belfy.pos.distance_to(Vector2(1.2, 2.5)) < 0.01, "she walks the trip's path to its last point")
	print("ALL PASS" if fails == 0 else "FAIL")
	quit(1 if fails else 0)
