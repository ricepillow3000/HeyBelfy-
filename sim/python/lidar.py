"""A spinning distance sensor: n_rays evenly spaced rays from her center, ray k at heading + 2*pi*k/n_rays.
Each reads the first wall or box it hits over max_range, so 1 means nothing in range. With her center inside the room every value is already in [0, 1].
Godot's copy is checked against sim/godot/fixtures/lidar_cases.json."""
import numpy as np


def lidar(pos, heading, room, boxes, n_rays, max_range):
    pos, room, boxes = np.asarray(pos, float), np.asarray(room, float), np.asarray(boxes, float).reshape(-1, 4)
    angles = heading + np.arange(n_rays) * (2 * np.pi / n_rays)
    d = np.stack([np.cos(angles), np.sin(angles)], axis=1)
    d[np.abs(d) < 1e-12] = 1e-12
    t1, t2 = (np.zeros(2) - pos) / d, (room - pos) / d
    dist = np.minimum(np.full(n_rays, max_range), np.maximum(t1, t2).min(axis=1))
    if len(boxes):
        t1, t2 = (boxes[:, None, :2] - pos) / d, (boxes[:, None, 2:] - pos) / d
        near = np.minimum(t1, t2).max(axis=-1)
        far = np.maximum(t1, t2).min(axis=-1)
        hit = np.where((near <= far) & (far >= 0) & (near >= 0), near, np.inf)
        dist = np.minimum(dist, hit.min(axis=0, initial=np.inf))
    return dist / max_range
