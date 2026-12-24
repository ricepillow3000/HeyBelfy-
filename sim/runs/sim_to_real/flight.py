"""A second simulator of Belfy in 3D: height, tilt and swing, from published equations (sources and results: FLIGHT.md).

Every speed is measured against the air, so wind just carries her. Units are meters, kilograms, seconds and radians.
"""
import math

import numpy as np

AIR, G, DT = 1.2, 9.81, 0.02
RADIUS = 0.349
HALF_THICK = 0.599 * RADIUS
DISPLACED = AIR * 2.7458 * RADIUS**3
RAMP, FLAP_HZ, FAST_SHARE, REAR_LAG, SWING = 1.5, 1.2, 0.35, 0.25, math.radians(40)
FLAP_AT = np.radians([50, -50, 130, -130])
MIRROR = np.array([1, -1, 1, -1])
FLAP_AREA, FLAP_OUT = 0.17 * 0.10, 0.111


def dragged_air(a, b):
    """Lamb's shares for a flattened ball: air dragged along edge first, face first, and the kg m2 it adds to a tilt."""
    e = math.sqrt(1 - (b / a) ** 2)
    face = 2 / e**2 * (1 - b / a / e * math.asin(e))
    edge = (2 - face) / 2
    flat, both = a**2 - b**2, a**2 + b**2
    tilt = AIR * 4 / 3 * math.pi * a**2 * b / 5 * flat**2 * (face - edge) / (2 * flat - both * (face - edge))
    return edge / (2 - edge), face / (2 - face), tilt


EDGE, FACE, TILT = dragged_air(RADIUS, HALF_THICK)
FOIL, PARTS, PARTS_BELOW = 0.049, 0.070, 0.05
BELFY = {"mass": DISPLACED, "dragged": (EDGE * DISPLACED, EDGE * DISPLACED, FACE * DISPLACED),
         "spin": ((FOIL + PARTS * 1.5) * RADIUS**2 / 3 + TILT,) * 2 + ((FOIL * 2 / 3 + PARTS) * RADIUS**2,),
         "below": PARTS * PARTS_BELOW / DISPLACED, "drag": (0.0125, 0.0125, 0.048), "spin_drag": (0.00086, 0.00086, 0.00009), "plate": 1.2}
GEORGIA_TECH = {"mass": 0.1249, "dragged": (0.0466, 0.0466, 0.0545), "spin": (0.0066, 0.0066, 0.0066),
                "below": 0.09705, "drag": (0.0125, 0.0125, 0.048), "spin_drag": (0.000862, 0.000862, 0.000862), "plate": 0}


def cross(a, b):
    (ax, ay, az), (bx, by, bz) = np.moveaxis(a, -1, 0), np.moveaxis(b, -1, 0)
    return np.stack(np.broadcast_arrays(ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx), -1)


def flaps(v, w, power, t, body):
    phase = (FLAP_HZ * t - np.array([0, 0, REAR_LAG, REAR_LAG])) % 1
    fast = phase < FAST_SHARE
    place = np.where(fast, 1 - 2 * phase / FAST_SHARE, 2 * (phase - FAST_SHARE) / (1 - FAST_SHARE) - 1)
    rate = np.where(fast, -2 / FAST_SHARE, 2 / (1 - FAST_SHARE)) * FLAP_HZ
    size = -MIRROR * SWING * np.where(np.abs(power) < 0.02, 0, power)
    angle, turn = FLAP_AT + size * place, size * rate
    out = np.stack([np.cos(angle), np.sin(angle), 0 * angle], -1)
    face = np.stack([-np.sin(angle), np.cos(angle), 0 * angle], -1)
    at = RADIUS * np.stack([np.cos(FLAP_AT), np.sin(FLAP_AT), 0 * FLAP_AT - PARTS_BELOW / RADIUS], -1) + FLAP_OUT * out
    speed = ((v[:, None] + cross(w[:, None], at)) * face).sum(-1) + FLAP_OUT * turn
    force = (-0.5 * AIR * body["plate"] * FLAP_AREA * np.abs(speed) * speed)[..., None] * face
    return force.sum(1), cross(at, force).sum(1)


def push(speed, body=BELFY, power=1.0):
    """The flaps' average forward push in newtons at a steady speed."""
    still, full = np.zeros((1, 3)), np.full((1, 4), power)
    return np.mean([flaps(np.array([[speed, 0, 0]]), still, full, t, body)[0][0, 0] for t in np.arange(0, 1 / FLAP_HZ, 0.001)])


def fly(moves, seconds, body=BELFY, on=math.inf, wind=lambda t, p: 0, heavy_g=0, nose_g=0, layer_g_per_m=0, lean=0):
    """Fly every (left, right) power in moves at once from rest and give back each path."""
    n = len(moves)
    m, dragged, spin = body["mass"], np.array(body["dragged"]), np.array(body["spin"])
    c = np.array([nose_g / 1000 * RADIUS / m, 0, -body["below"]])
    cx = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]])
    inverse = np.linalg.inv(np.block([[np.diag(m + dragged), -m * cx], [m * cx, np.diag(spin)]]))
    drag, spin_drag = np.array(body["drag"]), np.array(body["spin_drag"])
    moves = np.tile(moves, 2)

    def slope(t, p, r, v, w):
        power = np.sign(moves) * np.clip(np.minimum(np.abs(moves), RAMP * t) - RAMP * max(0, t - on), 0, 1)
        up = r[:, 2]
        force, torque = flaps(v, w, power, t, body)
        force = force - drag * v - (heavy_g + layer_g_per_m * p[:, 2:]) / 1000 * G * up
        torque = torque - spin_drag * w - m * G * cross(c, up)
        along, around = (m + dragged) * v + m * cross(w, c), spin * w + m * cross(c, v)
        change = np.hstack([force - cross(w, along), torque - cross(v, along) - cross(w, around)]) @ inverse.T
        return (r @ v[..., None])[..., 0] + wind(t, p), cross(r, w[:, None]), change[:, :3], change[:, 3:]

    tip = np.array([[math.cos(lean), 0, -math.sin(lean)], [0, 1, 0], [math.sin(lean), 0, math.cos(lean)]])
    state = [np.zeros((n, 3)), np.tile(tip, (n, 1, 1)), np.zeros((n, 3)) - wind(0, np.zeros((n, 3))), np.zeros((n, 3))]
    times, path, turned = np.arange(0, seconds, DT), [], []
    for t in times:
        path.append(state[0])
        turned.append(state[1])
        k1 = slope(t, *state)
        k2 = slope(t + DT / 2, *(s + DT / 2 * k for s, k in zip(state, k1)))
        k3 = slope(t + DT / 2, *(s + DT / 2 * k for s, k in zip(state, k2)))
        k4 = slope(t + DT, *(s + DT * k for s, k in zip(state, k3)))
        state = [s + DT / 6 * (a + 2 * b + 2 * c_ + d) for s, a, b, c_, d in zip(state, k1, k2, k3, k4)]
    path, turned = np.stack(path, 1), np.stack(turned, 1)
    return {"t": times, "x": path[..., 0], "y": path[..., 1], "z": path[..., 2], "nose_up": np.arcsin(np.clip(turned[..., 2, 0], -1, 1)),
            "heading": np.unwrap(np.arctan2(turned[..., 1, 0], turned[..., 0, 0]))}
