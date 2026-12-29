"""flock.py's Belfys, flown on the graphics card. Everything stays there: her body, her nose sensor, the light and the paint, the walls, the pay and the new trips. CARD_RULE.md says how closely it has to match.

card_flock.cu is flock.py and fast.py written again for the card, so change it when they change. test_card_flock.py says if they still fly the same.
It rolls numpy's own dice, two sets for each Belfy, one to fly with and one for the light and the paint, so a trip can be flown again on flock.py with the same dice.
Still air only. Moving air goes in one place, air() in card_flock.cu, and both her flying and what the judge is told use it.
flock.py never turns on fast.py's frozen sensor, random broken readings, weak flaps, old nose, empty battery or walls without an echo, so they aren't in here.
torch.cuda._compile_kernel is torch's own, but not an official part of it yet, so a new torch can break this."""
import math
import pathlib
import tempfile

import flock
import numpy as np
import sensor
import torch
import torch.utils.cpp_extension
from numba.np.random import _constants as zig

import belfy_env as E
import body
import judge
import real_body as R

SOURCE = (pathlib.Path(__file__).resolve().parent / "card_flock.cu").read_text()
BLOCK, SPARE, SLOTS = 8, 0.001, len(R.SLOTS)
BODY_NUMBERS = [0, 1, 2, 3, *range(12, 16), *(flock.BODY_ROW + sensor.Chip._fields.index(name) for name in sensor.RANGES)]


def numbers(place, values):
    """Every number the card needs, from the same places flock.py takes them."""
    wifi, plain, (thrust, drag, spin_top, spin_up) = values["wifi_delay_ms"] / 1000, R.chip(values), R.RANGES
    usual = sensor.Chip._field_defaults
    side = 1.0 if usual["turned"] else math.sqrt(0.5)
    offs = [side * ((2 * i + 1) / sensor.RAYS - 1) for i in range(sensor.RAYS)]
    tall = [1 - abs(off) if usual["turned"] else side for off in offs]
    known = {"N_BOXES": place.boxes.shape[1], "N_RECTS": place.rects.shape[1], "N_DOORS": place.doors.shape[1], "N_ROOMS": place.first.shape[1],
             "IDLE": E.IDLE, "FORWARD": E.FORWARD, "BACK": E.BACK, "LEFT": E.LEFT, "RIGHT": E.RIGHT, "SUBSTEPS": R.SUBSTEPS, "HOLD": flock.HOLD, "LOOKS": flock.LOOKS, "SLOTS": SLOTS, "TOLD": flock.TOLD,
             "DT": R.DT, "TICK": R.TICK, "BODY_R": R.BODY_R, "MAX_M": R.MAX_M, "BUMP_M": R.BUMP_M, "CHANGE_M": R.CHANGE_M, "GENTLE": R.GENTLE, "FLAP_SWING": R.FLAP_SWING, "FLAP_ARM": R.FLAP_ARM, "PI": math.pi,
             "SPARE": f"{SPARE}f", "CELL": flock.CELL, "HIT": flock.HIT, "AS_BUILT": flock.AS_BUILT, "STOP_M": values["stop_mm"] / 1000, "SLOW_M": values["slow_mm"] / 1000, "SLOW_SHARE": values["slow_share"], "SLOW_TURN": values["slow_turn"],
             "ESCAPE_STEPS": math.ceil(values["escape_ms"] / 1000 / R.DT - 1e-9), "ESCAPE_POWER": values["escape_power"], "ESCAPE_TURN": values["escape_turn"], "RAMP": values["ramp_per_s"], "SENSOR_MAX_M": values["sensor_max_m"], "NOTHING_M": values["sensor_far_mm"] / 1000, "QUIET_S": values["quiet_ms"] / 1000 - 1e-9, "LEFT_PRESENT": int(values["left_present"]),
             "LEFT_AIM": math.radians(values["sensor2_left_deg"]), "DEFAULT_POWER": values["default_power"], "WIFI_S": wifi, "MISSED": plain.missed, "TOP_THRUST": values["thrust_range_m_s2"][1],
             "ZIG_R": zig.ziggurat_nor_r, "ZIG_INV": zig.ziggurat_nor_inv_r, "MIDDLE": (*R.NOMINAL, *plain[:4]),
             "LEAST": usual["least"], **{name: getattr(sensor, name) for name in ("RAYS", "PHOTONS", "FLOOR", "STILL_MM", "SHOT", "STRAY", "SPADS", "TARGET", "GATE_M", "WHITE", "NEAR_M", "FAR_M")}}
    tables = {"LOG_THRUST": np.log(thrust), "DRAG": drag, "LOG_SPIN_TOP": np.log(spin_top), "SPIN_UP": spin_up, "LOG_AROUND": np.log(flock.AROUND_S), "SPOTS": flock.SPOTS,
              "RAY_TURN": [math.atan(off * math.tan(sensor.CORNER)) for off in offs], "RAY_TALL": tall, "RAY_RIM": [off * off + up * up / 3 for off, up in zip(offs, tall)],
              "EYE": [x for ends in sensor.RANGES.values() for x in ends], "LOG_LIGHT": np.log(sensor.RANGES["light"]), "PAINT": sensor.NUMBERS["paint"].value, "THINGS": sensor.NUMBERS["things"].value,
              "ZIG_W": zig.wi_double, "ZIG_F": zig.fi_double, "ZIG_K": zig.ki_double}

    def said(x):
        return x if isinstance(x, str) else ", ".join(map(said, x)) if np.ndim(x) else f"{int(x)}ULL" if isinstance(x, np.unsignedinteger) else repr(x.item() if isinstance(x, np.generic) else x)
    kinds = {name: "unsigned long long" if name == "ZIG_K" else "int" if name == "SPOTS" else "double" for name in tables}
    return "\n".join([f"#define {name} {said(x)}" for name, x in known.items()] + ["#define DICE_LOW 0x4385DF649FCCF645ULL\n#define DICE_HIGH 0x2360ED051FC65DA4ULL"]
                     + [f"__constant__ {kinds[name]} {name}[] = {{{said(x)}}};" for name, x in tables.items()]) + "\n"


def dice(rng):
    """A numpy generator's place in its dice, as the five numbers the card keeps for it."""
    state = rng.bit_generator.state
    pair, half = [state["state"][k] for k in ("state", "inc")], 2 ** 64 - 1
    return np.array([*(part for x in pair for part in (x >> 64, x & half)), state["has_uint32"] << 32 | state["uinteger"] * state["has_uint32"]], np.uint64)


class Flock:
    def __init__(self, place, n, seed, eyes="front", power=None, middle=None, source=SOURCE):
        """Like flock.Flock, in still air. Every number it gives back stays on the card."""
        self.n, self.power, self.middle = n, power or 0.0, -1 if middle is None else int(middle)
        with tempfile.TemporaryDirectory() as folder:
            values = body.load(judge.bodies([eyes], folder)[eyes])
        torch.utils.cpp_extension.CUDA_HOME = torch.utils.cpp_extension.CUDA_HOME or str(pathlib.Path(torch.__file__).parent)
        self.does = {name: torch.cuda._compile_kernel(numbers(place, values) + source, name, nvcc_options=["--fmad=false"]) for name in ("begin", "fly", "tell")}
        rough = np.concatenate([place.boxes[..., :2] + place.boxes[..., 2:], place.boxes[..., 2:] - place.boxes[..., :2]], 2).astype(np.float32) / 2
        self.town = [torch.as_tensor(x, device="cuda") for x in (*place[:2], rough, *place[2:])]
        self.dice, self.light = (torch.as_tensor(np.array([dice(np.random.default_rng(s)) for s in np.random.SeedSequence(kind).spawn(n)]).astype(np.int64), device="cuda") for kind in (seed, [seed, 2]))
        self.home, self.been, self.ticks, self.whole, self.news, self.hits = (torch.zeros(n, dtype=torch.int64, device="cuda") for _ in range(6))
        self.powers, self.pay = (torch.zeros(n, dtype=torch.float64, device="cuda") for _ in range(2))
        self.now, self.drawn, self.draft, self.shine = (torch.zeros(n, k, dtype=torch.float64, device="cuda") for k in (18, len(BODY_NUMBERS), 7, 4 + place.boxes.shape[1]))
        self.looks = torch.zeros(n, flock.LOOKS, device="cuda")
        self.over, self.stuck = (torch.zeros(n, dtype=torch.bool, device="cuda") for _ in range(2))

    def all(self, x, kind, wide=1):
        x = torch.as_tensor(x, dtype=kind, device="cuda")
        return x.reshape(-1, 1 if x.dim() < 2 else x.shape[1]).expand(self.n, wide).contiguous()

    def run(self, name, *args):
        self.does[name](grid=((self.n + BLOCK - 1) // BLOCK, 1, 1), block=(BLOCK, 1, 1), args=[*self.town, self.n, *args])

    def begin(self, who, home, near=math.inf, facing=math.pi, seconds=600.0, ask=True):
        """who is yes or no for each Belfy. The rest is one number for everybody, or one each. ask=False doesn't stop to hear if everybody found a spot, so call check() later."""
        self.run("begin", self.dice, self.light, self.home, self.powers, self.now, self.drawn, self.draft, self.shine, self.looks, self.been, self.ticks, self.whole, self.all(who, torch.bool), self.all(home, torch.int64),
                 *(self.all(x, torch.float64) for x in (near, facing, seconds)), self.power, self.middle, self.stuck)
        if ask:
            self.check()

    def check(self):
        if self.stuck.any():
            raise ValueError("no free spot to start in this home")

    def step(self, moves):
        """One move each, held for HOLD looks, or HOLD moves each."""
        self.run("fly", self.dice, self.home, self.all(moves, torch.int64, flock.HOLD), self.powers, self.now, self.drawn, self.draft, self.shine, self.looks, self.been, self.ticks, self.whole, self.pay, self.over, self.news, self.hits)

    def told(self):
        out = torch.empty(self.n, flock.TOLD, device="cuda")
        self.run("tell", self.home, self.powers, self.now, self.drawn, self.draft, self.looks, self.been, self.ticks, self.whole, out)
        return out
