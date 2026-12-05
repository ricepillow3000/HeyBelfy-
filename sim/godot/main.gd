extends Node3D
# Puts the camera above the room and moves the nest when Belfy lands on it gently.

const GOAL_RADIUS := 0.25
const GENTLE_SPEED := 0.2

@onready var belfy = $Belfy
@onready var goal: Node3D = $Goal
@onready var camera: Camera3D = $Camera


func _ready() -> void:
	camera.look_at_from_position(Vector3(2, 3.6, 0.9), Vector3(2, 0, -2))
	belfy.step(0, 0, 0) # draw her at the start spot
	_new_goal()


func _physics_process(_dt: float) -> void:
	var close: bool = belfy.pos.distance_to(_goal_pos()) < GOAL_RADIUS
	if close and belfy.vel.length() < GENTLE_SPEED:
		print("Nest reached!")
		_new_goal()


func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and event.keycode == KEY_R:
		_new_goal()


func _goal_pos() -> Vector2:
	return Vector2(goal.position.x, -goal.position.z)


func _new_goal() -> void:
	goal.position = Vector3(randf_range(0.5, 3.5), 0.01, -randf_range(0.5, 3.5))
