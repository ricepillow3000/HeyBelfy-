"""Puts the two film adults in a Blender scene and moves them exactly as a saved trip says.

    import film_people
    rig = film_people.load("a")                                   standing, or load("a", "sit")
    film_people.place(rig, x, y, turn, lift)                      someone who never walks: the person's "at", "turn" and "lift"
    film_people.walk(rig, frames, [w[i] for w in log["walks"]], log["dt"])   walker i for the whole trip, frames[k] is step k's film frame
    film_people.mood(rig, "neutral")                              neutral, happy, sad or calm

walk() puts the body where the trip has it on every film frame and turns the shoulders to the saved facing.
Legs are worked out from that path: each foot is set down on the floor once and stays there until it lifts, and longer steps go with faster people.
make_film_people.py builds the models.
"""
import math
import pathlib

import bpy
import numpy as np
from mathutils import Matrix

ROOT = pathlib.Path(__file__).resolve().parents[2]
LOOKS = "ab"
MOODS = ("neutral", "happy", "sad", "calm")
BALL = (-0.085, 0.0)
HEEL, TIP = 0.092, -0.158
SHORT_PAUSE = 0.6
BOTH_DOWN = 0.1
SWAY = 0.066
BEHIND = 0.056
MAX_TWIST = math.radians(50)


def model(look, pose="stand"):
    return ROOT / "sim" / "godot" / "models" / "film" / f"person_{look}{'' if pose == 'stand' else '_' + pose}.glb"


def load(look="a", pose="stand", name="Person"):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(model(look, pose)), disable_bone_shape=True)
    new = [o for o in bpy.data.objects if o not in before]
    rig = next(o for o in new if o.parent is None)
    rig.name, rig.rotation_mode = name, "XYZ"
    for mat in {m for o in new if o.type == "MESH" for m in o.data.materials}:
        _dress(mat)
    mood(rig, "neutral")
    return rig


def _dress(mat):
    kind, nodes, links = mat.name.split(".")[0], mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    if kind.startswith("Skin"):
        bsdf.inputs["Subsurface Weight"].default_value = 0.12
        bsdf.inputs["Subsurface Radius"].default_value = (0.012, 0.004, 0.002)
        bsdf.inputs["Subsurface Scale"].default_value = 1.0
    if kind in ("Sweater", "Pants"):
        grain, bump, spot = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeBump"), nodes.new("ShaderNodeTexCoord")
        grain.inputs["Scale"].default_value = 160 if kind == "Sweater" else 240
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.35, 0.002
        links.new(spot.outputs["Generated"], grain.inputs["Vector"])
        links.new(grain.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def meshes(rig):
    return [o for o in rig.children_recursive if o.type == "MESH"]


def remove(rig):
    bpy.data.batch_remove([*rig.children_recursive, rig])


def mood(rig, word):
    if word not in MOODS:
        raise ValueError(f"no face for {word!r}, only {', '.join(MOODS)}")
    for obj in meshes(rig):
        for key in obj.data.shape_keys.key_blocks[1:] if obj.data.shape_keys else ():
            key.value = key.name == word


def place(rig, x, y, turn, lift=0.0):
    rig.location, rig.rotation_euler = (x, y, lift), (0, 0, turn)


def step_length(speed):
    return 0.56 * max(speed, 0.2) ** 0.6


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def _ease(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


def _runs(path, dt):
    moving = np.r_[False, np.hypot(*np.diff(path, axis=0).T) > 1e-6, False]
    starts, ends = np.flatnonzero(moving[1:] & ~moving[:-1]), np.flatnonzero(moving[:-1] & ~moving[1:])
    runs = []
    for a, b in zip(starts, ends):
        if runs and (a - runs[-1][1]) * dt < SHORT_PAUSE:
            runs[-1][1] = b
        else:
            runs.append([a, b])
    return runs


def _plants(frames, walks, dt, stand):
    """Where and when each foot is down: per side a list of [frame down, frame up, x, y, yaw, roll when landing, roll when lifting]."""
    path, turn = walks[:, :2], np.unwrap(walks[:, 2])
    per_step = (frames[-1] - frames[0]) / max(len(frames) - 1, 1)

    def standing(side, k):
        c, s = math.cos(turn[k]), math.sin(turn[k])
        x, y = stand[side]
        return [path[k, 0] + c * x - s * y, path[k, 1] + s * x + c * y, turn[k]]

    feet = [[[-math.inf, math.inf, *standing(side, 0), 0.0, 0.0]] for side in (0, 1)]
    strides, runs, side = [], _runs(path, dt), 0

    def step(side, up, down, spot, lands, lifts):
        feet[side][-1][1], feet[side][-1][6] = up, lifts
        feet[side].append([max(down, up + 1e-3), math.inf, *spot, lands, 0.0])

    busy = np.zeros(len(path), bool)
    for a, b in runs:
        busy[a + 1:b + 1] = True
    pivots = [[k, k] for k in np.flatnonzero((np.abs(np.diff(turn)) > 1e-6) & ~busy[1:]) + 1]
    for a, b in sorted(pivots + runs):
        if a == b:
            free = min((r[0] for r in runs if r[0] >= a), default=len(path) - 1)
            half = min(0.3 / dt, max(free - a, 0.2) / 2) * per_step
            for n in (0, 1):
                step(n, frames[a] + n * half, frames[a] + (n + 1) * half, standing(n, a), 0.0, 0.0)
            continue
        far = np.r_[0, np.cumsum(np.hypot(*np.diff(path[a:b + 1], axis=0).T))]
        total, rising = far[-1], far + np.arange(len(far)) * 1e-9
        count = max(1, round(total / step_length(total / ((b - a) * dt))))
        size = total / count
        strides += [2 * size] * count

        def when(s):
            return float(np.interp(s, rising, frames[a:b + 1]))

        def where(s):
            return np.array([np.interp(s, rising, path[a:b + 1, i]) for i in (0, 1)])
        effort = min(1.0, size / 0.6)
        for i in range(1, count + 2):
            side = 1 - side
            up, down = when(max(0.0, (i - 1.5 + BOTH_DOWN) * size)), when(min(total, (i - 0.5 - BOTH_DOWN) * size))
            if i >= count:
                spot = standing(side, b)
            else:
                ahead = where(min(total, (i + 0.5) * size)) - where((i - 0.5) * size)
                ahead = ahead / (np.hypot(*ahead) or 1.0)
                facing = float(np.interp(down, frames, turn))
                off = _wrap(math.atan2(ahead[0], -ahead[1]) - facing)
                off = _wrap(off + math.pi) if abs(off) > math.radians(100) else off
                out = SWAY if side == 0 else -SWAY
                yaw = facing + float(np.clip(off, -MAX_TWIST, MAX_TWIST))
                spot = [*(where(i * size) - BEHIND * np.array([math.sin(yaw), -math.cos(yaw)]) + out * np.array([math.cos(yaw), math.sin(yaw)])), yaw]
            step(side, up, down, spot, 0.31 * effort if i <= count else 0.0, 0.70 * effort if i > 1 else 0.0)
    return feet, strides


def _foot(plants, now, ankle):
    """The ankle's x, y, z, the foot's yaw and pitch and the toe's bend, per film frame."""
    rows = np.array(plants)
    at = np.clip(np.searchsorted(rows[:, 0], now, side="right") - 1, 0, len(rows) - 1)
    this, then = rows[at], rows[np.minimum(at + 1, len(rows) - 1)]
    down, up = this[:, 0], this[:, 1]
    swing = now > up
    with np.errstate(invalid="ignore", divide="ignore"):
        u = np.where(swing, (now - up) / np.maximum(then[:, 0] - up, 1e-6), 0.0)
        held = np.where(np.isfinite(down) & np.isfinite(up), up - down, np.inf)
        window = np.where(np.isfinite(held), 0.4 * held, 6.0)
        land = np.where(np.isfinite(down), 1 - _ease((now - down) / np.where(np.isfinite(held), 0.16 * held, 3.0)), 0.0)
        lift = np.where(np.isfinite(up), _ease((now - up) / window + 1), 0.0)
    pitch = np.where(swing, this[:, 6] + (-then[:, 5] - this[:, 6]) * _ease(u / 0.9), this[:, 6] * lift - this[:, 5] * land)
    toe = np.where(swing, this[:, 6] * (1 - _ease(u * 2.2)), np.maximum(pitch, 0))

    def ankle_from(spot, tilt):
        pivot = np.where(tilt > 0, BALL[0], HEEL) - ankle[1]
        y, z = -pivot, ankle[2]
        along = pivot + y * np.cos(tilt) - z * np.sin(tilt)
        high = y * np.sin(tilt) + z * np.cos(tilt)
        return spot[:, 2] - along * np.sin(spot[:, 4]), spot[:, 3] + along * np.cos(spot[:, 4]), high
    from_, to = ankle_from(this, np.where(swing, this[:, 6], pitch)), ankle_from(then, -then[:, 5])
    x, y, z = (a + (b - a) * np.where(swing, g, 0.0) for a, b, g in zip(from_, to, (_ease(u), _ease(u), u)))
    yaw = this[:, 4] + np.where(swing, _wrap(then[:, 4] - this[:, 4]) * _ease(u), 0.0)
    reach = np.array([HEEL, BALL[0]]) - ankle[1]
    lows = [v * np.sin(pitch) - ankle[2] * np.cos(pitch) for v in reach]
    lows.append(lows[1] + (TIP - BALL[0]) * np.sin(pitch - toe))
    clear = np.where(swing, 0.03 * (1 - np.clip(1 - np.minimum(u, 1 - u) / 0.2, 0, 1) ** 2), 0.0)
    return x, y, np.maximum(z, clear - np.min(lows, axis=0)), yaw, pitch, toe


def _turn(axis, angle):
    c, s, out = np.cos(angle), np.sin(angle), np.tile(np.eye(4), (len(angle), 1, 1))
    i, j = (1, 2) if axis == "x" else (0, 1)
    out[:, i, i], out[:, j, j], out[:, i, j], out[:, j, i] = c, c, -s, s
    return out


def _move(v):
    out = np.tile(np.eye(4), (len(v), 1, 1))
    out[:, :3, 3] = v
    return out


def _about(point, turn):
    out = turn.copy()
    out[:, :3, 3] = np.asarray(point) - turn[:, :3, :3] @ np.asarray(point)
    return out


def _basis(along, pole):
    e1 = along / np.linalg.norm(along, axis=-1, keepdims=True)
    e2 = pole - (pole * e1).sum(-1, keepdims=True) * e1
    e2 /= np.linalg.norm(e2, axis=-1, keepdims=True)
    return np.stack([e1, e2, np.cross(e1, e2)], -1)


def _swing_bone(rest_a, rest_b, a, b, pole):
    out = np.tile(np.eye(4), (len(a), 1, 1))
    front = np.array([0.0, -1.0, 0.0])
    turn = _basis(b - a, pole) @ _basis((rest_b - rest_a)[None], front[None]).transpose(0, 2, 1)
    out[:, :3, :3], out[:, :3, 3] = turn, a - turn @ rest_a
    return out


def _poses(rig, frames, walks, dt):
    """Per film frame: where the person is, and how far each bone has moved from the standing pose."""
    rest = {b.name: np.array(b.matrix_local) for b in rig.data.bones}
    joint = {name: m[:3, 3] for name, m in rest.items()}
    frames, walks = np.asarray(frames, float), np.asarray(walks, float)
    now = np.arange(int(frames[0]), int(frames[-1]) + 1, dtype=float)
    x, y, turn = (np.interp(now, frames, v) for v in (walks[:, 0], walks[:, 1], np.unwrap(walks[:, 2])))
    feet, strides = _plants(frames, walks, dt, [joint["foot.L"][:2], joint["foot.R"][:2]])
    ankles, yaws, pitches, toes = [], [], [], []
    for side, plants in zip("LR", feet):
        fx, fy, fz, yaw, pitch, toe = _foot(plants, now, joint[f"foot.{side}"] * (0, 1, 1))
        dx, dy, c, s = fx - x, fy - y, np.cos(turn), np.sin(turn)
        ankles.append(np.stack([c * dx + s * dy, c * dy - s * dx, fz], -1))
        yaws.append(_wrap(yaw - turn))
        pitches.append(pitch)
        toes.append(toe)
    split = (ankles[1][:, 1] - ankles[0][:, 1]) / 2
    hips = (yaws[0] + yaws[1]) / 2
    hip_turn = _turn("z", hips + 0.22 * split)
    legs = {side: (np.linalg.norm(joint[f"shin.{side}"] - joint[f"thigh.{side}"]), np.linalg.norm(joint[f"foot.{side}"] - joint[f"shin.{side}"])) for side in "LR"}
    room = np.zeros(len(now))
    for side, ankle in zip("LR", ankles):
        hip = hip_turn[:, :3, :3] @ joint[f"thigh.{side}"]
        flat = np.linalg.norm(hip[:, :2] - ankle[:, :2], axis=1)
        room = np.minimum(room, ankle[:, 2] + np.sqrt(np.maximum((0.998 * sum(legs[side])) ** 2 - flat ** 2, 0.01)) - hip[:, 2])
    span = max(1, round(0.07 * (len(now) - 1) / max((len(walks) - 1) * dt, 1e-6)))
    around = np.lib.stride_tricks.sliding_window_view(np.pad(room, 2 * span, mode="edge"), 2 * span + 1)
    drop = np.lib.stride_tricks.sliding_window_view(around.min(1), 2 * span + 1).mean(1)
    lean = np.minimum(np.abs(split), 0.3) * 0.06
    down = _move(np.stack([0 * drop, 0 * drop, drop], -1))
    out = {"pelvis": down @ hip_turn, "spine": down @ _turn("z", hips / 2 + 0.05 * split)}
    out["chest"] = down @ _about(joint["spine"], _turn("z", -0.20 * split) @ _turn("x", lean))
    out["head"] = out["chest"] @ _about(joint["head"], _turn("z", 0.20 * split) @ _turn("x", -lean))
    for side, sign, ankle, yaw, pitch, toe in zip("LR", (1, -1), ankles, yaws, pitches, toes):
        hip = (out["pelvis"] @ np.r_[joint[f"thigh.{side}"], 1])[:, :3]
        mid = (hips + yaw) / 2
        pole = np.stack([np.sin(mid), -np.cos(mid), 0 * mid], -1)
        a, b = legs[side]
        d = ankle - hip
        long = np.linalg.norm(d, axis=1, keepdims=True)
        d, reach = d / long, np.minimum(long, a + b - 1e-4)
        along = (a * a - b * b + reach ** 2) / (2 * reach)
        bend = pole - (pole * d).sum(1, keepdims=True) * d
        knee = hip + along * d + np.sqrt(np.maximum(a * a - along ** 2, 0)) * bend / np.linalg.norm(bend, axis=1, keepdims=True)
        out[f"thigh.{side}"] = _swing_bone(joint[f"thigh.{side}"], joint[f"shin.{side}"], hip, knee, pole)
        out[f"shin.{side}"] = _swing_bone(joint[f"shin.{side}"], joint[f"foot.{side}"], knee, ankle, pole)
        out[f"foot.{side}"] = _move(ankle) @ _turn("z", yaw) @ _turn("x", pitch) @ _move(np.tile(-joint[f"foot.{side}"], (len(now), 1)))
        out[f"toe.{side}"] = out[f"foot.{side}"] @ _about((joint[f"toe.{side}"][0], *BALL), _turn("x", -toe))
        back = 0.80 * sign * split
        out[f"upperarm.{side}"] = out["chest"] @ _about(joint[f"upperarm.{side}"], _turn("x", back))
        out[f"forearm.{side}"] = out[f"upperarm.{side}"] @ _about(joint[f"forearm.{side}"], _turn("x", -np.minimum(np.abs(split), 0.3) * 0.5 - 0.6 * np.maximum(-back, 0)))
    return now, np.stack([x, y], -1), turn, out, rest, strides


def walk(rig, frames, walks, dt=0.1, lift=0.0):
    now, at, turn, moved, rest, strides = _poses(rig, frames, walks, dt)
    rig.animation_data_clear()
    place(rig, *at[0], turn[0], lift)
    action = bpy.data.actions.new(rig.name + "Walk")
    slot = action.slots.new("OBJECT", rig.name)
    curves = action.layers.new("Walk").strips.new(type="KEYFRAME").channelbag(slot, ensure=True).fcurves

    def key(path, values):
        for i, line in enumerate(np.asarray(values, np.float32).T):
            curve = curves.new(path, index=i)
            curve.keyframe_points.add(len(now))
            curve.keyframe_points.foreach_set("co", np.stack([now, line], -1).astype(np.float32).ravel())
            curve.keyframe_points.foreach_set("interpolation", np.ones(len(now), np.int32))
            curve.update()
    key("location", np.c_[at, np.full(len(now), lift)])
    key("rotation_euler", np.c_[0 * turn, 0 * turn, turn])
    for bone in rig.pose.bones:
        home, name = rest[bone.name], bone.name
        parent = np.linalg.inv(moved[bone.parent.name]) if bone.parent else np.eye(4)
        basis = np.linalg.inv(home) @ parent @ moved[name] @ home
        turns = np.array([Matrix(m[:3, :3].tolist()).to_quaternion() for m in basis])
        flips = np.cumprod(np.r_[1, np.where((turns[1:] * turns[:-1]).sum(1) < 0, -1, 1)])
        bone.rotation_mode = "QUATERNION"
        key(f'pose.bones["{name}"].rotation_quaternion', turns * flips[:, None])
        if name == "pelvis" or name.startswith("foot"):
            key(f'pose.bones["{name}"].location', basis[:, :3, 3])
    data = rig.animation_data_create()
    data.action, data.action_slot = action, slot
    rig["stride_m"] = float(np.mean(strides)) if strides else 0.0
