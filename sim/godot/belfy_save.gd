class_name BelfySave
extends RefCounted
# Saves Belfy's mood on this computer only. Same rules as load_state in ../python/belfy_mood.py.
# Anything missing or broken means a fresh, cheerful start.
# One known difference: Godot's JSON reader accepts a trailing comma ({"pout": 50, }) and Python's does not.
# save_state never writes one, so only a hand-edited file could tell them apart.

static var path := "user://belfy_save.json" # the demo swaps in its own file, so it never touches your save
const DAY := 86400.0


static func days_between(then: float, now: float) -> float:
	return maxf(0.0, (now - then) / DAY)


static func fresh(now: float) -> Dictionary:
	return {"pout": 0.0, "forgive": BelfyMood.FORGIVE_START, "last_hi": now}


static func load_state(now: float) -> Dictionary:
	if not FileAccess.file_exists(path):
		return fresh(now)
	return from_text(FileAccess.get_file_as_string(path), now)


static func from_text(text: String, now: float) -> Dictionary:
	var json := JSON.new() # parse() hands errors back quietly; JSON.parse_string() prints them as engine errors
	if json.parse(text) != OK:
		return fresh(now)
	var data = json.data
	if typeof(data) != TYPE_DICTIONARY:
		return fresh(now)
	for key in ["pout", "forgive", "last_hi"]:
		var value = data.get(key)
		if typeof(value) not in [TYPE_FLOAT, TYPE_INT] or is_nan(float(value)) or is_inf(float(value)):
			return fresh(now)
	return {
		"pout": clampf(float(data.pout), 0.0, BelfyMood.POUT_MAX),
		"forgive": clampf(float(data.forgive), BelfyMood.FORGIVE_START, BelfyMood.FORGIVE_MAX),
		"last_hi": minf(now, float(data.last_hi)),
	}


static func save_state(state: Dictionary) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(state))
