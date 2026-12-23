extends SceneTree

const PARTS := ["Head", "Hair", "EyeL", "EyeR", "Torso", "Hips", "ArmL", "ArmR", "LegL", "LegR"]

var fails := 0


func check(ok: bool, what: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _initialize() -> void:
	OS.add_logger(preload("res://tests/crash_watch.gd").new(self))
	quit(1)
	await process_frame
	var script = load("res://person.gd") if ResourceLoader.exists("res://person.gd") else null
	check(script is GDScript, "res://person.gd is there")
	if not script is GDScript:
		print("%d FAIL" % fails)
		return
	var stand := _person(script, "stand")
	check(_has_parts(stand), "the standing person has " + ", ".join(PARTS))
	var box := _bounds(stand)
	check(box.size.y > 1.5 and box.size.y < 1.9, "the standing person is an adult, 1.5 to 1.9 m tall (%.2f)" % box.size.y)
	check(absf(box.position.y) < 0.02, "the standing person's feet are on the floor (%.3f)" % box.position.y)
	check(box.size.x < 0.7 and box.size.z < 0.5, "the standing person fits in a 0.7 x 0.5 m spot (%.2f x %.2f)" % [box.size.x, box.size.z])
	check(_face_z(stand) > 0.05, "the face looks along +Z (%.3f)" % _face_z(stand))

	var sit := _person(script, "sit")
	check(_has_parts(sit), "the sitting person has every part too")
	var sit_box := _bounds(sit)
	check(sit_box.size.y > 1.1 and sit_box.size.y < 1.45, "the sitting person is 1.1 to 1.45 m tall (%.2f)" % sit_box.size.y)
	var seat := _bounds(sit.find_child("Hips", true, false)).position.y
	check(seat > 0.4 and seat < 0.52, "the sitting person's bottom is at chair seat height, 0.40 to 0.52 m (%.3f)" % seat)
	check(absf(sit_box.position.y) < 0.02, "the sitting person's feet are on the floor (%.3f)" % sit_box.position.y)
	check(_face_z(sit) > 0.05 and sit_box.end.z > 0.3, "the sitting person faces +Z with knees forward (%.2f)" % sit_box.end.z)

	var props: Array = script.get_script_property_list().map(func(p): return p.name)
	check("mood" in props and "look" in props, "a person has a mood and a look")
	if "mood" in props and "look" in props:
		_check_moods(script)
	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails > 0 else 0)


func _check_moods(script: GDScript) -> void:
	var heads := {}
	for look in ["a", "b"]:
		for mood in ["happy", "sad", "calm"]:
			var person := _person(script, "stand", mood, look)
			var tall := _bounds(person).size.y
			check(person.mood == mood and _has_parts(person), "look %s %s has a %s mood and every part" % [look, mood, person.mood])
			check(tall > 1.5 and tall < 1.9, "look %s %s is 1.5 to 1.9 m tall (%.2f)" % [look, mood, tall])
			heads[look + mood] = _bounds(person.find_child("Head", true, false)).get_center()
			if mood == "happy":
				var hand := _bounds(person.find_child("ArmL", true, false)).end.y
				check(hand > heads[look + mood].y, "look %s happy has arms up above the head (%.2f)" % [look, hand])
	for look in ["a", "b"]:
		var drop: float = heads[look + "calm"].y - heads[look + "sad"].y
		check(drop > 0.03, "look %s sad hangs the head lower than calm (%.3f)" % [look, drop])
	check(_shirt(script, "a") != _shirt(script, "b"), "the two looks wear different shirts")


func _shirt(script: GDScript, look: String) -> Color:
	var torso: MeshInstance3D = _person(script, "stand", "calm", look).find_child("Torso", true, false)
	return torso.mesh.surface_get_material(0).albedo_color


func _person(script: GDScript, pose: String, mood := "", look := "") -> Node3D:
	var person: Node3D = script.new()
	person.pose = pose
	if mood:
		person.mood = mood
		person.look = look
	root.add_child(person)
	return person


func _has_parts(person: Node) -> bool:
	for part in PARTS:
		if person.find_child(part, true, false) == null:
			return false
	return true


func _bounds(node: Node) -> AABB:
	var box := AABB()
	var first := true
	for mesh in [node] + node.find_children("*", "MeshInstance3D", true, false):
		if mesh is MeshInstance3D:
			var part: AABB = mesh.global_transform * mesh.get_aabb()
			box = part if first else box.merge(part)
			first = false
	return box


func _face_z(person: Node) -> float:
	var eyes: Vector3 = (_bounds(person.find_child("EyeL", true, false)).get_center() + _bounds(person.find_child("EyeR", true, false)).get_center()) / 2.0
	return eyes.z - _bounds(person.find_child("Head", true, false)).get_center().z
