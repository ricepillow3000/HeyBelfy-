class_name BelfyBrain
# Belfy's trained brain: the weights from ../python/export_brain.py, run as plain loops (it is tiny).
# It only picks a move. The speed cap and the walls stay in belfy.gd, so no brain can switch them off.

const INPUTS := 21
const MOVES := [Vector2(0, 0), Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)] # idle, forward, back, left, right as (push, turn)

var _layers: Array = [] # each {"w": Array of PackedFloat64Array rows, "b": PackedFloat64Array, "tanh": bool}


func load(path: String) -> bool:
	var data = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
	if not (data is Dictionary and data.get("inputs") == INPUTS and data.get("layers") is Array):
		push_error("%s is not a brain for %d inputs, run export_brain.py in sim/python" % [path, INPUTS])
		return false
	var layers: Array = []
	var width := INPUTS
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
	return true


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
