@tool
extends Node3D
# Same floating model as ../python/belfy_env.py. Room coordinates match the
# Python room: x and y run 0..room (y is minus z in Godot). Keep the numbers in sync!

const RADIUS := 0.30
const MAX_SPEED := 0.3
const THRUST := 0.6
const DRAG := 1.0
const TURN_RATE := 2.0
const MODEL_PATH := "res://models/belfy.glb" # made by ../blender/make_belfy.py: +X is her face, 0.30 m long
const FLAP_RATE := 6.0 # fin flaps per second (in radians), plus FLAP_SPEEDUP for each m/s she flies
const FLAP_SPEEDUP := 16.0
const LEAN_MAX := 0.25 # radians she tips into a turn
const BUMP_MIN_SPEED_CHANGE := 0.05
const STUCK_WINDOW := 20
const STUCK_MOVE := 0.08
const STUCK_LOOKS := 50
const SLACK := 0.000001 # sitting on a box face is not an overlap (Python uses 1e-9, but Godot's Vector2 is 32-bit)

var room := Vector2(4, 4)
var pos := Vector2(2, 2)
var vel := Vector2.ZERO
var heading := 0.0
var boxes: Array = [] # solid boxes as [x0, y0, x1, y1] in room coordinates (set by main.gd)
var time := 0.0
var target := Vector2(2, 2) # where her mood wants her to be (set by main.gd)
var hug := 0.0 # seconds of hug left
var nudge := 0.0 # seconds of nudge left
var joy := 0.0 # seconds of happy wiggle left
var brain_on := false # set by main.gd: her trained brain picks the move
var brain_drive := Vector2.ZERO # the brain's latest pick as (push, turn), set by main.gd
var pout_turn := 0.0 # radians she turns away when tsundere (set by main.gd)
var body_path := MODEL_PATH
var float_height := 0.25
var bump := 0.0
var stuck := 0.0
var _bumped := false
var _touching := {}
var _still_looks := 0
var _trail := PackedVector2Array()
var fin_left: Node3D
var fin_right: Node3D
var flap := 0.0 # fin phase, grows with physics time and speed
var lean := 0.0 # how far she tips into a turn
var fin_left_rest := Basis.IDENTITY # the fins sit slightly angled, flapping is added on top
var fin_right_rest := Basis.IDENTITY


func _ready() -> void:
	if not Engine.is_editor_hint():
		_swap_in_model()
	fin_left = find_child("FinL", true, false)
	fin_right = find_child("FinR", true, false)
	fin_left_rest = fin_left.basis
	fin_right_rest = fin_right.basis


func _swap_in_model() -> void: # the plain shapes in main.tscn stay if the model is missing or broken
	var scene = load(body_path) if ResourceLoader.exists(body_path) else null
	if not scene is PackedScene:
		push_warning("no body model at %s, using the plain shapes" % body_path)
		return
	var model: Node = scene.instantiate()
	for part in ["Body", "FinL", "FinR"]:
		if model.find_child(part, true, false) == null:
			push_warning("the body model at %s has no %s, using the plain shapes" % [body_path, part])
			model.free()
			return
	for shape in get_children():
		shape.free()
	add_child(model)


func _physics_process(dt: float) -> void:
	if Engine.is_editor_hint():
		return
	var turn := Input.get_axis("ui_right", "ui_left") + float(Input.is_key_pressed(KEY_A)) - float(Input.is_key_pressed(KEY_D))
	var push := float(Input.is_key_pressed(KEY_W) or Input.is_action_pressed("ui_up")) \
		- float(Input.is_key_pressed(KEY_S) or Input.is_action_pressed("ui_down"))
	if push == 0.0 and turn == 0.0: # nobody is flying her, so she follows her mood
		var drive := brain_drive if brain_on else steer_to(target)
		push = drive.x
		turn = drive.y
	hug = maxf(0.0, hug - dt)
	nudge = maxf(0.0, nudge - dt)
	joy = maxf(0.0, joy - dt)
	step(push, clampf(turn, -1, 1), dt)


func steer_to(t: Vector2) -> Vector2:
	var to := t - pos
	if to.length() < 0.15:
		return Vector2.ZERO # close enough, drag lets her settle
	var off := wrapf(to.angle() - heading, -PI, PI)
	var push := 1.0 if absf(off) < 0.8 else 0.0
	if to.length() < 0.5:
		push *= 0.4 # slow down near the spot so she arrives gently
	return Vector2(push, clampf(off * 2.0, -1.0, 1.0))


func step(push: float, turn: float, dt: float) -> void:
	var prev := pos # she was legal here
	heading += turn * TURN_RATE * dt
	var forward := Vector2.from_angle(heading)
	vel += forward * push * THRUST * dt - DRAG * vel * dt
	vel = vel.limit_length(MAX_SPEED)
	pos += vel * dt
	_notice_bumps()
	var pushed := _push_out_of_boxes(pos, vel)
	pos = pushed.pos
	vel = pushed.vel
	for axis in 2:
		if pos[axis] < RADIUS or pos[axis] > room[axis] - RADIUS:
			pos[axis] = clampf(pos[axis], RADIUS, room[axis] - RADIUS)
			vel[axis] = 0.0 # she stops against the wall
	if _overlaps_a_box(pos): # squeezed between a box and something else: stay put
		pos = prev
		vel = Vector2.ZERO
	_show(dt, turn)


func feel() -> void:
	bump = float(_bumped)
	_bumped = false
	if not _trail.is_empty():
		var from := _trail[maxi(_trail.size() - STUCK_WINDOW, 0)]
		_still_looks = _still_looks + 1 if pos.distance_to(from) < STUCK_MOVE else 0
	_trail = _trail.slice(-STUCK_WINDOW)
	_trail.append(pos)
	stuck = minf(_still_looks / float(STUCK_LOOKS), 1.0)


func forget_feelings() -> void:
	_bumped = false
	_touching.clear()
	_still_looks = 0
	_trail.clear()


func _notice_bumps() -> void:
	var now := _contacts(pos)
	for k in now:
		if not _touching.has(k) and -vel.dot(now[k]) >= BUMP_MIN_SPEED_CHANGE:
			_bumped = true
	_touching = now


func _contacts(p: Vector2) -> Dictionary:
	var found := {}
	var gaps := [p.x, room.x - p.x, p.y, room.y - p.y]
	for i in 4:
		if gaps[i] - RADIUS <= SLACK:
			found[i] = [Vector2.RIGHT, Vector2.LEFT, Vector2.DOWN, Vector2.UP][i]
	for i in boxes.size():
		var b: Array = boxes[i]
		if gap_to_box(b, p) - RADIUS > SLACK:
			continue
		var away := p - p.clamp(Vector2(b[0], b[1]), Vector2(b[2], b[3]))
		found[4 + i] = away.normalized() if away != Vector2.ZERO else [Vector2.LEFT, Vector2.UP, Vector2.RIGHT, Vector2.DOWN][_nearest_side(b, p)]
	return found


static func _nearest_side(b: Array, p: Vector2) -> int:
	var ways := [p.x - b[0], p.y - b[1], b[2] - p.x, b[3] - p.y]
	return ways.find(ways.min())


static func gap_to_box(b: Array, p: Vector2) -> float: # how far p is from the box (0 inside)
	return p.distance_to(p.clamp(Vector2(b[0], b[1]), Vector2(b[2], b[3])))


func _overlaps_a_box(p: Vector2) -> bool:
	for b in boxes:
		if gap_to_box(b, p) < RADIUS - SLACK:
			return true
	return false


func _push_out_of_boxes(p: Vector2, v: Vector2) -> Dictionary: # same rules as the Python room
	for b in boxes:
		var lo := Vector2(b[0], b[1])
		var hi := Vector2(b[2], b[3])
		var away := p - p.clamp(lo, hi)
		var dist := away.length()
		if dist >= RADIUS - SLACK:
			continue
		if dist > 0.0: # center is outside the box: push straight away from the closest point
			var normal := away / dist
			p += normal * (RADIUS - dist)
			v -= minf(v.dot(normal), 0.0) * normal
		else: # center is inside the box: leave by the shallowest side
			var i := _nearest_side(b, p) # left, bottom, right, top
			var axis := i % 2
			p[axis] = lo[axis] - RADIUS if i < 2 else hi[axis] + RADIUS
			v[axis] = 0.0
	return {"pos": p, "vel": v}


func _show(dt: float, turn: float) -> void:
	time += dt
	var bump := Vector2.from_angle(heading) * 0.06 * sin(nudge * 10.0) # nudge: little bumps forward
	position = Vector3(pos.x + bump.x, float_height + 0.03 * sin(time * 2.0), -(pos.y + bump.y)) # gentle bob
	lean = lerpf(lean, -turn * minf(vel.length() / 0.3, 1.0) * LEAN_MAX, minf(dt * 6.0, 1.0)) # leans toward the inside of the turn
	rotation = Vector3(lean, heading + pout_turn + 0.25 * sin(time * 18.0) * minf(joy, 1.0), 0)
	var squish := 0.1 * minf(hug, 1.0) # hug: a soft squish
	scale = Vector3(1.0 + squish, 1.0 - squish, 1.0 + squish)
	var speed := vel.length()
	flap += dt * (FLAP_RATE + FLAP_SPEEDUP * speed)
	var wiggle := 0.3 + 2.0 * speed + 2.0 * minf(joy, 1.0)
	var swing := 0.5 * wiggle * sin(flap) - 0.5 * minf(hug, 1.0) # hug: fins fold in
	fin_left.basis = Basis(Vector3.UP, -swing) * fin_left_rest
	fin_right.basis = Basis(Vector3.UP, swing) * fin_right_rest
