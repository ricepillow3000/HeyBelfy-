class_name BelfyParts
extends Node3D

const MODEL := "res://models/belfy_parts.glb"
const CORNERS := ["front_left", "front_right", "back_left", "back_right"]
const FLAP_HZ := 1.2
const POWER_SHARE := 0.35
const REAR_LAG := 0.25
const RAMP_PER_S := 1.5
const SERVO_DIR := [1, -1, 1, -1]
const SWING_DEG := 40.0

var want_left := 0.0
var want_right := 0.0
var left := 0.0
var right := 0.0
var phase := 0.0
var flaps: Array[Node3D] = []
var rests: Array[Basis] = []


func _init() -> void:
	var model: Node3D = load(MODEL).instantiate()
	add_child(model)
	for corner in CORNERS:
		var flap: Node3D = model.find_child("flap_" + corner, true, false)
		flaps.append(flap)
		rests.append(flap.basis)


func _process(dt: float) -> void:
	left = move_toward(left, want_left, RAMP_PER_S * dt)
	right = move_toward(right, want_right, RAMP_PER_S * dt)
	phase = fmod(phase + FLAP_HZ * dt, 1000.0)
	pose(left, right, phase)


func pose(l: float, r: float, at: float) -> void:
	left = l
	right = r
	phase = at
	for i in 4:
		flaps[i].basis = rests[i] * Basis(Vector3.UP, angle(i))


func angle(i: int) -> float:
	var power: float = [left, right][i % 2]
	return -SERVO_DIR[i] * power * deg_to_rad(SWING_DEG) * _stroke(phase - (REAR_LAG if i > 1 else 0.0))


func _stroke(at: float) -> float:
	at -= floorf(at)
	if at < POWER_SHARE:
		return 1.0 - 2.0 * at / POWER_SHARE
	return -1.0 + 2.0 * (at - POWER_SHARE) / (1.0 - POWER_SHARE)
