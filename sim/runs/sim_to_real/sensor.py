"""What her VL53L1X distance sensor really says when it looks at a room: Medium mode, 33 ms a look, Pololu's library 1.3.1, like belfy_pico.ino sets it.
It counts the light that comes back from everything in its square view, 27 degrees corner to corner and 19 side to side, and gives one distance, the average
of all of it. So a wall behind a thin arm mostly hides the arm. Chip(turned=True) is the sensor mounted like a diamond, a corner pointing to each side. It never says "lost" at random: a look works, or there's too little light, too much sun or too much distance, and then she hears 9999.
mix() turns what's in her view into a status, the metres and the wobble (one sigma, m). look() does it for a flat room. A reading is metres + wobble * rng.normal().
The wobble is fresh every look. The offset and gain stay the same all trip, so that part of her error never averages away.
Every number is in NUMBERS with where it came from. A pair is a range, and draw() picks from it again each trip. SENSOR.md has the links and the tables."""
import math
from typing import NamedTuple

import numpy as np

try:
    from numba import njit
except ImportError:
    def njit(**_):
        return lambda plain: plain


class Number(NamedTuple):
    value: float | tuple[float, float]
    kind: str
    source: str


OTHERS, WORKED_OUT, GUESS = "measured by others", "worked out", "guess"
NUMBERS = {
    "photons": Number(86.9, OTHERS, "Jans 2020 Fig. 3a: kcps/SPAD back from 1 m, divided by how shiny the board was (62.6 / 0.73 and 20.2 / 0.23)"),
    "floor": Number(0.86, WORKED_OUT, "Jans 2020 Fig. 3b: kcps/SPAD of stray light left when the two boards' lines are drawn back to a black one"),
    "still_mm": Number(1.42, WORKED_OUT, "fit to 63 points in Jans 2020 Figs. 2 and 5, typical miss 11%, worst 53%"),
    "shot": Number(37.6, WORKED_OUT, "the same fit: how fast the wobble grows as less light comes back"),
    "stray": Number(21.2, WORKED_OUT, "the same fit: how much worse stray light is than her own"),
    "spads": Number(211.0, OTHERS, "ST forum thread 163669: light catchers in use when little comes back (210.9)"),
    "target": Number(20000.0, WORKED_OUT, "Pololu library 1.3.1, TargetRate 0x0A00 / 128 = 20 Mcps: the chip turns catchers off above this"),
    "gate_m": Number(2.92, WORKED_OUT, "Medium mode's window, 0x78 against Short's 0x38, scaled from ST DS12385 Table 5 (1.36 m and 2.90 m)"),
    "corner": Number(math.radians(13.5), OTHERS, "ST DS12385 Table 20 and AN5191 section 2: 27 degrees corner to corner with every catcher on"),
    "white": Number(0.88, OTHERS, "ST DS12385 section 7.1: the white chart ST's light levels go with"),
    "near_m": Number(0.04, OTHERS, "ST DS12385 section 7.3: closer than this it sees something but the distance is wrong"),
    "least": Number(1500.0, WORKED_OUT, "Pololu library 1.3.1, MIN_COUNT_RATE_RTN_LIMIT 192 / 128 = 1.5 Mcps. ST's own drivers use 1.0"),
    "strength": Number((0.5, 1.1), GUESS, "ST DS12385 Table 17: the weakest chip ST promises gets 22 to 52% of the usual light, the lab's one got 100%"),
    "offset": Number((-0.02, 0.02), OTHERS, "ST DS12385 Table 17: ranging error of 20 mm either way. How it's spread is a guess"),
    "gain": Number((-0.02, 0.0), OTHERS, "Jans 2020 Fig. 2 reads 0 to 2% short, PiWars 2019 1.1% short at 30 ms"),
    "light": Number((1.0, 50.0), GUESS, "ST DS12385 section 7.1: 5 is an office, 50 a sunny day behind a window, 200 sun on the sensor. Which rooms have which is a guess"),
    "glare": Number((0.1, 0.62), GUESS, "0.62 fits ST DS12385 Table 18, with ST's strict 15 mm limit. Pololu's is 90 mm, so hers may see farther, and noisier"),
    "smudge": Number((0.0, 0.2), GUESS, "ST AN5231 Rev 1 section 7: under 0.2 kcps/SPAD bounces off a good cover. Hers is bare, so this is dust"),
    "edge": Number((0.0, 1.0), GUESS, "how much weaker a corner is than the middle. ST AN5191 section 2: the laser is a round 27 degree cone, so corners sit on its rim"),
    "jitter": Number((1.0, 3.0), OTHERS, "1 is Jans 2020 and ST Figure 6, 3 is Komarizadehasl 2022 Tables 6 and 7, which wobbled more. What's between is a guess"),
    "paint": Number((0.5, 0.9), GUESS, "walls. ST's white chart is 0.88, Jans 2020's light foam board 0.73"),
    "things": Number((0.05, 0.9), GUESS, "furniture and clothes. Jans 2020's dark board is about 0.06, white cotton 0.87 (PMC10034426 Table 1)"),
}
PHOTONS, FLOOR, STILL_MM, SHOT, STRAY, SPADS, TARGET, GATE_M, CORNER, WHITE, NEAR_M = [n.value for n in NUMBERS.values()][:11]
FAR_M, NOTHING_M, RAYS = 9.999, 99.0, 27


class Chip(NamedTuple):
    """Her sensor and the light in this home, for one trip."""
    strength: float
    offset: float
    gain: float
    light: float
    glare: float
    smudge: float
    edge: float
    jitter: float
    least: float = NUMBERS["least"].value
    turned: bool = False


RANGES = {name: NUMBERS[name].value for name in Chip._fields if name in NUMBERS and name != "least"}
TYPICAL = Chip(strength=1.0, offset=0.0, gain=0.0, light=0.0, glare=0.62, smudge=0.0, edge=0.0, jitter=1.0)


def draw(rng):
    """A new Chip for this trip."""
    picked = {name: float(rng.uniform(*ends)) for name, ends in RANGES.items()}
    low, high = np.log(RANGES["light"])
    return Chip(**{**picked, "light": float(np.exp(rng.uniform(low, high)))})


def shines(rng, walls, things):
    """How shiny the outside walls and this many inside walls are, all one paint, and then each other thing."""
    return np.append(np.full(4 + walls, rng.uniform(*NUMBERS["paint"].value)), rng.uniform(*NUMBERS["things"].value, things))


@njit(cache=True)
def wobble_m(signal, stray):
    return math.sqrt(STILL_MM ** 2 + SHOT * (signal + STRAY * stray) / signal ** 2) / 1000


@njit(cache=True)
def mix(far, square, shine, share, chip):
    """What's in her view, one entry a piece: metres away, how square on it is (cosine), how shiny at 940 nm (0 to 1) and its share of her view (adding up to 1).
    Glass is a dim piece with what's behind it as another piece. A mirror is a dim piece with the room it shows, that much farther away."""
    back = PHOTONS * chip.strength * shine * square * share / np.maximum(far, NEAR_M) ** 2
    signal, sun = back.sum() + chip.smudge, chip.light * (shine * share).sum() / WHITE
    if signal * min(SPADS, TARGET / (signal + FLOOR + sun)) < chip.least:
        return 2, FAR_M, 0.0
    if signal < chip.least / SPADS + chip.glare * sun:
        return 1, FAR_M, 0.0
    metres = (back * far).sum() / signal
    if metres > GATE_M:
        return 4, FAR_M, 0.0
    metres = metres * (1 + chip.gain) + chip.offset
    return (0, metres, chip.jitter * wobble_m(signal, FLOOR + sun)) if metres > 0 else (3, 0.0, 0.0)


@njit(cache=True)
def passed_on(status, metres):
    """What belfy_pico.ino's distMm holds after this status, in metres: the reading, 9.999 for nothing there, or 0 for a broken one."""
    if status in (0, 3, 6):
        return metres
    return FAR_M if status in (1, 2, 4, 7) else 0.0


@njit(cache=True)
def look(px, py, way, r, room, boxes, shine, chip):
    """mix() for a sensor on her skin, r from her middle, pointing way. shine is for the 4 walls (left, right, bottom, top) and then the boxes."""
    px, py = px + (r - 0.001) * math.cos(way), py + (r - 0.001) * math.sin(way)
    far, square, shiny, share = np.full(RAYS, NOTHING_M), np.zeros(RAYS), np.zeros(RAYS), np.zeros(RAYS)
    side = 1.0 if chip.turned else math.sqrt(0.5)
    for i in range(RAYS):
        off = side * ((2 * i + 1) / RAYS - 1)
        angle = way + math.atan(off * math.tan(CORNER))
        dx, dy = math.cos(angle), math.sin(angle)
        dx, dy = 1e-12 if abs(dx) < 1e-12 else dx, 1e-12 if abs(dy) < 1e-12 else dy
        across, along = max(-px / dx, (room[0] - px) / dx), max(-py / dy, (room[1] - py) / dy)
        far[i], square[i], seen = (across, abs(dx), int(dx > 0)) if across < along else (along, abs(dy), 2 + int(dy > 0))
        for k in range(len(boxes)):
            a, b, c, d = (boxes[k, 0] - px) / dx, (boxes[k, 2] - px) / dx, (boxes[k, 1] - py) / dy, (boxes[k, 3] - py) / dy
            x_in, y_in = min(a, b), min(c, d)
            if max(x_in, y_in) <= min(max(a, b), max(c, d)) and 0 <= max(x_in, y_in) < far[i]:
                far[i], square[i], seen = max(x_in, y_in), abs(dx) if x_in > y_in else abs(dy), 4 + k
        shiny[i], tall = shine[seen], 1 - abs(off) if chip.turned else side
        share[i] = tall * (1 - chip.edge * (off * off + tall * tall / 3))
    return mix(far, square, shiny, share / share.sum(), chip)
