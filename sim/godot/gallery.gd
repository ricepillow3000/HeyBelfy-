extends SceneTree
# One gallery picture of a real home: a top view or a view into the living room.
# Run: godot --path sim/godot --resolution 1600x1000 --fixed-fps 10 --quit-after 20 --write-movie OUT.png -s res://gallery.gd -- --house=res://fixtures/real_site85_10aa8e7b.json --view=top

const HOVER := 1.1
const OFF_WALL := 0.6
const LOOK_BACK := 2.6
const FACE := {"N": Vector2(0, -1), "S": Vector2(0, 1), "E": Vector2(-1, 0), "W": Vector2(1, 0)}
const LOOK_UP := 4.2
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
	var size := Vector2(h.size[0], h.size[1])
	if args.get("view", "top") == "top":
		cam.projection = Camera3D.PROJECTION_ORTHOGONAL
		cam.size = maxf(size.y, size.x * 0.625) * 1.04
		cam.look_at_from_position(Vector3(size.x / 2, 20.0, -size.y / 2), Vector3(size.x / 2, 0, -size.y / 2), Vector3(0, 0, -1))
	else:
		var sofa: Dictionary = h.furniture.filter(func(p): return p.type == "sofa")[0]
		var target: Vector2 = _middle([sofa.rect]) + FACE[sofa.wall] * 1.0
		var eye: Vector2 = target + FACE[sofa.wall] * LOOK_BACK
		cam.fov = 55.0
		cam.look_at_from_position(Vector3(eye.x, LOOK_UP, -eye.y), Vector3(target.x, 0.3, -target.y))
	cam.current = true
	var hud := CanvasLayer.new()
	root.add_child(hud)
	var label := Label.new()
	label.text = CREDIT
	label.add_theme_font_size_override("font_size", 16)
	label.add_theme_color_override("font_color", Color(1, 1, 1, 0.85))
	label.position = Vector2(14, 8)
	hud.add_child(label)


func _middle(rects: Array) -> Vector2:
	var total := 0.0
	var sum := Vector2.ZERO
	for r in rects:
		var a: float = (r[2] - r[0]) * (r[3] - r[1])
		sum += Vector2(r[0] + r[2], r[1] + r[3]) / 2 * a
		total += a
	return sum / total
