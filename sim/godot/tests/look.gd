extends RefCounted

const WIDE_ENOUGH := 90.0

var solids := {}


func trouble(main: Node3D) -> String:
	var screen := Rect2(Vector2.ZERO, main.get_viewport().get_visible_rect().size)
	var eye: Vector3 = main.camera.global_position
	var skin := PackedVector3Array()
	for part in main.belfy.find_children("*", "MeshInstance3D", true, false):
		if part is LidarView:
			continue
		var faces: PackedVector3Array = part.mesh.get_faces()
		for i in range(0, faces.size(), maxi(1, faces.size() / 40)):
			skin.append(part.global_transform * faces[i])
	var left := INF
	var right := -INF
	for at in skin:
		var pixel: Vector2 = main.camera.unproject_position(at)
		if main.camera.is_position_behind(at) or not screen.has_point(pixel):
			return "she is off the screen"
		left = minf(left, pixel.x)
		right = maxf(right, pixel.x)
	if right - left < WIDE_ENOUGH:
		return "she is %.0f pixels wide" % (right - left)
	for mesh in main.find_children("*", "MeshInstance3D", true, false):
		if main.belfy.is_ancestor_of(mesh) or not mesh.is_visible_in_tree() or mesh.mesh == null or mesh.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			continue
		var around: AABB = mesh.global_transform * mesh.get_aabb()
		if around.grow(0.4).intersects_segment(eye, main.belfy.global_position) == null:
			continue
		var back: Transform3D = mesh.global_transform.affine_inverse()
		var from := back * eye
		if not solids.has(mesh.mesh):
			solids[mesh.mesh] = mesh.mesh.generate_triangle_mesh()
		if solids[mesh.mesh] == null:
			continue
		for at in skin:
			if solids[mesh.mesh].intersect_segment(from, back * at):
				return "%s of %s is in front of her" % [mesh.name, mesh.get_parent().name]
	return ""


func tilt(main: Node3D) -> float:
	return rad_to_deg(asin(main.camera.global_basis.z.y))


func turned_away(main: Node3D) -> float:
	var eye: Vector3 = main.camera.global_position - main.belfy.global_position
	return absf(rad_to_deg(Vector2.from_angle(main.belfy.heading).angle_to(Vector2(eye.x, -eye.z))))
