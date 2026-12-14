@tool
extends Node3D

const KIT := "res://assets/kenney_furniture_kit/"
const FURNITURE := [["sideTableDrawers", 0.62], ["cabinetBedDrawerTable", 0.48], ["cardboardBoxOpen", 0.36]]
const WALL_HEIGHT := 1.6
const WALL := 0.1
const SILL := 0.6
const WINDOW_TOP := 1.35
const CURTAIN_BOTTOM := 0.5
const CREAM := Color(1.0, 0.95, 0.88)
const TRIM := Color(0.6, 0.57, 0.52)
const RUG_DARKEN := 0.35
const FURNITURE_DARKEN := 0.3
const SHADE := Color(0.5, 0.41, 0.3)
const SHADE_GLOW := Color(1.0, 0.78, 0.5)
const SHADE_GLOW_ENERGY := 0.35
const INWARD := {"N": Vector2(0, -1), "S": Vector2(0, 1), "E": Vector2(-1, 0), "W": Vector2(1, 0)}
const HEIGHTS := {"bed": 0.9, "nightstand": 0.55, "desk": 0.75, "chair": 0.95, "bookshelf": 2.02, "dresser": 0.78, "pc_tower": 0.47, "figure_shelf": 2.02}
const WOOD := Color(0.62, 0.45, 0.3)
const PALE_WOOD := Color(0.8, 0.7, 0.55)
const DARK := Color(0.16, 0.16, 0.19)
const LINEN := Color(0.86, 0.84, 0.78)
const BLANKET := Color(0.35, 0.5, 0.62)
const RUG := Color(0.55, 0.32, 0.34)
const RUG_CENTER := Color(0.72, 0.52, 0.46)
const SCREEN := Color(0.2, 0.45, 0.7)
const BRIGHTS := [Color(0.8, 0.3, 0.3), Color(0.3, 0.55, 0.75), Color(0.9, 0.75, 0.3), Color(0.4, 0.65, 0.4), Color(0.6, 0.4, 0.7), Color(0.9, 0.55, 0.3)]
const SHELF_COUNT := 5
const BOARD := 0.025
const TOP_BOARD := 0.03
const POSTER := Vector2(0.45, 0.6)
const POSTER_HEIGHT := 1.1


func build(room: Vector2, boxes: Array, home := {}) -> void:
	for old in get_children():
		old.free()
	var wood := _textured("polyhaven_wood_floor/wood_floor", Color(0.88, 0.8, 0.72), 1.5)
	wood.ao_enabled = true
	wood.ao_texture = load("res://assets/polyhaven_wood_floor/wood_floor_arm_1k.jpg")
	_box("WoodFloor", Vector3(room.x, 0.1, room.y), Vector3(room.x / 2, -0.05, -room.y / 2), wood)
	var paint := _textured("polyhaven_painted_plaster_wall/painted_plaster_wall", CREAM, 2.0)
	var win_w := minf(1.6, room.x - 1.0)
	var win_x := room.x / 2 - win_w / 2
	var z_north := -room.y - WALL / 2
	_box("WallNorthL", Vector3(win_x + WALL, WALL_HEIGHT, WALL), Vector3((win_x - WALL) / 2, WALL_HEIGHT / 2, z_north), paint)
	_box("WallNorthR", Vector3(room.x - win_x - win_w + WALL, WALL_HEIGHT, WALL), Vector3((room.x + win_x + win_w + WALL) / 2, WALL_HEIGHT / 2, z_north), paint)
	_box("WallNorthLow", Vector3(win_w, SILL, WALL), Vector3(room.x / 2, SILL / 2, z_north), paint)
	_box("WallNorthHigh", Vector3(win_w, WALL_HEIGHT - WINDOW_TOP, WALL), Vector3(room.x / 2, (WALL_HEIGHT + WINDOW_TOP) / 2, z_north), paint)
	_box("WallWest", Vector3(WALL, WALL_HEIGHT, room.y), Vector3(-WALL / 2, WALL_HEIGHT / 2, -room.y / 2), paint)
	_box("WallEast", Vector3(WALL, WALL_HEIGHT, room.y), Vector3(room.x + WALL / 2, WALL_HEIGHT / 2, -room.y / 2), paint)
	_box("WallSouthLow", Vector3(room.x + 2 * WALL, 0.4, WALL), Vector3(room.x / 2, 0.2, WALL / 2), paint)
	var sun_blocker := _box("Ceiling", Vector3(room.x + 2 * WALL, 0.05, room.y + 2 * WALL), Vector3(room.x / 2, WALL_HEIGHT, -room.y / 2), paint)
	sun_blocker.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	_window(room, win_x, win_w)
	if home.is_empty():
		var rug := _model("rugRounded", Vector3(1.7, 0.01, 1.15), Vector3(room.x / 2, 0.002, -room.y / 2))
		rug.name = "Rug"
		_darken(rug, RUG_DARKEN)
		for i in boxes.size():
			_furniture(i, boxes[i])
	else:
		_home(home, paint)
	var sun := DirectionalLight3D.new()
	sun.name = "Daylight"
	sun.basis = Basis.looking_at(Vector3(0.15, -0.55, 0.8))
	sun.light_color = Color(1.0, 0.95, 0.86)
	sun.shadow_enabled = true
	sun.light_energy = 0.75
	sun.shadow_blur = 3.0
	add_child(sun)


func _window(room: Vector2, x: float, w: float) -> void:
	var win := Node3D.new()
	win.name = "Window"
	add_child(win)
	var z := -room.y - WALL / 2
	var h := WINDOW_TOP - SILL
	var trim := _plain(TRIM)
	for bar in [[Vector3(w + 0.1, 0.06, 0.14), Vector3(room.x / 2, SILL - 0.01, z + 0.03)], [Vector3(w + 0.1, 0.05, 0.12), Vector3(room.x / 2, WINDOW_TOP, z)], [Vector3(0.05, h, 0.12), Vector3(x, SILL + h / 2, z)], [Vector3(0.05, h, 0.12), Vector3(x + w, SILL + h / 2, z)], [Vector3(0.035, h, 0.05), Vector3(room.x / 2, SILL + h / 2, z)], [Vector3(w, 0.035, 0.05), Vector3(room.x / 2, SILL + h * 0.55, z)]]:
		_box("Frame", bar[0], bar[1], trim, win)
	var sky := StandardMaterial3D.new()
	sky.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	sky.albedo_color = Color(0.78, 0.9, 1.0)
	_box("Outside", Vector3(w + 0.3, h + 0.3, 0.02), Vector3(room.x / 2, SILL + h / 2, z - 0.2), sky, win).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var gingham := _textured("polyhaven_fabric_pattern_07/fabric_pattern_07", Color.WHITE, 0.6, "col_1")
	var curtain_h := WINDOW_TOP + 0.12 - CURTAIN_BOTTOM
	for side in [["CurtainL", x - 0.1], ["CurtainR", x + w + 0.1]]:
		_box(side[0], Vector3(0.36, curtain_h, 0.03), Vector3(side[1], CURTAIN_BOTTOM + curtain_h / 2, -room.y + 0.03), gingham, win)


func _furniture(i: int, b: Array) -> void:
	var pick: Array = FURNITURE[i % FURNITURE.size()]
	var piece := Node3D.new()
	piece.name = "Furniture%d" % i
	piece.position = Vector3(b[0], 0, -b[3])
	add_child(piece)
	var size := Vector3(b[2] - b[0], pick[1], b[3] - b[1])
	_fit(load(KIT + pick[0] + ".glb").instantiate(), size, piece)
	_darken(piece, FURNITURE_DARKEN)
	if pick[0] != "cabinetBedDrawerTable":
		return
	_lamp(piece, Vector3(size.x / 2, pick[1], size.z / 2))


func _lamp(parent: Node, top: Vector3) -> void:
	var lamp := _model("lampRoundTable", Vector3(0.22, 0.4, 0.22), top, parent)
	lamp.name = "Lamp"
	_light_up(lamp)
	var glow := OmniLight3D.new()
	glow.name = "LampLight"
	glow.position = top + Vector3(0, 0.3, 0)
	glow.light_color = Color(1.0, 0.72, 0.45)
	glow.light_energy = 1.6
	glow.omni_range = 3.0
	glow.shadow_enabled = true
	parent.add_child(glow)


func _model(model: String, size: Vector3, base: Vector3, parent: Node = self) -> Node3D:
	var holder := Node3D.new()
	holder.position = base - Vector3(size.x / 2, 0, size.z / 2)
	parent.add_child(holder)
	_fit(load(KIT + model + ".glb").instantiate(), size, holder)
	return holder


func _darken(node: Node3D, amount: float) -> void:
	for mesh in node.find_children("*", "MeshInstance3D", true, false):
		for i in mesh.mesh.get_surface_count():
			var mat: StandardMaterial3D = mesh.get_active_material(i).duplicate()
			mat.albedo_color = mat.albedo_color.darkened(amount)
			mesh.set_surface_override_material(i, mat)


func _light_up(node: Node3D) -> void:
	for mesh in node.find_children("*", "MeshInstance3D", true, false):
		for i in mesh.mesh.get_surface_count():
			var mat: StandardMaterial3D = mesh.get_active_material(i).duplicate()
			mat.albedo_color = SHADE
			mat.emission_enabled = true
			mat.emission = SHADE_GLOW
			mat.emission_energy_multiplier = SHADE_GLOW_ENERGY
			mesh.set_surface_override_material(i, mat)


func _fit(model: Node3D, size: Vector3, holder: Node3D) -> void:
	var box := _bounds(model, Transform3D.IDENTITY)
	var s := size / box.size
	model.transform = Transform3D(Basis.from_scale(s), -box.position * s)
	holder.add_child(model)


func _bounds(node: Node, xf: Transform3D) -> AABB:
	var box := AABB()
	if node is MeshInstance3D:
		box = xf * node.get_aabb()
	for child in node.get_children():
		if child is Node3D:
			var part := _bounds(child, xf * child.transform)
			if part.size != Vector3.ZERO:
				box = part if box.size == Vector3.ZERO else box.merge(part)
	return box


func _box(name_: String, size: Vector3, center: Vector3, mat: Material, parent: Node = self) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	return _shape(name_, mesh, center, mat, parent)


func _shape(name_: String, mesh: Mesh, center: Vector3, mat: Material, parent: Node) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.name = name_
	node.mesh = mesh
	node.material_override = mat
	node.position = center
	parent.add_child(node)
	return node


func _textured(path: String, tint: Color, tile_meters: float, color_map := "diff") -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = tint
	mat.albedo_texture = load("res://assets/%s_%s_1k.jpg" % [path, color_map])
	mat.normal_enabled = true
	mat.normal_texture = load("res://assets/%s_nor_gl_1k.jpg" % path)
	mat.roughness = 0.8
	mat.uv1_triplanar = true
	mat.uv1_world_triplanar = true
	mat.uv1_scale = Vector3.ONE / tile_meters
	return mat


func _plain(color: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = 0.7
	return mat


func _home(home: Dictionary, paint: Material) -> void:
	for i in home.walls.size():
		var w: Array = home.walls[i]
		_box("InnerWall%d" % i, Vector3(w[2] - w[0], WALL_HEIGHT, w[3] - w[1]), Vector3((w[0] + w[2]) / 2, WALL_HEIGHT / 2, -(w[1] + w[3]) / 2), paint)
	for i in home.furniture.size():
		_piece(i, home.furniture[i])
	for i in home.decor.size():
		_item(i, home.decor[i], home.furniture)


func _local_size(f: Dictionary) -> Vector3:
	var r: Array = f.rect
	var size := Vector3(r[2] - r[0], HEIGHTS[f.type], r[3] - r[1])
	return Vector3(size.z, size.y, size.x) if INWARD[f.wall].x != 0.0 else size


func _faced(node: Node3D, f: Dictionary) -> void:
	var r: Array = f.rect
	var inward: Vector2 = INWARD[f.wall]
	node.position = Vector3((r[0] + r[2]) / 2, 0, -(r[1] + r[3]) / 2)
	node.rotation.y = atan2(inward.x, -inward.y)


func _piece(i: int, f: Dictionary) -> void:
	var piece := Node3D.new()
	piece.name = "Piece%d" % i
	_faced(piece, f)
	add_child(piece)
	var s := _local_size(f)
	match f.type:
		"bed":
			_bed(piece, s)
		"nightstand":
			_nightstand(piece, s)
		"desk":
			_desk(piece, s)
		"chair":
			_chair(piece, s)
		"bookshelf":
			_shelf(piece, s, WOOD.lightened(0.1))
		"figure_shelf":
			_shelf(piece, s, DARK.lightened(0.25))
		"dresser":
			_dresser(piece, s)
		"pc_tower":
			_pc_tower(piece, s)


func _part(parent: Node, size: Vector3, center: Vector3, color: Color, glow := 0.0) -> void:
	var mat := _plain(color)
	if glow > 0.0:
		mat.emission_enabled = true
		mat.emission = color
		mat.emission_energy_multiplier = glow
	_box("Part", size, center, mat, parent)


func _bed(p: Node3D, s: Vector3) -> void:
	_part(p, Vector3(s.x, 0.28, s.z), Vector3(0, 0.14, 0), WOOD)
	_part(p, Vector3(s.x - 0.06, 0.17, s.z - 0.08), Vector3(0, 0.365, 0), LINEN)
	var blanket := s.z * 0.55
	_part(p, Vector3(s.x - 0.04, 0.03, blanket), Vector3(0, 0.465, s.z / 2 - 0.02 - blanket / 2), BLANKET)
	_part(p, Vector3(s.x * 0.7, 0.1, 0.35), Vector3(0, 0.5, 0.32 - s.z / 2), LINEN)
	_part(p, Vector3(s.x, 0.9, 0.06), Vector3(0, 0.45, 0.03 - s.z / 2), WOOD.darkened(0.2))


func _nightstand(p: Node3D, s: Vector3) -> void:
	_part(p, Vector3(s.x - 0.02, s.y - 0.03, s.z - 0.02), Vector3(0, (s.y - 0.03) / 2, 0), WOOD)
	_part(p, Vector3(s.x, 0.03, s.z), Vector3(0, s.y - 0.015, 0), PALE_WOOD)
	_part(p, Vector3(s.x - 0.1, 0.16, 0.01), Vector3(0, s.y * 0.6, s.z / 2 - 0.005), WOOD.darkened(0.25))


func _desk(p: Node3D, s: Vector3) -> void:
	_part(p, Vector3(s.x, 0.04, s.z), Vector3(0, s.y - 0.02, 0), PALE_WOOD)
	for sx in [-1, 1]:
		for sz in [-1, 1]:
			_part(p, Vector3(0.04, s.y - 0.04, 0.04), Vector3(sx * (s.x / 2 - 0.02), (s.y - 0.04) / 2, sz * (s.z / 2 - 0.02)), WOOD)
	_part(p, Vector3(s.x - 0.1, 0.3, 0.02), Vector3(0, s.y - 0.19, 0.03 - s.z / 2), WOOD)


func _chair(p: Node3D, s: Vector3) -> void:
	_part(p, Vector3(s.x, 0.04, 0.06), Vector3(0, 0.02, 0), DARK)
	_part(p, Vector3(0.06, 0.04, s.z), Vector3(0, 0.02, 0), DARK)
	_part(p, Vector3(0.05, 0.38, 0.05), Vector3(0, 0.23, 0), DARK)
	_part(p, Vector3(s.x * 0.7, 0.08, s.z * 0.7), Vector3(0, 0.46, 0), SCREEN.darkened(0.3))
	_part(p, Vector3(s.x * 0.7, s.y - 0.5, 0.06), Vector3(0, 0.5 + (s.y - 0.5) / 2, s.z * 0.35 - 0.03), SCREEN.darkened(0.3))


func _shelf_gap(height: float) -> float:
	return (height - TOP_BOARD) / SHELF_COUNT


func _shelf(p: Node3D, s: Vector3, color: Color) -> void:
	for side in [-1, 1]:
		_part(p, Vector3(0.03, s.y, s.z), Vector3(side * (s.x / 2 - 0.015), s.y / 2, 0), color)
	_part(p, Vector3(s.x, s.y, 0.01), Vector3(0, s.y / 2, 0.005 - s.z / 2), color.darkened(0.15))
	_part(p, Vector3(s.x, TOP_BOARD, s.z), Vector3(0, s.y - TOP_BOARD / 2, 0), color)
	for k in SHELF_COUNT:
		_part(p, Vector3(s.x - 0.06, BOARD, s.z - 0.01), Vector3(0, k * _shelf_gap(s.y) + BOARD / 2, 0.005), color)


func _dresser(p: Node3D, s: Vector3) -> void:
	_part(p, Vector3(s.x - 0.02, s.y - 0.03, s.z - 0.02), Vector3(0, (s.y - 0.03) / 2, 0), WOOD)
	_part(p, Vector3(s.x, 0.03, s.z), Vector3(0, s.y - 0.015, 0), PALE_WOOD)
	for row in [0.35, 0.65]:
		_part(p, Vector3(s.x - 0.1, 0.012, 0.01), Vector3(0, s.y * row, s.z / 2 - 0.005), WOOD.darkened(0.4))
	_part(p, Vector3(0.012, s.y * 0.6, 0.01), Vector3(0, s.y * 0.5, s.z / 2 - 0.005), WOOD.darkened(0.4))


func _pc_tower(p: Node3D, s: Vector3) -> void:
	_part(p, s, Vector3(0, s.y / 2, 0), DARK)
	_part(p, Vector3(0.04, 0.02, 0.01), Vector3(0, s.y * 0.85, s.z / 2 - 0.005), SCREEN, 2.0)


func _item(i: int, d: Dictionary, furniture: Array) -> void:
	var item := Node3D.new()
	item.name = "Item%d" % i
	add_child(item)
	match d.type:
		"rug":
			var r: Array = d.rect
			var center := Vector3((r[0] + r[2]) / 2, 0, -(r[1] + r[3]) / 2)
			_part(item, Vector3(r[2] - r[0], 0.01, r[3] - r[1]), center + Vector3(0, 0.005, 0), RUG)
			_part(item, Vector3(r[2] - r[0] - 0.2, 0.012, r[3] - r[1] - 0.2), center + Vector3(0, 0.006, 0), RUG_CENTER)
		"poster":
			var inward: Vector2 = INWARD[d.wall]
			item.position = Vector3(d.at[0] + inward.x * 0.008, POSTER_HEIGHT, -d.at[1] - inward.y * 0.008)
			item.rotation.y = atan2(inward.x, -inward.y)
			_part(item, Vector3(POSTER.x + 0.06, POSTER.y + 0.06, 0.012), Vector3.ZERO, LINEN)
			_part(item, Vector3(POSTER.x, POSTER.y, 0.016), Vector3.ZERO, BRIGHTS[i % BRIGHTS.size()])
			_part(item, Vector3(POSTER.x * 0.6, POSTER.y * 0.3, 0.02), Vector3(0, POSTER.y * 0.15, 0), BRIGHTS[(i + 2) % BRIGHTS.size()])
		_:
			var f: Dictionary = furniture[int(d.on)]
			_faced(item, f)
			var s := _local_size(f)
			match d.type:
				"books":
					_books(item, s)
				"figures":
					_figures(item, s)
				"monitor":
					_monitor(item, s)
				"keyboard":
					_part(item, Vector3(0.38, 0.02, 0.13), Vector3(0, s.y + 0.01, 0.08), Color(0.55, 0.55, 0.6))
				"lamp":
					_lamp(item, Vector3(0, s.y, 0))


func _books(item: Node3D, s: Vector3) -> void:
	for k in SHELF_COUNT:
		for j in 12:
			var tall := 0.22 + 0.05 * ((j * 3 + k) % 3)
			_part(item, Vector3(0.04, tall, s.z - 0.08), Vector3(0.06 - s.x / 2 + j * 0.05, k * _shelf_gap(s.y) + BOARD + tall / 2, 0), BRIGHTS[(j + k) % BRIGHTS.size()])


func _figures(item: Node3D, s: Vector3) -> void:
	var body := CapsuleMesh.new()
	body.radius = 0.05
	body.height = 0.2
	var head := SphereMesh.new()
	head.radius = 0.045
	head.height = 0.09
	for k in SHELF_COUNT:
		for j in 3:
			var base := Vector3((j - 1) * 0.11, k * _shelf_gap(s.y) + BOARD, 0)
			var color: Color = BRIGHTS[(j + k) % BRIGHTS.size()]
			_shape("Figure", body, base + Vector3(0, 0.1, 0), _plain(color), item)
			_shape("Head", head, base + Vector3(0, 0.245, 0), _plain(color.lightened(0.4)), item)


func _monitor(item: Node3D, s: Vector3) -> void:
	var z := 0.14 - s.z / 2
	_part(item, Vector3(0.2, 0.012, 0.12), Vector3(0, s.y + 0.006, z), DARK)
	_part(item, Vector3(0.04, 0.14, 0.04), Vector3(0, s.y + 0.082, z), DARK)
	_part(item, Vector3(0.58, 0.35, 0.025), Vector3(0, s.y + 0.327, z), DARK)
	_part(item, Vector3(0.54, 0.31, 0.004), Vector3(0, s.y + 0.327, z + 0.0125), SCREEN, 0.6)
