@tool
class_name FollowCam
extends Camera3D

const AWAY := 1.8
const UP := 0.75
const LENS := 45.0
const ABOVE := Vector3(0, 1.05, 0.35)
const ABOVE_LENS := 75.0
const CATCH_UP := 3.0
const FROM_FACE := 0.9
const SIDES := 24
const RETHINK := 0.2
const SWING := 0.8
const SWING_EASE := 3.0
const FADE := 0.3
const HER := 0.2
const NEARLY := 0.4
const ACROSS := [-1.5, -0.75, 0.0, 0.75, 1.5]
const FLAT := 0.12
const REACH := 4.0
const THIN := 0.35
const STAY := 0.35
const WALL_COST := 0.3
const PIECE_COST := 0.4
const BACKDROP := 3.0
const BACKDROP_COST := 0.7
const IN_MY_FACE := 0.5

var things: Array[Node] = []
var from_above := false
var spot := Vector3.ZERO
var side := 0.0
var best_side := 0.0
var swing := 0.0
var think_in := 0.0


func start(her: Vector3, heading: float) -> void:
	spot = her
	side = heading + FROM_FACE
	side = _best(heading, 0.0)
	best_side = side
	swing = 0.0
	think_in = RETHINK
	_look()
	_clear_the_way(her, INF)


func follow(her: Vector3, heading: float, dt: float, watched: float) -> void:
	spot = spot.lerp(her, 1.0 - exp(-CATCH_UP * dt))
	think_in -= watched
	if think_in <= 0.0:
		think_in = RETHINK
		best_side = _best(heading, STAY)
	var turn := clampf(wrapf(best_side - side, -PI, PI) * 2.0, -SWING, SWING)
	swing = lerpf(swing, turn, 1.0 - exp(-SWING_EASE * watched))
	side += swing * watched
	_look()
	_clear_the_way(her, watched)


func _look() -> void:
	fov = ABOVE_LENS if from_above else LENS
	look_at_from_position(spot + (ABOVE if from_above else _off(side)), spot)


func _off(a: float) -> Vector3:
	return Vector3(cos(a) * AWAY, UP, -sin(a) * AWAY)


func _best(heading: float, stay: float) -> float:
	var solid := _solid().map(_around)
	var best := side
	var least := INF
	for k in SIDES:
		var a := side + TAU * k / SIDES
		var eye := spot + _off(a)
		var cost := absf(absf(wrapf(a - heading, -PI, PI)) - FROM_FACE) + stay * absf(wrapf(a - side, -PI, PI))
		var wall := 0.0
		var backdrop := 0.0
		var past := spot - Vector3(cos(a), 0, -sin(a)) * BACKDROP
		for box in solid:
			if _parts(box, eye, spot):
				wall = WALL_COST
			elif _near_line(box, eye, spot):
				cost += PIECE_COST
			if box.intersects_segment(spot, past) != null:
				backdrop = BACKDROP_COST
		cost += wall + backdrop
		if cost < least:
			least = cost
			best = a
	return best


func _clear_the_way(her: Vector3, watched: float) -> void:
	for thing in _solid():
		var box := _around(thing)
		var shown: float = thing.get_meta("shown", 1.0)
		var now := 1.0
		if not from_above:
			if box.grow(HER).intersects_segment(position, her) != null:
				now = 0.0
			elif _near_line(box, position, her) or _parts(box, position, her) or box.grow(IN_MY_FACE).has_point(position):
				now = move_toward(shown, 0.0, watched / FADE)
			else:
				now = move_toward(shown, 1.0, watched / FADE)
		if now != shown:
			thing.set_meta("shown", now)
			for mesh in _meshes(thing):
				_fade(mesh, now)


func _near_line(box: AABB, eye: Vector3, her: Vector3) -> bool:
	return box.grow(NEARLY).intersects_segment(eye, her.move_toward(eye, NEARLY + HER)) != null


func _parts(box: AABB, eye: Vector3, her: Vector3) -> bool:
	var flat := Vector3.AXIS_X if box.size.x < box.size.z else Vector3.AXIS_Z
	var mid := box.get_center()[flat]
	if box.size[flat] > THIN or box.end.y < eye.y or (eye[flat] - mid) * (her[flat] - mid) >= 0.0:
		return false
	var across := (her - eye).cross(Vector3.UP).normalized()
	var high := clampf(eye.y, box.position.y, box.end.y)
	return ACROSS.any(func(x): return box.intersects_segment(Vector3(eye.x, high, eye.z), Vector3(her.x, high, her.z) + across * x) != null)


func _solid() -> Array:
	var found := []
	for home in things:
		for thing in home.get_children():
			if not thing is Node3D:
				continue
			var box := _around(thing)
			if box.end.y > FLAT and (box.grow(REACH).has_point(spot) or thing.get_meta("shown", 1.0) < 1.0):
				found.append(thing)
	return found


func _around(thing: Node3D) -> AABB:
	if not thing.has_meta("around"):
		var box := AABB()
		for mesh in _meshes(thing):
			var part: AABB = thing.global_transform.affine_inverse() * mesh.global_transform * mesh.get_aabb()
			box = part if box.size == Vector3.ZERO else box.merge(part)
		thing.set_meta("around", box)
	return thing.global_transform * thing.get_meta("around")


func _meshes(thing: Node3D) -> Array:
	return ([thing] if thing is MeshInstance3D else []) + thing.find_children("*", "MeshInstance3D", true, false).filter(func(m): return m.mesh != null)


func _fade(mesh: MeshInstance3D, shown: float) -> void:
	var count := mesh.mesh.get_surface_count()
	if not mesh.has_meta("own"):
		mesh.set_meta("own", [mesh.material_override, range(count).map(func(s): return mesh.get_surface_override_material(s))])
		mesh.set_meta("thin", range(count).map(func(s): return _see_through(mesh.get_active_material(s))))
	mesh.visible = shown > 0.0
	mesh.material_override = mesh.get_meta("own")[0] if shown >= 1.0 else null
	for s in count:
		var thin: BaseMaterial3D = mesh.get_meta("thin")[s]
		thin.albedo_color.a = thin.get_meta("solid") * shown
		mesh.set_surface_override_material(s, thin if shown < 1.0 else mesh.get_meta("own")[1][s])


func _see_through(from: Material) -> BaseMaterial3D:
	var thin: BaseMaterial3D = from.duplicate() if from is BaseMaterial3D else StandardMaterial3D.new()
	thin.set_meta("solid", thin.albedo_color.a)
	thin.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS
	return thin
