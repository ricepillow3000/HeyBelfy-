class_name Person
extends Node3D

const MODELS := {"stand": "res://models/person.glb", "sit": "res://models/person_sit.glb"}
const MOODS := ["happy", "sad", "calm"]

@export_enum("stand", "sit") var pose := "stand"
@export_enum("none", "happy", "sad", "calm") var mood := "none"
@export_enum("a", "b") var look := "a"


func _ready() -> void:
	var path: String = MODELS[pose]
	if mood in MOODS:
		path = "res://models/person%s_%s.glb" % ["_b" if look == "b" else "", mood]
	var scene = load(path) if ResourceLoader.exists(path) else null
	if not scene is PackedScene:
		push_warning("no person model at %s" % path)
		return
	add_child(scene.instantiate())
