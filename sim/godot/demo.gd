extends Node
# Debug only. main.gd adds this node only when you start Godot with --demo=NAME, never in normal play.
# It presses the same keys you would, counts physics frames (no clock), saves pictures to sim/runs/ and quits.
# Run: godot --path sim/godot -- --demo=hug
# Steps: "T" taps a key, "W+" holds it, "W-" lets go, a number waits that many frames (60 = 1 second), "shot" saves a picture.

const DEMOS := {
	"cheerful": [120, "shot"],
	"boxes": [60, "shot"],
	"tsundere4": ["T", "T", "T", "T", 240, "shot"],
	"tsundere5": ["T", "T", "T", "T", "T", 240, "shot"],
	"nudge": ["2", 420, "shot"],
	"hug": ["3", 420, "shot"],
	"takeover": ["3", 420, "W+", 90, "shot", "W-", 300, "shot"],
}

var demo_name := ""
var shots := 0


func _ready() -> void:
	if demo_name not in DEMOS:
		printerr("No demo called '%s'. Try one of: %s" % [demo_name, ", ".join(DEMOS.keys())])
		get_tree().quit(1)
		return
	seed(1) # same nest spot every run, so pictures are comparable
	await get_tree().physics_frame # let main.gd finish loading her mood first
	for step in DEMOS[demo_name]:
		if step is int:
			for i in step:
				await get_tree().physics_frame
		elif step == "shot":
			await RenderingServer.frame_post_draw
			shots += 1
			var file := ProjectSettings.globalize_path("res://").path_join("../runs/%s_%d.png" % [demo_name, shots])
			DirAccess.make_dir_recursive_absolute(file.get_base_dir())
			get_viewport().get_texture().get_image().save_png(file)
			print("saved " + file.simplify_path())
		else:
			_key(step)
			await get_tree().physics_frame
	get_tree().quit()


func _key(step: String) -> void:
	var event := InputEventKey.new()
	event.keycode = OS.find_keycode_from_string(step.trim_suffix("+").trim_suffix("-"))
	event.pressed = not step.ends_with("-")
	Input.parse_input_event(event)
	if not step.ends_with("+") and not step.ends_with("-"): # a tap: press, then let go
		var up := event.duplicate()
		up.pressed = false
		Input.parse_input_event(up)
