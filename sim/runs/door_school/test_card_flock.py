"""Does the graphics card fly her like flock.py does? This needs the graphics card. CARD_RULE.md says how far off each thing may be.

Run: python -m pytest -q test_card_flock.py"""
import os
import pathlib
import sys
from typing import NamedTuple

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
import pytest
import torch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import card_flock as C
import flock as F

MOST = {"where she is": 1e-6, "which way she points": 1e-6, "how fast she flies and turns": 1e-6, "what her nose reads": 1e-6, "the rest of her": 1e-6, "pay": 1e-6, "the 48 numbers": 1e-5, "what her brain sees": 1e-6,
        "hard hits, new rooms, the end": 0}

TIGHT = {"seed": 10_000, "level": 1, "size": [0.75, 0.75], "rooms": [[0, 0, 0.75, 0.75]], "doors": [[0.3, 0, 0.4, 0.01]], "walls": [[0.3, 0.3, 0.4, 0.4]], "furniture": [], "decor": []}


class Seen(NamedTuple):
    """Everything about a flock after one move."""
    now: np.ndarray
    pay: np.ndarray
    told: np.ndarray
    looks: np.ndarray
    counts: np.ndarray


def place(seeds):
    return F.pack([F.narrow(F.homes.make_home(seed, level), F.DOORS[(a + b) % 3]) for a, seed in enumerate(seeds) for b, level in enumerate(F.LEVELS)])


def moves_for(n, steps, seed=5):
    """A third picks a new move every look, a third holds one for a whole decision, and a third mostly flies ahead."""
    rng, who = np.random.default_rng(seed), np.arange(n)[None, :, None] % 3
    every, held = rng.integers(0, 5, (steps, n, F.HOLD)), rng.integers(0, 5, (steps, n, 1))
    return np.where(who == 0, every, np.where((who == 1) | (rng.random((steps, n, 1)) < 0.2), held, 1))


class Cores:
    """flock.py itself, with a set of dice for each Belfy, the same ones the card starts with."""

    def __init__(self, town, n, seed, **body):
        self.crew, self.dice = F.Flock(town, n, 0, **body), [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(n)]

    def begin(self, who, home, *lesson):
        for e in np.flatnonzero(who):
            self.crew.rng = self.dice[e]
            self.crew.begin([e], [home[e]], *lesson)

    def step(self, moves):
        c, moves = self.crew, np.ascontiguousarray(np.broadcast_to(moves, (len(self.dice), F.HOLD)), np.int64)
        for e, rng in enumerate(self.dice):
            F.fly(rng, c.town, *(x[e:e + 1] for x in (c.home, moves, c.now, c.drawn, c.draft, c.looks, c.been, c.ticks, c.whole, c.knobs, c.pay, c.over, c.news, c.hits)))

    def seen(self):
        c = self.crew
        return Seen(c.now.copy(), c.pay.copy(), c.told(), c.looks.copy(), np.stack([c.hits, c.news, c.over, c.been, c.ticks, c.whole], 1))


def card_seen(crew):
    counts = torch.stack([x.long() for x in (crew.hits, crew.news, crew.over, crew.been, crew.ticks, crew.whole)], 1)
    return Seen(*(x.cpu().numpy() for x in (crew.now, crew.pay, crew.told(), crew.looks, counts)))


def off(a, b):
    """How far apart two flocks are, for each Belfy."""
    now = np.abs(a.now - b.now)
    return {"where she is": now[:, :2].max(1), "which way she points": now[:, 4], "how fast she flies and turns": now[:, [2, 3, 5]].max(1), "what her nose reads": now[:, 14:].max(1), "the rest of her": now[:, 6:14].max(1),
            "pay": np.abs(a.pay - b.pay), "the 48 numbers": np.abs(a.told - b.told).max(1), "what her brain sees": np.abs(a.looks - b.looks).max(1), "hard hits, new rooms, the end": (a.counts != b.counts).sum(1)}


def fly(crew, look, n, homes, moves, lesson):
    """Every look at a flock, from its start on. A Belfy whose trip is over starts again."""
    who = np.ones(n, bool)
    crew.begin(who, np.arange(n) % homes, *lesson)
    yield look(crew)
    for k, move in enumerate(moves):
        crew.step(move)
        seen = look(crew)
        yield seen
        over = seen.counts[:, 2] > 0
        if k + 1 < len(moves) and over.any():
            crew.begin(over, (np.arange(n) + k) % homes, *lesson)


def worst(flown, crew, n, homes, moves, lesson):
    """The farthest the card ever got from what flock.py flew, thing by thing."""
    far = {}
    for a, b in zip(flown, fly(crew, card_seen, n, homes, moves, lesson), strict=True):
        for name, x in off(a, b).items():
            far[name] = max(far.get(name, 0), float(np.nan_to_num(x, nan=np.inf).max()))
    return far


def too_far(far):
    return {name: x for name, x in far.items() if x > MOST[name]}


def pair(town, n, seed, moves, lesson, **body):
    homes = len(town.size)
    flown = list(fly(Cores(town, n, seed, **body), Cores.seen, n, homes, moves, lesson))
    return flown, worst(flown, C.Flock(town, n, seed, **body), n, homes, moves, lesson)


@pytest.fixture(scope="module")
def town():
    return place(range(10_000, 10_010))


@pytest.fixture(scope="module")
def drawn(town):
    n, moves, lesson = 90, moves_for(90, 100), (2.5, 1.0, 60)
    return n, moves, lesson, *pair(town, n, 7, moves, lesson, middle=False)


def test_the_middle_body_flies_the_same(town):
    n, moves = 60, moves_for(60, 100)
    flown, far = pair(town, n, 3, moves, (np.inf, np.pi, 90), middle=True)
    assert too_far(far) == {}
    assert sum((seen.counts[:, 2] > 0).sum() for seen in flown) == 60
    assert (np.abs(flown[70].now[:, :2] - flown[0].now[:, :2]).max(1) > 0.3).mean() > 0.5


def test_drawn_bodies_fly_the_same_and_so_do_their_new_trips(drawn):
    *_, flown, far = drawn
    assert too_far(far) == {}
    hits, rooms, ends = (sum((seen.counts[:, k] > 0).sum() for seen in flown) for k in range(3))
    assert hits > 5 and rooms > 5 and ends > 50


def test_both_sensors_and_a_draw_of_middle_and_drawn_bodies_fly_the_same(town):
    moves = moves_for(60, 60)
    _, far = pair(town, 60, 4, moves, (5.0, np.pi, 40), eyes="28")
    assert too_far(far) == {}


MISTAKES = {
    "drag forgets how fast she goes": ("b.drag * speed * ax", "b.drag * 0.05 * ax"),
    "she pushes the way she pointed before": ("        s.heading -= s.spin * DT;\n        sincos(s.heading, &n, &c);", "        s.heading -= s.spin * DT;"),
    "turning has a little too much drag": ("s.spin * fabs(s.spin)) * DT", "s.spin * fabs(s.spin) * 1.01) * DT"),
    "her flaps never fold": ("(tip < wind ? fold : 1.0)", "1.0"),
    "her push fades too little": ("ahead + swing", "0.99 * ahead + swing"),
    "a move never gets lost": ("share(d) >= b.missed", "share(d) >= 0"),
    "a move lands right away": ("wait = fmod(b.late, DT)", "wait = 0.0"),
    "a wall bounces her back": ("s.vx += into * nx; s.vy += into * ny;", "s.vx += 1.05 * into * nx; s.vy += 1.05 * into * ny;"),
    "she backs off one step too long": ("s.escape <= 0", "s.escape < 0"),
    "she slows down too close": ("fmin(s.front, s.left) < SLOW_M", "fmin(s.front, s.left) < SLOW_M - 0.05"),
    "a hard hit has to be harder": ("hit > GENTLE", "hit > 1.2 * GENTLE"),
    "her nose starts at her middle": ("    x += (BODY_R - 0.001) * ahead;\n    y += (BODY_R - 0.001) * aside;\n", ""),
    "her nose sees a thin line": ("narrow = cos(half)", "narrow = 1.0"),
    "a reading never goes missing": ("lost_front = share(d) < DROPOUT", "lost_front = share(d) < 0"),
    "readings are a little less noisy": ("true_front + NOISE_M", "true_front + 0.99 * NOISE_M"),
    "a room counts before all of her is in": ("BODY_R - 0.001) return -1", "BODY_R - 0.03) return -1"),
    "a hard hit costs less": ("HIT * hard", "0.9 * HIT * hard"),
    "coming closer pays more": ("+ 0.2 * (room", "+ 0.21 * (room"),
    "far boxes are skipped too soon": ("    far += SPARE;", "    far -= 0.02f;"),
    "a new trip starts too close to a wall": ("BODY_R + 0.02)) continue", "BODY_R + 0.01)) continue"),
    "the judge hears the wrong door side": ("out[42] = clamp(dy * c - dx * m", "out[42] = clamp(dy * c + dx * m"),
}


@pytest.mark.parametrize("mistake", MISTAKES)
def test_a_planted_mistake_is_noticed(town, drawn, mistake):
    n, moves, lesson, flown, _ = drawn
    right, wrong = MISTAKES[mistake]
    assert C.SOURCE.count(right) == 1
    far = worst(flown, C.Flock(town, n, 7, middle=False, source=C.SOURCE.replace(right, wrong)), n, len(town.size), moves, lesson)
    assert too_far(far)


def test_never_moving_in_still_air_goes_nowhere(town):
    crew = C.Flock(town, 300, 1)
    crew.begin(True, torch.arange(300) % 30)
    rooms = hits = 0
    for _ in range(500):
        crew.step(0)
        rooms, hits = rooms + crew.news, hits + crew.hits
    assert crew.over.all() and rooms.sum() == 0 and hits.sum() == 0


def test_a_home_with_no_room_for_her_says_so():
    with pytest.raises(ValueError, match="no free spot"):
        C.Flock(F.pack([TIGHT]), 2, 0).begin(True, 0)
    crew = C.Flock(F.pack([TIGHT, F.homes.make_home(10_000, 7)]), 2, 0)
    crew.begin(True, 0, ask=False)
    crew.begin(True, 1, ask=False)
    with pytest.raises(ValueError, match="no free spot"):
        crew.check()
