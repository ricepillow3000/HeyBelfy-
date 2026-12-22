extends SceneTree
# One gallery picture of a real home: the happy person at home, the quiet one in their room, or the whole flat from above.
# Run: godot --path sim/godot --resolution 1920x1080 --fixed-fps 10 --quit-after 20 --write-movie OUT.png -s res://gallery.gd -- --house=res://fixtures/real_site85_10aa8e7b.json --view=living

const HOVER := 1.1
const OFF_WALL := 0.6
const EYE := 1.7
const CHEST := 1.3
const STEP := 0.25
const ROOM_EDGE := 0.45
const CLOSEST := 1.3
const FURTHEST := 4.2
const IN_FRONT := 0.4
const IN_VIEW := 0.6
const FRAME := 1.3
const ASPECT := 16.0 / 9.0
const CUT := 1.2
const ABOVE_CUT := ["Header", "Door", "Head", "Glass", "Curtain"]
const CREDIT := "Floor plan: Swiss Dwellings v3.0.0 by Archilyse AG, CC BY 4.0. Furniture and textures: Poly Haven, CC0."


func _init() -> void:
	var args := {}
	for a in OS.get_cmdline_user_args():
		var kv: PackedStringArray = a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else ""
	var h: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args.get("house", "res://fixtures/real_site85_10aa8e7b.json")))
	var house: Node3D = load("res://real_house.gd").new()
	house.name = "House"
	root.add_child(house)
	house.build_real(h)
	var belfy: Node3D = load("res://models/belfy.glb").instantiate()
	belfy.name = "Belfy"
	var living_mid := _middle(h.rooms.filter(func(r): return r.type == "LIVING_ROOM")[0].rects)
	var nest := Vector2(h.nest[0], h.nest[1])
	var hover := nest + (living_mid - nest).normalized() * OFF_WALL
	belfy.position = Vector3(hover.x, HOVER, -hover.y)
	root.add_child(belfy)
	var cam := Camera3D.new()
	root.add_child(cam)
	var view: String = args.get("view", "overview")
	if view == "overview":
		_cut_away(house)
		_dollhouse(cam, h)
	else:
		_portrait(cam, h, "happy" if view == "living" else "sad")
	cam.current = true
	var hud := CanvasLayer.new()
	root.add_child(hud)
	var label := Label.new()
	label.text = CREDIT
	label.add_theme_font_size_override("font_size", 16)
	label.add_theme_color_override("font_color", Color(1, 1, 1, 0.85))
	label.position = Vector2(14, 8)
	hud.add_child(label)


func _portrait(cam: Camera3D, h: Dictionary, mood: String) -> void:
	var who: Dictionary = h.people.filter(func(p): return p.mood == mood)[0]
	var rects: Array = h.rooms[who.room].rects
	var at := Vector2(who.at[0], who.at[1])
	var face := Vector2(sin(who.turn), -cos(who.turn))
	var eye := _best_eye(h, rects, at, face, CLOSEST, IN_FRONT)
	if eye == Vector2.ZERO:
		eye = _best_eye(h, rects, at, face, 0.8, -1.0)
	var away := eye.distance_to(at)
	cam.fov = clampf(rad_to_deg(2 * atan(FRAME / away)), 38.0, 68.0)
	cam.look_at_from_position(Vector3(eye.x, EYE, -eye.y), Vector3(at.x, CHEST, -at.y))


func _best_eye(h: Dictionary, rects: Array, at: Vector2, face: Vector2, closest: float, in_front: float) -> Vector2:
	var best := Vector2.ZERO
	var top := 0.0
	for r in rects:
		for i in int((r[2] - r[0]) / STEP):
			for j in int((r[3] - r[1]) / STEP):
				var spot := Vector2(r[0], r[1]) + Vector2(i + 0.5, j + 0.5) * STEP
				var away := spot.distance_to(at)
				if away < closest or away > FURTHEST:
					continue
				if (spot - at).normalized().dot(face) < in_front:
					continue
				if not _clear(rects, spot) or h.furniture.any(func(p): return _near(p.rect, spot)):
					continue
				var score := _behind(h, spot, at) + away / 10.0
				if score > top:
					top = score
					best = spot
	return best


func _behind(h: Dictionary, spot: Vector2, at: Vector2) -> float:
	var aim := (at - spot).normalized()
	var seen := 0.0
	for p in h.furniture:
		var v: Vector2 = _middle([p.rect]) - spot
		if v.length() > at.distance_to(spot) * 0.7 and v.normalized().dot(aim) > IN_VIEW:
			seen += 1.0
	return seen


func _cut_away(house: Node3D) -> void:
	for wall in house.find_children("Wall*", "MeshInstance3D", false, false):
		var tall: float = wall.mesh.size.y
		if tall > CUT:
			wall.scale.y = CUT / tall
			wall.position.y = CUT / 2
	for node in house.find_children("*", "Node3D", true, false):
		if ABOVE_CUT.any(func(n): return node.name.begins_with(n)) or node.name.ends_with("_art"):
			node.visible = false


func _dollhouse(cam: Camera3D, h: Dictionary) -> void:
	var size := Vector2(h.size[0], h.size[1])
	var middle := Vector3(size.x / 2, h.ceiling * 0.4, -size.y / 2)
	var reach := Vector3(size.x, h.ceiling, size.y).length()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.far = reach * 4
	cam.look_at_from_position(middle + Vector3(0.52, 0.68, 0.52).normalized() * reach * 1.5, middle, Vector3.UP)
	var wide := 0.0
	var high := 0.0
	for x in [0.0, size.x]:
		for y in [0.0, h.ceiling]:
			for z in [0.0, -size.y]:
				var corner := cam.to_local(Vector3(x, y, z))
				wide = maxf(wide, absf(corner.x))
				high = maxf(high, absf(corner.y))
	cam.size = 2 * maxf(high, wide / ASPECT) * 0.96


func _clear(rects: Array, p: Vector2) -> bool:
	for step in [Vector2.ZERO, Vector2(ROOM_EDGE, 0), Vector2(-ROOM_EDGE, 0), Vector2(0, ROOM_EDGE), Vector2(0, -ROOM_EDGE)]:
		if not rects.any(func(r): return _near(r, p + step, 0.0)):
			return false
	return true


func _near(r: Array, p: Vector2, grow := 0.3) -> bool:
	return p.x >= r[0] - grow and p.x <= r[2] + grow and p.y >= r[1] - grow and p.y <= r[3] + grow


func _middle(rects: Array) -> Vector2:
	var total := 0.0
	var sum := Vector2.ZERO
	for r in rects:
		var a: float = (r[2] - r[0]) * (r[3] - r[1])
		sum += Vector2(r[0] + r[2], r[1] + r[3]) / 2 * a
		total += a
	return sum / total
