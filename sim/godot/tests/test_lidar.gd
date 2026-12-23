extends SceneTree

const TOLERANCE := 0.000001

var fails := 0


func check(ok: bool, what: String) -> void:
	print(("PASS  " if ok else "FAIL  ") + what)
	if not ok:
		fails += 1


func _init() -> void:
	OS.add_logger(preload("res://tests/crash_watch.gd").new(self))
	var data = JSON.parse_string(FileAccess.get_file_as_string("res://fixtures/lidar_cases.json"))
	var cases: Array = data.cases if data is Dictionary else data
	var worst := 0.0
	var kinds := {}
	for c in cases:
		var got := Lidar.lidar(Vector2(c.pos[0], c.pos[1]), c.heading, Vector2(c.room[0], c.room[1]), c.boxes, int(c.n_rays), c.max_range)
		kinds["%d rays, %s m" % [c.n_rays, c.max_range]] = true
		if got.size() != c.expected.size():
			worst = INF
			continue
		for i in got.size():
			worst = maxf(worst, absf(got[i] - c.expected[i]))
	check(cases.size() >= 50, "there are at least 50 cases (%d)" % cases.size())
	check(kinds.size() == 4, "the cases cover 8 and 36 rays at 2 and 4 m (%s)" % ", ".join(kinds.keys()))
	check(worst < TOLERANCE, "every ray matches Python, worst gap %.9f" % worst)
	print("ALL PASS" if fails == 0 else "FAIL")
	quit(1 if fails else 0)
