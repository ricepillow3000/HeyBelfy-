extends SceneTree

const LIVE := "res://live_home.tscn"
const TRIP := "res://fixtures/live_trip.json"
const LOW := 0.85
const HIGH := 1.65
const SLOP := 0.051

var fails := 0


func check(ok: bool, what: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _init() -> void:
	_run()


func _run() -> void:
	check(ResourceLoader.exists(LIVE), LIVE + " is there")
	check(FileAccess.file_exists(TRIP), TRIP + " is there")
	if fails == 0:
		var trip: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(TRIP))
		var live: Node3D = load(LIVE).instantiate()
		root.add_child(live)
		await process_frame
		_pieces(live, trip)
		_solid(live, trip)
		_windows(live, trip)
		_flight(live, trip)
		_words(live, trip)
		_light(live)
		live.free()
	print("ALL PASS" if fails == 0 else "FAIL")
	quit(1 if fails else 0)


func _pieces(live: Node3D, trip: Dictionary) -> void:
	var worst := 0.0
	var missing := []
	for i in trip.real.furniture.size():
		var p: Dictionary = trip.real.furniture[i]
		var node: Node3D = live.house.get_node_or_null("Piece%d_%s" % [i, p.type])
		if node == null:
			missing.append(p.type)
			continue
		var box := _box(node)
		var r: Array = p.rect
		for gap in [box.position.x - r[0], box.end.x - r[2], -box.end.z - r[1], -box.position.z - r[3], box.end.y - p.lift - p.height]:
			worst = maxf(worst, absf(gap))
	check(missing.is_empty(), "all %d pieces of the trip stand in the scene (missing: %s)" % [trip.real.furniture.size(), ", ".join(missing)])
	check(worst <= SLOP, "every piece is at its place and size to 5 cm (worst %.3f m)" % worst)


func _solid(live: Node3D, trip: Dictionary) -> void:
	var drawn: Array = live.house.find_children("*", "MeshInstance3D", true, false).filter(func(m): return m.is_visible_in_tree()).map(_box).filter(func(b): return b.position.y < HIGH and b.end.y > LOW)
	var extra: Array = drawn.filter(func(b): return not _covered(b, trip.boxes))
	check(drawn.size() > 0 and extra.is_empty(), "nothing at her height is drawn that she could not bump (%d of %d drawn parts, first %s)" % [extra.size(), drawn.size(), extra.slice(0, 3)])
	var bare: Array = trip.boxes.filter(func(r): return _inside(trip, r) and not drawn.any(func(b): return b.position.x < r[2] and b.end.x > r[0] and -b.end.z < r[3] and -b.position.z > r[1]))
	check(bare.is_empty(), "every solid box she could bump is drawn (%d of %d bare, first %s)" % [bare.size(), trip.boxes.size(), bare.slice(0, 3)])


func _windows(live: Node3D, trip: Dictionary) -> void:
	var walls: Array = live.house.find_children("Wall*", "MeshInstance3D", false, false).map(_box)
	var shut := 0
	for w in trip.real.windows:
		for r in w.rects:
			var flat: bool = r[2] - r[0] >= r[3] - r[1]
			var mid := Vector3((r[0] + r[2]) / 2, (w.sill + w.top) / 2, -(r[1] + r[3]) / 2)
			var out := Vector3(0, 0, 0.5) if flat else Vector3(0.5, 0, 0)
			shut += int(walls.any(func(b): return b.intersects_segment(mid - out, mid + out) != null))
	check(shut == 0, "daylight gets through every window (%d walled up)" % shut)


func _inside(trip: Dictionary, r: Array) -> bool:
	return trip.real.rooms.any(func(room): return room.rects.any(func(q): return r[0] <= q[2] and r[2] >= q[0] and r[1] <= q[3] and r[3] >= q[1]))


func _covered(b: AABB, boxes: Array) -> bool:
	var left := [Rect2(b.position.x, -b.end.z, b.size.x, b.size.z).grow(-minf(SLOP, minf(b.size.x, b.size.z) / 2 - 0.001))]
	for r in boxes:
		var next := []
		for q in left:
			var cut: Rect2 = q.intersection(Rect2(r[0], r[1], r[2] - r[0], r[3] - r[1]).grow(0.001))
			if not cut.has_area():
				next.append(q)
				continue
			next += [Rect2(q.position, Vector2(cut.position.x - q.position.x, q.size.y)), Rect2(cut.end.x, q.position.y, q.end.x - cut.end.x, q.size.y),
				Rect2(cut.position.x, q.position.y, cut.size.x, cut.position.y - q.position.y), Rect2(cut.position.x, cut.end.y, cut.size.x, q.end.y - cut.end.y)].filter(func(n): return n.has_area())
		left = next
	return left.is_empty()


func _flight(live: Node3D, trip: Dictionary) -> void:
	var worst := 0.0
	for step in [0, 1, trip.path.size() / 2, trip.path.size() - 1]:
		live.show_at(step * 0.1)
		worst = maxf(worst, live.belfy.global_position.distance_to(Vector3(trip.path[step][0], 1.25, -trip.path[step][1])))
	check(worst < 0.001, "she is where the saved flight says, 1.25 m up (worst %.4f m)" % worst)
	live.show_at(0.0)
	live.playing = true
	live._process(2.0)
	check(absf(live.clock - 2.0) < 0.001, "two seconds on the clock are two seconds of her flight (%.2f)" % live.clock)
	var body := _box(live.belfy)
	check(absf(maxf(body.size.x, body.size.z) - 0.6) < 0.06, "her body is drawn 0.60 m across like the simulator's (%.2f)" % maxf(body.size.x, body.size.z))


func _words(live: Node3D, trip: Dictionary) -> void:
	var said: String = live.words.text
	check(said.contains("saved simulator flight") and said.contains(trip.brain) and said.contains("%d laser beams" % trip.lidar_rays) and said.contains("%d m" % trip.lidar_range), "the screen says it is a saved simulator flight, which brain and which senses (%s)" % said.replace("\n", " | "))


func _light(live: Node3D) -> void:
	var env: Environment = live.house.get_node("Mood").environment
	check(env.tonemap_mode == Environment.TONE_MAPPER_ACES and env.sdfgi_enabled and env.ssao_enabled and env.ssr_enabled and env.glow_enabled and env.fog_enabled, "ACES, bounced light, corner shade, reflections, glow and fog are on")
	check(env.tonemap_white > 1.0 and env.glow_blend_mode != Environment.GLOW_BLEND_MODE_ADDITIVE and not root.use_hdr_2d and not root.hdr_output_requested, "nothing asks an HDR screen for extra bright whites")
	var sun: DirectionalLight3D = live.house.get_node("Sun")
	var thin: Array = live.house.find_children("Wall*", "MeshInstance3D", false, false).filter(func(w): return w.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_ON)
	check(sun.shadow_opacity == 1.0 and thin.is_empty(), "the sun comes in through the windows, not through the walls (%d walls let it through, shadows are %.1f dark)" % [thin.size(), sun.shadow_opacity])


func _box(node: Node) -> AABB:
	var out := AABB()
	for m in [node] + node.find_children("*", "MeshInstance3D", true, false):
		if m is MeshInstance3D and m.mesh != null and not m.top_level:
			var b: AABB = m.global_transform * m.get_aabb()
			out = b if out.size == Vector3.ZERO else out.merge(b)
	return out
