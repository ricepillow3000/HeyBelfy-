extends "res://tests/checks.gd"
# Starts Godot again and again: a test that crashes anywhere must exit 1, and so must a demo nobody made.
# Run: godot --headless --path sim/godot -s res://tests/test_rules_starts.gd   (prints ALL PASS or FAIL, exit code 1 on FAIL)

const EXPECTED_CHECKS := 4
const SEED := 10000
const FROZEN_AFTER := 30.0
const SLOWEST_TEST := 600.0
const DEMO_NAMES := ["", "nope", "Hug", "hug.png", "../hug"]
const MARK := "user://rules_crash_mark"
const CRASH := "\tFileAccess.open(\"%s\", FileAccess.WRITE).close()\n\tvar crash_now = null\n\tcrash_now.crash()\n" % MARK

const BAD_ENDS := {"a failed check": "check(false, \"\")\n\tfinish()", "a check that never ran": "check(true, \"\")\n\tfinish(2)", "a rule nobody tried": "rule(\"\", 0, [])\n\tfinish()", "a broken rule": "rule(\"\", 1, [1])\n\tfinish()"}

var dice := RandomNumberGenerator.new()


func rule(what: String, tried: int, broken: Array) -> void:
	check(tried > 0 and broken.is_empty(), "%s (%d cases%s)" % [what, tried, "" if broken.is_empty() else ", %d broke it: %s" % [broken.size(), "; ".join(broken)]])


func _initialize() -> void:
	OS.add_logger(preload("res://tests/crash_watch.gd").new(self))
	Engine.max_fps = 30
	dice.seed = SEED
	await _demos()
	await _bad_ends()
	await _crashes()
	finish(EXPECTED_CHECKS)


func _demos() -> void:
	var broken := []
	var names := DEMO_NAMES.duplicate()
	for _i in 4:
		names.append("".join(range(dice.randi_range(1, 12)).map(func(_n): return String.chr(dice.randi_range(97, 122)))))
	for name in names:
		var ended := await _start(["--", "--demo=" + name])
		if ended != "exit 1":
			broken.append("--demo=%s: %s" % [name, ended])
	rule("a demo nobody made exits 1 fast", names.size(), broken)


func _bad_ends() -> void:
	var broken := []
	var copy := ProjectSettings.globalize_path("user://rules_bad_end.gd")
	for why in BAD_ENDS:
		var out := FileAccess.open(copy, FileAccess.WRITE)
		out.store_string("extends \"res://tests/checks.gd\"\n\n\nfunc _init() -> void:\n\t%s\n" % BAD_ENDS[why])
		out.close()
		var ended := await _start(["-s", copy])
		if ended != "exit 1":
			broken.append("%s: %s" % [why, ended])
	DirAccess.remove_absolute(copy)
	rule("a test that goes wrong exits 1", BAD_ENDS.size(), broken)


func _crashes() -> void:
	var broken := []
	var tried := 0
	var unwatched := []
	var files := Array(DirAccess.get_files_at("res://tests")).filter(func(f): return f.begins_with("test_") and f.ends_with(".gd"))
	var copy := ProjectSettings.globalize_path("user://rules_crash_test.gd")
	for file in files:
		var lines := FileAccess.get_file_as_string("res://tests/" + file).replace("\r", "").split("\n")
		if not "crash_watch.gd" in "\n".join(lines):
			unwatched.append(file)
		if file == "test_rules_starts.gd":
			continue
		for _try in 6:
			var at := dice.randi_range(0, lines.size() - 1)
			while not _is_a_step(lines, at):
				at = (at + 1) % lines.size()
			var out := FileAccess.open(copy, FileAccess.WRITE)
			out.store_string("\n".join(lines.slice(0, at)) + "\n" + CRASH + "\n".join(lines.slice(at)))
			out.close()
			DirAccess.remove_absolute(MARK)
			var ended := await _start(["-s", copy], true)
			if not FileAccess.file_exists(MARK):
				continue
			tried += 1
			if ended in ["exit 0", "froze"]:
				broken.append("%s crashed at line %d: %s" % [file, at + 1, ended])
			break
	DirAccess.remove_absolute(copy)
	DirAccess.remove_absolute(MARK)
	rule("every test turns on the crash watch", files.size(), unwatched)
	rule("a test that crashes on any line exits 1", tried, broken)


func _is_a_step(lines: PackedStringArray, at: int) -> bool:
	var line := lines[at]
	if at < 1 or not line.begins_with("\t") or line.begins_with("\t\t") or line.begins_with("\t)") or line.begins_with("\tel") or "crash_watch" in line:
		return false
	var before := lines[at - 1].strip_edges()
	return before != "" and not ["(", "[", "{", ",", "\\"].any(func(end): return before.ends_with(end))


func _start(args: Array, crashes := false) -> String:
	var child := OS.create_process(OS.get_executable_path(), ["--headless", "--fixed-fps", "60", "--path", ProjectSettings.globalize_path("res://")] + args)
	var opened := Time.get_ticks_msec()
	var began := opened
	while OS.is_process_running(child):
		var now := Time.get_ticks_msec()
		if crashes and not FileAccess.file_exists(MARK):
			began = now
		if now - began > FROZEN_AFTER * 1000 or now - opened > SLOWEST_TEST * 1000:
			OS.kill(child)
			return "froze"
		await create_timer(0.05).timeout
	return "exit %d" % OS.get_process_exit_code(child)
