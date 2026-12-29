"""Turns phone videos or typed numbers into Belfy's push, drag, speed and turning, with error bars.

sim/.venv/Scripts/python.exe sim/runs/sim_to_real/fit_flight.py glide=1.mp4 glide=2.mp4 glide=3.csv spin=4.mp4 ...
  glide: a hand push, motors off.  spin: a hand spin, motors off.  fly: flaps straight ahead, 2 runs from still and 4 with a gentle push.
  turn: flaps turning on the spot.  stick: 2 motors on the ends of a hanging stick, --dots is the distance between the middles of the 2 flaps.
A video looks up from a phone lying on the floor at 2 sticky dots under her, orange in front and green behind, --dots meters apart.
A .csv has the columns t,x,y,deg: seconds, meters, meters and where her nose points.
The law it fits is the flat simulator's, plus a push that may fade with speed. Where a name it prints is in body.json, the number goes there.
"""
import argparse
import math

import numpy as np

FRONT, BACK = (0, 110, 255), (60, 190, 40)
STEP = 0.1
PUSH, FADE, DRAG, WIND = 0, 1, 2, slice(3, 5)


def dots(frame):
    """The middle of the orange dot and of the green dot in a blue, green, red picture, or None if one is missing or cut off by the edge."""
    blue, green, red = np.moveaxis(frame.astype(float), -1, 0)
    found = []
    for strong in (np.minimum(red - green, green - blue + 20) - 40, green - np.maximum(red, blue) - 40):
        strong = np.clip(strong, 0, None)
        edge = strong[[0, -1]].any() or strong[:, [0, -1]].any()
        if edge or (strong > 0).sum() < 20:
            return None
        found += [(strong * grid).sum() / strong.sum() for grid in np.indices(strong.shape)[::-1]]
    return found


def spots(frames):
    """From (seconds, picture) pairs: rows of seconds, the point between her dots, where her nose points and the gap between the dots, in pixels."""
    rows = []
    for t, frame in frames:
        if (found := dots(frame)) is not None:
            (fx, fy, bx, by), (tall, wide) = found, frame.shape[:2]
            gap = math.hypot(fx - bx, fy - by)
            rows.append((t, (fx + bx - wide) / 2, (tall - fy - by) / 2, (fx - bx) / gap, (by - fy) / gap, gap))
    if len(rows) < 10:
        raise ValueError(f"I saw both dots in only {len(rows)} pictures")
    rows = np.array(rows)
    return rows[abs(rows[:, 5] / np.median(rows[:, 5]) - 1) < 0.2]


def tracks(clips, apart):
    """Rows of seconds, meters, meters and radians for each clip. The gap gives her height in each clip, how fast she sinks and how much the
    phone leans. One clip can't tell sinking from leaning, so film both ways, don't move the phone, and don't change her weight."""
    known = []
    for i, rows in enumerate(clips):
        height, middle, nose = np.zeros((len(rows), len(clips) + 1)), rows[:, 1:3], rows[:, 3:5]
        height[:, i], height[:, -1] = 1, rows[:, 0]
        known.append(np.hstack([height, middle + (middle * nose).sum(1)[:, None] * nose]))
    level = np.eye(len(clips) + 3)[-2:] * 50
    fit = np.linalg.lstsq(np.vstack([*known, level]), np.append(np.log(np.concatenate([rows[:, 5] for rows in clips])), [0, 0]))[0]
    return [np.column_stack([rows[:, 0], rows[:, 1:3] * (apart / np.exp(k[:, :-2] @ fit[:-2]) * (1 - rows[:, 1:3] @ fit[-2:]))[:, None],
                             np.unwrap(np.arctan2(rows[:, 4], rows[:, 3]))]) for rows, k in zip(clips, known)]


def pictures(path):
    import cv2
    video = cv2.VideoCapture(path)
    while (got := video.read())[0]:
        yield video.get(cv2.CAP_PROP_POS_MSEC) / 1000, got[1]


def load(names, apart):
    names = [name.split("=", 1) for name in names]
    clips = [spots(pictures(path)) for _, path in names if not path.lower().endswith(".csv")]
    filmed, runs = iter(tracks(clips, apart) if clips else ()), []
    for kind, path in names:
        if path.lower().endswith(".csv"):
            rows = np.loadtxt(path, delimiter=",", skiprows=1)
            runs.append((kind, np.column_stack([rows[:, :3], np.radians(rows[:, 3])])))
        else:
            runs.append((kind, next(filmed)))
    return [(kind, rows * [1, 1, 1, apart / 2] if kind == "stick" else rows) for kind, rows in runs]


def paths(tries, runs):
    """Every run flown once for each row of tries: the 5 shared numbers, then each run's start place and speed."""
    n = len(runs)
    shared, starts = tries[:, None, :5], tries[:, 5:].reshape(len(tries), n, 4)
    grid = np.arange(0, max(rows[-1, 0] - rows[0, 0] for _, rows, _ in runs) + 2 * STEP, STEP)
    ahead = np.stack([np.stack([np.interp(grid, rows[:, 0] - rows[0, 0], way) for way in nose.T], -1) for _, rows, nose in runs])
    on = np.array([[kind in ("fly", "turn")] for kind, _, _ in runs])

    def pull(speed, nose):
        felt = speed - shared[..., WIND]
        push = shared[..., [PUSH]] - shared[..., [FADE]] * (felt * nose).sum(-1, keepdims=True)
        return on * push * nose - shared[..., [DRAG]] * np.linalg.norm(felt, axis=-1, keepdims=True) * felt

    place, speed, path = starts[..., :2], starts[..., 2:], []
    for k in range(len(grid)):
        path.append(place)
        half = speed + STEP / 2 * pull(speed, ahead[:, k])
        place, speed = place + STEP * half, speed + STEP * pull(half, ahead[:, k])
    path = np.stack(path, 2)
    out = []
    for i, (_, rows, _) in enumerate(runs):
        at, part = np.divmod((rows[:, 0] - rows[0, 0]) / STEP, 1)
        at = at.astype(int)
        flown = path[:, i, at] * (1 - part)[:, None] + path[:, i, at + 1] * part[:, None]
        out.append((flown - rows[:, 1:3]).reshape(len(tries), -1))
    return np.hstack(out)


def first_guess(runs, free):
    guess = [0.005, 0, 0.2, 0, 0]
    for _, rows, _ in runs:
        early = rows[:, 0] < rows[0, 0] + 2
        guess += [*rows[0, 1:3], *np.polyfit(rows[early, 0], rows[early, 1:3], 1)[0]]
    guess = np.array(guess)
    guess[[i for i in range(5) if i not in free]] = 0
    return guess


def solve(runs, free, guess):
    """Least squares (Levenberg and Marquardt) for the free shared numbers and every start."""
    moves = np.eye(len(guess))[[*free, *range(5, len(guess))]] * 1e-4
    damp, miss = 1e-3, paths(guess[None], runs)[0]
    for _ in range(60):
        slope = (paths(guess + moves, runs) - miss) / 1e-4
        square = slope @ slope.T
        step = -np.linalg.solve(square + damp * np.diag(np.diag(square)), slope @ miss) @ moves / 1e-4
        new = paths((guess + step)[None], runs)[0]
        if new @ new < miss @ miss:
            done = miss @ miss - new @ new < 1e-9 * (miss @ miss)
            guess, miss, damp = guess + step, new, damp / 5
            if done:
                break
        else:
            damp *= 5
    return guess


def straight(shared):
    push, fade, drag = shared[:3]
    found = {"drag_per_m": drag, "room_air_m_s": math.hypot(*shared[WIND])}
    if push:
        found |= {"thrust_m_s2": push, "push_lost_per_s": fade, "top_speed_m_s": 2 * push / (fade + math.sqrt(max(fade**2 + 4 * drag * push, 1e-12)))}
    return found


def turning(shared):
    push, _, drag = shared[:3]
    found = {"spin_drag_per_rad": drag}
    if push:
        found |= {"turn_rate_rad_s": math.sqrt(max(push / drag, 0)), "spin_up_s": 1 / math.sqrt(max(push * drag, 1e-12))}
    return found


def range95(spare):
    return 1.96 + 2.4 / spare + 3 / spare**2 + 5 * (spare == 1)


def stick(runs):
    """The steady speed in the last half of each run. A stick that stops speeding up has flaps with no push left. Turning both ways cancels a draft."""
    if 0 < len(runs) < 3:
        raise ValueError("I need at least 3 stick runs for an error bar")
    speeds = [abs(np.polyfit(*rows[rows[:, 0] > rows[[0, -1], 0].mean()][:, [0, 3]].T, 1)[0]) for rows in runs]
    return {"push_ends_m_s": (np.mean(speeds), range95(len(speeds) - 1) * np.std(speeds, ddof=1) / math.sqrt(len(speeds)))} if speeds else {}


def fit(runs):
    """{name: (value, give or take)}. The give or take is a 95% range from leaving out one run at a time, wider when there are few runs."""
    answers = stick([rows for kind, rows in runs if kind == "stick"])
    for kinds, name in ((("glide", "fly"), straight), (("spin", "turn"), turning)):
        mine = []
        for kind, rows in runs:
            if kind in kinds:
                nose = np.column_stack([np.cos(rows[:, 3]), np.sin(rows[:, 3])])
                if name is turning:
                    way = np.sign(rows[-1, 3] - rows[0, 3])
                    rows, nose = np.column_stack([rows[:, 0], rows[:, 3] * way, 0 * rows[:, :2]]), np.tile([1.0, 0.0], (len(rows), 1))
                mine.append((kind, rows, nose))
        if not mine:
            continue
        if min(sum(kind == k for kind, _, _ in mine) or 3 for k in kinds) < 3:
            raise ValueError(f"I need at least 3 runs of each kind for an error bar, and {kinds} has fewer")
        free = [PUSH] * any(kind == kinds[1] for kind, _, _ in mine) + [FADE] * (name is straight and any(kind == "fly" for kind, _, _ in mine)) + [DRAG] + [3, 4] * (name is straight)
        whole = solve(mine, free, first_guess(mine, free))
        others = [name(solve(mine[:i] + mine[i + 1:], free, np.delete(whole, range(5 + 4 * i, 9 + 4 * i)))) for i in range(len(mine))]
        wide = range95(max(len(mine) - len(free), 1))
        for key, value in name(whole).items():
            answers[key] = value, wide * math.sqrt((len(mine) - 1) * np.var([other[key] for other in others]))
    return answers


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("runs", nargs="+", metavar="kind=file")
    ask.add_argument("--dots", type=float, default=0.30, help="meters between the middles of her two dots")
    said = ask.parse_args()
    for name, (value, give) in fit(load(said.runs, said.dots)).items():
        print(f"{name:18} {value:8.4f}  give or take {give:.4f}")


if __name__ == "__main__":
    main()
