"""Can a judge tell Belfy's simulator from the real Belfy? 50% right means it can't tell, 100% means the simulator gives itself away.

    python judge_real.py ~/Belfy-recordings/real_*.jsonl      real recordings against the simulator at the same spots
    python judge_real.py --prove                              how small a change it finds, simulator against simulator

It hears clips of CLIP readings (about 6 seconds) and turns each into the CLUES below. Every real recording is paired with
a simulator copy of the same spot, tape distance, length and pace. Both of a pair are always kept out of learning together,
then judged. The room, the file name, the time of day and the length aren't clues, so it can't win by spotting those.
The simulator is real_body/pretend_pico.py, answering on a pretend clock. On her desk she has no balloon, so she doesn't wobble.
Luck is measured by swapping real and simulator inside pairs, FLIPS times: a score counts when the luckiest clue of a swap
beats it at most 1 time in 20. The range is 2 spreads each way, using the wider of two spreads: redrawing whole pairs, or
those swaps. Redrawing alone held the true 50% in only 75 to 90 of 100 tries.

The rule for --prove, written before the first run: a change is found at a size when at least 8 in 10 fresh tries say
CAN_TELL and name the right clue.
"""
import argparse
import glob
import math
import pathlib
import sys
import warnings

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "real_body"), str(HERE.parents[1] / "python")]

import record_nose
from flight_log import LOST
from pretend_pico import Pico, World, settings
from real_body import RealBodyEnv, pool

CLIP, FOLDS, FLIPS, ENOUGH, CANT_TELL_MAX = 60, 5, 199, 6, 0.60
CAN_TELL, CANT_TELL, NOT_ENOUGH = "it can tell", "it can't tell", "not enough data"
SPOTS = [{"true_mm": cm * 10, "box": box, "seconds": record_nose.SECONDS, "every_s": record_nose.EVERY_S}
         for cm in record_nose.WALLS_CM for box in (False, True)]
CLUES = {
    "repeat": ("distance", "real readings repeat", "the simulator's readings repeat, real ones don't"),
    "jump": ("distance", "real readings jump around more", "real readings are steadier"),
    "wander": ("distance", "real readings drift, the simulator's don't", "the simulator's readings drift, real ones don't"),
    "wild": ("distance", "real readings have more wild ones", "the simulator has more wild readings"),
    "off": ("distance", "real readings land farther than the tape measure says", "real readings land closer than the tape measure says"),
    "far": ("distance", "real readings see nothing more often", "the simulator sees nothing too often"),
    "broken": ("distance", "real readings break more often", "the simulator breaks readings too often"),
    "bunch": ("distance", "real misses come in bunches", "the simulator's misses come in bunches, real ones don't"),
    "slow": ("timing", "real answers take longer", "real answers come back faster"),
    "uneven": ("timing", "the simulator's timing is too even", "the simulator's timing is too uneven"),
    "missed": ("timing", "real answers get lost more often", "the simulator loses too many answers"),
}


def place(spot, beam_deg):
    """The simulator with her sitting still at this spot. A cone reads the nearest of 13 lines across it."""
    env, y = RealBodyEnv(homes=pool([10_000], [0])), 3.0
    env.reset(seed=10_000)
    ahead, aside = 1 + record_nose.BOX_AHEAD_CM / 100, y + record_nose.BOX_ASIDE_CM / 100
    env.radius, env.pos, env.heading = 0.0, np.array([1.0, y]), 0.0
    env.room = np.array([1 + spot["true_mm"] / 1000, 2 * y])
    env.boxes = np.array([[ahead, aside, ahead + 0.3, aside + 0.3]] if spot["box"] else np.zeros((0, 4)))
    half = math.radians(beam_deg / 2)
    nearest = np.min([env.gaps(a) for a in np.linspace(-half, half, 13)], axis=0)
    env.gaps = lambda _: nearest
    return env


def pretend(spot, seed, **changes):
    """One recording from the simulator, in record_nose.py's own words and pace."""
    mess = {**settings(), "left_present": False, "beam_deg": 0.0, "wifi_jitter_ms": 0.0, **changes}
    eyes, radio, reflex = (np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(3))
    now = [0.0]
    pico = Pico(lambda: int(now[0]), World(place(spot, mess["beam_deg"]), mess, eyes), reflex, mess)
    pico.last_print = math.inf

    def wait(seconds):
        now[0] += seconds * 1000

    def ask(path):
        delay = (mess["wifi_delay_ms"] + radio.exponential(mess["wifi_jitter_ms"])) / 1000
        if radio.random() < mess["wifi_loss_rate"]:
            wait(record_nose.TIMEOUT_S)
            return LOST
        wait(delay / 2)
        pico.loop()
        code, kind, text, _ = pico.answer(path, {})
        wait(delay / 2)
        return code, kind, text.encode()
    return {"kind": "pretend", **spot}, list(record_nose.record(ask, lambda: now[0] / 1000, wait, spot["seconds"], spot["every_s"]))


def clues(notes, lines):
    """One row per clip, one column per clue. A clue that can't be worked out is nan."""
    n = len(lines) // CLIP
    got = [(heard[0], r["rtt_ms"]) if (heard := record_nose.nose(r)) else (np.nan, np.nan) for r in lines[:n * CLIP]]
    mm, rtt = np.array(got, float).reshape(n, CLIP, 2).transpose(2, 0, 1)
    seen = np.where((mm > 0) & (mm < 9999), mm, np.nan)
    step, none = np.diff(seen), np.where(np.isnan(mm), np.nan, mm == 9999)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        off = np.abs(seen - np.nanmedian(seen, axis=1, keepdims=True))
        found = {
            "repeat": np.nanmean(np.where(np.isnan(step), np.nan, step == 0), axis=1),
            "jump": np.log1p(np.nanmean(np.abs(step), axis=1)),
            "wander": 1 - np.nanmean(step ** 2, axis=1) / (2 * np.nanvar(seen, axis=1) + 1e-9),
            "wild": np.nanmax(off, axis=1) / (np.nanmean(off, axis=1) + 1),
            "off": np.nanmedian(seen, axis=1) - notes["true_mm"],
            "far": np.nanmean(none, axis=1),
            "broken": np.nanmean(np.where(np.isnan(mm), np.nan, mm == 0), axis=1),
            "bunch": np.nanmean(np.where(none[:, :-1] == 1, none[:, 1:], np.nan), axis=1) - np.nanmean(none, axis=1),
            "slow": np.log1p(np.nanmedian(rtt, axis=1)),
            "uneven": np.log1p(np.nanstd(rtt, axis=1)),
            "missed": np.isnan(rtt).mean(axis=1),
        }
    return np.column_stack([found[c] for c in CLUES])


def right_calls(x, real, pair, juries):
    """For every clip, 1 if a jury that never heard its pair is right, 0 if wrong, a half for a shrug. A jury is a list of clues."""
    out = np.empty((len(x), len(juries)))
    for fold in range(FOLDS):
        held = pair % FOLDS == fold
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            mid, size = np.nanmean(x[~held], axis=0), np.nanstd(x[~held], axis=0)
            z = np.nan_to_num((x - mid) / (size + 1e-6))
        a, b = z[~held & (real > 0)], z[~held & (real < 0)]
        gap, centre = a.mean(axis=0) - b.mean(axis=0), (a.mean(axis=0) + b.mean(axis=0)) / 2
        spread = (np.cov(a.T) + np.cov(b.T)) / 2 + 0.1 * np.eye(x.shape[1])
        for j, jury in enumerate(juries):
            lean = (z[held][:, jury] - centre[jury]) @ np.linalg.solve(spread[np.ix_(jury, jury)], gap[jury])
            out[held, j] = 0.5 + 0.5 * np.sign(np.round(lean, 9)) * real[held]
    return out


def judge(real, sim, flips=FLIPS):
    """real and sim are lists of clues(), the k-th of each from the same spot."""
    dice, pairs = np.random.default_rng(0), len(real)
    trimmed = [(r[:n], s[:n]) for r, s in zip(real, sim, strict=True) for n in [min(len(r), len(s))]]
    x = np.concatenate([half for both in trimmed for half in both])
    label = np.concatenate([np.repeat((1.0, -1.0), len(r)) for r, _ in trimmed])
    pair = np.concatenate([np.full(2 * len(r), k) for k, (r, _) in enumerate(trimmed)])
    names = list(CLUES)
    usable = [k for k in range(len(names)) if not np.isnan(x[:, k]).all()]
    x, names = x[:, usable], [names[k] for k in usable]
    groups = list(dict.fromkeys(CLUES[c][0] for c in names))
    juries = [list(range(len(names))), *([k for k, c in enumerate(names) if CLUES[c][0] == g] for g in groups), *([k] for k in range(len(names)))]
    if pairs < ENOUGH:
        return {"verdict": NOT_ENOUGH, "pairs": pairs, "clips": len(x) // 2, "right": None, "range": None, "groups": {}, "giveaways": []}
    calls = right_calls(x, label, pair, juries)
    luck = np.array([right_calls(x, label * dice.choice((-1, 1), pairs)[pair], pair, juries).mean(axis=0) for _ in range(flips)])
    score, first = calls.mean(axis=0), 1 + len(groups)
    sure = (1 + (luck.max(axis=1)[:, None] >= score - 1e-9).sum(axis=0)) / (1 + flips) <= 0.05
    each = np.array([calls[pair == k].mean(axis=0) for k in range(pairs)])
    redrawn = each[dice.integers(pairs, size=(2000, pairs))].mean(axis=1)
    reach = 2 * np.maximum(redrawn.std(axis=0), luck.std(axis=0))
    low, high = np.clip(score - reach, 0, 1), np.clip(score + reach, 0, 1)
    giveaways = []
    for k in np.argsort(-score[first:]):
        if sure[first + k]:
            more = np.nanmean(x[label > 0, k]) > np.nanmean(x[label < 0, k])
            giveaways.append({"clue": names[k], "words": CLUES[names[k]][1 if more else 2], "right": float(score[first + k])})
    verdict = CAN_TELL if sure.any() else CANT_TELL if high[0] <= CANT_TELL_MAX else NOT_ENOUGH
    return {"verdict": verdict, "pairs": pairs, "clips": len(x) // 2, "right": float(score[0]), "range": (float(low[0]), float(high[0])),
            "groups": {g: float(score[1 + k]) for k, g in enumerate(groups)}, "giveaways": giveaways}


SIZES = {
    "noise": ("jump", "{:g} mm more noise", (0.5, 1, 2, 5, 10), lambda v: {"sensor_noise_m": 0.02 + v / 1000}),
    "later": ("slow", "{:g} ms later", (1, 2, 5, 10, 50), lambda v: {"wifi_delay_ms": 50 + v}),
    "cone": ("off", "a {:g} degree cone", (5, 10, 15, 20, 27), lambda v: {"beam_deg": float(v)}),
    "lost": ("far", "{:g} in 100 more lost", (0.5, 1, 2, 5), lambda v: {"sensor_dropout": 0.05 + v / 100}),
}
MINUTES, JITTER_MS = (10, 30, 60), 20.0


def bank(first_seed, sets, **changes):
    return [clues(*pretend(spot, first_seed + 10 * s + k, **changes)) for s in range(sets) for k, spot in enumerate(SPOTS)]


def tries(real, sim, minutes, most=None):
    return [judge(real[k:k + minutes], sim[k:k + minutes]) for k in range(0, len(sim) - minutes + 1, minutes)[:most]]


def prove(sets):
    """Every recording is a minute, so 10 of them are 10 minutes. Wi-Fi gets a guessed 20 ms of wobble, or any delay at all would show."""
    messy = {"wifi_jitter_ms": JITTER_MS}
    same, sim = bank(10 ** 6, 2 * sets, **messy), bank(2 * 10 ** 6, 2 * sets, **messy)
    for minutes in MINUTES:
        found = tries(same, sim, minutes)
        rights = np.array([f["right"] for f in found])
        print(f"same against same, {minutes} min: right {rights.mean():.1%} (middle 95% of tries {np.quantile(rights, 0.025):.1%} to {np.quantile(rights, 0.975):.1%}), "
              f"range holds 50% in {np.mean([f['range'][0] <= 0.5 <= f['range'][1] for f in found]):.0%}, "
              f"wrongly tells in {sum(f['verdict'] == CAN_TELL for f in found)} of {len(found)}, "
              f"says can't tell in {sum(f['verdict'] == CANT_TELL for f in found)}", flush=True)
    for number, (clue, words, sizes, change) in enumerate(SIZES.values(), 3):
        for size in sizes:
            real = bank(number * 10 ** 6 + int(size * 10) * 10 ** 4, sets, **messy, **change(size))
            row = []
            for minutes in MINUTES:
                found = tries(real, sim[:len(real)], minutes, 20)
                hits = sum(f["verdict"] == CAN_TELL and clue in [g["clue"] for g in f["giveaways"]] for f in found)
                row.append(f"{minutes} min: {hits} of {len(found)}, right {np.mean([f['right'] for f in found]):.0%}")
            print(f"{words.format(size)}: " + "   ".join(row), flush=True)


def report(files):
    files = [f for name in files for f in sorted(glob.glob(str(pathlib.Path(name).expanduser()))) or [name]]
    if missing := [f for f in files if not pathlib.Path(f).exists()]:
        raise SystemExit(f"There are no recordings at {', '.join(missing)}")
    real = [record_nose.load(f) for f in files]
    if short := [str(f) for f, (_, lines) in zip(files, real) if len(lines) < CLIP]:
        raise SystemExit(f"Too short to judge, under {CLIP} readings: {', '.join(short)}")
    sim = [pretend({k: notes[k] for k in ("true_mm", "box", "seconds", "every_s")}, 7000 + k) for k, (notes, _) in enumerate(real)]
    found = judge([clues(*r) for r in real], [clues(*s) for s in sim])
    if any(notes["kind"] != "real" for notes, _ in real):
        print("PRACTICE. Some of these recordings are pretend, so this says nothing about the real Belfy.")
    print(f"{found['pairs']} recordings, {found['clips']} clips. The judge says: {found['verdict']}.")
    if found["right"] is None:
        print(f"It needs at least {ENOUGH} recordings.")
        return
    print(f"It was right {found['right']:.0%} of the time (between {found['range'][0]:.0%} and {found['range'][1]:.0%}). 50% means it can't tell.")
    print("Using only " + ", only ".join(f"{g}: {right:.0%}" for g, right in found["groups"].items()))
    for g in found["giveaways"]:
        print(f"  Gave it away: {g['words']} (right {g['right']:.0%} on this alone)")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Can a judge tell Belfy's simulator from the real Belfy?")
    parser.add_argument("files", nargs="*", help="recordings from record_nose.py")
    parser.add_argument("--prove", type=int, nargs="?", const=60, metavar="SETS", help="test the judge on simulator against simulator, with this many 10 minute sets")
    args = parser.parse_args(argv)
    if args.prove:
        prove(args.prove)
    elif args.files:
        report(args.files)
    else:
        parser.error("give me recordings, or --prove")


if __name__ == "__main__":
    main()
