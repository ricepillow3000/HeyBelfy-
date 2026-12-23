extends SceneTree
# Belfy's body check: the Blender body loads, falls back to plain shapes when it is missing, faces where she flies, and looks alive.
# Run: godot --headless --path sim/godot -s res://tests/test_body.gd   (prints ALL PASS or FAIL, exit code 1 on FAIL)

const PARTS := ["Body", "FinL", "FinR", "EyeL", "EyeR", "CheekL", "CheekR"]
const MISSING := "res://models/no_such_belfy.glb"
const DT := 1.0 / 60.0

var fails := 0


func check(ok: bool, what: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _initialize() -> void:
	OS.add_logger(preload("res://tests/crash_watch.gd").new(self))
	quit(1) # fails by default, so a script error ends the run instead of hanging it; the last line below flips it
	await process_frame # the tree is ready after the first frame
	BelfySave.path = "user://belfy_test_save.json" # main.gd saves on start: keep it off the real save
	var main := _load_main("")
	var belfy: Node3D = main.get_node("Belfy")
	check(_has_parts(belfy), "the scene's Belfy has Body, FinL, FinR, EyeL, EyeR, CheekL and CheekR")
	var length := _length(belfy.find_child("Body", true, false))
	check(absf(length - 0.30) < 0.06, "her Blender body is about 0.30 m long (%.3f)" % length)
	check(_face_error(belfy) < 5.0, "her face points along her heading (within 5 degrees)")
	var still := _flap(belfy, 0.0)
	var fast := _flap(belfy, 0.4)
	check(still.x < fast.x and still.y < fast.y, "both fins flap more when she moves faster")
	check(fast.x > 0.05 and fast.y > 0.05 and fast.z < 0.0, "both fins move, in opposite directions")
	check(_lean(belfy, 1.0) > 0.02 and _lean(belfy, -1.0) < -0.02, "she leans into turns, left and right")

	var plain := _load_main(MISSING)
	var plain_belfy: Node3D = plain.get_node("Belfy")
	check(plain_belfy.find_child("Body", true, false) != null, "with the model missing she still has a body")
	var plain_length := _length(plain_belfy.find_child("Body", true, false))
	check(absf(plain_length - 0.30) < 0.06, "the plain body is about 0.30 m long too (%.3f)" % plain_length)
	check(plain_belfy.find_child("FinL", true, false) != null and plain_belfy.find_child("FinR", true, false) != null, "with the model missing she still has both fins")
	check(_face_error(plain_belfy) < 5.0, "the plain shapes face her heading too")
	var broken_belfy: Node3D = _load_main(_save_scene_without("FinR")).get_node("Belfy")
	var broken_length := _length(broken_belfy.find_child("Body", true, false))
	check(absf(broken_length - 0.30) < 0.06 and broken_belfy.fin_right != null, "a model with no FinR is refused and she keeps the plain body")
	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails > 0 else 0)


func _load_main(model_path: String) -> Node:
	var main: Node = load("res://main.tscn").instantiate()
	if model_path != "":
		main.get_node("Belfy").body_path = model_path
	root.add_child(main)
	return main


func _save_scene_without(missing: String) -> String: # a tiny model that lacks one part, saved where only this test looks
	var model := Node3D.new()
	for part in PARTS:
		if part != missing:
			var node := MeshInstance3D.new()
			node.name = part
			model.add_child(node)
			node.owner = model
	var scene := PackedScene.new()
	scene.pack(model)
	model.free()
	var path := "user://model_without_%s.tscn" % missing
	ResourceSaver.save(scene, path)
	return path


func _has_parts(belfy: Node) -> bool:
	for part in PARTS:
		if belfy.find_child(part, true, false) == null:
			return false
	return true


func _length(body: MeshInstance3D) -> float: # her real size in the room, scale included
	return body.get_aabb().size.x * body.global_transform.basis.get_scale().x


func _face_error(belfy: Node3D) -> float: # degrees between her heading and the way her eyes sit from her middle
	belfy.heading = 1.0
	belfy.step(0, 0, 0)
	var eyes: Vector3 = (belfy.find_child("EyeL", true, false).global_position + belfy.find_child("EyeR", true, false).global_position) / 2.0
	var face: Vector3 = eyes - belfy.find_child("Body", true, false).global_position
	var way := Vector3(cos(belfy.heading), 0, -sin(belfy.heading))
	return absf(rad_to_deg(Vector2(face.x, face.z).angle_to(Vector2(way.x, way.z))))


func _flap(belfy: Node3D, speed: float) -> Vector3: # a second of flapping: x and y are how far the left and right fins swing, z is how much they mirror (below 0 is opposite)
	var left: Node3D = belfy.find_child("FinL", true, false)
	var right: Node3D = belfy.find_child("FinR", true, false)
	var start_left := left.basis.get_euler().y
	var start_right := right.basis.get_euler().y
	var lo := Vector2.ZERO
	var hi := Vector2.ZERO
	var mirror := 0.0
	for i in 60:
		belfy.vel = Vector2.from_angle(belfy.heading) * speed
		belfy.step(0, 0, DT)
		var d := Vector2(left.basis.get_euler().y - start_left, right.basis.get_euler().y - start_right)
		lo = lo.min(d)
		hi = hi.max(d)
		mirror += d.x * d.y
	return Vector3(hi.x - lo.x, hi.y - lo.y, mirror)


func _lean(belfy: Node3D, turn: float) -> float: # how far her top tips to the left (negative: right) after turning for a bit
	for i in 60:
		belfy.vel = Vector2.from_angle(belfy.heading) * 0.3
		belfy.step(0, turn, DT)
	var forward := Vector3(cos(belfy.heading), 0, -sin(belfy.heading))
	return belfy.global_transform.basis.y.dot(Vector3.UP.cross(forward))
