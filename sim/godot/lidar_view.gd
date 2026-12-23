class_name LidarView
extends MeshInstance3D

const HEIGHT := 0.3

@export_range(1, 360) var num_rays := 36
@export_range(0.5, 20.0, 0.5, "suffix:m") var max_range := 4.0
@export var show_rays := false

var readings := PackedFloat64Array()


func _ready() -> void:
	top_level = true
	global_transform = Transform3D.IDENTITY
	mesh = ImmediateMesh.new()
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.vertex_color_use_as_albedo = true
	material_override = mat


func _process(_dt: float) -> void:
	var belfy = get_parent()
	readings = Lidar.lidar(belfy.pos, belfy.heading, belfy.room, belfy.boxes, num_rays, max_range)
	mesh.clear_surfaces()
	visible = show_rays
	if not show_rays:
		return
	var from := Vector3(belfy.pos.x, HEIGHT + belfy.float_height - 0.25, -belfy.pos.y)
	mesh.surface_begin(Mesh.PRIMITIVE_LINES)
	for k in num_rays:
		var a: float = belfy.heading + TAU * k / num_rays
		var reach := readings[k] * max_range
		mesh.surface_set_color(Color.RED if readings[k] < 1.0 else Color.GREEN)
		mesh.surface_add_vertex(from)
		mesh.surface_add_vertex(from + Vector3(cos(a), 0.0, -sin(a)) * reach)
	mesh.surface_end()
