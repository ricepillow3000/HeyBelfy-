extends Node3D

const STEP := 0.1
const FLY_HEIGHT := 1.25
const BODY := 0.6
const EYE_UP := 0.45
const BACK := 2.0
const NEAR := 0.7
const WALK := 2.0
const SETTLE := 90
const SHARP := 1200.0

var trip := {}
var house: Node3D
var belfy: Node3D
var beams: LidarView
var camera := Camera3D.new()
var words := Label.new()
var clock := 0.0
var playing := true
var view := "ride"
var look := Vector2(0.0, -0.1)
var zoom := BACK
var turn := 0.0
var grow := 1.0
var shots: Array = []
var measure := 0.0
var times := PackedFloat64Array()


func _ready() -> void:
	get_window().hdr_output_requested = false
	get_viewport().use_hdr_2d = false
	get_viewport().msaa_3d = Viewport.MSAA_2X
	get_viewport().use_taa = true
	get_viewport().size_changed.connect(_keep_fast)
	_keep_fast()
	var file := "res://fixtures/live_trip.json"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--trip="):
			file = arg.trim_prefix("--trip=")
		elif arg.begins_with("--shot="):
			shots.append(arg.trim_prefix("--shot=").split(",", true, 2))
		elif arg.begins_with("--measure="):
			measure = float(arg.trim_prefix("--measure="))
	trip = JSON.parse_string(FileAccess.get_file_as_string(file))
	house = preload("res://live_house.gd").new()
	house.name = "House"
	add_child(house)
	house.build_real(trip.real)
	belfy = preload("res://belfy.gd").new()
	belfy.name = "Belfy"
	add_child(belfy)
	belfy.set_physics_process(false)
	belfy.room = Vector2(trip.room[0], trip.room[1])
	belfy.boxes = trip.boxes
	var size: Vector3 = house._bounds(belfy.get_child(0), Transform3D.IDENTITY).size
	grow = BODY / maxf(size.x, size.z)
	for part in belfy.find_children("*", "MeshInstance3D", true, false):
		part.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	beams = LidarView.new()
	beams.num_rays = int(trip.lidar_rays)
	beams.max_range = float(trip.lidar_range)
	belfy.add_child(beams)
	beams.material_override.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	beams.material_override.albedo_color = Color(0.8, 0.8, 0.8, 0.3)
	beams.position.y = FLY_HEIGHT - LidarView.HEIGHT
	camera.fov = 70.0
	camera.near = 0.03
	add_child(camera)
	camera.make_current()
	_write_words()
	show_at(0.0)
	turn = belfy.heading
	_aim(1.0)
	if not shots.is_empty():
		_shoot()


func _keep_fast() -> void:
	var tall := get_viewport().get_visible_rect().size.y
	get_viewport().scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2 if tall > SHARP else Viewport.SCALING_3D_MODE_BILINEAR
	get_viewport().scaling_3d_scale = minf(1.0, SHARP / tall)


func _write_words() -> void:
	var hud := CanvasLayer.new()
	add_child(hud)
	var keys := Label.new()
	keys.text = "Space pause   R start over   C change view   L beams   drag look   wheel zoom   W A S D Q E fly   Esc close"
	for label in [words, keys]:
		label.add_theme_font_size_override("font_size", 15)
		label.add_theme_color_override("font_color", Color(0.92, 0.91, 0.88))
		label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
		label.add_theme_constant_override("outline_size", 6)
		hud.add_child(label)
	words.position = Vector2(16, 10)
	keys.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT, Control.PRESET_MODE_MINSIZE, 12)


func show_at(seconds: float) -> void:
	var path: Array = trip.path
	var last: int = path.size() - 1
	clock = clampf(seconds, 0.0, last * STEP)
	var i := mini(int(clock / STEP + 1e-6), last)
	var j := mini(i + 1, last)
	var part := clampf(clock / STEP - i, 0.0, 1.0)
	belfy.pos = Vector2(path[i][0], path[i][1]).lerp(Vector2(path[j][0], path[j][1]), part)
	belfy.heading = lerp_angle(path[i][2], path[j][2], part)
	belfy.vel = Vector2.from_angle(belfy.heading) * trip.speed[i]
	belfy._show(get_process_delta_time(), 0.0)
	belfy.position = Vector3(belfy.pos.x, FLY_HEIGHT, -belfy.pos.y)
	belfy.scale = Vector3.ONE * grow
	var end := ("  she reached her charger" if trip.landed else "  she ran out of time") if i == last else ""
	words.text = "This is a saved simulator flight, played at real speed. It is not the real robot.\nBrain: %s, trained in the simulator\nSenses: %d laser beams all around her that see %d m, plus feeling a touch\n%d of %d seconds   %.2f m/s%s" % [
		trip.get("brain", "not named in this file"), trip.lidar_rays, trip.lidar_range, clock, last * STEP, trip.speed[i], end]


func _process(dt: float) -> void:
	if playing:
		show_at(clock + dt)
	if view == "free":
		var go := Vector3(_key(KEY_D) - _key(KEY_A), _key(KEY_E) - _key(KEY_Q), _key(KEY_S) - _key(KEY_W))
		camera.position += camera.basis * go * WALK * dt
	_aim(1.0 - exp(-3.0 * dt))
	if measure > 0.0:
		times.append(dt)
		if clock >= measure:
			_report()


func _key(code: Key) -> float:
	return float(Input.is_physical_key_pressed(code))


func _aim(ease_: float) -> void:
	turn = lerp_angle(turn, belfy.heading, ease_)
	if view == "free":
		camera.rotation = Vector3(look.y, look.x, 0)
	elif view == "top":
		var mid := Vector3(trip.room[0] / 2, 0, -trip.room[1] / 2)
		camera.look_at_from_position(mid + Vector3(0, maxf(trip.room[0], trip.room[1]) * 0.85, 0.01), mid)
	else:
		var back := Vector2.from_angle(turn + look.x + PI)
		var far := NEAR
		while far < zoom and not _blocked(belfy.pos + back * (far + 0.15)):
			far += 0.05
		var eye: Vector2 = belfy.pos + back * far
		camera.look_at_from_position(Vector3(eye.x, clampf(FLY_HEIGHT + EYE_UP - look.y * 1.5 - 0.15, 0.3, trip.real.ceiling - 0.2), -eye.y), belfy.position)


func _blocked(p: Vector2) -> bool:
	return trip.boxes.any(func(b): return p.x > b[0] and p.x < b[2] and p.y > b[1] and p.y < b[3])


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and event.button_mask != 0:
		look = Vector2(look.x - event.relative.x * 0.005, clampf(look.y - event.relative.y * 0.005, -1.4, 1.4))
	elif event is InputEventMouseButton and event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		zoom = clampf(zoom + (0.2 if event.button_index == MOUSE_BUTTON_WHEEL_DOWN else -0.2), NEAR, 5.0)
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.physical_keycode:
			KEY_SPACE:
				playing = not playing
			KEY_R:
				show_at(0.0)
			KEY_C:
				_change_view({"ride": "free", "free": "top", "top": "ride"}[view])
			KEY_L:
				beams.show_rays = not beams.show_rays
			KEY_ESCAPE:
				get_tree().quit()


func _change_view(to: String) -> void:
	look = Vector2(camera.rotation.y, camera.rotation.x) if to == "free" else Vector2(0.0, -0.1)
	view = to


func _shoot() -> void:
	playing = false
	for shot in shots:
		show_at(float(shot[0]))
		_change_view(shot[1])
		turn = belfy.heading
		_aim(1.0)
		for i in SETTLE:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var image := get_viewport().get_texture().get_image()
		print("saved " if image.save_png(shot[2]) == OK else "FAIL could not save ", shot[2])
	get_tree().quit()


func _report() -> void:
	var sorted := Array(times.slice(30))
	sorted.sort()
	var total: float = sorted.reduce(func(a, b): return a + b, 0.0)
	print("measured %d frames in %.1f s at %s on %s, %s: %.0f frames a second, slowest 1 in 100 at %.0f, HDR output %s" % [
		sorted.size(), total, get_viewport().get_visible_rect().size, RenderingServer.get_video_adapter_name(), RenderingServer.get_current_rendering_method(), sorted.size() / total, 1.0 / sorted[int(sorted.size() * 0.99)], "on" if DisplayServer.window_is_hdr_output_enabled() else "off"])
	get_tree().quit()
