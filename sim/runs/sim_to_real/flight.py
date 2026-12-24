"""A second simulator of Belfy in 3D: height, tilt and swing, from published equations (sources and results: FLIGHT.md).

Every speed is measured against the air, so wind just carries her. Units are meters, kilograms, seconds and radians.
sim/.venv/Scripts/python.exe sim/runs/sim_to_real/flight.py flies 200 moves in this simulator and in the flat one (real_body.py), then adds what the flat one leaves out, one thing at a time.
"""
import math
import pathlib
import sys

import numpy as np

AIR, G, DT, ROOM_K = 1.2, 9.81, 0.02, 295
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
         "below": PARTS * PARTS_BELOW / DISPLACED, "flaps_at": np.stack([RADIUS * np.cos(FLAP_AT), RADIUS * np.sin(FLAP_AT), 0 * FLAP_AT - PARTS_BELOW], -1),
         "drag": (0.0125, 0.0125, 0.048), "spin_drag": (0.00086, 0.00086, 0.00009), "plate": 1.2, "feels": 1, "drag2": 0, "spin_drag2": 0}
GEORGIA_TECH = {**BELFY, "mass": 0.1249, "dragged": (0.0466, 0.0466, 0.0545), "spin": (0.0066,) * 3, "below": 0.09705, "plate": 0}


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
    at = body["flaps_at"] + FLAP_OUT * out
    speed = body["feels"] * ((v[:, None] + cross(w[:, None], at)) * face).sum(-1) + FLAP_OUT * turn
    force = (-0.5 * AIR * body["plate"] * FLAP_AREA * np.abs(speed) * speed)[..., None] * face
    return force.sum(1), cross(at, force).sum(1)


def push(speed, body=BELFY, sides=(1, 1)):
    """The flaps' average push forward (newtons) and to the left turn (newton meters) at a steady speed."""
    both = [flaps(np.array([[speed, 0, 0]]), np.zeros((1, 3)), np.tile(sides, (1, 2)), t, body) for t in np.arange(0, 1 / FLAP_HZ, 0.001)]
    return np.mean([force[0, 0] for force, _ in both]), np.mean([torque[0, 2] for _, torque in both])


def fly(moves, seconds, body=BELFY, on=math.inf, wind=lambda t, p: 0, heavy_g=0, nose_g=0, warmer_up=0, lean=0):
    """Fly every (left, right) power in moves at once from rest and give back each path. warmer_up is how many C warmer the air gets each meter up."""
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
        force = force - (drag + body["drag2"] * np.linalg.norm(v, axis=-1, keepdims=True)) * v - (heavy_g / 1000 + warmer_up / ROOM_K * m * p[:, 2:]) * G * up
        torque = torque - (spin_drag + body["spin_drag2"] * np.abs(w)) * w - m * G * cross(c, up)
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


def flat_guesses(values):
    """Belfy with the flat simulator's assumptions: its push, drag and turning from body.json, and flaps that push the same at any speed."""
    m = BELFY["mass"] + BELFY["dragged"][0]
    plate = values["thrust_m_s2"] * m / push(0)[0] * BELFY["plate"]
    windup = values["turn_rate_rad_s"] / values["spin_up_s"]
    heavy = push(0, {**BELFY, "plate": plate}, (-1, 1))[1] / windup
    return {**BELFY, "plate": plate, "feels": 0, "drag": (0, 0, 0.048), "drag2": values["drag_per_m"] * m,
            "spin": (*BELFY["spin"][:2], heavy), "spin_drag": (0.00086, 0.00086, 0), "spin_drag2": np.array([0, 0, heavy * windup / values["turn_rate_rad_s"] ** 2])}


def fly_flat(env, moves, seconds, on):
    """real_body.py's own flying, in an empty 200 m room. Push goes with power squared, like_chip's middle guess."""
    ends = []
    for move in moves:
        env.pos, env.vel, env.heading, env.spin, env.clock = np.array([100.0, 100.0]), np.zeros(2), 0.0, 0.0, 0.0
        for t in np.arange(0, seconds - 0.05, 0.1) + 0.1:
            power = np.sign(move) * np.clip(np.minimum(np.abs(move), RAMP * t) - RAMP * max(0, t - on), 0, 1)
            env._fly(power * np.abs(power))
        ends.append((*(env.pos - 100), 0, env.heading))
    return np.array(ends)


def main():
    here = pathlib.Path(__file__).resolve()
    sys.path[:0] = [str(here.parents[1] / "real_body"), str(here.parents[2] / "python")]
    from real_body import BODY, RealBodyEnv
    forward, turn = np.random.default_rng(10000).uniform(-0.6, 0.6, (2, 200))
    moves, seconds, on = np.column_stack([forward - turn, forward + turn]), 30, 20
    env = RealBodyEnv()
    env.reset(seed=10000)
    env.room, env.boxes = np.array([200.0, 200.0]), np.zeros((0, 4))
    start, blow = flat_guesses(BODY), lambda speed: {"wind": lambda t, p: np.array([[0, speed, 0]])}

    def ends(body, **more):
        out = fly(moves, seconds, body, on, **more)
        return np.column_stack([out[k][:, -1] for k in ("x", "y", "z", "heading")]), np.degrees(np.abs(out["nose_up"]).max())

    def tell(what, one, two, lean):
        far, turned = np.linalg.norm(one[:, :3] - two[:, :3], axis=1), np.degrees(np.abs(one[:, 3] - two[:, 3]))
        print(f"{what:58} {100 * np.median(far):6.1f} {100 * np.percentile(far, 90):6.1f} {np.median(turned):6.1f} {lean:6.1f}", flush=True)

    flat = fly_flat(env, moves, seconds, on)
    print(f"200 moves, {seconds} s each, flaps on for {on} s. The flat one flies {100 * np.median(np.hypot(*flat[:, :2].T)):.0f} cm and turns {np.degrees(np.median(np.abs(flat[:, 3]))):.0f} degrees (middle move)")
    print(f"{'path change after 30 s':58} {'middle':>6} {'9 in 10':>6} {'turned':>6} {'lean':>6}\n{'':58} {'cm':>6} {'cm':>6} {'deg':>6} {'deg':>6}")
    same, lean = ends(start)
    tell("both on the flat one's assumptions", same, flat, lean)
    feels = {**start, "feels": 1, "spin_drag2": 0}
    for what, body, more in (
            ("1 g too heavy", start, {"heavy_g": 1}), ("0.1 g too heavy", start, {"heavy_g": 0.1}),
            ("0.1 g too heavy, air 1 C warmer each meter up", start, {"heavy_g": 0.1, "warmer_up": 1}),
            ("air at 30 cm/s, above a heater", start, blow(0.30)), ("air at 12.4 cm/s, the empty homes", start, blow(0.124)), ("air at 5.3 cm/s, the lived-in homes", start, blow(0.053)),
            ("flaps that feel the air they row through", feels, {}), ("Georgia Tech's measured drag", {**start, "drag": GEORGIA_TECH["drag"], "drag2": 0}, {}),
            ("1 g too much on her nose", start, {"nose_g": 1}), ("no swing", {**start, "below": 10 * start["below"]}, {})):
        new, lean = ends(body, **more)
        tell(what, new, same, lean)
    new, lean = ends(BELFY)
    tell("my best guess of her against the flat one", new, flat, lean)
    print("push in mN at 0, 2, 4, 6, 8 cm/s:", *(f"{1000 * push(speed)[0]:.2f}" for speed in (0, 0.02, 0.04, 0.06, 0.08)))
    for name, body in (("flat assumptions", start), ("my best guess", BELFY)):
        out = fly(np.array([[1, 1], [0.6, 0.6], [-1, 1], [-0.6, 0.6]]), 60, body)
        k = round(1 / FLAP_HZ * 12 / DT)
        print(f"{name}: forward {100 * (out['x'][0, -1] - out['x'][0, -1 - k]) / (k * DT):.1f} cm/s at full power, {100 * (out['x'][1, -1] - out['x'][1, -1 - k]) / (k * DT):.1f} at 0.6. "
              f"Turning {(out['heading'][2, -1] - out['heading'][2, -1 - k]) / (k * DT):.2f} rad/s at full power, {(out['heading'][3, -1] - out['heading'][3, -1 - k]) / (k * DT):.2f} at 0.6")


if __name__ == "__main__":
    main()
