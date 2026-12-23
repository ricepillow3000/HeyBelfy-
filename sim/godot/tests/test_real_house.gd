extends SceneTree
# Every imported real home (res://fixtures/real_*.json from sim/python/real_home.py) builds in Godot at 1:1 with nothing stretched, floating or in a wall.
# Run: godot --headless --path sim/godot -s res://tests/test_real_house.gd   (prints ALL PASS or FAIL, exit code 1 on FAIL)

var fails := 0


func check(ok: bool, what: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _init() -> void:
	OS.add_logger(preload("res://tests/crash_watch.gd").new(self))
	_run()


func _run() -> void:
	var found := Array(DirAccess.get_files_at("res://fixtures")).filter(func(f): return f.begins_with("real_") and f.ends_with(".json"))
	check(found.size() >= 2, "there are at least two real homes to build (%d)" % found.size())
	var script = load("res://real_house.gd") if ResourceLoader.exists("res://real_house.gd") else null
	check(script is GDScript, "res://real_house.gd is there")
	if script is GDScript:
		for f in found:
			var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/" + f))
			if not data.decor.any(func(d): return d.type == "floor_lamp"):
				var spot: Array = data.rooms[data.people[0].room].rects[0]
				data.decor.append({"type": "floor_lamp", "rect": [spot[0] + 0.3, spot[1] + 0.3, spot[0] + 0.6, spot[1] + 0.6], "room": data.people[0].room, "height": 1.6})
			var house: Node3D = script.new()
			root.add_child(house)
			house.build_real(data)
			await process_frame
			_check(house, data, f.get_basename())
			house._real_piece(999, {"type": "shower", "model": "", "rect": [0.0, 0.0, 1.524, 0.914], "wall": "S", "height": 1.956, "lift": 0.0, "scale": 1.0})
			check(house.get_node("Piece999_shower").get_node_or_null("Body") == null, "%s: a piece uses the furniture model with its name, a plain box only until there is one" % f.get_basename())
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
	var door_rects: Array = data.doors.reduce(func(a, d): return a + d.rects, [])
	var leaves := house.find_children("Door*", "Node3D", false, false)
	check(leaves.size() == door_rects.size(), "%s: every doorway has a door leaf (%d of %d)" % [tag, leaves.size(), door_rects.size()])
	var door_out := 0.0
	var door_float := 0.0
	for i in mini(leaves.size(), door_rects.size()):
		var c := _clear_box(door_rects[i], house.DOOR_CLEAR)
		var box := _world_aabb(leaves[i])
		door_out = maxf(door_out, maxf(maxf(c[0] - box.position.x, box.end.x - c[2]), maxf(c[1] + box.end.z, -box.position.z - c[3])))
		door_float = maxf(door_float, absf(box.position.y))
	check(door_out <= 0.01, "%s: every door leaf swings inside its own clear box (worst %.3f m out)" % [tag, door_out])
	check(door_float <= 0.02, "%s: every door leaf reaches the floor (worst %.3f m)" % [tag, door_float])
	var curtain_bad := 0
	var win_rects: Array = data.windows.reduce(func(a, w): return a + w.rects, [])
	for i in mini(windows.size(), win_rects.size()):
		var r: Array = win_rects[i]
		var want := 2 if maxf(r[2] - r[0], r[3] - r[1]) >= house.CURTAIN_MIN else 0
		var panels := windows[i].find_children("Curtain*", "MeshInstance3D", true, false)
		if panels.size() != want:
			curtain_bad += 1
			continue
		for c in panels:
			var box := _world_aabb(c)
			if not _in_rooms(data, Vector2(box.get_center().x, -box.get_center().z)) or box.position.y > 0.3 or box.end.y < data.ceiling - 0.4:
				curtain_bad += 1
	check(curtain_bad == 0, "%s: every window has two cloth panels hanging inside the room (%d wrong)" % [tag, curtain_bad])
	var mood: WorldEnvironment = house.get_node_or_null("Mood")
	var sky = mood.environment.sky.sky_material if mood != null and mood.environment.sky != null else null
	check(mood != null and mood.environment.background_mode == Environment.BG_SKY and sky is ProceduralSkyMaterial and sky.sky_horizon_color.r > sky.sky_horizon_color.b and sky.sky_top_color.b > sky.sky_top_color.r, "%s: the sky is dusk, violet above and warm at the horizon" % tag)
	var stands := house.find_children("FloorLamp*", "Node3D", false, false)
	var floor_lamps: Array = data.decor.filter(func(d): return d.type == "floor_lamp")
	check(stands.size() == floor_lamps.size(), "%s: one floor lamp per floor lamp spot (%d of %d)" % [tag, stands.size(), floor_lamps.size()])
	var stand_off := 0.0
	for i in mini(stands.size(), floor_lamps.size()):
		var box := _world_aabb(stands[i])
		stand_off = maxf(stand_off, maxf(absf(box.position.y), absf(box.end.y - floor_lamps[i].height)))
	check(stand_off <= 0.1, "%s: every floor lamp stands on the floor at its full height (worst %.3f m)" % [tag, stand_off])
	var shine := house.find_children("FloorLight*", "OmniLight3D", true, false)
	check(shine.size() == floor_lamps.size() and shine.all(func(l): return l.light_color.r > l.light_color.g and l.light_color.g > l.light_color.b and l.light_energy <= 1.5), "%s: every floor lamp glows warm and dim" % tag)
	var pieces := house.find_children("Piece*", "Node3D", false, false)
	var dull := []
	for i in mini(pieces.size(), data.furniture.size()):
		var p: Dictionary = data.furniture[i]
		if not (p.get("plan", false) and p.type in house.CERAMIC):
			continue
		for m in pieces[i].find_children("*", "MeshInstance3D", true, false):
			var mat = m.material_override
			if not (mat is StandardMaterial3D) or minf(minf(mat.albedo_color.r, mat.albedo_color.g), mat.albedo_color.b) < 0.85 or mat.roughness > 0.25:
				dull.append(p.type)
	check(dull.is_empty(), "%s: the plan's toilet, bathtub and sink are glossy white china (%s)" % [tag, ", ".join(dull)])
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
	var murky := 0
	for mesh in house.find_children("Piece*", "Node3D", false, false).reduce(func(a, p): return a + p.find_children("*", "MeshInstance3D", true, false), []):
		for s in mesh.mesh.get_surface_count():
			var m: Material = mesh.mesh.surface_get_material(s)
			if m != null and m.resource_name.contains("glass"):
				var shown: Material = mesh.get_surface_override_material(s)
				if not (shown is StandardMaterial3D and shown.albedo_color.a <= 0.2):
					murky += 1
	check(murky == 0, "%s: glass in picture frames is clear, not dark (%d murky)" % [tag, murky])
	var tops: Array = data.decor.filter(func(d): return d.has("on") and d.type != "lamp")
	var top_float := 0.0
	var top_missing := 0
	for d in tops:
		var node := house.get_node_or_null("Top%d_%s" % [d.on, d.type])
		if node == null:
			top_missing += 1
			continue
		top_float = maxf(top_float, absf(_world_aabb(node).position.y - _world_aabb(pieces[d.on]).end.y))
	check(top_missing == 0 and top_float <= 0.01, "%s: every tv and book set sits on its stand's top (%d missing, worst %.4f m)" % [tag, top_missing, top_float])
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


func _clear_box(r: Array, clear: float) -> Array:
	if r[2] - r[0] >= r[3] - r[1]:
		return [r[0], r[1] - clear, r[2], r[3] + clear]
	return [r[0] - clear, r[1], r[2] + clear, r[3]]


func _in_rooms(data: Dictionary, p: Vector2) -> bool:
	return data.rooms.any(func(room): return room.rects.any(func(r): return p.x >= r[0] and p.x <= r[2] and p.y >= r[1] and p.y <= r[3]))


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
