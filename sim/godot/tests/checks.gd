extends SceneTree

var fails := 0
var checks := 0


func check(ok: bool, what: String) -> void:
	checks += 1
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func rule(what: String, tried: int, broken: Array) -> void:
	check(tried > 0 and broken.is_empty(), "%s (%d cases%s)" % [what, tried, "" if broken.is_empty() else ", %d broke it, first: %s" % [broken.size(), broken[0]]])


func finish(expected := -1) -> void:
	if expected >= 0 and checks != expected:
		print("FAIL  ran %d checks, expected %d" % [checks, expected])
		fails += 1
	print("ALL PASS" if fails == 0 else "%d FAIL" % fails)
	quit(1 if fails else 0)
