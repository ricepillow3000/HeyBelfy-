extends SceneTree

const REAL_BODY := "res://../runs/real_body/"
const RED_READ := 0.3
const AMBER_READ := 0.7
const FAR_READ := 2.0

var fails := 0


func check(ok: bool, what: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _initialize() -> void:
	OS.add_logger(preload("res://tests/crash_watch.gd").new(self))
	_run()


func _run() -> void:
	await process_frame
	var layout = _json("layout.json")
	var trip = _json("parts_trip.json")
	var main = load("res://main.tscn").instantiate()
	main.replay = trip
	root.add_child(main)
	await process_frame
	var player = main.get_children().filter(func(n): return n.get_script() == preload("res://replay.gd"))[0]
	var parts: Node = main.belfy.find_child("BelfyParts", false, false)
	check(parts is BelfyParts, "a trip with flap power flies her real parts")
	if not parts is BelfyParts:
		print("%d FAIL" % fails)
		return quit(1)
	check(main.belfy.find_child("FinL", true, false) == null and main.belfy.find_child("LidarView", true, false) == null, "her small body and its 36 rays are gone")
	var balloon: MeshInstance3D = parts.find_child("Body", true, false)
	var box: AABB = balloon.global_transform * balloon.get_aabb()
	check(absf(balloon.get_aabb().size.x - 0.697) < 0.002 and absf(box.size.y - 0.418) < 0.002, "her balloon is 69.7 cm wide and 41.8 cm thick (%.3f, %.3f)" % [balloon.get_aabb().size.x, box.size.y])
	check(balloon.global_basis.get_scale().is_equal_approx(Vector3.ONE), "nothing stretches her")
	check(absf(main.belfy.global_position.y - 1.1) < 0.05, "she floats 1.1 m up, over the low furniture")
	check(main.camera.global_position.distance_to(main.belfy.global_position) < 3.5, "the camera follows close (%.1f m)" % main.camera.global_position.distance_to(main.belfy.global_position))

	for i in 30:
		await physics_frame
	var began: float = player.at
	for i in 60:
		await physics_frame
	check(absf(player.at - began - 10.0) < 0.01, "60 frames, one real second, play 10 steps of 0.1 s (%.2f)" % (player.at - began))

	_jump(player, 500.5)
	var a: Array = trip.path[500]
	var b: Array = trip.path[501]
	var halfway := Vector2(a[0] + b[0], a[1] + b[1]) / 2
	check(Vector2(main.belfy.global_position.x, -main.belfy.global_position.z).distance_to(halfway) < 0.0005 and halfway.distance_to(Vector2(a[0], a[1])) > 0.001,
		"between two steps she is between their two spots")

	for power in [[0.6, 0.6], [0.3, -0.6], [0.0, 0.0]]:
		trip.powers = trip.path.map(func(_p): return power)
		var swing := _swings(player, parts)
		check(absf(swing[0] - absf(power[0]) * 80.0) < 1.5 and absf(swing[1] - absf(power[1]) * 80.0) < 1.5, "power %s swings her left flap %.0f and her right flap %.0f degrees" % [power, swing[0], swing[1]])
	trip.powers = trip.path.map(func(_p): return [0.6, 0.6])
	check(_flaps_in(player, parts, 50) == 6, "she flaps 6 times in 5 seconds of the trip, 1.2 a second like her firmware")

	var around := {}
	for part in layout.parts:
		around[part.name] = part.around_deg
	for want in [["sensor1", 0, around.pico], ["sensor2", 1, around.sensor2]]:
		var beam: MeshInstance3D = main.belfy.find_child("Beam_" + want[0], true, false)
		check(beam != null, "%s has a beam" % want[0])
		if beam == null:
			continue
		for read in [[RED_READ, "red", func(c): return c.r > 0.7 and c.g < 0.3], [AMBER_READ, "amber", func(c): return c.r > 0.7 and c.g > 0.4 and c.b < 0.3], [FAR_READ, "neither red nor amber", func(c): return c.r < 0.6]]:
			trip.reads = trip.path.map(func(_p): return [read[0], read[0]])
			_jump(player, 700.0)
			var ends := _ends(beam)
			var aim := rad_to_deg(wrapf(atan2(-(ends[1].z - ends[0].z), ends[1].x - ends[0].x) - float(trip.path[700][2]), -PI, PI))
			var sensor: Vector3 = parts.find_child(want[0], true, false).global_position
			check(beam.visible and absf(ends[0].distance_to(ends[1]) - read[0]) < 0.01 and ends[0].distance_to(sensor) < 0.01, "%s: a %.1f m reading draws a %.2f m beam from the sensor" % [want[0], read[0], ends[0].distance_to(ends[1])])
			check(absf(aim - float(want[2])) < 1.0, "%s: it points %.1f degrees left of her nose, layout.json says %s" % [want[0], aim, want[2]])
			check(read[2].call(beam.material_override.albedo_color), "%s: at %.1f m it is %s" % [want[0], read[0], read[1]])
		trip.reads = trip.path.map(func(_p): return [4.0, 4.0])
		_jump(player, 700.0)
		check(not beam.visible, "%s: nothing seen, no beam" % want[0])
	main.free()
	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails else 0)


func _json(file: String):
	return JSON.parse_string(FileAccess.get_file_as_string(ProjectSettings.globalize_path(REAL_BODY) + file))


func _jump(player: Node, to: float) -> void:
	player.at = to
	player._physics_process(0.0)


func _angles(parts: Node) -> Array:
	return [0, 1].map(func(i): return rad_to_deg((parts.rests[i].inverse() * parts.flaps[i].basis).get_euler().y))


func _swings(player: Node, parts: Node) -> Array:
	var low := [INF, INF]
	var high := [-INF, -INF]
	for k in 200:
		_jump(player, 100.0 + k * 0.1)
		var now := _angles(parts)
		for i in 2:
			low[i] = minf(low[i], now[i])
			high[i] = maxf(high[i], now[i])
	return [high[0] - low[0], high[1] - low[1]]


func _flaps_in(player: Node, parts: Node, steps: int) -> int:
	var turns := 0
	var before := 0.0
	for k in steps * 10:
		_jump(player, 100.0 + k * 0.1)
		var now: float = _angles(parts)[0]
		turns += 1 if before < 0.0 and now >= 0.0 else 0
		before = now
	return turns


func _ends(beam: MeshInstance3D) -> Array:
	var box := beam.get_aabb()
	var mid := box.get_center()
	var half := Vector3(box.size.x / 2, 0, 0)
	return [beam.global_transform * (mid - half), beam.global_transform * (mid + half)]
