extends "res://decor.gd"

const MODELS := "res://models/furniture/"
const POSTER_LIFT := 1.2
const FACING := {"N": 0.0, "E": -PI / 2, "S": PI, "W": PI / 2}
const INWARD := {"N": Vector2(0, -1), "S": Vector2(0, 1), "E": Vector2(-1, 0), "W": Vector2(1, 0)}
const LAWN := Color(0.2, 0.27, 0.16)
const PAD_GLOW := Color(0.2, 0.8, 1.0)
const SEATS := {
	"chair": [0.0, PI, 0.06],
	"armchair": [-0.06, 0.0, 0.01],
	"reading_chair": [-0.1, 0.0, 0.0],
	"bed": [0.75, 0.0, 0.15],
	"twin_bed": [0.75, 0.0, 0.15],
	"guest_bed": [0.75, 0.0, 0.15],
	"king_bed": [0.75, 0.0, 0.15],
}
const BELFY_GAP := 1.0
const STAND_STEP := 0.25
const CUT := 1.2
const ABOVE_CUT := ["Header", "Door", "Head", "Glass", "Curtain"]
const STAND_FEET := Vector2(0.61, 0.31)


func build_house(trip: Dictionary) -> void:
	var size := Vector2(trip.room[0], trip.room[1])
	_box("Lawn", Vector3(size.x + 80, 0.1, size.y + 80), _at(size / 2, -0.16), _plain(LAWN))
	var wood := _wood()
	for i in trip.rooms.size() + trip.doors.size():
		_slab("Floor%d" % i, (trip.rooms + trip.doors)[i], -0.1, 0.0, wood)
	var paint := _plaster()
	for i in trip.shell.size():
		_slab("Wall%d" % i, trip.shell[i], 0.0, trip.shell[i][4], paint)
	for i in trip.furniture.size():
		var p: Dictionary = trip.furniture[i]
		_piece("Piece%d_%s" % [i, p.type], p.type, _mid(p.rect), FACING[p.wall])
	for d in trip.decor:
		if d.has("on"):
			var host: Dictionary = trip.furniture[d.on]
			_piece("Decor_" + d.type, d.type, _mid(host.rect), FACING[host.wall])
			if d.type == "lamp":
				_lamp(_at(_mid(host.rect), host.height + 0.4))
		elif d.has("rect"):
			var r: Array = d.rect
			_piece("Decor_" + d.type, d.type, _mid(r), 0.0).scale = Vector3(r[2] - r[0], 1, r[3] - r[1])
		elif _on_tall_wall(trip.shell, Vector2(d.at[0], d.at[1])):
			_piece("Decor_" + d.type, d.type, Vector2(d.at[0], d.at[1]) + INWARD[d.wall] * 0.006, FACING[d.wall]).position.y = POSTER_LIFT
	_charger(Vector2(trip.nest[0], trip.nest[1]))
	_person(trip)
	var sun := DirectionalLight3D.new()
	sun.name = "Daylight"
	sun.basis = Basis.looking_at(Vector3(0.35, -1.0, 0.5))
	sun.light_color = Color(1.0, 0.95, 0.86)
	sun.shadow_enabled = true
	sun.shadow_blur = 2.0
	add_child(sun)


func open_top(on: bool) -> void:
	for wall in find_children("Wall*", "MeshInstance3D", false, false):
		var tall: float = wall.mesh.size.y
		var high := minf(tall, CUT) if on else tall
		wall.scale.y = high / tall
		wall.position.y = high / 2
	for node in find_children("*", "Node3D", true, false):
		if ABOVE_CUT.any(func(n): return node.name.begins_with(n)) or node.get_parent() == self and node.name.begins_with("Piece") and (node.position.y > CUT or node.name.ends_with("_art")):
			node.visible = not on


func _person(trip: Dictionary) -> void:
	if trip.has("people"):
		for i in trip.people.size():
			var p: Dictionary = trip.people[i]
			_place("Person%d" % i, {"pose": p.pose, "at": Vector2(p.at[0], p.at[1]), "lift": p.lift, "turn": p.turn})
		return
	var spot := _seat_spot(trip)
	if spot.is_empty():
		spot = _stand_spot(trip)
	if not spot.is_empty():
		_place("Person", spot)


func _place(name_: String, spot: Dictionary) -> void:
	var person := Person.new()
	person.name = name_
	person.pose = spot.pose
	person.position = _at(spot.at, spot.lift)
	person.rotation.y = spot.turn
	add_child(person)


func _seat_spot(trip: Dictionary) -> Dictionary:
	for type in SEATS:
		for p in trip.furniture:
			var at: Vector2 = _mid(p.rect) + INWARD[p.wall] * SEATS[type][0]
			if p.type == type and _clear_of_belfy(trip, at):
				return {"pose": "sit", "at": at, "turn": FACING[p.wall] + SEATS[type][1], "lift": SEATS[type][2]}
	return {}


func _stand_spot(trip: Dictionary) -> Dictionary:
	var blocks: Array = trip.furniture.map(func(p): return _rect(p.rect)) + trip.shell.map(_rect)
	var best := {}
	var room_most := 0.0
	for r in trip.rooms:
		var room := _rect(r)
		for i in int(room.size.x / STAND_STEP):
			for j in int(room.size.y / STAND_STEP):
				var at := room.position + Vector2(i + 0.5, j + 0.5) * STAND_STEP
				var feet := Rect2(at - STAND_FEET / 2, STAND_FEET)
				var room_left := minf(minf(at.x - room.position.x, room.end.x - at.x), minf(at.y - room.position.y, room.end.y - at.y))
				var free: float = blocks.reduce(func(m, b): return minf(m, _gap(b, at)), room_left)
				if free > room_most and room.encloses(feet) and not blocks.any(func(b): return b.intersects(feet)) and _clear_of_belfy(trip, at):
					room_most = free
					best = {"pose": "stand", "at": at, "turn": 0.0, "lift": 0.0}
	return best


func _clear_of_belfy(trip: Dictionary, at: Vector2) -> bool:
	return at.distance_to(Vector2(trip.nest[0], trip.nest[1])) >= BELFY_GAP and trip.path.all(func(p): return at.distance_to(Vector2(p[0], p[1])) >= BELFY_GAP)


func _gap(box: Rect2, at: Vector2) -> float:
	return Vector2(maxf(maxf(box.position.x - at.x, at.x - box.end.x), 0.0), maxf(maxf(box.position.y - at.y, at.y - box.end.y), 0.0)).length()


func _rect(r: Array) -> Rect2:
	return Rect2(r[0], r[1], r[2] - r[0], r[3] - r[1])


func _on_tall_wall(shell: Array, p: Vector2) -> bool:
	return shell.any(func(r): return r[4] > POSTER_LIFT and Rect2(r[0], r[1], r[2] - r[0], r[3] - r[1]).grow(0.01).has_point(p))


func _piece(name_: String, type: String, at: Vector2, turn: float) -> Node3D:
	var model: Node3D = load(MODELS + type + ".glb").instantiate()
	var holder := Node3D.new()
	holder.name = name_
	holder.position = _at(at, 0.0)
	holder.rotation.y = turn
	holder.add_child(model)
	add_child(holder)
	return holder


func _lamp(at: Vector3) -> void:
	var glow := OmniLight3D.new()
	glow.name = "LampLight"
	glow.position = at
	glow.light_color = Color(1.0, 0.72, 0.45)
	glow.light_energy = 1.2
	glow.omni_range = 1.6
	glow.shadow_enabled = true
	add_child(glow)


func _charger(nest: Vector2) -> void:
	var pad := Node3D.new()
	pad.name = "Charger"
	pad.position = _at(nest, 0.0)
	add_child(pad)
	_disc(pad, 0.3, 0.03, _plain(Color(0.93, 0.93, 0.95)))
	_disc(pad, 0.22, 0.04, _plain(Color(0.14, 0.15, 0.18)))
	var ring := StandardMaterial3D.new()
	ring.albedo_color = PAD_GLOW
	ring.emission_enabled = true
	ring.emission = PAD_GLOW
	ring.emission_energy_multiplier = 2.5
	_disc(pad, 0.25, 0.035, ring)
	var light := OmniLight3D.new()
	light.light_color = PAD_GLOW
	light.light_energy = 1.5
	light.omni_range = 0.9
	light.shadow_enabled = true
	light.position.y = 0.25
	pad.add_child(light)


func _disc(pad: Node3D, radius: float, height: float, mat: Material) -> void:
	var disc := MeshInstance3D.new()
	disc.mesh = CylinderMesh.new()
	disc.mesh.top_radius = radius
	disc.mesh.bottom_radius = radius
	disc.mesh.height = height
	disc.material_override = mat
	disc.position.y = height / 2
	pad.add_child(disc)


func _slab(name_: String, r: Array, y0: float, y1: float, mat: Material) -> MeshInstance3D:
	return _box(name_, Vector3(r[2] - r[0], y1 - y0, r[3] - r[1]), _at(_mid(r), (y0 + y1) / 2), mat)


func _mid(r: Array) -> Vector2:
	return Vector2((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)


func _at(p: Vector2, y: float) -> Vector3:
	return Vector3(p.x, y, -p.y)
