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
const BRAIN_DT := 0.1 # seconds between her brain's picks, the same as DT in ../python/belfy_env.py
const BRAIN_PATH := "res://brain/belfy_brain.json" # written by ../python/export_brain.py
const LAYOUT_PATH := "res://fixtures/obs_cases.json" # written by ../python/make_fixtures.py: the same 3 boxes Python checks against

## How big the square room is, in meters. Belfy's brain was trained in a 4 m room.
@export_range(2.0, 10.0, 0.5, "suffix:m") var room_size := 4.0:
	set(value):
		room_size = value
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
const CAM_OFFSET := Vector3(0, 1.1, 0.9) # the room view hangs this far above and behind her, close enough to see her face
const CAM_EASE := 3.0 # how fast the camera catches up, per second

var state := {} # pout, forgive, last_hi (see BelfySave)
var vibe := "" # "", "focused", "tired" or "frustrated": keys 1, 2, 3 stand in for your face
var follow_cam := true # demo.gd turns this off when it flies the camera itself
var next_nudge := 0.0
var brain := BelfyBrain.new()
var brain_ok := false # the brain file loaded
var brain_on := false # key B: her trained brain flies her (WASD still takes over)
var brain_frames := 0 # physics frames since the brain was switched on
var desk := Vector2.ZERO # where focused Belfy settles: picked in _build_room so she can reach it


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
		_follow_camera(1.0) # start on her, no swoop from the room view
		brain_ok = brain.load(BRAIN_PATH) # if it can't load, B does nothing and the HUD says brain: off
		_new_goal()
		state = BelfySave.load_state(_now())
		BelfySave.save_state(state) # so time away counts even if the game is stopped from the editor


func _process(dt: float) -> void:
	if not Engine.is_editor_hint():
		_follow_camera(dt)


func _follow_camera(dt: float) -> void:
	if follow_cam:
		camera.position = camera.position.lerp(belfy.position + CAM_OFFSET, minf(CAM_EASE * dt, 1.0))
		camera.look_at(belfy.position)


func _physics_process(_dt: float) -> void:
	if Engine.is_editor_hint():
		return
	if landed() and vibe == "" and _pout() < 50.0:
		print("Nest reached!")
		_new_goal()
	if brain_on:
		if brain_frames % roundi(BRAIN_DT * Engine.physics_ticks_per_second) == 0: # a new pick every 0.1 s, counted in physics frames
			var obs := BelfyObs.compute(belfy.pos, belfy.heading, belfy.vel, _goal_pos(), belfy.boxes)
			belfy.brain_drive = BelfyBrain.MOVES[brain.pick(obs)]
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
	var s := room_size
	var mid := Vector3(s / 2, 0, -s / 2)
	$Floor.mesh.size = Vector3(s, 0.1, s)
	$Floor.position = mid + Vector3(0, -0.05, 0)
	$WallSouth.mesh.size = Vector3(s + 0.2, 0.4, 0.1) # North uses the same wall shape
	$WallEast.mesh.size = Vector3(0.1, 0.4, s) # West uses the same wall shape
	$WallSouth.position = Vector3(s / 2, 0.15, 0.05)
	$WallNorth.position = Vector3(s / 2, 0.15, -s - 0.05)
	$WallWest.position = Vector3(-0.05, 0.15, -s / 2)
	$WallEast.position = Vector3(s + 0.05, 0.15, -s / 2)
	camera.look_at_from_position(Vector3(s / 2, 0.9 * s, 0.225 * s), mid)
	_build_boxes()
	belfy.room = s
	belfy.pos = Vector2(s / 2, s / 2)
	belfy.vel = Vector2.ZERO
	belfy.step(0, 0, 0) # draw her in the middle
	you.position = Vector3(s / 2, 0.01, -0.3)
	var nest := _goal_pos().clampf(NEST_MARGIN, s - NEST_MARGIN)
	goal.position = Vector3(nest.x, 0.01, -nest.y)
	if not _clear_of_boxes(nest):
		_new_goal()
	_pick_desk()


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
	return p.x >= belfy.RADIUS and p.x <= room_size - belfy.RADIUS and p.y >= belfy.RADIUS and p.y <= room_size - belfy.RADIUS


func _build_boxes() -> void: # Level 2: solid boxes, same as the Python room (belfy.gd stops her at them)
	belfy.boxes = []
	for old in boxes_node.get_children():
		old.free()
	if room_size != BelfyObs.ROOM:
		push_warning("the box layout is for a %s m room, so this %s m room has no boxes" % [BelfyObs.ROOM, room_size])
		return
	var data = JSON.parse_string(FileAccess.get_file_as_string(LAYOUT_PATH))
	if not (data is Dictionary and data.has("layout")):
		push_error("no box layout in " + LAYOUT_PATH + ", run make_fixtures.py in sim/python")
		return
	belfy.boxes = data.layout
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
	var far := room_size - NEST_MARGIN
	for i in MAX_NEST_TRIES:
		var spot := Vector2(randf_range(NEST_MARGIN, far), randf_range(NEST_MARGIN, far))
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
