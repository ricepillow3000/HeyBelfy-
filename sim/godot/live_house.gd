extends "res://real_house.gd"

const SUN_DAY := Color(1.0, 0.86, 0.68)
const SKY_LIGHT := Color(0.86, 0.92, 1.0)
const SLIVER := 0.06
const LID := 0.3
const FILL_MIN := 1.0
const TV_GLOW := Color(0.6, 0.75, 1.0)


func _door_leaf(_k: int, _r: Array, _height: float, _h: Dictionary) -> void:
	pass


func _curtains(_k: int, _r: Array, _h: Dictionary) -> void:
	pass


func build_real(h: Dictionary) -> void:
	h = h.duplicate()
	h.walls = h.walls.filter(func(w): return not h.windows.any(func(o): return o.rects.any(func(r): return _rect(r).grow(SLIVER).encloses(_rect(w)))))
	super(h)
	var white := _plain(Color(0.8, 0.79, 0.76))
	var n := 0
	for part in h.rooms.filter(func(r): return r.type != "BALCONY") + h.doors:
		for r in part.rects:
			var roof := MeshInstance3D.new()
			roof.name = "Roof%d" % n
			roof.mesh = PlaneMesh.new()
			roof.mesh.size = Vector2(r[2] - r[0], r[3] - r[1])
			roof.mesh.flip_faces = true
			roof.material_override = white
			roof.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			roof.position = _at(_mid(r), h.ceiling)
			add_child(roof)
			_slab("Shade%d" % n, [r[0] - LID, r[1] - LID, r[2] + LID, r[3] + LID], h.ceiling, h.ceiling + LID, white).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			n += 1
	for room in h.rooms:
		for r in room.rects:
			if minf(r[2] - r[0], r[3] - r[1]) >= FILL_MIN:
				_fill(r, h.ceiling)
	_daylight(h)
	for slab in find_children("Floor*", "MeshInstance3D", false, false):
		slab.material_override.roughness = 0.38
	for d in h.decor:
		if d.type == "tv":
			var glow := OmniLight3D.new()
			glow.name = "TvLight"
			glow.light_color = TV_GLOW
			glow.light_energy = 0.8
			glow.omni_range = 2.5
			glow.position = Vector3(0, d.height / 2, 0.35)
			get_node("Top%d_tv" % d.on).add_child(glow)


func _daylight(h: Dictionary) -> void:
	var mid := Vector2(h.size[0], h.size[1]) / 2
	var from := Vector2.ZERO
	for w in h.windows:
		for r in w.rects:
			var flat: bool = r[2] - r[0] >= r[3] - r[1]
			var wide := maxf(r[2] - r[0], r[3] - r[1])
			var way := Vector2(0, signf(_mid(r).y - mid.y)) if flat else Vector2(signf(_mid(r).x - mid.x), 0)
			if wide < 0.4 or _in_room(h, _mid(r) + way * 0.4):
				continue
			from += way * wide * (w.top - w.sill)
			var sky := AreaLight3D.new()
			sky.name = "Sky%d" % sky.get_instance_id()
			sky.area_size = Vector2(wide, w.top - w.sill)
			sky.light_color = SKY_LIGHT
			sky.light_energy = 1.5
			sky.area_range = 6.0
			sky.shadow_enabled = true
			add_child(sky)
			sky.look_at_from_position(_at(_mid(r) - way * 0.2, (w.sill + w.top) / 2), _at(_mid(r) - way, (w.sill + w.top) / 2))
	var side := from.normalized().rotated(0.2)
	get_node("Sun").basis = Basis.looking_at(Vector3(-side.x, -0.5, side.y))


func _fill(r: Array, ceiling: float) -> void:
	var soft := OmniLight3D.new()
	soft.light_color = AMBIENT_COLOR
	soft.light_energy = 0.5
	soft.light_specular = 0.0
	soft.light_size = 0.5
	soft.omni_range = maxf(r[2] - r[0], r[3] - r[1]) + 1.0
	soft.omni_attenuation = 0.6
	soft.shadow_enabled = true
	soft.position = _at(_mid(r), ceiling - 0.3)
	add_child(soft)


func _table_lamp(d: Dictionary, host: Dictionary) -> void:
	super(d, host)
	get_node("Lamp%d" % d.on).rotation.y += PI / 2
	get_node("Lamp%d/LampLight%d" % [d.on, d.on]).light_energy = 0.6


func _light() -> void:
	super()
	var sun: DirectionalLight3D = get_node("Sun")
	sun.light_color = SUN_DAY
	sun.light_energy = 2.2
	sun.light_angular_distance = 1.0
	sun.shadow_opacity = 1.0
	sun.directional_shadow_max_distance = 30.0
	for mesh in find_children("*", "MeshInstance3D", true, false):
		if SUN_BLOCKERS.any(func(n): return mesh.name.begins_with(n)):
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	var env: Environment = get_node("Mood").environment
	env.sky.sky_material.sky_top_color = Color(0.3, 0.48, 0.78)
	env.sky.sky_material.sky_horizon_color = Color(0.86, 0.82, 0.76)
	env.sky.sky_material.ground_horizon_color = Color(0.7, 0.68, 0.62)
	env.sky.sky_material.ground_bottom_color = Color(0.45, 0.47, 0.4)
	env.sky.sky_material.sky_energy_multiplier = 1.0
	env.background_energy_multiplier = 2.0
	env.ambient_light_energy = 0.12
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_white = 6.0
	env.sdfgi_enabled = true
	env.sdfgi_min_cell_size = 0.1
	env.sdfgi_bounce_feedback = 0.6
	env.sdfgi_use_occlusion = true
	env.sdfgi_energy = 1.6
	env.ssao_enabled = true
	env.ssao_radius = 0.6
	env.ssao_intensity = 1.5
	env.ssr_enabled = true
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	env.fog_enabled = true
	env.fog_light_color = Color(1.0, 0.9, 0.78)
	env.fog_density = 0.006
	env.fog_sky_affect = 0.0
