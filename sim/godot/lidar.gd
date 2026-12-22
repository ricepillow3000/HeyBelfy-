class_name Lidar


static func lidar(pos: Vector2, heading: float, room: Vector2, boxes: Array, n_rays: int, max_range: float) -> PackedFloat64Array:
	var out := PackedFloat64Array()
	for k in n_rays:
		var a := heading + TAU * k / n_rays
		var dx := _finite(cos(a))
		var dy := _finite(sin(a))
		var dist := minf(max_range, slab(pos.x, pos.y, dx, dy, 0.0, 0.0, room.x, room.y)[1])
		for b in boxes:
			var hit := slab(pos.x, pos.y, dx, dy, b[0], b[1], b[2], b[3])
			if hit[0] <= hit[1] and hit[1] >= 0.0 and hit[0] >= 0.0:
				dist = minf(dist, hit[0])
		out.append(clampf(dist / max_range, 0.0, 1.0))
	return out


static func slab(px: float, py: float, dx: float, dy: float, x0: float, y0: float, x1: float, y1: float) -> PackedFloat64Array:
	var ax := (x0 - px) / dx
	var bx := (x1 - px) / dx
	var ay := (y0 - py) / dy
	var by := (y1 - py) / dy
	return PackedFloat64Array([maxf(minf(ax, bx), minf(ay, by)), minf(maxf(ax, bx), maxf(ay, by))])


static func _finite(v: float) -> float:
	return 1e-12 if absf(v) < 1e-12 else v
