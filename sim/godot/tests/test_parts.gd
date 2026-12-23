extends SceneTree
# Her real parts body check: 4 flaps move the way belfy_pico.ino drives the 4 motors, and nothing else moves.
# Run: godot --headless --path sim/godot -s res://tests/test_parts.gd   (prints ALL PASS or FAIL, exit code 1 on FAIL)

const STEPS := 1000

var fails := 0


func check(ok: bool, what: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _initialize() -> void:
	OS.add_logger(preload("res://tests/crash_watch.gd").new(self))
	quit(1)
	await process_frame
	var parts: Node3D = load("res://belfy_parts.gd").new()
	root.add_child(parts)
	parts.set_process(false)
	var battery: Transform3D = parts.find_child("battery", true, false).global_transform
	var rest := _tips(parts, 0.0, 0.0, 0.0)
	check(rest.all(func(t): return absf(t.length() - 0.52) < 0.03), "all 4 flap tips reach about 52 cm from her middle")
	for side in [[1.0, "forward"], [-1.0, "backward"]]:
		var back := [0, 0, 0, 0]
		var fastest := [0.0, 0.0, 0.0, 0.0]
		var before := _tips(parts, side[0], side[0], 0.0)
		for k in range(1, STEPS + 1):
			var now := _tips(parts, side[0], side[0], float(k) / STEPS)
			for i in 4:
				var push: float = (before[i].x - now[i].x) * side[0]
				back[i] += 1 if push > 0 else 0
				fastest[i] = maxf(fastest[i], push)
			before = now
		check(back.all(func(n): return absf(float(n) / STEPS - 0.35) < 0.01), "%s: every flap sweeps against her travel for 35%% of the flap, the fast part (%s)" % [side[1], back])
	var spread := _swing(parts, 1.0)
	check(spread.all(func(a): return absf(a - 80.0) < 1.0), "full power swings each flap 40 degrees each way (%s)" % [spread])
	check(_swing(parts, 0.4).all(func(a): return absf(a - 32.0) < 1.0), "wander power, 0.4, swings them 16 degrees each way")
	var late := _tips(parts, 1.0, 1.0, 0.25)
	var early := _tips(parts, 1.0, 1.0, 0.0)
	check(absf(_turned(late[2], rest[2]) - _turned(early[0], rest[0])) < 0.5, "the back pair is a quarter flap behind the front pair")
	var stopped := _tips(parts, 0.0, 0.0, 0.6)
	check(range(4).all(func(i): return stopped[i].distance_to(rest[i]) < 0.0001), "no power: every flap rests straight out")
	check(parts.find_child("battery", true, false).global_transform == battery, "her battery stays put")
	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails > 0 else 0)


func _tips(parts: Node3D, left: float, right: float, phase: float) -> Array:
	parts.pose(left, right, phase)
	return parts.CORNERS.map(func(c):
		var flap: MeshInstance3D = parts.find_child("flap_" + c, true, false)
		var box := flap.get_aabb()
		var far := Vector3.ZERO
		for k in 8:
			var p := flap.global_transform * box.get_endpoint(k)
			far = p if p.length() > far.length() else far
		return Vector3(far.x, 0, far.z))


func _turned(tip: Vector3, rest: Vector3) -> float:
	return absf(rad_to_deg(tip.signed_angle_to(rest, Vector3.UP)))


func _swing(parts: Node3D, power: float) -> Array:
	var low := [INF, INF, INF, INF]
	var high := [-INF, -INF, -INF, -INF]
	for k in 200:
		parts.pose(power, power, k / 200.0)
		for i in 4:
			var a := rad_to_deg(parts.angle(i))
			low[i] = minf(low[i], a)
			high[i] = maxf(high[i], a)
	return range(4).map(func(i): return high[i] - low[i])
