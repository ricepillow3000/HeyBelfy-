extends Logger
# Ends a test run with exit code 1 at the first script error. Godot alone carries on, so a broken test could still say ALL PASS.
# Use: OS.add_logger(preload("res://tests/crash_watch.gd").new(self))

var tree: SceneTree


func _init(running: SceneTree) -> void:
	tree = running


func _log_error(_function: String, _file: String, _line: int, _code: String, _rationale: String, _editor_notify: bool, error_type: int, _backtraces: Array[ScriptBacktrace]) -> void:
	if error_type == ERROR_TYPE_SCRIPT:
		_stop.call_deferred()


func _stop() -> void:
	print("FAIL  a script error stopped this run early")
	tree.quit(1)
