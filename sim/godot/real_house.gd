extends "res://house.gd"

const LAMP_COLOR := Color(1.0, 0.86, 0.7)
const LAMP_ENERGY := 0.22
const LAMP_RANGE := 3.5
const LAMP_HEAD := 0.12
const SUN_COLOR := Color(1.0, 0.95, 0.88)
const SUN_ENERGY := 0.18
const SOFT := 0.4
const SUN_BLOCKERS := ["Wall", "Header", "Door", "Sill", "Head", "Curtain"]
const CALM := {"coffee_table": Color(0.9, 0.62, 0.6)}
const AMBIENT_COLOR := Color(0.96, 0.97, 1.0)
const AMBIENT_ENERGY := 0.45
const SKY_TOP := Color(0.1, 0.09, 0.28)
const SKY_HORIZON := Color(0.95, 0.46, 0.3)
const SKY_GROUND := Color(0.16, 0.12, 0.13)
const FLOOR_WOOD := Color(0.8, 0.68, 0.58)
const WALL_PAINT := Color(0.95, 0.97, 1.0)
const FLOOR_TILE := 2.0
const WALL_TILE := 2.0
const RUG_TILE := 0.8
const RUG_WOOL := Color(0.55, 0.36, 0.27)
const PAD_ENERGY := 0.5
const PAD_RANGE := 0.6
const OWN_KIT := "res://models/furniture/%s.glb"
const CABINET := Color(0.93, 0.91, 0.87)
const COUNTER_TOP := 0.04
const GLASS := Color(0.78, 0.88, 1.0, 0.18)
const TILED := ["BATHROOM", "BALCONY"]
const TILE := Color(0.8, 0.78, 0.74)
const CERAMIC := ["toilet", "bathtub", "sink"]
const CHINA := Color(0.97, 0.97, 0.96)
const DOOR_CLEAR := 0.9
const DOOR_LEAF := 0.84
const DOOR_THICK := 0.04
const DOOR_WOOD := Color(0.42, 0.27, 0.17)
const CURTAIN := Color(0.96, 0.89, 0.78)
const CURTAIN_HEM := 0.12
const CURTAIN_DEEP := 0.05
const CURTAIN_OFF := 0.12
const CURTAIN_MIN := 0.4
const POLE := Color(0.24, 0.21, 0.19)
const SHADE := Color(1.0, 0.92, 0.78)
const SHADE_HIGH := 0.28
const SHADE_WIDE := 0.22


func build_real(h: Dictionary) -> void:
	var laminate := _textured("polyhaven_laminate_floor_02/laminate_floor_02", FLOOR_WOOD, FLOOR_TILE)
	var beige := _textured("polyhaven_beige_wall_001/beige_wall_001", WALL_PAINT, WALL_TILE)
	var n := 0
	var tile := _plain(TILE)
	tile.roughness = 0.35
	for r in h.rooms:
		for x in r.rects:
			_slab("Floor%d" % n, x, -0.05, 0.0, tile if r.type in TILED else laminate)
			n += 1
	var leaf := 0
	for d in h.doors:
		for x in d.rects:
			_slab("Floor%d" % n, x, -0.05, 0.0, laminate)
			_slab("Header%d" % n, x, d.height, h.ceiling, beige)
			_door_leaf(leaf, x, d.height, h)
			leaf += 1
			n += 1
	for i in h.walls.size():
		_slab("Wall%d" % i, h.walls[i], 0.0, h.walls[i][4], beige)
	var k := 0
	for w in h.windows:
		for x in w.rects:
			_window_in(k, x, w.sill, w.top, h.ceiling, beige)
			_curtains(k, x, h)
			k += 1
	for i in h.furniture.size():
		_real_piece(i, h.furniture[i])
	var stands := 0
	for d in h.decor:
		if d.type == "rug":
			var wool := _textured("polyhaven_fabric_pattern_07/fabric_pattern_07", RUG_WOOL, RUG_TILE, "col_1")
			wool.albedo_texture = null
			wool.roughness = 1.0
			_slab("Rug", d.rect, 0.0, 0.01, wool)
		elif d.type == "lamp":
			_table_lamp(d, h.furniture[d.on])
		elif d.has("on"):
			_on_top("Top%d_%s" % [d.on, d.type], d, h.furniture[d.on])
		elif d.type == "floor_lamp":
			_floor_lamp(stands, d)
			stands += 1
	for i in h.people.size():
		var p: Dictionary = h.people[i]
		var person := Person.new()
		person.name = "Person%d" % i
		person.mood = p.mood
		person.look = p.look
		person.position = _at(Vector2(p.at[0], p.at[1]), 0.0)
		person.rotation.y = p.turn
		add_child(person)
	_charger(Vector2(h.nest[0], h.nest[1]))
	for glow in get_node("Charger").find_children("*", "OmniLight3D", true, false):
		glow.light_energy = PAD_ENERGY
		glow.omni_range = PAD_RANGE
	_light()


func _real_piece(i: int, p: Dictionary) -> void:
	var holder := Node3D.new()
	holder.name = "Piece%d_%s" % [i, p.type]
	holder.position = _at(_mid(p.rect), p.lift)
	add_child(holder)
	var model: String = OWN_KIT % p.type if p.model == "" and not p.get("plan", false) and ResourceLoader.exists(OWN_KIT % p.type) else p.model
	if model == "":
		var size := Vector3(p.rect[2] - p.rect[0], p.height, p.rect[3] - p.rect[1])
		_box("Body", size - Vector3(0, COUNTER_TOP, 0), Vector3(0, (p.height - COUNTER_TOP) / 2, 0), _plain(CABINET), holder)
		_box("Top", Vector3(size.x, COUNTER_TOP, size.z), Vector3(0, p.height - COUNTER_TOP / 2, 0), _wood(), holder)
	else:
		holder.rotation.y = FACING[p.wall] + p.get("yaw", 0.0)
		_sit_on_origin(load(model).instantiate(), p.scale, holder)
		_clear_glass(holder)
	if p.type in CALM:
		for mesh in holder.find_children("*", "MeshInstance3D", true, false):
			var paint: BaseMaterial3D = mesh.get_active_material(0).duplicate()
			paint.albedo_color = CALM[p.type]
			mesh.set_surface_override_material(0, paint)
	if p.get("plan", false) and p.type in CERAMIC:
		var china := _plain(CHINA)
		china.roughness = 0.08
		for mesh in holder.find_children("*", "MeshInstance3D", true, false):
			mesh.material_override = china


func _clear_glass(holder: Node3D) -> void:
	var clear := StandardMaterial3D.new()
	clear.albedo_color = Color(1, 1, 1, 0.06)
	clear.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	clear.roughness = 0.05
	for mesh in holder.find_children("*", "MeshInstance3D", true, false):
		for s in mesh.mesh.get_surface_count():
			var m: Material = mesh.mesh.surface_get_material(s)
			if m != null and m.resource_name.contains("glass"):
				mesh.set_surface_override_material(s, clear)


func _sit_on_origin(model: Node3D, s: float, holder: Node3D) -> void:
	var box := _bounds(model, Transform3D.IDENTITY)
	var centre := box.get_center()
	model.scale = Vector3.ONE * s
	model.position = -Vector3(centre.x, box.position.y, centre.z) * s
	holder.add_child(model)


func _on_top(name_: String, d: Dictionary, host: Dictionary) -> Node3D:
	var holder := Node3D.new()
	holder.name = name_
	holder.position = _at(_mid(host.rect), host.lift + host.height)
	holder.rotation.y = FACING[d.wall]
	add_child(holder)
	_sit_on_origin(load(d.model).instantiate(), 1.0, holder)
	return holder


func _table_lamp(d: Dictionary, host: Dictionary) -> void:
	var holder := _on_top("Lamp%d" % d.on, d, host)
	var glow := OmniLight3D.new()
	glow.name = "LampLight%d" % d.on
	glow.position = Vector3(0, d.height - LAMP_HEAD, 0)
	glow.light_color = LAMP_COLOR
	glow.light_energy = LAMP_ENERGY
	glow.omni_range = LAMP_RANGE
	glow.shadow_enabled = true
	glow.shadow_opacity = SOFT
	holder.add_child(glow)


func _door_leaf(k: int, r: Array, height: float, h: Dictionary) -> void:
	var axis := _across(r)
	var mid := _mid(r)
	var half: float = (r[3] - r[1]) / 2 if axis == 1 else (r[2] - r[0]) / 2
	var hinge: float = (r[0] if axis == 1 else r[1]) + DOOR_THICK / 2
	var swing := 1.0
	var worst := INF
	for side in [1.0, -1.0]:
		var at := _leaf_at(axis, mid, half, hinge, side)
		var cost: float = (0.0 if _in_room(h, at) else 10.0) + h.furniture.reduce(func(c, p): return c + (1.0 if _hits(p.rect, at) else 0.0), 0.0)
		if cost < worst:
			worst = cost
			swing = side
	var tall := height - 0.03
	var size := Vector3(DOOR_THICK, tall, DOOR_LEAF) if axis == 1 else Vector3(DOOR_LEAF, tall, DOOR_THICK)
	var wood := _plain(DOOR_WOOD)
	wood.roughness = 0.45
	_box("Door%d" % k, size, _at(_leaf_at(axis, mid, half, hinge, swing), tall / 2), wood)


func _leaf_at(axis: int, mid: Vector2, half: float, hinge: float, side: float) -> Vector2:
	var reach: float = side * (half + DOOR_LEAF / 2)
	return Vector2(hinge, mid.y + reach) if axis == 1 else Vector2(mid.x + reach, hinge)


func _curtains(k: int, r: Array, h: Dictionary) -> void:
	var win: Node3D = get_node("Window%d" % k)
	var axis := _across(r)
	var mid := _mid(r)
	var half: float = (r[3] - r[1]) / 2 if axis == 1 else (r[2] - r[0]) / 2
	var span: float = r[2] - r[0] if axis == 1 else r[3] - r[1]
	if span < CURTAIN_MIN:
		return
	var side := 1.0 if _in_room(h, mid + (Vector2(0, half + 0.3) if axis == 1 else Vector2(half + 0.3, 0))) else -1.0
	var wide := clampf(span * 0.22, 0.14, 0.3)
	var tall: float = h.ceiling - 0.08 - CURTAIN_HEM
	var cloth := _textured("polyhaven_fabric_pattern_07/fabric_pattern_07", CURTAIN, 0.6, "col_1")
	cloth.albedo_texture = null
	cloth.roughness = 1.0
	for i in 2:
		var along := (span - wide) / 2 * (1.0 if i == 1 else -1.0)
		var off: float = side * (half + CURTAIN_OFF)
		var at := Vector2(mid.x + along, mid.y + off) if axis == 1 else Vector2(mid.x + off, mid.y + along)
		var size := Vector3(wide, tall, CURTAIN_DEEP) if axis == 1 else Vector3(CURTAIN_DEEP, tall, wide)
		_box("Curtain%d" % i, size, _at(at, CURTAIN_HEM + tall / 2), cloth, win)


func _floor_lamp(k: int, d: Dictionary) -> void:
	var holder := Node3D.new()
	holder.name = "FloorLamp%d" % k
	holder.position = _at(_mid(d.rect), 0.0)
	add_child(holder)
	var tall: float = d.height
	var metal := _plain(POLE)
	metal.roughness = 0.4
	_box("Base", Vector3(0.28, 0.03, 0.28), Vector3(0, 0.015, 0), metal, holder)
	_box("Pole", Vector3(0.035, tall - SHADE_HIGH, 0.035), Vector3(0, (tall - SHADE_HIGH) / 2, 0), metal, holder)
	var top := Node3D.new()
	top.position.y = tall - SHADE_HIGH
	holder.add_child(top)
	var cloth := _textured("polyhaven_fabric_pattern_07/fabric_pattern_07", SHADE, 0.6, "col_1")
	cloth.albedo_texture = null
	cloth.emission_enabled = true
	cloth.emission = LAMP_COLOR
	cloth.emission_energy_multiplier = 0.7
	_disc(top, SHADE_WIDE, SHADE_HIGH, cloth)
	var glow := OmniLight3D.new()
	glow.name = "FloorLight%d" % k
	glow.position = Vector3(0, tall - SHADE_HIGH / 2, 0)
	glow.light_color = LAMP_COLOR
	glow.light_energy = LAMP_ENERGY
	glow.omni_range = 4.5
	glow.shadow_enabled = true
	glow.shadow_opacity = SOFT
	holder.add_child(glow)


func _across(r: Array) -> int:
	return 1 if r[2] - r[0] >= r[3] - r[1] else 0


func _in_room(h: Dictionary, p: Vector2) -> bool:
	return h.rooms.any(func(room): return room.rects.any(func(r): return _hits(r, p)))


func _hits(r: Array, p: Vector2) -> bool:
	return p.x >= r[0] and p.x <= r[2] and p.y >= r[1] and p.y <= r[3]


func _window_in(k: int, r: Array, sill: float, top: float, ceiling: float, paint: Material) -> void:
	var win := Node3D.new()
	win.name = "Window%d" % k
	add_child(win)
	var size := Vector2(r[2] - r[0], r[3] - r[1])
	var centre := _mid(r)
	_box("Sill", Vector3(size.x, sill, size.y), _at(centre, sill / 2), paint, win)
	_box("Head", Vector3(size.x, ceiling - top, size.y), _at(centre, (top + ceiling) / 2), paint, win)
	var glass := StandardMaterial3D.new()
	glass.albedo_color = GLASS
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass.roughness = 0.05
	var thin := Vector3(size.x, top - sill, 0.02) if size.x > size.y else Vector3(0.02, top - sill, size.y)
	_box("Glass", thin, _at(centre, (sill + top) / 2), glass, win).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _light() -> void:
	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.basis = Basis.looking_at(Vector3(0.3, -1.0, 0.25))
	sun.light_color = SUN_COLOR
	sun.light_energy = SUN_ENERGY
	sun.shadow_enabled = true
	sun.shadow_blur = 4.0
	sun.shadow_opacity = SOFT
	add_child(sun)
	for mesh in find_children("*", "MeshInstance3D", true, false):
		if SUN_BLOCKERS.any(func(n): return mesh.name.begins_with(n)):
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var env := Environment.new()
	var dusk := ProceduralSkyMaterial.new()
	dusk.sky_top_color = SKY_TOP
	dusk.sky_horizon_color = SKY_HORIZON
	dusk.ground_horizon_color = SKY_HORIZON
	dusk.ground_bottom_color = SKY_GROUND
	dusk.sky_energy_multiplier = 0.7
	dusk.sun_angle_max = 24.0
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = dusk
	env.background_energy_multiplier = 0.8
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = AMBIENT_COLOR
	env.ambient_light_energy = AMBIENT_ENERGY
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_white = 1.6
	env.ssao_enabled = true
	var world := WorldEnvironment.new()
	world.name = "Mood"
	world.environment = env
	add_child(world)
