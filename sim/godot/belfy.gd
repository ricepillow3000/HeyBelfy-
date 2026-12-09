@tool
extends Node3D
# Same floating model as ../python/belfy_env.py. Room coordinates match the
# Python room: x and y run 0..room (y is minus z in Godot). Keep the numbers in sync!

const RADIUS := 0.15
const MAX_SPEED := 0.5 # SAFETY: hard cap, lives here and not in any brain
const THRUST := 0.6
const DRAG := 1.0
const TURN_RATE := 2.0

var room := 4.0 # set by main.gd from the Room Size slider
var pos := Vector2(2, 2)
var vel := Vector2.ZERO
var heading := 0.0
var time := 0.0

@onready var fin_left: Node3D = $FinL
@onready var fin_right: Node3D = $FinR


func _physics_process(dt: float) -> void:
	if Engine.is_editor_hint():
		return
	var turn := Input.get_axis("ui_right", "ui_left") + float(Input.is_key_pressed(KEY_A)) - float(Input.is_key_pressed(KEY_D))
	var push := float(Input.is_key_pressed(KEY_W) or Input.is_action_pressed("ui_up")) \
		- float(Input.is_key_pressed(KEY_S) or Input.is_action_pressed("ui_down"))
	step(push, clampf(turn, -1, 1), dt)


func step(push: float, turn: float, dt: float) -> void:
	heading += turn * TURN_RATE * dt
	var forward := Vector2.from_angle(heading)
	vel += forward * push * THRUST * dt - DRAG * vel * dt
	vel = vel.limit_length(MAX_SPEED)
	pos += vel * dt
	for axis in 2:
		if pos[axis] < RADIUS or pos[axis] > room - RADIUS:
			pos[axis] = clampf(pos[axis], RADIUS, room - RADIUS)
			vel[axis] = 0.0 # she stops against the wall
	_show(dt)


func _show(dt: float) -> void:
	time += dt
	position = Vector3(pos.x, 0.25 + 0.03 * sin(time * 2.0), -pos.y) # gentle bob
	rotation.y = heading
	var wiggle := 0.3 + 2.0 * vel.length()
	fin_left.rotation.x = 0.5 * wiggle * sin(time * 6.0)
	fin_right.rotation.x = -0.5 * wiggle * sin(time * 6.0)
