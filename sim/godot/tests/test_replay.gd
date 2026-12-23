extends SceneTree
# A saved trip from the Python sim builds its house in Godot and moves Belfy along her real path.
# Run: godot --headless --path sim/godot -s res://tests/test_replay.gd   (prints ALL PASS or FAIL, exit code 1 on FAIL)

const COLORS: Array = preload("res://replay.gd").LEVEL_COLORS
const SEATS := ["chair", "armchair", "reading_chair", "bed", "twin_bed", "guest_bed", "king_bed"]

var fails := 0


func check(ok: bool, what: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _init() -> void:
	OS.add_logger(preload("res://tests/crash_watch.gd").new(self))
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
	check(_dot_colors(main) == [COLORS[2]], "an old trip with no levels leaves a grey dot")
	main.free()
	await _levels(trip)
	await _house()
	await _people()
	await _walking()
	await _shots()
	print("ALL PASS" if fails == 0 else "FAIL")
	quit(1 if fails else 0)


func _levels(trip: Dictionary) -> void:
	trip.path = range(25).map(func(i): return [0.5 + 0.1 * i, 0.5, 0.0])
	trip.levels = range(25).map(func(i): return 0)
	trip.levels[0] = -2
	trip.levels[3] = -1
	trip.levels[15] = 1
	trip.levels[20] = 2
	trip.levels[22] = -1
	var main = load("res://main.tscn").instantiate()
	main.replay = trip
	root.add_child(main)
	await process_frame
	for i in 60:
		await physics_frame
	var c: Array = COLORS
	check(_dot_colors(main) == [c[0], c[1], c[2], c[3], c[4]], "each trail dot is colored by the strongest reward level since the last dot: red, orange, grey, light green, green")
	main.free()


func _dot_colors(main: Node) -> Array:
	var dots := main.find_children("TrailDot*", "MeshInstance3D", true, false)
	dots.sort_custom(func(a, b): return int(a.name.trim_prefix("TrailDot")) < int(b.name.trim_prefix("TrailDot")))
	return dots.map(func(d): return d.mesh.material.albedo_color)


func _house() -> void:
	var trip = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/replay_home.json"))
	var main = load("res://main.tscn").instantiate()
	main.replay = trip
	root.add_child(main)
	await process_frame
	var house: Node3D = main.get_node_or_null("House")
	check(house != null, "the replay builds a House")
	if house == null:
		return
	check(main.get_node("Decor").get_child_count() == 0, "the one-room decor with its stretched boxes is gone")
	var pieces := house.find_children("Piece*", "", false, false)
	check(pieces.size() == trip.furniture.size(), "one real model per furniture piece (%d of %d)" % [pieces.size(), trip.furniture.size()])
	var worst := 0.0
	var all_real := true
	for i in mini(pieces.size(), trip.furniture.size()):
		var p: Dictionary = trip.furniture[i]
		all_real = all_real and pieces[i].get_child(0).scene_file_path == "res://models/furniture/%s.glb" % p.type
		var got := _world_aabb(pieces[i])
		var r: Array = p.rect
		worst = maxf(worst, maxf(maxf(absf(got.position.x - r[0]), absf(got.end.x - r[2])), maxf(absf(-got.end.z - r[1]), absf(-got.position.z - r[3]))))
	check(all_real, "every piece is its own furniture model from models/furniture")
	check(worst < 0.03, "every piece stands on its own spot, turned to face its wall (worst off by %.3f m)" % worst)
	var walls := house.find_children("Wall*", "MeshInstance3D", false, false)
	check(walls.size() == trip.shell.size(), "every painted wall piece is built (%d of %d)" % [walls.size(), trip.shell.size()])
	var plaster := walls.size() > 0 and walls.all(func(w): return w.material_override.albedo_texture.resource_path.contains("painted_plaster_wall"))
	check(plaster, "the walls are painted plaster")
	var heights := walls.map(func(w): return snappedf(w.mesh.size.y, 0.001))
	check(heights == trip.shell.map(func(s): return snappedf(s[4], 0.001)) and heights.max() >= 2.4, "each wall is as tall as the trip says, the back walls full height")
	check(house.find_children("Ceiling*", "", true, false).is_empty(), "no ceiling, so the top camera sees in")
	var eye: Vector3 = main.camera.global_position
	var spots := [Vector3(trip.nest[0], 0.05, -trip.nest[1]), Vector3(trip.path[0][0], 0.05, -trip.path[0][1])]
	var blocked := walls.filter(func(w): return spots.any(func(s): return _world_aabb(w).intersects_segment(eye, s) != null))
	check(blocked.is_empty(), "no wall hides the charger pad or her start from the camera (%d in the way)" % blocked.size())
	var floors := house.find_children("Floor*", "MeshInstance3D", false, false)
	check(floors.size() == trip.rooms.size() + trip.doors.size() and floors.all(func(f): return f.material_override.albedo_texture.resource_path.contains("wood_floor")), "every room and doorway has a wood floor")
	var pad: Node3D = house.get_node_or_null("Charger")
	check(pad != null and Vector2(pad.position.x, -pad.position.z).distance_to(Vector2(trip.nest[0], trip.nest[1])) < 0.01, "a charger pad sits on the nest")
	check(pad != null and not pad.find_children("*", "OmniLight3D", true, false).is_empty(), "the charger pad glows")
	for i in 30:
		await physics_frame
	check(not main.find_children("TrailDot*", "MeshInstance3D", true, false).is_empty(), "the trail dots are still there")
	_check_lidar(main)
	_check_person(main, trip, "sit")
	main.free()
	for p in trip.furniture:
		if p.type in SEATS:
			p.type = "dresser"
	main = load("res://main.tscn").instantiate()
	main.replay = trip
	root.add_child(main)
	await process_frame
	_check_person(main, trip, "stand")
	main.free()


func _shots() -> void:
	var trip = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/replay_case.json"))
	var main = load("res://main.tscn").instantiate()
	main.replay = trip
	root.add_child(main)
	var player = main.get_children().filter(func(n): return n.get_script() == preload("res://replay.gd"))[0]
	check("shot_dir" in player and "shot_at" in player and "shots" in player, "the replay can take pictures")
	if not ("shot_dir" in player and "shot_at" in player and "shots" in player):
		main.free()
		return
	player.shot_dir = "user://shot_test"
	player.shot_at = [1, 9]
	var wide: Vector3 = main.camera.global_position
	for i in 80:
		await physics_frame
	var made: Array = player.shots
	check(made.map(func(s): return s.file.get_file()) == ["step00001_wide.png", "step00001_close.png"], "step 1 gets a wide and a close picture named by its step, and step 9, past her last step, gets none (%s)" % ", ".join(made.map(func(s): return s.file.get_file())))
	if made.size() == 2:
		var her := Vector3(trip.path[1][0], 0.0, -trip.path[1][1])
		check(made[0].eye.distance_to(wide) < 0.01, "the wide picture is from the house camera")
		check(made[1].eye.distance_to(her) < 7.0 and made[1].eye.distance_to(her) < wide.distance_to(her) and made[1].at.distance_to(her) < 0.5, "the close picture looks at her from nearer than the house camera, under 7 m (%.2f m away)" % made[1].eye.distance_to(her))
		check(made[0].step == 1 and made[1].step == 1 and made[0].her.distance_to(Vector2(trip.path[1][0], trip.path[1][1])) < 0.001 and made[1].her == made[0].her, "she is at step 1 of her path in both pictures")
	check(main.camera.global_position.distance_to(wide) < 0.01, "the house camera is back after the close picture")
	check(main.belfy.pos.distance_to(Vector2(1.2, 2.5)) < 0.01, "she still flies on to the end of her path")
	main.free()


func _people() -> void:
	var trip = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/replay_people.json"))
	var main = load("res://main.tscn").instantiate()
	main.replay = trip
	root.add_child(main)
	await process_frame
	var people: Array = main.find_children("*", "Node3D", true, false).filter(func(n): return n is Person)
	people.sort_custom(func(a, b): return String(a.name) < String(b.name))
	check(trip.people.size() == 4 and people.size() == trip.people.size(), "every person she flew with is in the house, and nobody else (%d of %d)" % [people.size(), trip.people.size()])
	check(trip.people.any(func(p): return p.pose == "sit") and trip.people.any(func(p): return p.pose == "stand"), "some sit and some stand")
	for i in mini(people.size(), trip.people.size()):
		var p: Dictionary = trip.people[i]
		var node: Person = people[i]
		var at := Vector2(node.global_position.x, -node.global_position.z)
		check(node.pose == p.pose and at.distance_to(Vector2(p.at[0], p.at[1])) < 0.001 and absf(node.global_position.y - p.lift) < 0.001 and absf(node.rotation.y - p.turn) < 0.001,
			"person %d %ss where the trip says, turned the same way" % [i, p.pose])
		var box := _world_aabb(node)
		var r: Array = p.rect
		var feet := [box.position.x, -box.end.z, box.end.x, -box.position.z]
		var out := maxf(maxf(r[0] - feet[0], feet[2] - r[2]), maxf(r[1] - feet[1], feet[3] - r[3]))
		var extra := maxf(maxf(feet[0] - r[0], r[2] - feet[2]), maxf(feet[1] - r[1], r[3] - feet[3]))
		check(out < 0.005, "person %d is inside the box Belfy feels (sticks out %.3f m)" % [i, out])
		check(extra < 0.02, "the box Belfy feels is at most 2 cm bigger than person %d (%.3f m)" % [i, extra])
		check(main.belfy.boxes.has(r), "person %d's box is one of the boxes she flew in" % i)
	main.free()


func _walking() -> void:
	var trip = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/replay_walk.json"))
	var main = load("res://main.tscn").instantiate()
	main.replay = trip
	root.add_child(main)
	var player = main.get_children().filter(func(n): return n.get_script() == preload("res://replay.gd"))[0]
	player.every = 20
	var walks: Array = trip.walks
	for i in 6:
		await physics_frame
	_people_at(main, walks, int(player.at - player.every / float(player.FRAMES_PER_STEP)), "part way")
	for i in walks.size():
		await physics_frame
	_people_at(main, walks, walks.size() - 1, "at the end")
	var fresh = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/replay_walk.json"))
	var rows: Array = fresh.people.map(func(p): return fresh.boxes.find(p.rect))
	var last := range(fresh.boxes.size() - rows.size(), fresh.boxes.size())
	check(rows == last, "the walkers are the last boxes she feels (rows %s, wanted %s)" % [rows, last])
	var kept := range(fresh.boxes.size()).filter(func(i): return i in rows or main.belfy.boxes[i] == fresh.boxes[i])
	check(kept.size() == fresh.boxes.size(), "every wall and furniture box stays put while people walk (%d of %d)" % [kept.size(), fresh.boxes.size()])
	var moved := range(walks[0].size()).filter(func(j): return Vector2(walks[0][j][0], walks[0][j][1]).distance_to(Vector2(walks[-1][j][0], walks[-1][j][1])) > 0.5)
	check(moved.size() > 0, "someone walked more than half a meter in the trip (%d of %d)" % [moved.size(), walks[0].size()])
	main.free()


func _people_at(main: Node, walks: Array, step: int, when: String) -> void:
	var now: Array = walks[step]
	for j in now.size():
		var node: Node3D = main.get_node("House/Person%d" % j)
		var at := Vector2(node.global_position.x, -node.global_position.z)
		check(at.distance_to(Vector2(now[j][0], now[j][1])) < 0.001 and absf(node.rotation.y - now[j][2]) < 0.001,
			"%s, person %d is where the trip says at step %d, turned the same way (%.3f m off)" % [when, j, step, at.distance_to(Vector2(now[j][0], now[j][1]))])
		var row: int = main.belfy.boxes.size() - now.size() + j
		var r: Array = main.belfy.boxes[row]
		var box := _world_aabb(node)
		var feet := [box.position.x, -box.end.z, box.end.x, -box.position.z]
		var out := maxf(maxf(r[0] - feet[0], feet[2] - r[2]), maxf(r[1] - feet[1], feet[3] - r[3]))
		var extra := maxf(maxf(feet[0] - r[0], r[2] - feet[2]), maxf(feet[1] - r[1], r[3] - feet[3]))
		check(out < 0.005 and extra < 0.02, "%s, the box Belfy feels for person %d wraps them (sticks out %.3f m, %.3f m too big)" % [when, j, out, extra])
		var drawn: MeshInstance3D = main.boxes_node.get_child(row)
		var mid := Vector2((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
		check(Vector2(drawn.position.x, -drawn.position.z).distance_to(mid) < 0.001 and absf(drawn.mesh.size.x - (r[2] - r[0])) < 0.001 and absf(drawn.mesh.size.z - (r[3] - r[1])) < 0.001,
			"%s, the tan box drawn for person %d sits on the box she feels" % [when, j])


func _check_person(main: Node, trip: Dictionary, pose: String) -> void:
	var people: Array = main.find_children("*", "Node3D", true, false).filter(func(n): return n is Person)
	check(people.size() == 1, "one person is in the house (%d)" % people.size())
	if people.size() != 1:
		return
	var person: Person = people[0]
	var at := Vector2(person.global_position.x, -person.global_position.z)
	check(person.pose == pose, "with a seat around they sit, with none they stand (%s, wanted %s)" % [person.pose, pose])
	check(trip.rooms.any(func(r): return Rect2(r[0], r[1], r[2] - r[0], r[3] - r[1]).has_point(at)), "the person is inside the house at (%.2f, %.2f)" % [at.x, at.y])
	var near: float = trip.path.reduce(func(m, p): return minf(m, at.distance_to(Vector2(p[0], p[1]))), at.distance_to(Vector2(trip.nest[0], trip.nest[1])))
	check(near >= 1.0, "the person is at least 1 m from Belfy's whole path and her nest (%.2f m)" % near)
	if pose == "sit":
		var seat = trip.furniture.filter(func(p): return p.type in SEATS and _rect(p.rect).has_point(at))
		check(seat.size() == 1, "the seated person is on a seat piece (%s)" % ", ".join(seat.map(func(p): return p.type)))
		return
	var box := _world_aabb(person)
	var feet := Rect2(box.position.x, -box.end.z, box.size.x, box.size.z)
	var hit = (trip.furniture.map(func(p): return p.rect) + trip.shell).filter(func(r): return _rect(r).intersects(feet))
	check(hit.is_empty(), "the standing person touches no wall or furniture (%d hit)" % hit.size())


func _check_lidar(main: Node) -> void:
	var view = main.belfy.get_node_or_null("LidarView")
	check(view != null and view.num_rays == 36 and view.max_range == 4.0 and not view.show_rays, "Belfy carries a LidarView with 36 rays reaching 4 m, hidden until you press L")
	if view == null:
		return
	view.show_rays = true
	view._process(0.0)
	var b = main.belfy
	check(view.readings == Lidar.lidar(b.pos, b.heading, b.room, b.boxes, 36, 4.0), "the rays show her real LiDAR numbers in this house")
	check(Array(view.readings).any(func(r): return r < 1.0), "at least one ray is red because it hits a wall or furniture")
	var ends: int = view.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX].size() if view.mesh.get_surface_count() == 1 else 0
	check(ends == 72, "36 ray lines are drawn (%d line ends)" % ends)
	if ends != 72:
		return
	var at := Vector3(b.pos.x, view.HEIGHT, -b.pos.y)
	var line_ends: PackedVector3Array = view.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var off := 0.0
	for k in 36:
		var a: float = b.heading + TAU * k / 36
		var tip: Vector3 = at + Vector3(cos(a), 0.0, -sin(a)) * view.readings[k] * 4.0
		off = maxf(off, maxf((view.global_transform * line_ends[2 * k]).distance_to(at), (view.global_transform * line_ends[2 * k + 1]).distance_to(tip)))
	check(off < 0.01, "every ray starts at Belfy and stops where it hits (worst off by %.3f m)" % off)


func _rect(r: Array) -> Rect2:
	return Rect2(r[0], r[1], r[2] - r[0], r[3] - r[1])


func _world_aabb(node: Node) -> AABB:
	var box := AABB()
	var first := true
	for mesh in ([node] if node is MeshInstance3D else []) + node.find_children("*", "MeshInstance3D", true, false):
		var part: AABB = mesh.global_transform * mesh.get_aabb()
		box = part if first else box.merge(part)
		first = false
	return box
