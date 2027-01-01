"""Belfy's wall test before she flies it: her real board program, one pretend balloon with 2 side flaps, one sensor, one wall.

The program is belfy_pico.ino built by wasm_pico.py. Its own servo signals on GP10 and GP11 move the balloon, and her front
sensor reads the pretend room back to it. Simulator only, still air, and her push and turning are guesses. She has never flown.

Run it in Git Bash from sim/runs/real_body, with the Python that has all the parts. The checks go first:
    PY=/c/Users/john4/Claude/Projects/HeyBelfy/sim/.venv/Scripts/python.exe
    $PY -m pytest test_wall_rehearsal.py
Then the trust check. The program from before the wall fix should show the known wall bug from 55 and 80 cm:
    git show ad70dfcc:hardware/prototype-1/firmware/belfy_pico/belfy_pico.ino > old.ino
    $PY wall_rehearsal.py --ino old.ino
Then the program in this branch:
    $PY wall_rehearsal.py
Every try flies twice, once with a thin sensor beam and once with a wide one. --beam thin or --beam wide flies just one. The
results file is named after the program, the body and the beams, and it never writes over old results. Move the old file away
to fly the same three again, and give BODY_MODEL a new name when you change her body.

Guesses, drawn anew for every body seed:
  PUSH_MN          both flaps at power 0.6, standing still. About 0.8, from the two flap sums of 26 December 2026,
                   for a quick push that takes 0.35 of the flap. A quicker one pushes harder by itself
  BACK_SHARE       how hard backward flaps push next to forward ones
  SLOW_DRAG_SHARE  the linear drag, next to the one Georgia Tech measured on a blimp her size (sim_to_real/FLIGHT.md)
  DRAGGED_AIR      the share of her own air she drags along, 30 to 45%. balloon.py says 35% flying edge first, as she does
  body.json        her square drag. Its turning numbers are for 4 flaps, so they aren't used here
  REACH_M          how far out from its motor a flap pushes, 0.10 to 0.15 m of its 18.5 cm. A longer reach swings the flap
                   faster and gives it a longer lever. A motor taped 57 cm of 107 cm round sits 0.34 m from her middle
                   (PARTS-DAY.md), so her turning push is 0.44 to 0.49 m times the same drawn push. A weak Belfy turns weakly too
  SPIN_WEIGHT      how hard she is to start turning, 0.0085 to 0.015 kg m2: foil, parts on the ring, helium and dragged air
  SPIN_DRAG        how much her skin alone slows a turn, square or linear, never both. 0.0002 to 0.002 or 0.00004 to 0.00086,
                   from a smooth spinning disk up to flipping edge over edge (physics_facts.md, FLIGHT.md). Her flaps slow a
                   turn far more, and move() already does that, so don't add it here
The last three are worked out from the parts list, two ways, on 26 December 2026. Both answers say about 0.14 rad/s at full power.

Guesses that stay the same for every body:
  BATTERY_V        3.62 V, what her battery pin would read with 2 flaps moving, from the two flap sums (3.8 V resting). It could
                   be 3.41 to 3.98. Under 3.45 her program stops her. body.json says 0 until the battery is wired, and at 0
                   the program's battery rule sleeps
  WIDE_HALF_DEG    the wide beam looks 9.5 degrees to each side. The sensor's 27 degrees is corner to corner, so about 19 side
                   to side (ST's VL53L1X sheet), or up to 13.5 to each side if it's taped on turned like a diamond
SERVO_US_PER_S is the motor maker's 0.1 s for 60 degrees, and FLAP_REACH_CM is worked out, both in FLIGHT.md. Her
flaps lose push by themselves as she speeds up, because each one only feels its own speed through the air.

Two things to know. A touch is her skin only, so tries where a flap could have reached a wall are counted apart. And her real
sensor averages all the light it gets back. The thin beam sees a slanted wall too late, and the wide beam takes the nearest spot
it can see, which is a bit too early. The real one should be in between, so trust a fix only when both beams like it. A sensor
taped on like a diamond sees up to 13.5 degrees to each side, so don't call a wide result near 5% a pass or a fail. If she touches
too often, look at turned_deg in first_touch before blaming the board.
"""
import argparse
import hashlib
import json
import math
import pathlib
import re
import statistics
import sys
import tempfile

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parent / "sim_to_real")]

from flight import BELFY, DISPLACED, FLAP_HZ, SWING
from real_body import BODY, BODY_R, GENTLE, shaken
from twin_room import SIGNAL_FAIL, VALID
from wasm_pico import FIRMWARE, Firmware, build

INO = FIRMWARE / "belfy_pico" / "belfy_pico.ino"
AIRS, BEAMS = ("square", "linear"), ("thin", "wide")
STARTS_CM, BUG_CM = (40, 55, 80, 120, 150), (55, 80)
FIRST_BODY, BODIES = 48600, 30
ROOM_M, FLIGHT_S, SETTLE_S, LOOK_MS = 4.0, 65, 1, 40
NEAR_CM, BACK_CM, MOST_TOUCHES = 90, 10, 0.05
FLAP_REACH_CM = 18.5
WALLS = (("back", "front"), ("right", "left"))
PUSH_MN, PUSH_POWER = (0.4, 1.4), 0.6
BACK_SHARE = (0.6, 1.0)
SLOW_DRAG_SHARE = (0.5, 1.5)
BODY_MODEL = "two_side_flaps_2"
DRAGGED_AIR = (0.30, 0.45)
MOTOR_M, REACH_M, SPIN_WEIGHT = 0.341, (0.10, 0.15), (0.0085, 0.015)
SPIN_DRAG = {"square": (0.0002, 0.002), "linear": (0.00004, 0.00086)}
BATTERY_V, WIDE_HALF_DEG = 3.62, 9.5
SERVO_US_PER_S = 6000
RAD_PER_US = SWING / 400
FAST, SLOW = 1 / 0.35, 1 / 0.65
HONEST = "Simulator only, still air, her push and turning are guesses."


def score(front_cm, touched, hard):
    closest, backed_off = math.inf, 0
    for cm in front_cm:
        closest = min(closest, cm)
        if closest < NEAR_CM:
            backed_off = max(backed_off, cm - closest)
    backed_off = round(backed_off, 6)
    return {"passed": backed_off >= BACK_CM and not touched and not hard, "closest_cm": closest, "backed_off_cm": backed_off,
            "touched": touched, "hard": hard}


def rolls(seed):
    return np.random.default_rng([seed, 1]).integers(0, 2, 64).tolist()


def turn_side(seed):
    """1 when the dice turn her right, -1 for left."""
    return 1 if rolls(seed)[0] else -1


class Balloon:
    def __init__(self, seed, air, start_cm):
        dice = np.random.default_rng(seed)
        self.air, self.push_mn, self.back_share = air, dice.uniform(*PUSH_MN), dice.uniform(*BACK_SHARE)
        self.mass = DISPLACED * (1 + dice.uniform(*DRAGGED_AIR))
        self.slow_drag = BELFY["drag"][0] * dice.uniform(*SLOW_DRAG_SHARE) / self.mass
        self.drag = shaken(dice).drag
        self.reach, self.spin_weight = dice.uniform(*REACH_M), dice.uniform(*SPIN_WEIGHT)
        self.lever = MOTOR_M + self.reach
        self.spin_drag = math.exp(dice.uniform(*map(math.log, SPIN_DRAG[air])))
        self.fold = (SLOW + FAST * self.back_share) / (FAST + SLOW * self.back_share)
        self.full = (2 * SWING * self.reach * FLAP_HZ) ** 2 * (FAST - SLOW * self.fold)
        self.thrust = self.push_mn / 1000 / PUSH_POWER ** 2 / self.mass
        self.at, self.speed = [ROOM_M - BODY_R - start_cm / 100, ROOM_M / 2], [0.0, 0.0]
        self.heading = self.spin = 0.0
        self.us = [1500, 1500]

    @property
    def front_cm(self):
        return (ROOM_M - BODY_R - self.at[0]) * 100

    @property
    def nearest_wall_cm(self):
        return (min(min(p, ROOM_M - p) for p in self.at) - BODY_R) * 100

    def ahead_m(self, beam="thin"):
        """How far her nose is from the nearest wall spot in the beam."""
        x, y = self.at[0] + BODY_R * math.cos(self.heading), self.at[1] + BODY_R * math.sin(self.heading)
        half, far = math.radians(WIDE_HALF_DEG) if beam == "wide" else 0, math.inf
        for quarter, gap in enumerate((ROOM_M - x, ROOM_M - y, x, y)):
            slant = max(abs(math.remainder(self.heading - quarter * math.pi / 2, math.tau)) - half, 0)
            if math.cos(slant) > 1e-9:
                far = min(far, gap / math.cos(slant))
        return far

    def move(self, us, seconds):
        """Moves her on by one board loop and gives the speed she met a wall with and which wall, named from how she started."""
        way = math.cos(self.heading), math.sin(self.heading)
        ahead, pushes = self.speed[0] * way[0] + self.speed[1] * way[1], []
        for flap, side in enumerate((1, -1)):
            most = SERVO_US_PER_S * seconds
            turned = min(max(us[flap] - self.us[flap], -most), most) if us[flap] else 0
            self.us[flap] += turned
            wind = -side * turned * RAD_PER_US * self.reach / seconds - ahead - side * self.spin * self.lever
            pushes.append(wind * abs(wind) * (self.fold if wind < 0 else 1) / self.full)
        push, turn = self.thrust * sum(pushes) / 2, (pushes[0] - pushes[1]) / 2
        if self.air == "square":
            slowing, unwinding = self.drag * math.hypot(*self.speed), self.spin_drag * abs(self.spin)
        else:
            slowing, unwinding = self.slow_drag, self.spin_drag
        self.spin += (self.lever * self.thrust * self.mass * turn - unwinding * self.spin) / self.spin_weight * seconds
        self.heading -= self.spin * seconds
        hit, wall = 0.0, None
        for axis in (0, 1):
            self.speed[axis] += (push * way[axis] - slowing * self.speed[axis]) * seconds
            there = self.at[axis] + self.speed[axis] * seconds
            self.at[axis] = min(max(there, BODY_R), ROOM_M - BODY_R)
            if self.at[axis] != there:
                hit, wall = max(hit, abs(self.speed[axis])), WALLS[axis][there > BODY_R]
                self.speed[axis] = 0.0
        return hit, wall


def fly(wasm, seed, start_cm, air, beam="thin"):
    """One press of wander, FLIGHT_S long. turned_deg is above 0 when she ends up turned to her right."""
    balloon, dice = Balloon(seed, air, start_cm), np.random.default_rng([seed, start_cm, AIRS.index(air)])
    firmware = Firmware(wasm, (1,), BATTERY_V)
    try:
        firmware.dice(rolls(seed))
        now, front_cm, hit, first_touch = firmware.woke, [balloon.front_cm], 0.0, None
        nearest_wall_cm = balloon.nearest_wall_cm
        for look in range((SETTLE_S + FLIGHT_S) * 1000 // LOOK_MS):
            if look == SETTLE_S * 1000 // LOOK_MS and firmware.ask("/cmd", {"go": "wander"})["code"] != 200:
                raise RuntimeError("her board program said no to wander")
            seen = balloon.ahead_m(beam) + dice.normal(0, BODY["sensor_noise_m"])
            lost = dice.random() < BODY["sensor_dropout"] or seen > BODY["sensor_max_m"]
            firmware.see(0, *((0, SIGNAL_FAIL) if lost else (round(max(seen, BODY["sensor_min_m"]) * 1000), VALID)))
            now += LOOK_MS
            loops = firmware.flaps(now)
            for us in loops:
                speed, wall = balloon.move(us, LOOK_MS / 1000 / len(loops))
                hit = max(hit, speed)
                if wall and not first_touch:
                    first_touch = {"wall": wall, "second": round((now - firmware.woke) / 1000 - SETTLE_S, 2), "turned_deg": -math.degrees(balloon.heading)}
            front_cm.append(balloon.front_cm)
            nearest_wall_cm = min(nearest_wall_cm, balloon.nearest_wall_cm)
        status = json.loads(firmware.ask("/status", {})["body"])
    finally:
        firmware.close()
    return {"seed": seed, "start_cm": start_cm, "air": air, "beam": beam, **score(front_cm, hit > 0, hit > GENTLE), "first_touch": first_touch,
            "nearest_wall_cm": nearest_wall_cm, "turned_deg": -math.degrees(balloon.heading),
            "turn_side": turn_side(seed), "push_mn": balloon.push_mn, "back_share": balloon.back_share, "lever_m": balloon.lever,
            "spin_weight": balloon.spin_weight, "spin_drag": balloon.spin_drag, "battery_v": status.get("battery_v"), "stopped_because": status.get("why"),
            "each_second_cm": [round(cm, 1) for cm in front_cm[::1000 // LOOK_MS]]}


def share(tries, key):
    return sum(one[key] for one in tries) / len(tries)


def summary(tries, trust):
    lines, never_passed = [HONEST], []
    for air in AIRS:
        for start in STARTS_CM:
            some = [one for one in tries if (one["air"], one["start_cm"]) == (air, start)]
            came = [one for one in some if one["closest_cm"] < NEAR_CM]
            backed = sum(one["backed_off_cm"] >= BACK_CM for one in came)
            lines.append(f"{air:6} drag, from {start:3} cm: passed {share(some, 'passed'):4.0%}, came under {NEAR_CM} cm {len(came)} of {len(some)}, "
                         f"backed off {backed} of those, touched {share(some, 'touched'):4.0%}, hard hits {sum(one['hard'] for one in some)}, "
                         f"closest {statistics.median(one['closest_cm'] for one in some):.0f} cm (middle)")
            if not any(one["passed"] for one in some):
                never_passed.append(f"{start} cm in {air} drag")
    touched, hard = share(tries, "touched"), sum(one["hard"] for one in tries)
    flap = sum(not one["touched"] and one["nearest_wall_cm"] < FLAP_REACH_CM for one in tries)
    lines.append(f"All {len(tries)} tries: passed {share(tries, 'passed'):.0%}, touched {touched:.1%}, hard hits {hard}. "
                 f"In {flap} more, a flap may have touched")
    if trust:
        front = [share([{"front": (one["first_touch"] or {}).get("wall") == "front"} for one in tries if one["start_cm"] == start], "front")
                 for start in BUG_CM]
        lines.append("Trust check: " + ("the known wall bug shows" if min(front) > MOST_TOUCHES else "the known wall bug does NOT show, so don't trust this simulator yet")
                     + f". She hit the front wall first in {front[0]:.0%} from 55 cm and {front[1]:.0%} from 80 cm. The old study with 4 flaps had 67% touches from both")
    else:
        lines.append("Pass mark, touches and hard hits only: " + ("met" if touched <= MOST_TOUCHES and hard == 0 else "NOT met"))
        if never_passed:
            lines.append("Backing off is NOT proven. No try passed from " + ", ".join(never_passed))
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Belfy's real board program against a wall, in a simulator")
    parser.add_argument("--ino", type=pathlib.Path, help="the trust check: an older board program that should show the wall bug")
    parser.add_argument("--beam", choices=(*BEAMS, "both"), default="both", help="how her front sensor sees, both if you leave it out")
    args = parser.parse_args(argv)
    beams = BEAMS if args.beam == "both" else (args.beam,)
    ino, seeds = args.ino or INO, range(FIRST_BODY, FIRST_BODY + BODIES)
    program = ino.read_text(encoding="utf-8")
    named = re.search(r'PROGRAM_VERSION = "([^"]+)"', program)
    board = {"board_version": named[1] if named else "no version in it", "board_sha256": hashlib.sha256(program.encode()).hexdigest()[:12], "body_model": BODY_MODEL}
    out = HERE / f"wall_rehearsal_{board['board_sha256']}_{BODY_MODEL}_{args.beam}.jsonl"
    print(f"Board program {board['board_version']}, {board['board_sha256']}. Body model {BODY_MODEL}. Bodies: {', '.join(map(str, seeds))}\n"
          f"Pass mark, set before any flight: touches in at most {MOST_TOUCHES:.0%} of tries and 0 hard hits, for each beam", flush=True)
    tries = []
    with tempfile.TemporaryDirectory() as folder:
        wasm = build(folder, ino)
        with out.open("x", encoding="utf-8", newline="\n") as raw:
            for seed in seeds:
                for start in STARTS_CM:
                    for air in AIRS:
                        for beam in beams:
                            tries.append(fly(wasm, seed, start, air, beam))
                            print(json.dumps({**board, **tries[-1]}), file=raw, flush=True)
    for beam in beams:
        print(f"\nWith the {beam} beam. {summary([one for one in tries if one['beam'] == beam], args.ino)}")
    print(f"\nRaw results: {out}")


if __name__ == "__main__":
    main()
