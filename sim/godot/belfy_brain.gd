class_name BelfyBrain
# Belfy's trained brain: the weights from ../python/export_brain.py, run as plain loops (it is tiny).
# It only picks a move. The speed cap and the walls stay in belfy.gd, so no brain can switch them off.

const MOVES := [Vector2(0, 0), Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)] # idle, forward, back, left, right as (push, turn)

var look_size := 21
var senses := "v1"
var n_stack := 1 # how many of her last looks the brain sees at once (from "n_stack" in the file)
var _looks := PackedFloat32Array() # her last n_stack looks side by side, oldest first, like SB3's VecFrameStack
var _layers: Array = [] # each {"w": Array of PackedFloat64Array rows, "b": PackedFloat64Array, "tanh": bool}


func load(path: String) -> bool:
	var data = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
	var stack := float(data.get("n_stack", 1)) if data is Dictionary else 0.0 # old 21 number brains have no n_stack: one look
	var per_look := int(data.get("look", 21)) if data is Dictionary else 21
	if not (data is Dictionary and stack >= 1 and data.get("inputs") == per_look * stack and data.get("layers") is Array):
		push_error("%s is not a brain for %d numbers per look, run export_brain.py in sim/python" % [path, per_look])
		return false
	var layers: Array = []
	var width := per_look * int(stack)
	for l in data.layers:
		var rows: Array = []
		for r in l.get("w", []):
			rows.append(PackedFloat64Array(r))
		if rows.is_empty() or rows[0].size() != width or l.get("b", []).size() != rows.size():
			push_error("%s has a layer that doesn't fit, run export_brain.py in sim/python" % path)
			return false
		width = rows.size()
		layers.append({"w": rows, "b": PackedFloat64Array(l.b), "tanh": l.get("act") == "tanh"})
	if width != MOVES.size():
		push_error("%s picks from %d moves, not %d" % [path, width, MOVES.size()])
		return false
	_layers = layers
	n_stack = int(stack)
	look_size = per_look
	senses = data.get("senses", "v1")
	reset()
	return true


func reset() -> void: # a new trip: no looks yet, so zeros
	_looks = PackedFloat32Array()
	_looks.resize(look_size * n_stack)


func observe(look: PackedFloat32Array) -> PackedFloat32Array: # slide the newest look in, the oldest out, and return what the brain sees
	if look.size() != look_size:
		push_error("this brain takes %d numbers per look, not %d" % [look_size, look.size()])
		return _looks
	_looks = _looks.slice(look_size) + look
	return _looks


func pick(obs: PackedFloat32Array) -> int: # the move with the biggest score (the first one on a tie, like numpy)
	var x := scores(obs)
	var best := 0
	for k in x.size():
		if x[k] > x[best]:
			best = k
	return best


func scores(obs: PackedFloat32Array) -> PackedFloat64Array: # one score per move
	var x := PackedFloat64Array()
	for v in obs:
		x.append(v)
	for l in _layers:
		var y := PackedFloat64Array()
		for k in l.w.size():
			var row: PackedFloat64Array = l.w[k]
			var sum: float = l.b[k]
			for i in x.size():
				sum += row[i] * x[i]
			y.append(tanh(sum) if l.tanh else sum)
		x = y
	return x
