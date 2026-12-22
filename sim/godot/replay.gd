extends Node
# Plays a saved Python trip: Belfy follows the exact path the Python brain flew, one sim step every FRAMES_PER_STEP frames.
# Run: godot --path sim/godot -- --replay=C:/path/trip.json   (add --quit-at-end to stop when she is done)

const FRAMES_PER_STEP := 2
const HOLD_FRAMES := 90

var frame := 0


const TRAIL_EVERY := 6
const LEVEL_COLORS: Array[Color] = [Color(0.9, 0.1, 0.1), Color(1.0, 0.55, 0.1), Color(0.55, 0.55, 0.55), Color(0.6, 0.95, 0.55), Color(0.1, 0.75, 0.2)]

var trail_mats: Array[StandardMaterial3D] = []
const CLOSE := Vector3(0.0, 5.0, 3.0)
var shot_dir := ""
var shot_at: Array = []
var shots: Array = []


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--shots="):
			shot_dir = arg.trim_prefix("--shots=")
		elif arg.begins_with("--at="):
			shot_at = Array(arg.trim_prefix("--at=").split(",")).map(func(s): return int(s))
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
	for color in LEVEL_COLORS:
		var mat := StandardMaterial3D.new()
		mat.albedo_color = color
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		trail_mats.append(mat)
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
		dot.mesh.material = trail_mats[_strongest_level(frame / FRAMES_PER_STEP) + 2]
		dot.position = Vector3(p[0], 0.05, -p[1])
		add_child(dot)
	var step := frame / FRAMES_PER_STEP
	if shot_dir != "" and frame % FRAMES_PER_STEP == 0 and step < path.size() and shot_at.has(step):
		shot_at.erase(step)
		set_physics_process(false)
		await _shoot(step)
		set_physics_process(true)
	frame += 1
	if frame > path.size() * FRAMES_PER_STEP + HOLD_FRAMES and "--quit-at-end" in OS.get_cmdline_user_args():
		get_tree().quit()


func _strongest_level(step: int) -> int:
	var levels: Array = get_parent().replay.get("levels", [])
	var best := 0
	for i in range(maxi(step - TRAIL_EVERY + 1, 0), mini(step + 1, levels.size())):
		var lv := clampi(int(levels[i]), -2, 2)
		if absi(lv) > absi(best) or (absi(lv) == absi(best) and lv < best):
			best = lv
	return best


func _shoot(step: int) -> void:
	var cam: Camera3D = get_parent().camera
	var wide := cam.transform
	await _save(step, "wide")
	var her: Vector3 = get_parent().belfy.position
	cam.look_at_from_position(her + CLOSE, her)
	await _save(step, "close")
	cam.transform = wide


func _save(step: int, view: String) -> void:
	for i in 3:
		await get_tree().process_frame
	var file := shot_dir.path_join("step%05d_%s.png" % [step, view])
	DirAccess.make_dir_recursive_absolute(shot_dir)
	var tex := get_viewport().get_texture()
	var image := tex.get_image() if tex else null
	var ok := image != null and image.save_png(file) == OK
	var cam: Camera3D = get_parent().camera
	shots.append({"file": file, "ok": ok, "step": step, "her": get_parent().belfy.pos, "eye": cam.global_position, "at": cam.global_position - cam.global_basis.z * cam.global_position.distance_to(get_parent().belfy.position)})
	print(("saved " if ok else "FAIL could not save ") + file)
