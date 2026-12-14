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


func build(room: Vector2, boxes: Array) -> void:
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
	var rug := _model("rugRounded", Vector3(1.7, 0.01, 1.15), Vector3(room.x / 2, 0.002, -room.y / 2))
	rug.name = "Rug"
	_darken(rug, RUG_DARKEN)
	for i in boxes.size():
		_furniture(i, boxes[i])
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
	var top := Vector3(size.x / 2, pick[1], size.z / 2)
	var lamp := _model("lampRoundTable", Vector3(0.22, 0.4, 0.22), top, piece)
	lamp.name = "Lamp"
	_light_up(lamp)
	var glow := OmniLight3D.new()
	glow.name = "LampLight"
	glow.position = top + Vector3(0, 0.3, 0)
	glow.light_color = Color(1.0, 0.72, 0.45)
	glow.light_energy = 1.6
	glow.omni_range = 3.0
	glow.shadow_enabled = true
	piece.add_child(glow)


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
	var mesh := MeshInstance3D.new()
	mesh.name = name_
	mesh.mesh = BoxMesh.new()
	mesh.mesh.size = size
	mesh.material_override = mat
	mesh.position = center
	parent.add_child(mesh)
	return mesh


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
