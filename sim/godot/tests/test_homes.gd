extends SceneTree

const HEIGHTS := {"bed": 0.9, "nightstand": 0.55, "desk": 0.75, "chair": 0.95, "bookshelf": 2.02, "dresser": 0.78, "pc_tower": 0.47, "figure_shelf": 2.02}

const PHONE := Vector2i(720, 1280)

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
	var window := Vector2i(ProjectSettings.get_setting("display/window/size/viewport_width", 1152), ProjectSettings.get_setting("display/window/size/viewport_height", 648))
	check(main.has_method("show_home") and main.has_method("homes"), "main.gd can show a generated home (show_home and homes)")
	if fails > 0:
		print("%d FAIL" % fails)
		return
	var homes: Array = main.homes()
	check(not homes.is_empty(), "there are homes to show")
	var built := {}
	for size in [window, PHONE]:
		root.size = size
		var view := Rect2(Vector2.ZERO, root.get_visible_rect().size)
		built = {}
		for home in homes:
			var label := "%dx%d seed %d level %d" % [size.x, size.y, home.seed, home.level]
			main.show_home(home)
			var decor: Node3D = main.get_node("Decor")
			check(main.belfy.room == Vector2(home.size[0], home.size[1]), label + ": the room is the home's size")
			var rects: Array = home.furniture.map(func(f): return f.rect) + home.walls
			check(main.belfy.boxes == rects, label + ": her boxes are the furniture rects then the inner walls, exactly")
			for i in home.furniture.size():
				var f: Dictionary = home.furniture[i]
				var piece: Node3D = decor.get_node_or_null("Piece%d" % i)
				var got := _world_aabb(piece) if piece else AABB()
				var off := _off(got, f.rect)
				check(piece != null and off < 0.001, "%s: %s %d covers its rect (off by %.4f m)" % [label, f.type, i, off])
				var inward: Vector2 = decor.INWARD[f.wall]
				check(piece != null and piece.global_basis.z.distance_to(Vector3(inward.x, 0, -inward.y)) < 0.001, "%s: %s %d faces away from the %s wall" % [label, f.type, i, f.wall])
				var tops_in_view := true
				for x in [f.rect[0], f.rect[2]]:
					for y in [f.rect[1], f.rect[3]]:
						var top := Vector3(x, HEIGHTS[f.type], -y)
						tops_in_view = tops_in_view and main.camera.is_position_in_frustum(top) and view.has_point(main.camera.unproject_position(top))
				check(tops_in_view, "%s: every top corner of %s %d is in view" % [label, f.type, i])
				check(piece != null and absf(got.end.y - HEIGHTS[f.type]) < 0.01 and absf(got.position.y) < 0.01, "%s: %s %d is %.2f m tall (wants %.2f)" % [label, f.type, i, got.end.y, HEIGHTS[f.type]])
			for i in home.walls.size():
				var wall_node: Node3D = decor.get_node_or_null("InnerWall%d" % i)
				check(wall_node != null and _off(_world_aabb(wall_node), home.walls[i]) < 0.001, "%s: inner wall %d covers its rect" % [label, i])
			for i in home.decor.size():
				_check_item(decor, home, i, label)
			var nest := Vector2(main.goal.position.x, -main.goal.position.z)
			check(nest.distance_to(Vector2(home.nest[0], home.nest[1])) < 0.001, label + ": the nest is where the home says")
			check(main.belfy.pos.distance_to(Vector2(home.start[0], home.start[1])) < 0.001, label + ": Belfy starts where the home says")
			check(_bodies(main) == 0, label + ": nothing in the scene is a physics body or collision shape")
			var wall: float = decor.WALL_HEIGHT
			var corners := [Vector3(0, 0, 0), Vector3(home.size[0], 0, 0), Vector3(0, 0, -home.size[1]), Vector3(home.size[0], 0, -home.size[1]), Vector3(0, wall, -home.size[1]), Vector3(home.size[0], wall, -home.size[1])]
			check(corners.all(func(c): return main.camera.is_position_in_frustum(c) and view.has_point(main.camera.unproject_position(c))), label + ": every corner of the room is in view")
			if home.seed == homes[0].seed:
				built[int(home.level)] = decor.get_children().filter(func(n): return n.name.begins_with("Piece") or n.name.begins_with("Item")).size()
	var levels := built.keys()
	levels.sort()
	var middle = levels[levels.size() / 2]
	check(built[levels[0]] < built[middle] and built[middle] < built[levels[-1]], "seed %d builds more as the level grows: %s" % [homes[0].seed, built])
	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails > 0 else 0)


func _off(got: AABB, rect: Array) -> float:
	return maxf(maxf(absf(got.position.x - rect[0]), absf(got.end.x - rect[2])), maxf(absf(-got.end.z - rect[1]), absf(-got.position.z - rect[3])))


func _check_item(decor: Node3D, home: Dictionary, i: int, label: String) -> void:
	var d: Dictionary = home.decor[i]
	var item: Node3D = decor.get_node_or_null("Item%d" % i)
	check(item != null, "%s: %s %d is in the room" % [label, d.type, i])
	if item == null:
		return
	var got := _world_aabb(item)
	if d.type == "rug":
		check(_off(got, d.rect) < 0.001, "%s: the rug fills its rect" % label)
	elif d.type == "poster":
		var center := got.get_center()
		check(Vector2(center.x, -center.z).distance_to(Vector2(d.at[0], d.at[1])) < 0.05, "%s: the poster hangs at its wall point" % label)
	else:
		var r: Array = home.furniture[int(d.on)].rect
		var inside: bool = got.position.x > r[0] - 0.02 and got.end.x < r[2] + 0.02 and -got.end.z > r[1] - 0.02 and -got.position.z < r[3] + 0.02
		check(inside, "%s: %s %d stays on its furniture %d" % [label, d.type, i, int(d.on)])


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
