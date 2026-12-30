"""Turns the numbers from DESK-HOUR.md into Belfy's body numbers, each with a 95% range. It only prints. It never changes body.json.

    sim/.venv/Scripts/python.exe sim/flight/desk_hour.py notes.json

notes.json holds only what was really measured. Leave out what wasn't:
{"zeros": {"looks": N, "zeros": N, "minutes": N},
 "air": {"celsius": N, "sea_hpa": N, "metres_above_sea": N},
 "mug_g": [[mug alone, mug with her tied on], ...], "empty_balloons_g": N,
 "films": [["glide", "C:/path/long.mp4", second she's let go, second to stop], ["spin", "C:/path/long.mp4", N, N], ...], "dots_cm": N,
 "quick_push_cm": {"0.35": [N, ...], "0.25": [N, ...]}}
One long film can hold every push and twist. fit_flight.py finds her dots in it, only between each letting go and its stop. Leave drift films out: in pretend tests they doubled the range on her drag.
"""
import argparse
import json
import math
import sys
from itertools import dropwhile, groupby, pairwise, takewhile
from operator import itemgetter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "runs/sim_to_real"))

import fit_flight

BODY = HERE / "body.json"
FILE = json.loads(BODY.read_text(encoding="utf-8"))
AIR_OF_SIM, SENSOR_PER_S, DRAWS = 1.2, 25, 20000
HELIUM_PURE, DRAGGED = (0.95, 1.0), (0.35, 0.55)
DRAG_AT = FILE["drag_at"]["value"]
SKIN = 2 * 1.3 * 0.6 * 3.87 * math.sqrt(1.5e-5) * FILE["radius"]["value"] ** 4
RULES = {"speed to the 1": (lambda x: 1 - np.exp(-x), (math.log(2), math.log(2))),
         "speed to the 1.5": (lambda x: x / (1 + x), (math.sqrt(2) - 1, 2 - math.sqrt(2))),
         "speed to the 2": (np.log1p, (1, 2))}
OURS = "speed to the 1.5"


def average(values, rng):
    values = np.asarray(values, float)
    give = fit_flight.range95(len(values) - 1) * values.std(ddof=1) / math.sqrt(len(values))
    return rng.normal(values.mean(), give / 1.96, DRAWS)


def pushed_aside(notes, rng):
    """Kilograms of air her balloons push aside, as if the air were the simulator's own 1.2 kg/m3."""
    air = notes["air"]
    if not 5 < air["celsius"] < 40 or not 900 < air["sea_hpa"] < 1090:
        raise SystemExit("Celsius and hPa, please. 68 F is 20 C, and 29.92 inches is 1013 hPa.")
    lifts = [alone - tied for alone, tied in notes["mug_g"]]
    if min(lifts) <= 0:
        raise SystemExit("The mug has to weigh less with her tied on. Are the two numbers swapped?")
    lift = rng.choice(lifts, (DRAWS, len(lifts))).mean(1) + rng.normal(0, 1 / math.sqrt(len(lifts)), DRAWS)
    foil = notes["empty_balloons_g"] + rng.normal(0, 1, DRAWS)
    hpa = air["sea_hpa"] * (1 - 2.25577e-5 * air["metres_above_sea"]) ** 5.25588
    density = 100 * hpa / (287.05 * (air["celsius"] + 273.15))
    lifting = rng.uniform(*HELIUM_PURE, DRAWS) * (1 - 4.0026 / 28.96)
    return (lift + foil) / 1000 / lifting * AIR_OF_SIM / density


def glide_miss(guess, tracks, crawl):
    """Where a gliding Belfy would be, minus where the films saw her. It's fly.cu's own drag, solved on paper for steady air."""
    drag, wind, misses = math.exp(guess[0]), guess[1:3], []
    for rows, start in zip(tracks, guess[3:].reshape(-1, 4)):
        t, felt = rows[:, 0] - rows[0, 0], start[2:] - wind
        speed = math.hypot(*felt) + 1e-9
        gone = np.log((speed * -np.expm1(-drag * crawl * t) + crawl) / crawl) / drag
        misses.append((start[:2] + wind * t[:, None] + felt / speed * gone[:, None] - rows[:, 1:3]).ravel())
    return np.concatenate(misses)


def settle(miss, guess):
    """Least squares (Levenberg and Marquardt)."""
    damp, now, moves = 1e-3, miss(guess), np.eye(len(guess)) * 1e-6
    for _ in range(100):
        slope = np.stack([miss(guess + move) - now for move in moves]) / 1e-6
        square = slope @ slope.T
        step = np.linalg.solve(square + damp * np.diag(np.diag(square) + 1e-9), slope @ now)
        new = miss(guess - step)
        if new @ new < now @ now:
            done = now @ now - new @ new < 1e-7 * (now @ now)
            guess, now, damp = guess - step, new, damp / 5
            if done:
                break
        else:
            damp *= 5
            if damp > 1e9:
                break
    return guess


def glide(tracks, crawls, rng):
    """Draws of her drag, 1/m, and the room's air, m/s, for each guessed crawl. The spread comes from leaving out one film at a time."""
    if len(tracks) < 5:
        raise SystemExit("I need at least 5 push films.")
    guess = [math.log(0.3), 0, 0]
    for rows in tracks:
        early = rows[:, 0] < rows[0, 0] + 3
        guess += [*rows[0, 1:3], *np.polyfit(rows[early, 0], rows[early, 1:3], 1)[0]]
    guess, ends, fits = np.array(guess), np.linspace(0.0005, max(crawls), 3), []
    for crawl in ends:
        guess = settle(lambda g: glide_miss(g, tracks, crawl), guess)
        others = [settle(lambda g: glide_miss(g, tracks[:i] + tracks[i + 1:], crawl), np.delete(guess, range(3 + 4 * i, 7 + 4 * i)))[:3] for i in range(len(tracks))]
        fits.append([guess[:3], fit_flight.range95(len(tracks) - 3) / 1.96 * np.sqrt((len(tracks) - 1) * np.var(others, 0))])
    middle, give = (np.stack([np.interp(crawls, ends, [fit[part][k] for fit in fits]) for k in range(3)]) for part in (0, 1))
    drawn = middle + give * rng.normal(size=middle.shape)
    return np.exp(drawn[0]), np.hypot(*drawn[1:])


def twist(track):
    """How far each turning rule misses one hand twist, her first speed, and how fast she slows."""
    t, angle = track[:, 0] - track[0, 0], np.abs(track[:, 3] - track[0, 3])
    slows, angle = np.geomspace(1e-4, 3, 4000)[:, None], angle - angle.mean()
    found = {}
    for name, (shape, _) in RULES.items():
        curve = shape(slows * t) / slows
        curve -= curve.mean(1, keepdims=True)
        start = curve @ angle / (curve**2).sum(1)
        miss = ((angle - start[:, None] * curve) ** 2).sum(1)
        best = miss.argmin()
        found[name] = miss[best], start[best], slows[best, 0]
    return found


def load(notes):
    """Each push and twist, read only from the picture where she's let go to the one where we stop. One long film can hold them all."""
    for film in notes["films"]:
        try:
            _, _, go, stop = film
            timed = 0 < go < stop
        except (TypeError, ValueError):
            timed = False
        if not timed:
            raise SystemExit(f"{film} needs the second she's let go and the second to stop, or a hand gets read as a glide.")
    films, clips = sorted(notes["films"], key=itemgetter(1, 2)), []
    for one, after in pairwise(films):
        if one[1] == after[1] and after[2] < one[3]:
            raise SystemExit(f"{one} and {after} overlap. Stop before she's touched again.")
    for file, parts in groupby(films, itemgetter(1)):
        rest = fit_flight.pictures(file)
        for _, _, go, stop in parts:
            free = dropwhile(lambda seen, go=go: seen[0] < go, rest)
            clips.append(fit_flight.spots(takewhile(lambda seen, stop=stop: seen[0] <= stop, free)))
    return list(zip([film[0] for film in films], fit_flight.tracks(clips, notes["dots_cm"] / 100)))


def answers(notes, runs):
    """{name in body.json: (low, high, where it comes from)}, and the turning rule when there are spins."""
    rng, found = np.random.default_rng(0), {}

    def keep(name, draws, why):
        found[name] = (*np.percentile(draws, [2.5, 97.5]), why)

    if "zeros" in notes:
        count = notes["zeros"]
        seen = min(count["looks"], SENSOR_PER_S * 60 * count["minutes"])
        zeros = count["zeros"] / count["looks"] * seen
        keep("zeros", rng.beta(zeros + 0.5, seen - zeros + 0.5, DRAWS) * (rng.random(DRAWS) > 0.05 * (zeros == 0)), "measured")
    mass = None
    if "mug_g" in notes:
        mass = pushed_aside(notes, rng) * (1 + rng.uniform(*DRAGGED, DRAWS))
        keep("mass", mass, "lift measured, dragged air (35 to 55%) still a guess")
    glides = [rows for kind, rows in runs if kind == "glide"]
    if glides:
        crawl = rng.uniform(*FILE["crawl"]["value"], DRAWS)
        drag, air = glide(glides, crawl, rng)
        keep("air", air, "measured, this room in this hour only")
        if mass is not None:
            keep("cda", drag * mass * (DRAG_AT + crawl) / DRAG_AT / (AIR_OF_SIM / 2), "measured, crawl and dragged air still guesses")
    twists = [twist(rows) for kind, rows in runs if kind == "spin"]
    if twists:
        totals = {name: sum(each[name][0] for each in twists) for name in RULES}
        rule = min(totals, key=totals.get)
        found["turning rule"] = rule
        found["halvings"] = [[turn / each[rule][2] for turn in RULES[rule][1]] for each in twists]
        if rule == OURS:
            slowing = average([2 * each[rule][2] / math.sqrt(each[rule][1]) for each in twists], rng)
            keep("yaw", slowing * rng.uniform(*FILE["inertia"]["value"], DRAWS) / SKIN, "measured, inertia still a guess")
    return found


def quick_push(tries):
    old, new = (np.array(tries[share], float) for share in ("0.35", "0.25"))
    more = new.mean() - old.mean()
    give = fit_flight.range95(min(len(old), len(new)) - 1) * math.sqrt(old.var(ddof=1) / len(old) + new.var(ddof=1) / len(new))
    winner = "Can't tell yet. Do more pairs" if abs(more) < give else "0.25 moves her more" if more > 0 else "0.35 moves her more"
    return f"{winner}. 0.25 went {more:+.0f} cm further, give or take {give:.0f}"


def main(argv=None):
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("notes", type=Path)
    notes = json.loads(ask.parse_args(argv).notes.read_text(encoding="utf-8"))
    found = answers(notes, load(notes) if "films" in notes else [])
    if "turning rule" in found:
        rule = found.pop("turning rule")
        print("Each twist's first and second halving, seconds:", ", ".join(f"{a:.0f} and {b:.0f}" for a, b in found.pop("halvings")))
        print(f"She slows with {rule}." + ("" if rule == OURS else " The simulator uses 1.5, so its turning rule is wrong. Don't fix that with yaw."))
    if "quick_push_cm" in notes:
        print(quick_push(notes["quick_push_cm"]))
    print("\nLines to change in body.json. I changed nothing.")
    for name, (low, high, why) in found.items():
        guess = FILE[name]["value"]
        first, last = guess if isinstance(guess, list) else (guess, guess)
        where = "inside" if first <= low and high <= last else "outside" if high < first or low > last else "partly outside"
        print(f'  "{name}": [{low:.4g}, {high:.4g}]  today {guess}. {where.capitalize()} today\'s guess, its middle moves {(low + high - first - last) / 2:+.3g}. {why}')


if __name__ == "__main__":
    main()
