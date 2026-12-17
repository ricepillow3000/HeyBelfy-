class_name Person
extends Node3D

const MODELS := {"stand": "res://models/person.glb", "sit": "res://models/person_sit.glb"}

@export_enum("stand", "sit") var pose := "stand"


func _ready() -> void:
	var path: String = MODELS[pose]
	var scene = load(path) if ResourceLoader.exists(path) else null
	if not scene is PackedScene:
		push_warning("no person model at %s" % path)
		return
	add_child(scene.instantiate())
