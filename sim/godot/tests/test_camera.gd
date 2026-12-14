extends SceneTree

const ROOMS := [Vector2(3, 3), Vector2(3.4, 3.25), Vector2(3.1, 4.4), Vector2(4, 4), Vector2(5.85, 3.1), Vector2(5.9, 4.7), Vector2(6, 5)]
const OLD_FOV := 75.0
const MIN_BELFY_ROOM := 4.0
const FILL := 0.8

var fails := 0


func check(ok: bool, what: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _initialize() -> void:
	quit(1)
	await process_frame
	BelfySave.path = "user://belfy_test_save.json"
	var main: Node = load("res://main.tscn").instantiate()
	root.add_child(main)
	root.size = Vector2i(ProjectSettings.get_setting("display/window/size/viewport_width", 1152), ProjectSettings.get_setting("display/window/size/viewport_height", 648))
	var view := Rect2(Vector2.ZERO, root.get_visible_rect().size)
	var wall: float = main.get_node("Decor").WALL_HEIGHT
	var old := Camera3D.new()
	old.fov = OLD_FOV
	main.add_child(old)
	for room in ROOMS:
		main.room_size = room.x
		main.room_depth = room.y
		var cam: Camera3D = main.camera
		var label := "%.2fx%.2f" % [room.x, room.y]
		var points := [Vector3(0, 0, 0), Vector3(room.x, 0, 0), Vector3(0, 0, -room.y), Vector3(room.x, 0, -room.y), Vector3(0, wall, -room.y), Vector3(room.x, wall, -room.y)]
		var inside := true
		var low := Vector2(INF, INF)
		var high := Vector2(-INF, -INF)
		for p in points:
			var seen: Vector2 = cam.unproject_position(p)
			inside = inside and cam.is_position_in_frustum(p) and view.has_point(seen)
			low = low.min(seen)
			high = high.max(seen)
		check(inside, "%s: every corner of the room is in view" % label)
		var fill := maxf((high.x - low.x) / view.size.x, (high.y - low.y) / view.size.y)
		check(fill >= FILL, "%s: the room fills %.0f%% of the frame (needs %.0f%%)" % [label, fill * 100, FILL * 100])
		var at: Vector3 = main.belfy.global_position
		var big := maxf(maxf(room.x, room.y), MIN_BELFY_ROOM)
		old.look_at_from_position(Vector3(room.x / 2, 0.9 * big, 0.225 * big), Vector3(room.x / 2, 0, -room.y / 2))
		var before := _width(old, at, view)
		var after := _width(cam, at, view)
		check(after > before, "%s: Belfy is %.1f%% of the frame wide, was %.1f%% with the old camera" % [label, after * 100, before * 100])
	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails > 0 else 0)


func _width(cam: Camera3D, at: Vector3, view: Rect2) -> float:
	return absf(cam.unproject_position(at + Vector3(0.15, 0, 0)).x - cam.unproject_position(at + Vector3(-0.15, 0, 0)).x) / view.size.x
