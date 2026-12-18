extends "res://house.gd"

const LAMP_COLOR := Color(1.0, 0.72, 0.45)
const LAMP_ENERGY := 1.3
const LAMP_RANGE := 3.5
const LAMP_HEAD := 0.12
const SUN_COLOR := Color(1.0, 0.8, 0.6)
const SUN_ENERGY := 0.35
const AMBIENT_COLOR := Color(1.0, 0.86, 0.72)
const AMBIENT_ENERGY := 0.35
const NIGHT := Color(0.09, 0.08, 0.08)
const FLOOR_TILE := 2.0
const WALL_TILE := 2.0
const RUG_TILE := 0.8
const RUG_WOOL := Color(0.55, 0.36, 0.27)
const PAD_ENERGY := 0.5
const PAD_RANGE := 0.6
const CABINET := Color(0.93, 0.91, 0.87)
const COUNTER_TOP := 0.04
const GLASS := Color(0.78, 0.88, 1.0, 0.18)
const TILED := ["BATHROOM", "BALCONY"]
const TILE := Color(0.8, 0.78, 0.74)


func build_real(h: Dictionary) -> void:
	var laminate := _textured("polyhaven_laminate_floor_02/laminate_floor_02", Color.WHITE, FLOOR_TILE)
	var beige := _textured("polyhaven_beige_wall_001/beige_wall_001", Color.WHITE, WALL_TILE)
	var n := 0
	var tile := _plain(TILE)
	tile.roughness = 0.35
	for r in h.rooms:
		for x in r.rects:
			_slab("Floor%d" % n, x, -0.05, 0.0, tile if r.type in TILED else laminate)
			n += 1
	for d in h.doors:
		for x in d.rects:
			_slab("Floor%d" % n, x, -0.05, 0.0, laminate)
			_slab("Header%d" % n, x, d.height, h.ceiling, beige)
			n += 1
	for i in h.walls.size():
		_slab("Wall%d" % i, h.walls[i], 0.0, h.walls[i][4], beige)
	var k := 0
	for w in h.windows:
		for x in w.rects:
			_window_in(k, x, w.sill, w.top, h.ceiling, beige)
			k += 1
	for i in h.furniture.size():
		_real_piece(i, h.furniture[i])
	for d in h.decor:
		if d.type == "rug":
			var wool := _textured("polyhaven_fabric_pattern_07/fabric_pattern_07", RUG_WOOL, RUG_TILE, "col_1")
			wool.albedo_texture = null
			wool.roughness = 1.0
			_slab("Rug", d.rect, 0.0, 0.01, wool)
		elif d.type == "lamp":
			_table_lamp(d, h.furniture[d.on])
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
	if p.model == "":
		var size := Vector3(p.rect[2] - p.rect[0], p.height, p.rect[3] - p.rect[1])
		_box("Body", size - Vector3(0, COUNTER_TOP, 0), Vector3(0, (p.height - COUNTER_TOP) / 2, 0), _plain(CABINET), holder)
		_box("Top", Vector3(size.x, COUNTER_TOP, size.z), Vector3(0, p.height - COUNTER_TOP / 2, 0), _wood(), holder)
		return
	holder.rotation.y = FACING[p.wall]
	_sit_on_origin(load(p.model).instantiate(), p.scale, holder)


func _sit_on_origin(model: Node3D, s: float, holder: Node3D) -> void:
	var box := _bounds(model, Transform3D.IDENTITY)
	var centre := box.get_center()
	model.scale = Vector3.ONE * s
	model.position = -Vector3(centre.x, box.position.y, centre.z) * s
	holder.add_child(model)


func _table_lamp(d: Dictionary, host: Dictionary) -> void:
	var holder := Node3D.new()
	holder.name = "Lamp%d" % d.on
	holder.position = _at(_mid(host.rect), host.lift + host.height)
	holder.rotation.y = FACING[d.wall]
	add_child(holder)
	_sit_on_origin(load(d.model).instantiate(), 1.0, holder)
	var glow := OmniLight3D.new()
	glow.name = "LampLight%d" % d.on
	glow.position = Vector3(0, d.height - LAMP_HEAD, 0)
	glow.light_color = LAMP_COLOR
	glow.light_energy = LAMP_ENERGY
	glow.omni_range = LAMP_RANGE
	glow.shadow_enabled = true
	holder.add_child(glow)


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
	sun.basis = Basis.looking_at(Vector3(0.6, -0.55, 0.45))
	sun.light_color = SUN_COLOR
	sun.light_energy = SUN_ENERGY
	sun.shadow_enabled = true
	sun.shadow_blur = 2.0
	add_child(sun)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = NIGHT
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = AMBIENT_COLOR
	env.ambient_light_energy = AMBIENT_ENERGY
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.ssao_enabled = true
	var world := WorldEnvironment.new()
	world.name = "Mood"
	world.environment = env
	add_child(world)
