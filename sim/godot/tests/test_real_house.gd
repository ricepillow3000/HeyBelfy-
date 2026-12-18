extends SceneTree
# Every imported real home (res://fixtures/real_*.json from sim/python/real_home.py) builds in Godot at 1:1 with nothing stretched, floating or in a wall.
# Run: godot --headless --path sim/godot -s res://tests/test_real_house.gd   (prints ALL PASS or FAIL, exit code 1 on FAIL)

var fails := 0


func check(ok: bool, what: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _init() -> void:
	_run()


func _run() -> void:
	var found := Array(DirAccess.get_files_at("res://fixtures")).filter(func(f): return f.begins_with("real_") and f.ends_with(".json"))
	check(found.size() >= 2, "there are at least two real homes to build (%d)" % found.size())
	var script = load("res://real_house.gd") if ResourceLoader.exists("res://real_house.gd") else null
	check(script is GDScript, "res://real_house.gd is there")
	if script is GDScript:
		for f in found:
			var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/" + f))
			var house: Node3D = script.new()
			root.add_child(house)
			house.build_real(data)
			await process_frame
			_check(house, data, f.get_basename())
			house.free()
	print("ALL PASS" if fails == 0 else "FAIL")
	quit(1 if fails else 0)


func _check(house: Node3D, data: Dictionary, tag: String) -> void:
	var floors := house.find_children("Floor*", "MeshInstance3D", false, false)
	var floor_rects: int = data.rooms.reduce(func(n, r): return n + r.rects.size(), 0) + data.doors.reduce(func(n, d): return n + d.rects.size(), 0)
	var tiled_rects: int = data.rooms.filter(func(r): return r.type in house.TILED).reduce(func(n, r): return n + r.rects.size(), 0)
	var laminate := floors.filter(func(f): return f.material_override.albedo_texture != null and f.material_override.albedo_texture.resource_path.contains("laminate_floor_02"))
	var tiles := floors.filter(func(f): return f.material_override.albedo_texture == null and f.material_override.albedo_color == house.TILE)
	check(floors.size() == floor_rects and laminate.size() == floor_rects - tiled_rects and tiles.size() == tiled_rects, "%s: living rooms, bedrooms and halls have laminate, the bathroom and balcony have tiles (%d laminate, %d tiles, %d floors)" % [tag, laminate.size(), tiles.size(), floor_rects])
	var walls := house.find_children("Wall*", "MeshInstance3D", false, false)
	check(walls.size() == data.walls.size() and walls.all(func(w): return w.material_override.albedo_texture.resource_path.contains("beige_wall_001")), "%s: every wall piece is built in beige plaster (%d of %d)" % [tag, walls.size(), data.walls.size()])
	var windows := house.find_children("Window*", "Node3D", false, false)
	check(windows.size() == data.windows.reduce(func(n, w): return n + w.rects.size(), 0), "%s: every window has a sill, a header and glass" % tag)
	var pieces := house.find_children("Piece*", "Node3D", false, false)
	check(pieces.size() == data.furniture.size(), "%s: one piece per furniture entry (%d of %d)" % [tag, pieces.size(), data.furniture.size()])
	var worst_fit := 0.0
	var worst_float := 0.0
	var stretched := []
	for i in mini(pieces.size(), data.furniture.size()):
		var p: Dictionary = data.furniture[i]
		var box := _world_aabb(pieces[i])
		var r: Array = p.rect
		var outside := maxf(maxf(r[0] - box.position.x, box.end.x - r[2]), maxf(r[1] + box.end.z, -box.position.z - r[3]))
		var gap := maxf(maxf(box.position.x - r[0], r[2] - box.end.x), maxf(-box.end.z - r[1], r[3] + box.position.z))
		worst_fit = maxf(worst_fit, maxf(outside * 20.0, gap))
		if not p.get("mounted", false):
			worst_float = maxf(worst_float, absf(box.position.y - p.lift))
		if p.model != "":
			var s: Vector3 = pieces[i].get_child(0).global_transform.basis.get_scale()
			if absf(s.x - s.y) > 1e-4 or absf(s.y - s.z) > 1e-4 or absf(s.x - p.scale) > 1e-3:
				stretched.append(p.type)
	check(worst_fit <= 0.05, "%s: every piece sits inside its spot and fills it to within 5 cm (worst %.3f, outside counts 20x)" % [tag, worst_fit])
	check(stretched.is_empty(), "%s: no model is stretched, every scale is even on x, y and z (%s)" % [tag, ", ".join(stretched)])
	check(worst_float <= 0.01, "%s: nothing on the floor floats or sinks more than 1 cm (worst %.4f m)" % [tag, worst_float])
	var lamps := house.find_children("Lamp*", "Node3D", false, false)
	var lamp_decor: Array = data.decor.filter(func(d): return d.type == "lamp")
	check(lamps.size() == lamp_decor.size(), "%s: a lamp on every side table (%d of %d)" % [tag, lamps.size(), lamp_decor.size()])
	var lamp_float := 0.0
	for i in mini(lamps.size(), lamp_decor.size()):
		lamp_float = maxf(lamp_float, absf(_world_aabb(lamps[i]).position.y - _world_aabb(pieces[lamp_decor[i].on]).end.y))
	check(lamp_float <= 0.01, "%s: each lamp stands on its table top, not floating (worst %.4f m)" % [tag, lamp_float])
	var glows := house.find_children("LampLight*", "OmniLight3D", true, false)
	check(glows.size() == lamp_decor.size() and glows.all(func(l): return l.light_color.r > l.light_color.g and l.light_color.g > l.light_color.b and l.light_energy <= 1.5), "%s: every lamp glows warm and dim" % tag)
	var sun: DirectionalLight3D = house.get_node_or_null("Sun")
	check(sun != null and sun.light_energy <= 0.6 and sun.light_color.r > sun.light_color.b, "%s: the sun is warm and low" % tag)
	var env: WorldEnvironment = house.get_node_or_null("Mood")
	check(env != null and env.environment.ambient_light_energy <= 0.5, "%s: the room light is dim" % tag)
	var rug := house.get_node_or_null("Rug")
	check(rug != null and absf(_world_aabb(rug).position.y) <= 0.01, "%s: the rug lies on the floor" % tag)
	var people := house.find_children("*", "Node3D", true, false).filter(func(n): return n is Person)
	check(people.size() == data.people.size() and people.size() == 2, "%s: two people are home (%d)" % [tag, people.size()])
	var wall_boxes := walls.map(func(w): return _world_aabb(w))
	for i in mini(people.size(), data.people.size()):
		var want: Dictionary = data.people[i]
		var person: Person = people[i]
		check(person.mood == want.mood and person.look == want.look, "%s: person %d is look %s and %s, as the house records" % [tag, i, want.look, want.mood])
		var body := _world_aabb(person)
		check(absf(body.position.y) <= 0.02 and body.size.y > 1.4, "%s: person %d stands on the floor (%.3f)" % [tag, i, body.position.y])
		check(not wall_boxes.any(func(b): return b.intersects(body)) and not pieces.any(func(p): return _world_aabb(p).intersects(body)), "%s: person %d is not in a wall or furniture" % [tag, i])
	var pad: Node3D = house.get_node_or_null("Charger")
	check(pad != null and Vector2(pad.position.x, -pad.position.z).distance_to(Vector2(data.nest[0], data.nest[1])) < 0.01, "%s: Belfy's charger sits on the nest" % tag)


func _world_aabb(node: Node) -> AABB:
	var box := AABB()
	var first := true
	for mesh in ([node] if node is MeshInstance3D else []) + node.find_children("*", "MeshInstance3D", true, false):
		if mesh.mesh == null:
			continue
		var part: AABB = mesh.global_transform * mesh.get_aabb()
		box = part if first else box.merge(part)
		first = false
	return box
