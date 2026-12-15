class_name BelfyObs
# The numbers Belfy's brain senses (21 in v1, 31 in v2), same order and math as BlankRoomEnv._obs in ../python/belfy_env.py.
# Everything here is in room coordinates (x, y), the same ones belfy.gd uses. Keep the numbers in sync!

const ROOM := 4.0 # the room her brain was trained in
const MAX_SPEED := 0.3
const FEELER_RANGE := 2.0
const LOOK_V2 := 31
const MEMORY_SECONDS := 60.0


static func compute(pos: Vector2, heading: float, vel: Vector2, goal: Vector2, boxes: Array, room: Vector2 = Vector2(ROOM, ROOM), senses := "v1", seen_at = null, since := 0.0, bump := 0.0) -> PackedFloat32Array:
	var c := cos(heading)
	var s := sin(heading)
	var to_goal := _to_body(goal - pos, c, s)
	var dist := to_goal.length()
	var obs := PackedFloat64Array()
	var v := _to_body(vel, c, s) / MAX_SPEED
	var unit := to_goal / dist if dist > 1e-9 else Vector2.ZERO
	if senses == "v2":
		var seen := sees_nest(pos, goal, boxes)
		obs.append_array([s, c, v.x, v.y, unit.x, unit.y, minf(dist / FEELER_RANGE, 1.0)] if seen else [s, c, v.x, v.y, 0.0, 0.0, 1.0])
		obs.append_array(_feelers(pos, heading, boxes, room))
		obs.append(bump)
		obs.resize(LOOK_V2 - 6)
		var remembered = goal if seen else seen_at
		var ago := 0.0 if seen else since
		var bearing := Vector2.ZERO
		if remembered == null:
			ago = MEMORY_SECONDS
		else:
			var there := _to_body(remembered - pos, c, s)
			bearing = Vector2(there.y, there.x) / there.length() if there.length() > 1e-9 else Vector2.ZERO
		obs.append_array([bearing.x, bearing.y, minf(ago / MEMORY_SECONDS, 1.0), 0.0, 0.0, 0.0])
	else:
		obs.append_array([pos.x / room.x * 2 - 1, pos.y / room.y * 2 - 1, s, c])
		obs.append_array([v.x, v.y])
		obs.append_array([unit.x, unit.y])
		obs.append_array([pos.x / room.x, (room.x - pos.x) / room.x, pos.y / room.y, (room.y - pos.y) / room.y])
		obs.append(minf(dist / maxf(room.x, room.y), 1.0))
		obs.append_array(_feelers(pos, heading, boxes, room))
	var out := PackedFloat32Array()
	for x in obs:
		out.append(clampf(x, -1.0, 1.0))
	return out


static func sees_nest(pos: Vector2, goal: Vector2, boxes: Array) -> bool:
	var d := goal - pos
	for axis in 2:
		if absf(d[axis]) < 1e-12:
			d[axis] = 1e-12
	for b in boxes:
		var hit := _slab(pos, d, Vector2(b[0], b[1]), Vector2(b[2], b[3]))
		if hit.x <= hit.y and hit.y >= 0.0 and hit.x <= 1.0:
			return false
	return true


static func _to_body(w: Vector2, c: float, s: float) -> Vector2: # world vector -> (ahead, to her left)
	return Vector2(w.x * c + w.y * s, -w.x * s + w.y * c)


static func _feelers(pos: Vector2, heading: float, boxes: Array, room: Vector2) -> PackedFloat64Array:
	var out := PackedFloat64Array()
	for k in 8:
		var a := heading + k * PI / 4
		var d := Vector2(cos(a), sin(a))
		for axis in 2:
			if absf(d[axis]) < 1e-12:
				d[axis] = 1e-12 # keep the slab division finite
		var dist := FEELER_RANGE
		var wall := _slab(pos, d, Vector2.ZERO, room)
		dist = minf(dist, wall.y) # she is inside the room, so the wall is where the ray leaves
		for b in boxes:
			var hit := _slab(pos, d, Vector2(b[0], b[1]), Vector2(b[2], b[3]))
			if hit.x <= hit.y and hit.y >= 0.0 and hit.x >= 0.0:
				dist = minf(dist, hit.x)
		out.append(dist / FEELER_RANGE)
	return out


static func _slab(pos: Vector2, d: Vector2, lo: Vector2, hi: Vector2) -> Vector2: # (near, far) along the ray
	var t1 := (lo - pos) / d
	var t2 := (hi - pos) / d
	return Vector2(maxf(minf(t1.x, t2.x), minf(t1.y, t2.y)), minf(maxf(t1.x, t2.x), maxf(t1.y, t2.y)))
