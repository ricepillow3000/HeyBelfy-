class_name BelfySave
extends RefCounted
# Saves Belfy's mood on this computer only. Same rules as load_state in ../python/belfy_mood.py.
# Anything missing or broken means a fresh, cheerful start.

const PATH := "user://belfy_save.json"
const DAY := 86400.0


static func days_between(then: float, now: float) -> float:
	return maxf(0.0, (now - then) / DAY)


static func fresh(now: float) -> Dictionary:
	return {"pout": 0.0, "forgive": BelfyMood.FORGIVE_START, "last_hi": now}


static func load_state(now: float) -> Dictionary:
	if not FileAccess.file_exists(PATH):
		return fresh(now)
	var data = JSON.parse_string(FileAccess.get_file_as_string(PATH))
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
	var file := FileAccess.open(PATH, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(state))
