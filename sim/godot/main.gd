@tool
extends Node3D
# Builds the room from one Room Size slider, puts the camera above it,
# and moves the nest when Belfy lands on it gently.

const GOAL_RADIUS := 0.25
const GENTLE_SPEED := 0.2
const NEST_MARGIN := 0.5

## How big the square room is, in meters. Belfy's brain was trained in a 4 m room.
@export_range(2.0, 10.0, 0.5, "suffix:m") var room_size := 4.0:
	set(value):
		room_size = value
		if is_node_ready():
			_build_room()

@onready var belfy = $Belfy
@onready var goal: Node3D = $Goal
@onready var camera: Camera3D = $Camera


func _ready() -> void:
	_build_room()
	if not Engine.is_editor_hint():
		_new_goal()


func _physics_process(_dt: float) -> void:
	if Engine.is_editor_hint():
		return
	var close: bool = belfy.pos.distance_to(_goal_pos()) < GOAL_RADIUS
	if close and belfy.vel.length() < GENTLE_SPEED:
		print("Nest reached!")
		_new_goal()


func _unhandled_key_input(event: InputEvent) -> void:
	if Engine.is_editor_hint():
		return
	if event is InputEventKey and event.pressed and event.keycode == KEY_R:
		_new_goal()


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
	belfy.room = s
	belfy.pos = Vector2(s / 2, s / 2)
	belfy.vel = Vector2.ZERO
	belfy.step(0, 0, 0) # draw her in the middle
	var nest := _goal_pos().clampf(NEST_MARGIN, s - NEST_MARGIN)
	goal.position = Vector3(nest.x, 0.01, -nest.y)


func _goal_pos() -> Vector2:
	return Vector2(goal.position.x, -goal.position.z)


func _new_goal() -> void:
	var far := room_size - NEST_MARGIN
	goal.position = Vector3(randf_range(NEST_MARGIN, far), 0.01, -randf_range(NEST_MARGIN, far))
