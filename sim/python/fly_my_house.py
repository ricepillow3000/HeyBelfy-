"""Watch Belfy fly the homes my_house.py made from your file. Trains nothing.

Run: python fly_my_house.py ../my_house/home.txt   (prints how many new rooms 4 pilots find and draws where they flew in your house into sim/my_house/home_flights.svg, which git ignores)

Every pilot gets the same homes, starts and air, and only her nose sensor. A new room counts once, when all of her is in it. The one she starts in doesn't count.
"""
import argparse
import json
import math
import pathlib
import re
import sys

import belfy_env as E
import my_house as M
import numpy as np

sys.path.insert(0, str(M.R.ROOT / "runs" / "brain_race"))
import judge
from real_body import BODY, MAX_M, NOMINAL, SLOTS, TICK


class Wall:
    """Keeps a wall on her left with her nose alone: she flies 1.25 m, turns left to peek, flies on, and turns right at a wall.
    Copied from john/cross-a-house (cross_house.py) with its tuned numbers. She can't feel her turns or her speed, so she adds up her own pushes to guess them.
    curve is how her push grows with her flap power: 1 in today's body, 2 in the truer one on john/race-ground."""

    def __init__(self, env):
        self.curve = env.chip.curve if hasattr(env, "chip") else 1.0
        self.facing = self.spin = self.speed = self.flown = self.aim = 0.0
        self.turning, self.looks, self.last, self.was = False, 0, E.IDLE, MAX_M

    def __call__(self, look):
        front = MAX_M * float(look[0])
        self._feel(front)
        self.last, self.was = self._move(front), front
        return self.last

    def _feel(self, front):
        push, turn = (BODY["default_power"] * ((self.last == a) - (self.last == b)) for a, b in ((E.FORWARD, E.BACK), (E.RIGHT, E.LEFT)))
        if self.last != E.IDLE and self.was < BODY["stop_mm"] / 1000:
            push, turn = -BODY["escape_power"], 0.0
        elif push > 0 and self.was < BODY["slow_mm"] / 1000:
            push, turn = push * BODY["slow_share"], turn + BODY["slow_turn"]
        push, turn = (math.copysign(abs(v) ** self.curve, v) for v in (push, turn))
        spin = self.spin + NOMINAL.spin_top / NOMINAL.spin_up * (turn - self.spin * abs(self.spin) / NOMINAL.spin_top ** 2) * TICK
        self.facing -= (spin + self.spin) / 2 * TICK
        self.spin = spin
        self.speed += (NOMINAL.thrust * push - NOMINAL.drag * self.speed * abs(self.speed)) * TICK
        if max(front, self.was) < 3 and abs(front - self.was) < 0.1 and abs(spin) < 0.12:
            self.speed += 0.15 * ((self.was - front) / TICK - self.speed)
        self.flown += self.speed * TICK
        self.looks += 1

    def _move(self, front):
        brake = 2 * NOMINAL.spin_top / NOMINAL.spin_up * BODY["default_power"] ** self.curve
        off = self.aim - self.facing + self.spin * abs(self.spin) / brake
        done = abs(off) <= 0.12
        turn = E.IDLE if done and abs(self.spin) < 0.05 else E.LEFT if (self.spin if done else off) > 0 else E.RIGHT
        if self.turning:
            if turn != E.IDLE and self.looks < 200:
                return turn
            self.turning, self.flown, self.looks = False, 0.0, 0
        if front < 0.5 or self.flown > 1.25 or self.looks > 300:
            self.aim = self.facing + (-1 if front < 0.5 else 1)
            self.turning, self.looks = True, 0
            return E.IDLE
        return turn if turn != E.IDLE else E.FORWARD if self.speed < 0.0407 else E.IDLE


def dice(env):
    roll = np.random.default_rng(env.homes[0]["seed"])
    return lambda look: int(roll.integers(5))


PILOTS = {"never moves": ("#777", lambda env: lambda look: E.IDLE), "random": ("#8e44ad", dice), "always forward": ("#1f6fd1", lambda env: lambda look: E.FORWARD), "follows the wall": ("#d3541b", Wall)}


def fly(home, name, minutes):
    """Where she was at every look, her hard hits, the floor she saw and her new rooms."""
    env = judge.start(home, "as she is", None)
    pilot, path, hits = PILOTS[name][1](env), [env.pos], 0
    for _ in range(round(minutes * 60 / TICK)):
        hits += env.step(pilot(env.obs[-len(SLOTS):]))[-1]["hard"]
        path.append(env.pos)
    return np.array(path), hits, env.floor_seen(), new_rooms(np.array(path), home, env.radius)


def new_rooms(path, home, radius):
    def away(rects):
        lo, hi = np.reshape(rects, (-1, 1, 2, 2)).transpose(2, 0, 1, 3)
        return np.hypot(*np.maximum(np.maximum(lo - path, path - hi), 0).transpose(2, 0, 1)).min(0, initial=np.inf)
    whole = away(home["doors"]) >= radius - 0.001
    return max(sum((away(room) == 0)[whole].any() for room in home["floor"]) - 1, 0)


def picture(plan, home, paths):
    """The floor plan with a line for every pilot."""
    left, low = home["sketch"]
    x, y, wide, high = map(float, re.search('viewBox="(.*?)"', plan)[1].split())
    spots = {name: [f"{(a + left) * 100:.1f},{(low - b) * 100:.1f}" for a, b in path[::5]] for name, path in paths.items()}
    lines = [f'<polyline points="{" ".join(at)}" fill="none" stroke="{PILOTS[name][0]}" stroke-width="5"/>' for name, at in spots.items()]
    began = next(iter(spots.values()))[0].split(",")
    key = "".join(f'<tspan fill="{PILOTS[name][0]}">{name}, </tspan>' for name in paths)
    return (f'{plan.removesuffix("</svg>")}{"".join(lines)}<circle cx="{began[0]}" cy="{began[1]}" r="9"/>'
            f'<text x="{x + wide / 2}" y="{y + high - 20}" font-size="18">Where she flew: {key}<tspan>from the black dot</tspan></text></svg>')


@M.plainly()
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("house")
    ap.add_argument("--homes", type=int, default=20)
    ap.add_argument("--minutes", type=float, default=10)
    args = ap.parse_args(argv)
    name = pathlib.Path(args.house).stem
    flown, plan = (M.PRIVATE / f"{name}{end}" for end in ("_homes.json", ".svg"))
    if not (flown.is_file() and plan.is_file()):
        raise SystemExit(f"There is no {flown.name} to fly yet. Run my_house.py with {args.house} first.")
    M.lock()
    plan = plan.read_text(encoding="utf-8")
    try:
        homes = json.loads(flown.read_text(encoding="utf-8"))[:args.homes]
    except ValueError:
        raise SystemExit(f"{flown.name} is cut off. Run my_house.py with {args.house} again.") from None
    if homes[0].get("typed") != M.typed(pathlib.Path(args.house)):
        raise SystemExit(f"{args.house} changed since you last saved it. Run my_house.py with it again, then fly.")
    print(f"Each pilot flies one {args.minutes:g} minute trip in your house and one in each of {len(homes) - 1} copies.\n{'':<18}{'new rooms a trip':<20}{'hard hits a trip':<20}floor seen a trip")
    paths = {}
    for pilot in PILOTS:
        trips = [fly(home, pilot, args.minutes) for home in homes]
        paths[pilot] = trips[0][0]
        hits, floor, rooms = (np.array([t[k] for t in trips], float) for k in (1, 2, 3))
        print(f"{pilot:<18}{f'{rooms.mean():.2f}' + f' +-{judge.margin(rooms):.2f}' * (len(homes) > 1):<20}{hits.mean():<20.2f}{floor.mean():.1f} square meters", flush=True)
    (M.PRIVATE / f"{name}_flights.svg").write_text(picture(plan, homes[0], paths), encoding="utf-8", newline="\n")
    print("In the simulator one wind blows through every room and carries her along, so compare each line with 'never moves'. The air in your house is different.")
    print(f"See where she flew in your house:  {(M.PRIVATE / name).as_posix()}_flights.svg")


if __name__ == "__main__":
    main()
