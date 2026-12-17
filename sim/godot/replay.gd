extends Node
# Plays a saved Python trip: Belfy follows the exact path the Python brain flew, one sim step every FRAMES_PER_STEP frames.
# Run: godot --path sim/godot -- --replay=C:/path/trip.json   (add --quit-at-end to stop when she is done)

const FRAMES_PER_STEP := 2
const HOLD_FRAMES := 90

var frame := 0


const TRAIL_EVERY := 6

var trail_mat := StandardMaterial3D.new()


func _ready() -> void:
	var trip: Dictionary = get_parent().replay
	var big := maxf(trip.room[0], trip.room[1])
	get_parent().camera.fov = 40.0
	get_parent().camera.look_at_from_position(Vector3(trip.room[0] / 2, 1.75 * big, 0.3 * big), Vector3(trip.room[0] / 2, 0, -trip.room[1] / 2))
	if trip.has("shell"):
		var house := preload("res://house.gd").new()
		house.name = "House"
		get_parent().add_child(house)
		house.build_house(trip)
		get_parent().get_node("HUD/Help").visible = false
	trail_mat.albedo_color = Color(0.2, 0.45, 1.0)
	trail_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	get_parent().belfy.set_physics_process(false)
	var rays := LidarView.new()
	rays.name = "LidarView"
	get_parent().belfy.add_child(rays)
	get_parent().mood_label.text = "REPLAY of the Python brain, home %d level %d: %s" % [trip.get("seed"), trip.get("level"), "landed" if trip.get("landed") else "did not land"]


func _physics_process(dt: float) -> void:
	var path: Array = get_parent().replay.path
	var p: Array = path[mini(frame / FRAMES_PER_STEP, path.size() - 1)]
	var belfy = get_parent().belfy
	belfy.pos = Vector2(p[0], p[1])
	belfy.heading = p[2]
	belfy._show(dt, 0.0)
	if frame % (FRAMES_PER_STEP * TRAIL_EVERY) == 0 and frame / FRAMES_PER_STEP < path.size():
		var dot := MeshInstance3D.new()
		dot.name = "TrailDot%d" % frame
		dot.mesh = SphereMesh.new()
		dot.mesh.radius = 0.06
		dot.mesh.height = 0.12
		dot.mesh.material = trail_mat
		dot.position = Vector3(p[0], 0.05, -p[1])
		add_child(dot)
	frame += 1
	if frame > path.size() * FRAMES_PER_STEP + HOLD_FRAMES and "--quit-at-end" in OS.get_cmdline_user_args():
		get_tree().quit()
