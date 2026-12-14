@tool
extends Node3D
# Builds the room from one Room Size slider, puts the camera above it,
# moves the nest when Belfy lands on it gently, and runs her pout meter and moods.

const GOAL_RADIUS := 0.25
const GENTLE_SPEED := 0.2
const NEST_MARGIN := 0.5
const BOX_CLEARANCE := 0.4 # the nest stays this far from every box
const BOX_HEIGHT := 0.5
const MAX_NEST_TRIES := 1000
const CAMERA_PITCH := deg_to_rad(55.0)
const CAMERA_MARGIN := 0.03
const CAMERA_TOP_MARGIN := 0.14
const CAMERA_AIM_HEIGHT := 1.1
const CAMERA_STEP := 0.1
const CAMERA_MAX_AWAY := 100.0
const BRAIN_DT := 0.1 # seconds between her brain's picks, the same as DT in ../python/belfy_env.py
const BRAIN_PATH := "res://brain/belfy_brain.json" # written by ../python/export_brain.py
const LAYOUT_PATH := "res://fixtures/obs_cases.json" # written by ../python/make_fixtures.py: the same 3 boxes Python checks against
const HOMES_PATHS := ["res://fixtures/homes.json", "res://tests/homes_sample.json"]

## How big the square room is, in meters. Belfy's brain was trained in a 4 m room.
@export_range(2.0, 10.0, 0.5, "suffix:m") var room_size := 4.0:
	set(value):
		room_size = value
		if is_node_ready():
			_build_room()

@export_range(2.0, 10.0, 0.5, "suffix:m") var room_depth := 4.0:
	set(value):
		room_depth = value
		if is_node_ready():
			_build_room()

@onready var belfy = $Belfy
@onready var boxes_node: Node3D = $Boxes
@onready var goal: Node3D = $Goal
@onready var camera: Camera3D = $Camera
@onready var you: Node3D = $You
@onready var mood_label: Label = $HUD/Mood

const NUDGE_EVERY := 2.0 # seconds between nudges while you look tired
const DONE_JOY := 1.5 # seconds of happy wiggle when you finish

var state := {} # pout, forgive, last_hi (see BelfySave)
var vibe := "" # "", "focused", "tired" or "frustrated": keys 1, 2, 3 stand in for your face
var next_nudge := 0.0
var brain := BelfyBrain.new()
var brain_ok := false # the brain file loaded
var brain_on := false # key B: her trained brain flies her (WASD still takes over)
var brain_frames := 0 # physics frames since the brain was switched on
var home := {}
var desk := Vector2.ZERO # where focused Belfy settles: picked in _build_room so she can reach it


func _enter_tree() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--room="):
			_set_room_from(arg.trim_prefix("--room="))
		elif arg.begins_with("--home="):
			_set_home_from(arg.trim_prefix("--home="))


func _set_room_from(text: String) -> bool:
	var size := text.split("x")
	if size.size() != 2 or not size[0].is_valid_float() or not size[1].is_valid_float() or float(size[0]) <= 0.0 or float(size[1]) <= 0.0:
		push_error("--room needs a width and a depth like --room=6x5, not '%s', so the room stays as it is" % text)
		return false
	room_size = float(size[0])
	room_depth = float(size[1])
	return true


func _set_home_from(text: String) -> bool:
	var parts := text.split(":")
	if parts.size() == 2 and parts[0].is_valid_int() and parts[1].is_valid_int():
		for h in homes():
			if h.seed == int(parts[0]) and h.level == int(parts[1]):
				show_home(h)
				return true
	push_error("--home needs the SEED:LEVEL of a home in %s like --home=1:3, not '%s', so the room stays as it is" % [HOMES_PATHS, text])
	return false


func homes() -> Array:
	for path in HOMES_PATHS:
		if FileAccess.file_exists(path):
			var data = JSON.parse_string(FileAccess.get_file_as_string(path))
			return data.homes if data is Dictionary and data.has("homes") else []
	return []


func show_home(h: Dictionary) -> void:
	home = h
	room_size = h.size[0]
	room_depth = h.size[1]


func _ready() -> void:
	_build_room()
	if not Engine.is_editor_hint():
		for arg in OS.get_cmdline_user_args(): # debug only: --demo=NAME plays demo.gd with its own save file
			if arg.begins_with("--demo="):
				BelfySave.path = "user://belfy_demo_save.json"
				DirAccess.remove_absolute(BelfySave.path)
				var demo := preload("res://demo.gd").new()
				demo.demo_name = arg.trim_prefix("--demo=")
				add_child(demo)
				break # one demo at a time
		brain_ok = brain.load(BRAIN_PATH) # if it can't load, B does nothing and the HUD says brain: off
		if home.is_empty():
			_new_goal()
		state = BelfySave.load_state(_now())
		BelfySave.save_state(state) # so time away counts even if the game is stopped from the editor


func _physics_process(_dt: float) -> void:
	if Engine.is_editor_hint():
		return
	if landed() and vibe == "" and _pout() < 50.0:
		print("Nest reached!")
		_new_goal()
	if brain_on:
		if brain_frames % roundi(BRAIN_DT * Engine.physics_ticks_per_second) == 0: # a new pick every 0.1 s, counted in physics frames
			var obs := BelfyObs.compute(belfy.pos, belfy.heading, belfy.vel, _goal_pos(), belfy.boxes, belfy.room)
			belfy.brain_drive = BelfyBrain.MOVES[brain.pick(brain.observe(obs))]
		brain_frames += 1
	var where := BelfyMood.target_for(vibe, _pout())
	belfy.target = {"you": _you_pos() + Vector2(0, 0.35), "desk": desk, "nest": _goal_pos()}[where]
	belfy.pout_turn = BelfyMood.turn_away(_pout()) if vibe == "" else 0.0
	var near: bool = belfy.pos.distance_to(belfy.target) < 0.3
	if near and vibe == "frustrated":
		belfy.hug = 1.0 # keeps hugging while you look frustrated
	if near and vibe == "tired" and _now() >= next_nudge:
		belfy.nudge = 0.6
		next_nudge = _now() + NUDGE_EVERY
	var hmph := " (hmph)" if _pout() >= 80.0 or (_pout() >= 50.0 and vibe in ["tired", "frustrated"]) else ""
	mood_label.text = "Belfy: %s%s   pout %d   you look: %s   brain: %s" % [BelfyMood.mood_name(_pout()), hmph, int(_pout()), vibe if vibe != "" else "away", "on" if brain_on else "off"]


func _process(_delta: float) -> void:
	_shadow_under_belfy()


func _unhandled_key_input(event: InputEvent) -> void:
	if Engine.is_editor_hint():
		return
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	match event.keycode:
		KEY_R:
			_new_goal()
		KEY_B:
			brain_on = not brain_on and brain_ok
			brain_frames = 0
			brain.reset()
			belfy.brain_on = brain_on
		KEY_H: # say hi
			var after := BelfyMood.say_hi(state.pout, state.forgive, _days_away())
			state = {"pout": after.x, "forgive": after.y, "last_hi": _now()}
			BelfySave.save_state(state)
		KEY_T: # pretend a whole day went by without a hello
			state.last_hi -= BelfySave.DAY
			BelfySave.save_state(state)
		KEY_1:
			vibe = "focused"
		KEY_2:
			vibe = "tired"
		KEY_3:
			vibe = "frustrated"
		KEY_0: # done studying
			vibe = ""
			belfy.joy = DONE_JOY


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST and not Engine.is_editor_hint():
		BelfySave.save_state(state)


func _build_room() -> void:
	var s := Vector2(room_size, room_depth)
	var mid := Vector3(s.x / 2, 0, -s.y / 2)
	$Floor.mesh.size = Vector3(s.x, 0.1, s.y)
	$Floor.position = mid + Vector3(0, -0.05, 0)
	$WallSouth.mesh.size = Vector3(s.x + 0.2, 0.4, 0.1)
	$WallEast.mesh.size = Vector3(0.1, 0.4, s.y)
	$WallSouth.position = Vector3(s.x / 2, 0.15, 0.05)
	$WallNorth.position = Vector3(s.x / 2, 0.15, -s.y - 0.05)
	$WallWest.position = Vector3(-0.05, 0.15, -s.y / 2)
	$WallEast.position = Vector3(s.x + 0.05, 0.15, -s.y / 2)
	_frame_room(s)
	_build_boxes()
	$Decor.build(s, belfy.boxes, home)
	var at_home := not home.is_empty()
	belfy.room = s
	belfy.pos = Vector2(home.start[0], home.start[1]) if at_home else s / 2
	belfy.vel = Vector2.ZERO
	belfy.step(0, 0, 0) # draw her in the middle
	_shadow_under_belfy()
	you.position = Vector3(s.x / 2, 0.01, -0.3)
	var nest := Vector2(home.nest[0], home.nest[1]) if at_home else _goal_pos().clamp(Vector2(NEST_MARGIN, NEST_MARGIN), s - Vector2(NEST_MARGIN, NEST_MARGIN))
	goal.position = Vector3(nest.x, 0.01, -nest.y)
	if not at_home and not _clear_of_boxes(nest):
		_new_goal()
	_pick_desk()


func _frame_room(s: Vector2) -> void:
	var mid := Vector3(s.x / 2, CAMERA_AIM_HEIGHT, -s.y / 2)
	var corners := [Vector3(0, 0, 0), Vector3(s.x, 0, 0), Vector3(0, 0, -s.y), Vector3(s.x, 0, -s.y), Vector3(0, $Decor.WALL_HEIGHT, -s.y), Vector3(s.x, $Decor.WALL_HEIGHT, -s.y)]
	corners.append_array(_piece_tops())
	var view := Rect2(Vector2.ZERO, get_viewport().get_visible_rect().size)
	view = view.grow_individual(-CAMERA_MARGIN * view.size.x, -CAMERA_TOP_MARGIN * view.size.y, -CAMERA_MARGIN * view.size.x, -CAMERA_MARGIN * view.size.y)
	var away := 0.0
	while away < CAMERA_MAX_AWAY:
		away += CAMERA_STEP
		camera.look_at_from_position(mid + Vector3(0, sin(CAMERA_PITCH), cos(CAMERA_PITCH)) * away, mid)
		if corners.all(func(c): return not camera.is_position_behind(c) and view.has_point(camera.unproject_position(c))):
			return
	push_warning("the camera can't fit a %s by %s m room" % [s.x, s.y])


func _piece_tops() -> Array:
	var tops := []
	for f in home.get("furniture", []):
		for x in [f.rect[0], f.rect[2]]:
			for y in [f.rect[1], f.rect[3]]:
				tops.append(Vector3(x, $Decor.HEIGHTS[f.type], -y))
	return tops


func _shadow_under_belfy() -> void:
	$Shadow.position = Vector3(belfy.pos.x, 0.025, -belfy.pos.y)


func _pick_desk() -> void:
	var spots := [_you_pos() + Vector2(0.7, 0.3), Vector2(room_size - NEST_MARGIN, NEST_MARGIN), Vector2(NEST_MARGIN, NEST_MARGIN)]
	for spot in spots:
		desk = spot
		if _desk_is_reachable(spot):
			return
	push_error("no desk spot is clear of the boxes")


func _desk_is_reachable(p: Vector2) -> bool:
	for b in belfy.boxes:
		if belfy.gap_to_box(b, p) < belfy.RADIUS:
			return false
	return p.x >= belfy.RADIUS and p.x <= room_size - belfy.RADIUS and p.y >= belfy.RADIUS and p.y <= room_depth - belfy.RADIUS


func _build_boxes() -> void: # Level 2: solid boxes, same as the Python room (belfy.gd stops her at them)
	belfy.boxes = []
	for old in boxes_node.get_children():
		old.free()
	if not home.is_empty():
		belfy.boxes = home.furniture.map(func(f): return f.rect) + home.walls
		return
	var data = JSON.parse_string(FileAccess.get_file_as_string(LAYOUT_PATH))
	if not (data is Dictionary and data.has_all(["layout", "rooms"])):
		push_error("no box layout in " + LAYOUT_PATH + ", run make_fixtures.py in sim/python")
		return
	var room := Vector2(room_size, room_depth)
	if room == Vector2(BelfyObs.ROOM, BelfyObs.ROOM):
		belfy.boxes = data.layout
	for r in data.rooms:
		if room == Vector2(r.size[0], r.size[1]):
			belfy.boxes = r.layout
	if belfy.boxes.is_empty():
		push_warning("no box layout is made for a %s by %s m room, so it has no boxes" % [room_size, room_depth])
		return
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.82, 0.62, 0.42)
	for b in belfy.boxes:
		var mesh := BoxMesh.new()
		mesh.size = Vector3(b[2] - b[0], BOX_HEIGHT, b[3] - b[1])
		mesh.material = mat
		var box := MeshInstance3D.new()
		box.mesh = mesh
		box.position = Vector3((b[0] + b[2]) / 2, BOX_HEIGHT / 2, -(b[1] + b[3]) / 2)
		boxes_node.add_child(box)


func _clear_of_boxes(p: Vector2) -> bool:
	for b in belfy.boxes:
		if belfy.gap_to_box(b, p) < BOX_CLEARANCE:
			return false
	return true


func landed() -> bool: # the same rule as Python: close to the nest and slow
	return belfy.pos.distance_to(_goal_pos()) < GOAL_RADIUS and belfy.vel.length() < GENTLE_SPEED


func _goal_pos() -> Vector2:
	return Vector2(goal.position.x, -goal.position.z)


func _new_goal() -> void:
	brain.reset() # a new nest is a new trip, so her brain forgets the last one
	var far := Vector2(room_size, room_depth) - Vector2(NEST_MARGIN, NEST_MARGIN)
	for i in MAX_NEST_TRIES:
		var spot := Vector2(randf_range(NEST_MARGIN, far.x), randf_range(NEST_MARGIN, far.y))
		if _clear_of_boxes(spot):
			goal.position = Vector3(spot.x, 0.01, -spot.y)
			return
	push_error("no nest spot is %s m from every box, the nest stays where it was" % BOX_CLEARANCE)


func _you_pos() -> Vector2:
	return Vector2(you.position.x, -you.position.z)


func _now() -> float:
	return Time.get_unix_time_from_system()


func _days_away() -> float:
	return BelfySave.days_between(state.last_hi, _now())


func _pout() -> float:
	return BelfyMood.pout_after(state.pout, _days_away())
