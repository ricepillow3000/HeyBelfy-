extends SceneTree

const PARTS := ["WoodFloor", "Rug", "Window", "CurtainL", "CurtainR", "Lamp", "LampLight", "Daylight"]

var fails := 0


func check(ok: bool, what: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _initialize() -> void:
	OS.add_logger(preload("res://tests/crash_watch.gd").new(self))
	quit(1)
	await process_frame
	BelfySave.path = "user://belfy_test_save.json"
	var main: Node = load("res://main.tscn").instantiate()
	root.add_child(main)
	var decor: Node3D = main.get_node_or_null("Decor")
	check(decor != null, "main.tscn has a Decor node")
	if decor == null:
		print("%d FAIL" % fails)
		return
	var boxes: Array = main.belfy.boxes
	check(boxes.size() == 3, "the room has its 3 physics boxes")
	var layout = JSON.parse_string(FileAccess.get_file_as_string(main.LAYOUT_PATH)).layout
	check(boxes == layout, "after the decor is built, her boxes still match the fixture layout exactly")
	for i in boxes.size():
		var b: Array = boxes[i]
		var piece: Node3D = decor.get_node_or_null("Furniture%d" % i)
		var got := _world_aabb(piece) if piece else AABB()
		var off := maxf(maxf(absf(got.position.x - b[0]), absf(got.end.x - b[2])), maxf(absf(-got.end.z - b[1]), absf(-got.position.z - b[3])))
		check(piece != null and off < 0.001, "furniture %d covers exactly box %d (off by %.4f m)" % [i, i, off])
	var bed := _world_aabb(main.goal)
	check(absf(bed.size.x - 2 * main.GOAL_RADIUS) < 0.01 and absf(bed.size.z - 2 * main.GOAL_RADIUS) < 0.01, "the charging dock is as wide as her landing circle (%.3f m)" % bed.size.x)
	for part in PARTS:
		check(decor.find_child(part, true, false) != null, "the bedroom has its " + part)
	check(_bodies(main) == 0, "nothing in the scene is a physics body or collision shape")
	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails > 0 else 0)


func _world_aabb(node: Node) -> AABB:
	var box := AABB()
	var first := true
	for mesh in [node] + node.find_children("*", "MeshInstance3D", true, false):
		if mesh is MeshInstance3D:
			var part: AABB = mesh.global_transform * mesh.get_aabb()
			box = part if first else box.merge(part)
			first = false
	return box


func _bodies(node: Node) -> int:
	return node.find_children("*", "CollisionObject3D", true, false).size() + node.find_children("*", "CollisionShape3D", true, false).size()
