extends SceneTree
# Belfy's mood and save checks, the Godot twin of ../../python/tests/test_mood.py (same numbers).
# Run: godot --headless --path sim/godot -s res://tests/test_mood.gd   (prints PASS or FAIL, exit code 1 on FAIL)

const EXPECTED_CHECKS := 20 # a check that never ran, after a script error, must fail the run too
var fails := 0
var checks := 0


func check(ok: bool, what: String) -> void:
	checks += 1
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _init() -> void:
	OS.add_logger(preload("res://tests/crash_watch.gd").new(self))
	var M := BelfyMood
	var S := BelfySave
	check(M.pout_after(0, 1) == 12 and M.pout_after(0, 365) == 100 and M.pout_after(30, -2) == 30, "pout rises 12 a day and stops at 100")
	check(M.say_hi(5, 15, 0).x == 0, "a hello lowers pout, never below zero")

	var forgive := M.FORGIVE_START
	for i in 10:
		forgive = M.say_hi(50, forgive, 0).y
	check(forgive == 15, "spamming hellos does not teach her to forgive faster")
	for i in 30:
		forgive = M.say_hi(50, forgive, 1).y
	check(forgive == 40, "forgiveness grows when you come back, up to 40")
	check(M.say_hi(50, 15, 365).y == 17, "one long trip away is one step, not many")
	check(M.say_hi(100, 40, 30).x >= 60, "after a long time one hello leaves her a bit tsundere")

	check(M.mood_name(0) == "cheerful" and M.mood_name(19.9) == "cheerful" and M.mood_name(20) == "a little tsundere"
		and M.mood_name(50) == "very tsundere" and M.mood_name(80) == "max tsundere" and M.mood_name(100) == "max tsundere",
		"mood names cover every pout")
	check(M.target_for("tired", 100) == "you" and M.target_for("frustrated", 100) == "you" and M.target_for("focused", 0) == "desk"
		and M.target_for("", 60) == "nest" and M.target_for("", 10) == "you" and M.target_for("", 85) == "you",
		"caring always wins, and max tsundere floats over anyway")
	var bad := false
	for p in 101:
		for word in ["sick", "sad", "dead", "cry"]:
			bad = bad or word in M.mood_name(p)
	check(not bad, "no sick, sad, dead or cry moods")
	check(M.turn_away(0) == 0.0 and 0.0 < M.turn_away(30) and M.turn_away(30) < M.turn_away(60) and M.turn_away(90) == 0.0,
		"each pout level turns her face a different amount")

	var fresh := {"pout": 0.0, "forgive": 15.0, "last_hi": 1000.0}
	for text in ["", "not json", '{"pout": "lots"}', "[]", '{"pout": null}']:
		check(S.from_text(text, 1000.0) == fresh, "broken save starts fresh: " + text)
	check(S.from_text('{"pout": 500, "forgive": 3, "last_hi": 900}', 1000.0) == {"pout": 100.0, "forgive": 15.0, "last_hi": 900.0},
		"values out of range are clamped")
	check(S.from_text('{"pout": 10, "forgive": 20, "last_hi": 5000}', 1000.0).last_hi == 1000.0, "a save from the future counts as now")
	check(S.days_between(200.0, 100.0) == 0.0 and S.days_between(0.0, 86400.0) == 1.0, "clock backwards counts as zero days")
	check(S.from_text('{"pout": 1' + "0".repeat(400) + ', "forgive": 15, "last_hi": 1}', 1000.0).pout == 0.0, "a huge number starts fresh")
	check(S.from_text("[".repeat(100000) + "]".repeat(100000), 1000.0).pout == 0.0, "a deeply nested save starts fresh, no crash")

	if checks != EXPECTED_CHECKS:
		print("FAIL  ran %d checks, expected %d" % [checks, EXPECTED_CHECKS])
		fails += 1
	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails else 0)
