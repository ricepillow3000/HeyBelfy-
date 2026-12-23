@tool
extends Node3D
# Opens her real apartment (home.tscn) or a plain room from the Room Size slider, keeps the camera near Belfy's face with a sign to her nest,
# moves the nest when Belfy lands on it gently, and runs her pout meter and moods.

const GOAL_RADIUS := 0.25
const GENTLE_SPEED := 0.12
const NEST_MARGIN := 0.5
const BOX_CLEARANCE := 0.4 # the nest stays this far from every box
const BOX_HEIGHT := 0.5
const MAX_NEST_TRIES := 1000
const BRAIN_DT := 0.1 # seconds between her brain's picks, the same as DT in ../python/belfy_env.py
const BRAIN_PATH := "res://brain/belfy_brain.json" # written by ../python/export_brain.py
const SIGN_ROOM := Rect2(100, 120, -200, -220)
const HOME_PATH := "res://fixtures/real_%s.json"
const HOME_FLOAT := 1.25
const LAYOUT_PATH := "res://fixtures/obs_cases.json" # written by ../python/make_fixtures.py: the same 3 boxes Python checks against

@export var home_name := ""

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
@onready var camera: FollowCam = $Camera
@onready var you: Node3D = $You
@onready var mood_label: Label = $HUD/Mood
@onready var nest_sign: Node2D = $HUD/NestSign

const BESIDE_YOU := 0.8
const NUDGE_EVERY := 2.0 # seconds between nudges while you look tired
const LOST := "\nHer brain only learned in a small plain room, so she often gets lost in a real home. Use W A S D to help her."
const DONE_JOY := 1.5 # seconds of happy wiggle when you finish

var state := {} # pout, forgive, last_hi (see BelfySave)
var vibe := "" # "", "focused", "tired" or "frustrated": keys 1, 2, 3 stand in for your face
var next_nudge := 0.0
var brain := BelfyBrain.new()
var brain_ok := false # the brain file loaded
var brain_on := false # key B: her trained brain flies her (WASD still takes over)
var brain_frames := 0 # physics frames since the brain was switched on
var nest_seen_at = null
var nest_since := 0.0
var desk := Vector2.ZERO # where focused Belfy settles: picked in _build_room so she can reach it
var by_you := Vector2.ZERO
var home := {}
var replay := {} # a saved Python trip (--replay=FILE): its house, nest and her real path


func _enter_tree() -> void:
	var plain := home_name == "" or Engine.is_editor_hint()
	for arg in OS.get_cmdline_user_args():
		plain = plain or arg.begins_with("--room=") or arg.begins_with("--demo=")
		if arg.begins_with("--room="):
			_set_room_from(arg.trim_prefix("--room="))
		if arg.begins_with("--replay="):
			replay = JSON.parse_string(FileAccess.get_file_as_string(arg.trim_prefix("--replay=")))
	if not replay.is_empty():
		room_size = replay.room[0]
		room_depth = replay.room[1]
	elif not plain:
		home = JSON.parse_string(FileAccess.get_file_as_string(HOME_PATH % home_name))
		room_size = home.size[0]
		room_depth = home.size[1]


func _set_room_from(text: String) -> bool:
	var size := text.split("x")
	if size.size() != 2 or not size[0].is_valid_float() or not size[1].is_valid_float() or float(size[0]) <= 0.0 or float(size[1]) <= 0.0:
		push_error("--room needs a width and a depth like --room=6x5, not '%s', so the room stays as it is" % text)
		return false
	room_size = float(size[0])
	room_depth = float(size[1])
	return true


func _ready() -> void:
	_build_room()
	if not replay.is_empty():
		add_child(preload("res://replay.gd").new())
		return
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
		else:
			show_home(home)
			look_at_her()
		state = BelfySave.load_state(_now())
		BelfySave.save_state(state) # so time away counts even if the game is stopped from the editor


func _physics_process(dt: float) -> void:
	if Engine.is_editor_hint() or not replay.is_empty():
		return
	follow_her(dt, dt)
	if home.is_empty() and landed() and vibe == "" and _pout() < 50.0:
		print("Nest reached!")
		_new_goal()
	if brain_on:
		if brain_frames % roundi(BRAIN_DT * Engine.physics_ticks_per_second) == 0: # a new pick every 0.1 s, counted in physics frames
			if BelfyObs.sees_nest(belfy.pos, _goal_pos(), belfy.boxes):
				nest_seen_at = _goal_pos()
				nest_since = 0.0
			elif nest_seen_at != null:
				nest_since += BRAIN_DT
			belfy.feel()
			var obs := BelfyObs.compute(belfy.pos, belfy.heading, belfy.vel, _goal_pos(), belfy.boxes, belfy.room, brain.senses, nest_seen_at, nest_since, belfy.bump, belfy.stuck)
			belfy.brain_drive = BelfyBrain.MOVES[brain.pick(brain.observe(obs))]
		brain_frames += 1
	var where := BelfyMood.target_for(vibe, _pout())
	belfy.target = {"you": by_you, "desk": desk, "nest": _goal_pos()}[where]
	belfy.pout_turn = BelfyMood.turn_away(_pout()) if vibe == "" else 0.0
	var near: bool = belfy.pos.distance_to(belfy.target) < 0.3
	if near and vibe == "frustrated":
		belfy.hug = 1.0 # keeps hugging while you look frustrated
	if near and vibe == "tired" and _now() >= next_nudge:
		belfy.nudge = 0.6
		next_nudge = _now() + NUDGE_EVERY
	var hmph := " (hmph)" if _pout() >= 80.0 or (_pout() >= 50.0 and vibe in ["tired", "frustrated"]) else ""
	mood_label.text = "Belfy: %s%s   pout %d   you look: %s   brain: %s" % [BelfyMood.mood_name(_pout()), hmph, int(_pout()), vibe if vibe != "" else "away", "on" if brain_on else "off"]
	if brain_on and not home.is_empty():
		mood_label.text += LOST


func _unhandled_key_input(event: InputEvent) -> void:
	if Engine.is_editor_hint() or not replay.is_empty():
		return
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	match event.keycode:
		KEY_R:
			_new_goal()
		KEY_V:
			look_from_above(not camera.from_above)
		KEY_B:
			brain_on = not brain_on and brain_ok
			brain_frames = 0
			_forget_trip()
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
	_build_boxes()
	if home.is_empty() and not (replay.has("shell") or replay.has("real")):
		$Decor.build(s, belfy.boxes)
	belfy.room = s
	belfy.pos = s / 2 if home.is_empty() else Vector2(home.near[0], home.near[1])
	belfy.vel = Vector2.ZERO
	belfy.step(0, 0, 0) # draw her in the middle
	if replay.is_empty():
		look_at_her()
	you.position = Vector3(s.x / 2, 0.01, -0.3) if home.is_empty() else Vector3(home.people[0].at[0], 0.01, -home.people[0].at[1])
	var nest := _goal_pos().clamp(Vector2(NEST_MARGIN, NEST_MARGIN), s - Vector2(NEST_MARGIN, NEST_MARGIN))
	var given: Dictionary = home if replay.is_empty() else replay
	if not given.is_empty():
		nest = Vector2(given.nest[0], given.nest[1])
	goal.position = Vector3(nest.x, 0.01, -nest.y)
	if not Engine.is_editor_hint():
		_forget_trip()
	if given.is_empty() and not _clear_of_boxes(nest):
		_new_goal()
	if replay.is_empty():
		_pick_desk()


func show_home(plan: Dictionary) -> Node3D:
	var house: Node3D = load("res://real_house.gd").new()
	house.name = "House"
	add_child(house)
	house.build_real(plan)
	for old in ["Floor", "WallSouth", "WallNorth", "WallWest", "WallEast", "Goal", "You"]:
		get_node(old).visible = false
	$WorldEnvironment.environment = null
	belfy.float_height = HOME_FLOAT
	belfy.step(0, 0, 0)
	return house


func look_at_her() -> void:
	camera.things.assign([$Decor, get_node_or_null("House")].filter(func(n): return n != null))
	camera.start(_her_spot(), belfy.heading)


func follow_her(dt: float, watched: float) -> void:
	camera.follow(_her_spot(), belfy.heading, dt, watched)
	_show_nest_sign()


func look_from_above(on: bool) -> void:
	camera.from_above = true
	look_at_her()
	if has_node("House"):
		$House.open_top(on)
	camera.from_above = on
	look_at_her()


func _her_spot() -> Vector3:
	return Vector3(belfy.pos.x, belfy.float_height, -belfy.pos.y)


func _show_nest_sign() -> void:
	var screen := get_viewport().get_visible_rect().size
	var safe := Rect2(SIGN_ROOM.position, screen + SIGN_ROOM.size)
	var seen := camera.to_local(goal.position)
	var way := Vector2(seen.x, -seen.y).normalized()
	if seen.z < 0.0 and safe.has_point(camera.unproject_position(goal.position)):
		way = Vector2.UP
		nest_sign.position = camera.unproject_position(goal.position + Vector3(0, 0, 0.4)).clamp(safe.position, safe.end)
	else:
		var reach := safe.size / 2 / way.abs()
		nest_sign.position = safe.get_center() + way * minf(reach.x, reach.y)
	nest_sign.visible = true
	nest_sign.get_node("Arrow").rotation = way.angle()
	var words: Label = nest_sign.get_node("Words")
	words.text = "her nest, %.1f m" % belfy.pos.distance_to(_goal_pos())
	words.position = -way * Vector2(90, 30) - words.size / 2


func _pick_desk() -> void:
	if home.is_empty():
		by_you = _you_pos() + Vector2(0, 0.35)
		desk = _first_open([_you_pos() + Vector2(0.7, 0.3), Vector2(room_size - NEST_MARGIN, NEST_MARGIN), Vector2(NEST_MARGIN, NEST_MARGIN), _goal_pos()])
		return
	var round_you := range(16).map(func(k): return _you_pos() + Vector2.from_angle(TAU * k / 16) * BESIDE_YOU)
	by_you = _first_open(round_you)
	round_you.reverse()
	desk = _first_open(round_you)


func _first_open(spots: Array) -> Vector2:
	for spot in spots:
		if _desk_is_reachable(spot):
			return spot
	push_error("no desk spot is clear of the boxes")
	return spots[-1]


func _desk_is_reachable(p: Vector2) -> bool:
	for b in belfy.boxes:
		if belfy.gap_to_box(b, p) < belfy.RADIUS:
			return false
	return p.x >= belfy.RADIUS and p.x <= room_size - belfy.RADIUS and p.y >= belfy.RADIUS and p.y <= room_depth - belfy.RADIUS


func _build_boxes() -> void: # Level 2: solid boxes, same as the Python room (belfy.gd stops her at them)
	belfy.boxes = []
	for old in boxes_node.get_children():
		old.free()
	if not replay.is_empty():
		belfy.boxes = replay.boxes
	elif not home.is_empty():
		belfy.boxes = home.boxes
	else:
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


func _forget_trip() -> void:
	brain.reset()
	belfy.forget_feelings()
	nest_seen_at = null


func _new_goal() -> void:
	_forget_trip()
	var far := Vector2(room_size, room_depth) - Vector2(NEST_MARGIN, NEST_MARGIN)
	for i in MAX_NEST_TRIES:
		var spot := Vector2(randf_range(NEST_MARGIN, far.x), randf_range(NEST_MARGIN, far.y))
		if _clear_of_boxes(spot):
			goal.position = Vector3(spot.x, 0.01, -spot.y)
			if has_node("House/Charger"):
				$House/Charger.position = Vector3(spot.x, 0.0, -spot.y)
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
