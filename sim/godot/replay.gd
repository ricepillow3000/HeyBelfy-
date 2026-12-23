extends Node
# Plays a saved Python trip: Belfy follows the exact path the Python brain flew, one sim step every FRAMES_PER_STEP frames.
# Run: godot --path sim/godot -- --replay=C:/path/trip.json   (add --quit-at-end to stop when she is done)

const FRAMES_PER_STEP := 2
const HOLD_FRAMES := 90
const CUT := 1.2
const ABOVE_CUT := ["Header", "Door", "Head", "Glass", "Curtain"]
const FOLLOW_EYE := Vector3(0.0, 6.5, 3.2)
const FOLLOW_EASE := 0.08
const STEP_SECONDS := 0.1
const GENTLE_SPEED := 0.12
const SLOW_ADVANCE := 1.0 / 6.0
const FLOAT_HEIGHT := 1.1
const PARTS_EYE := Vector3(0.0, 0.6, 1.4)
const PARTS_CLOSE := Vector3(1.0, 0.35, -0.85)
const SENSORS := ["sensor1", "sensor2"]
const BEAM_ACROSS := 0.005
const STOP_M := 0.45
const SLOW_M := 0.9
const TOUCH_SHOWN := 10

var at := 0.0
var next_dot := 0
var held := 0
var every := 1
var follow := false
var aim := Vector3.ZERO
var speed_label := Label.new()
var parts: BelfyParts
var beams: Array[MeshInstance3D] = []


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
		elif arg.begins_with("--from="):
			at = float(arg.trim_prefix("--from="))
			next_dot = int(at)
	var trip: Dictionary = get_parent().replay
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--every="):
			every = maxi(1, int(arg.trim_prefix("--every=")))
	follow = "--follow" in OS.get_cmdline_user_args()
	var big := maxf(trip.room[0], trip.room[1])
	get_parent().camera.fov = 40.0
	get_parent().camera.look_at_from_position(Vector3(trip.room[0] / 2, 1.75 * big, 0.3 * big), Vector3(trip.room[0] / 2, 0, -trip.room[1] / 2))
	var house: Node3D = null
	if trip.has("real"):
		house = load("res://real_house.gd").new()
		house.name = "House"
		get_parent().add_child(house)
		house.build_real(trip.real)
		for old in ["Floor", "WallSouth", "WallNorth", "WallWest", "WallEast", "Goal", "You"]:
			get_parent().get_node(old).visible = false
	elif trip.has("shell"):
		house = preload("res://house.gd").new()
		house.name = "House"
		get_parent().add_child(house)
		house.build_house(trip)
	if house != null:
		get_parent().get_node("HUD/Help").visible = false
	for color in LEVEL_COLORS:
		var mat := StandardMaterial3D.new()
		mat.albedo_color = color
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		trail_mats.append(mat)
	get_parent().belfy.set_physics_process(false)
	if trip.has("powers"):
		return _wear_parts()
	var rays := LidarView.new()
	rays.name = "LidarView"
	if trip.has("lidar_rays"):
		rays.num_rays = int(trip.lidar_rays)
		rays.max_range = float(trip.lidar_range)
	get_parent().belfy.add_child(rays)
	get_parent().mood_label.text = "REPLAY of the Python brain, home %d level %d: %s" % [trip.get("seed"), trip.get("level"), "landed" if trip.get("landed") else "did not land"]
	if follow:
		_film_setup(house)


func _film_setup(house: Node3D) -> void:
	get_parent().boxes_node.visible = false
	get_parent().get_node("HUD/Help").visible = false
	if house != null:
		for wall in house.find_children("Wall*", "MeshInstance3D", false, false):
			var tall: float = wall.mesh.size.y
			if tall > CUT:
				wall.scale.y = CUT / tall
				wall.position.y = CUT / 2
		for node in house.find_children("*", "Node3D", true, false):
			if ABOVE_CUT.any(func(n): return node.name.begins_with(n)) or node.name.ends_with("_art"):
				node.visible = false
	get_parent().camera.fov = 55.0
	var p: Array = get_parent().replay.path[0]
	aim = Vector3(p[0], 0.0, -p[1])
	get_parent().camera.look_at_from_position(aim + FOLLOW_EYE, aim)
	speed_label.add_theme_font_size_override("font_size", 34)
	speed_label.add_theme_color_override("font_color", Color.WHITE)
	speed_label.add_theme_color_override("font_outline_color", Color.BLACK)
	speed_label.add_theme_constant_override("outline_size", 8)
	speed_label.position = Vector2(24, 96)
	get_parent().get_node("HUD").add_child(speed_label)


func _wear_parts() -> void:
	follow = false
	var belfy: Node3D = get_parent().belfy
	for shape in belfy.get_children():
		shape.free()
	parts = BelfyParts.new()
	parts.name = "BelfyParts"
	parts.set_process(false)
	belfy.add_child(parts)
	for sensor in SENSORS:
		var eye := Node3D.new()
		eye.position = parts.find_child(sensor, true, false).position
		eye.rotation.y = atan2(-eye.position.z, eye.position.x)
		belfy.add_child(eye)
		var beam := MeshInstance3D.new()
		beam.name = "Beam_" + sensor
		beam.mesh = BoxMesh.new()
		beam.material_override = StandardMaterial3D.new()
		beam.material_override.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		eye.add_child(beam)
		beams.append(beam)
	var world: WorldEnvironment = get_parent().get_node("WorldEnvironment")
	world.environment = world.environment.duplicate()
	world.environment.sky = Sky.new()
	world.environment.sky.sky_material = ProceduralSkyMaterial.new()
	world.environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	_film_setup(null)
	speed_label.add_theme_font_size_override("font_size", 24)
	speed_label.position.y = 24
	get_parent().mood_label.visible = false
	_fly_parts()
	aim = belfy.position


func _fly_parts() -> void:
	var trip: Dictionary = get_parent().replay
	var now := minf(at, trip.path.size() - 1)
	var i := int(now)
	var to := mini(i + 1, trip.path.size() - 1)
	var part := now - i
	var a: Array = trip.path[i]
	var b: Array = trip.path[to]
	var belfy = get_parent().belfy
	belfy.pos = Vector2(a[0], a[1]).lerp(Vector2(b[0], b[1]), part)
	belfy.heading = lerpf(a[2], b[2], part)
	belfy.position = Vector3(belfy.pos.x, FLOAT_HEIGHT, -belfy.pos.y)
	belfy.rotation = Vector3(0.0, belfy.heading, 0.0)
	var power: Array = trip.powers[i]
	var next: Array = trip.powers[to]
	parts.pose(lerpf(power[0], next[0], part), lerpf(power[1], next[1], part), now * STEP_SECONDS * BelfyParts.FLAP_HZ)
	var words: Array[String] = []
	for k in beams.size():
		var read: float = trip.reads[i][k]
		beams[k].visible = read <= trip.sees_m
		beams[k].mesh.size = Vector3(read, BEAM_ACROSS, BEAM_ACROSS)
		beams[k].position.x = read / 2
		beams[k].material_override.albedo_color = Color.RED if read < STOP_M else Color.ORANGE if read < SLOW_M else Color.LIME_GREEN
		words.append("%.2f m" % read if read <= trip.sees_m else "nothing near")
	speed_label.text = "home %d, %.0f s\n%s, %.2f m/s\nfront %s\nleft %s" % [trip.seed, now * STEP_SECONDS, trip.modes[i], trip.speed[i], words[0], words[1]]
	var touch: float = trip.hits.slice(maxi(i - TOUCH_SHOWN, 0), i + 1).max()
	if touch >= 0.001:
		speed_label.text += "\ntouch at %.3f m/s" % touch
	aim = aim.lerp(belfy.position, FOLLOW_EASE)
	get_parent().camera.look_at_from_position(aim + PARTS_EYE, aim)


func _physics_process(dt: float) -> void:
	var trip: Dictionary = get_parent().replay
	var path: Array = trip.path
	var i := mini(int(at), path.size() - 1)
	var p: Array = path[i]
	var belfy = get_parent().belfy
	if parts:
		_fly_parts()
	else:
		belfy.pos = Vector2(p[0], p[1])
		belfy.heading = p[2]
		belfy._show(dt, 0.0)
	_walk(i)
	if i >= next_dot:
		next_dot += TRAIL_EVERY
		var dot := MeshInstance3D.new()
		dot.name = "TrailDot%d" % i
		dot.mesh = SphereMesh.new()
		dot.mesh.radius = 0.06
		dot.mesh.height = 0.12
		dot.mesh.material = trail_mats[_strongest_level(i) + 2]
		dot.position = Vector3(p[0], 0.05, -p[1])
		add_child(dot)
	if shot_dir != "":
		for step in shot_at.duplicate():
			if step <= i:
				shot_at.erase(step)
				set_physics_process(false)
				await _shoot(i)
				set_physics_process(true)
	var advance := every * dt / STEP_SECONDS if parts else float(every) / FRAMES_PER_STEP
	if follow:
		var speed: float = trip.speed[i] if trip.has("speed") else 0.0
		var gentle := speed < GENTLE_SPEED and i > 0
		if gentle:
			advance = minf(advance, SLOW_ADVANCE)
		aim = aim.lerp(Vector3(p[0], 0.0, -p[1]), FOLLOW_EASE)
		get_parent().camera.look_at_from_position(aim + FOLLOW_EYE, aim)
		var done := ("   LANDED at the nest" if trip.get("landed") else "   did not land") if i == path.size() - 1 else ("   gentle" if gentle else "")
		speed_label.add_theme_color_override("font_color", Color(0.55, 1.0, 0.55) if gentle or i == path.size() - 1 else Color.WHITE)
		speed_label.text = "speed %.2f m/s%s\nstep %d of %d   (%.0fx real time)" % [speed, done, i, path.size() - 1, STEP_SECONDS * advance * Engine.physics_ticks_per_second]
	at += advance
	if i == path.size() - 1:
		held += 1
	if held > HOLD_FRAMES and "--quit-at-end" in OS.get_cmdline_user_args():
		get_tree().quit()


func _walk(step: int) -> void:
	var trip: Dictionary = get_parent().replay
	var walks: Array = trip.get("walks", [])
	if walks.is_empty():
		return
	var now: Array = walks[mini(step, walks.size() - 1)]
	var boxes: Array = get_parent().belfy.boxes
	for j in now.size():
		var x: float = now[j][0]
		var y: float = now[j][1]
		var person: Node3D = get_parent().get_node("House/Person%d" % j)
		person.position = Vector3(x, person.position.y, -y)
		person.rotation.y = now[j][2]
		var r: Array = trip.people[j].rect
		var half := Vector2(r[2] - r[0], r[3] - r[1]) / 2
		if absf(sin(now[j][2] - trip.people[j].turn)) > 0.5:
			half = Vector2(half.y, half.x)
		var row := boxes.size() - now.size() + j
		boxes[row] = [x - half.x, y - half.y, x + half.x, y + half.y]
		var drawn: MeshInstance3D = get_parent().boxes_node.get_child(row)
		drawn.mesh.size = Vector3(2 * half.x, drawn.mesh.size.y, 2 * half.y)
		drawn.position = Vector3(x, drawn.position.y, -y)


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
	cam.look_at_from_position(her + (PARTS_CLOSE.rotated(Vector3.UP, get_parent().belfy.rotation.y) if parts else CLOSE), her)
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
