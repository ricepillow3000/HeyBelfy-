"""One practice day for Belfy at home, a few minutes long: she explores, looks at people, picks what to do, nudges softly, chirps for a fish and charges at her dock.
Every event in the file comes from code that ran. lies(day) checks the file against itself, and its note says what it can't catch.

Run: python home_day.py --model MODEL.zip --plan site85_10aa8e7b --seed 10003 --out DAY.json [--fish 600] [--battery 0.3] [--real-eyes]
 or: python home_day.py --model MODEL.zip --days 20 [--plan site85_10aa8e7b] [--out DAY.json]   (seeds 10000 and up, prints the table, saves DAY_10000.json and so on)
"""
import argparse
import collections
import json
import math
import os
import pathlib
import re
import subprocess
import sys

import numpy as np

SIM = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SIM / "runs" / "power"), str(SIM / "runs" / "house1"), str(SIM / "python")]
SETTINGS = {"PLANNER": "map", "GOVERN": "ahead", "LIDAR_RAYS": "36", "LIDAR_RANGE": "6"}
os.environ.update(SETTINGS)

import belfy_env as E
import export_replay
import homes
import mapper
import people
import power
import real_home
import split
import visit_env
import visit_q

READS = {
    "sad": ("sad_alone", "a sad face is the one her brain was taught to comfort"),
    "happy": ("happy", "a happy face is good company"),
    "neutral": ("own_time", "a plain face asks for nothing, so it is their own time"),
}
UNSURE = "not_sure", "her eyes gave no word she knows"
LOOK, NOTICE, FRONT, NEAR = 2.0, 5.0, (1.4, 1.2, 1.0), 1.0
FACES, AIM = math.radians(35), 0.11
LOW, CHARGE_MA = 0.2, 200
LEG, HOLD, REST, SHOWN = 400, 80, 900, 100
STAY = 6
LONG, MOMENTS = 5, ("looked", "read a face right", "nudged softly", "crossed rooms", "reached the dock", "chirped")
SKIN, LULL, BRUSH, APART, NOSE, ASIDE = 0.005, 10, 30, 0.3, math.radians(30), 100
SLOW, SLOW_NEAR, FULL_SPEED_FROM = 0.1, 0.05, 0.3
HAIR, TINY = 1.5e-4, 1e-3
GUESSES = ["CHARGE_MA 200 mA is a GUESS, no charger is built yet", "every current in power.py is a GUESS, nothing is measured on her body",
           "people stay 6 times longer at each stop than in people.py, a GUESS at home life"]
SENSES = ("36 distance rays to 6 m that the sim tells apart as person or not, and it tells her where a person she can see stands and faces. "
          "Her real body has one front distance sensor today.")
RULES = ("Turning to face someone, holding still, slowing down next to a person, backing off after a touch and picking where to go are rules in home_day.py. Her trained pilot flies the rest. "
         "Turning a face into a mood name is a rule written by hand too: sad becomes sad_alone, happy stays happy, neutral becomes own_time and anything else becomes not_sure. "
         "Nobody checks if a sad person is alone. Then her trained visit table picks what to do. It counts her looks at that person since her last visit, not the time.")
WHY = {"look": "person {person} is {distance_m:.2f} m away and faces her", "nudge": "she came over because her brain chose it for {label}", "chirp": "a fish came",
       "fish": "a friend sent a fish. The app is not part of this sim, the step came from the command line", "dock": f"her battery was under {LOW:.0%}"}
WAIT, FULL = "she is on her dock. The long wait is cut out of this file, so the battery jumps to full", "full"
PRETEND, REAL = "NOT REAL: pretend eyes", "sim/eyes on a Blender picture"
LEFT_OUT = "her height and her own expression. The sim has neither, so this file doesn't make one up"
FLAP = json.loads((SIM / "runs" / "real_body" / "body.json").read_text(encoding="utf-8"))["default_power"]["value"]
FLAPS = {E.IDLE: (0, 0), E.FORWARD: (FLAP, FLAP), E.BACK: (-FLAP, -FLAP), E.LEFT: (-FLAP, FLAP), E.RIGHT: (FLAP, -FLAP)}
POWER_FROM = "The sim picks one of 5 moves a step and has no flap power. power is that move as [left, right] at the default power of her firmware"
ALWAYS = {"dt": E.DT, "radius": E.RADIUS, "senses": SENSES, "left_out": LEFT_OUT, "power_from": POWER_FROM, "guesses": GUESSES}
NEEDED = ["house", "people", "path", "walks", "battery", "power", "events", "touches", "nest", "landed", "rules", "visit_table", "fish_step"]
FIRMWARE = SIM.parent / "hardware" / "prototype-1" / "firmware" / "belfy_pico" / "belfy_pico.ino"


def face(mood):
    return "neutral" if mood == "plain" else mood


def made_up(moods, battery, steps):
    """What we chose for this day, in plain words."""
    who = ", ".join(f"person {i} is {mood}" for i, mood in enumerate(moods))
    return f"We gave each person their mood before the day: {who}. We started the day at {battery:.0%} battery, so she has to charge soon. This day is {steps * E.DT / 60:.1f} minutes long."


def rules(moods, battery, steps, times, top):
    return (f"{RULES} {made_up(moods, battery, steps)} She also touched a person {times} time{'s' * (times != 1)} outside a nudge, "
            f"and her top speed in those touches was {top:.2f} m/s.")


def drawn(house, crowd):
    """The house with its people in it, the way the film reads it."""
    real = {"real": {**house["real"], "people": [{k: p[k] for k in ("pose", "at", "turn", "lift")} for p in crowd]}} if "real" in house else {}
    return {**house, **real, "boxes": house["boxes"] + [p["rect"] for p in crowd]}


def thought(look):
    """The mood name she makes of a look, and why. READS is a rule written by hand."""
    label, reason = READS.get(look["read"], UNSURE)
    wrong = "" if look["right"] else f". That is wrong, the face is {face(look['true_mood'])}, and she acts on it anyway"
    return label, f"her eyes said {look['read']}, and {reason}{wrong}"


def charge_minutes(level):
    return round((1 - level) * power.USABLE_MAH / CHARGE_MA * 60, 1)


def chirp():
    text = FIRMWARE.read_text(encoding="utf-8")
    return {unit.lower(): [int(v) for v in re.search(rf"CHIRP_{unit}\[\] = {{(.*?)}}", text)[1].split(",")][:-1] for unit in ("HZ", "MS")}


def room_at(house, spot):
    """Which room of the house this spot is in, and its name. None in a doorway."""
    rooms = [(r["type"].replace("_", " ").lower(), r["rects"]) for r in house["real"]["rooms"]] if "real" in house else [(f"room {k}", [r]) for k, r in enumerate(house["rooms"])]
    return next(((k, name) for k, (name, rects) in enumerate(rooms) if any(people._to_point(r, spot) == 0 for r in rects)), None)


def entered(was, now):
    return f"she flew from the {was[1]} into the {now[1]}"


def clear(at, person):
    """How far her skin is from this person, from one row of her path and one of theirs."""
    return people._to_point(people._box("stand", person[:2], person[2]), at) - E.RADIUS


def presses(path, walk):
    """Every stretch her skin was on this person, as [first step, last step]. A gap of a second or less doesn't end one."""
    runs = []
    for k in (k for k, (at, person) in enumerate(zip(path, walk)) if clear(at, person) <= SKIN):
        if runs and k - runs[-1][1] <= LULL:
            runs[-1][1] = k
        else:
            runs.append([k, k])
    return runs


def moved(rows, k):
    was = rows[max(k - 1, 0)]
    return (rows[k][0] - was[0]) / E.DT, (rows[k][1] - was[1]) / E.DT


def meeting(path, walk, k):
    """How fast she and this person came together at step k: her move just before, against their move now."""
    return round(math.dist(moved(path, max(k - 1, 0)), moved(walk, k)), 4)


def fastest(path, walk, start, end):
    """The highest speed between her and this person from the step they met to the step they parted, and the step it happened."""
    on = [k for k in range(start, end + 1) if clear(path[k], walk[k]) <= SKIN]
    return max(((max(meeting(path, walk, k), round(math.dist(moved(path, k), moved(walk, k)), 4)), k) for k in on), key=lambda pair: pair[0])


def touch(path, walk, run, step):
    """What the path says about one touch: it began at this step, inside this stretch of her skin on this person."""
    speed, when = fastest(path, walk, *run)
    return {"step": step, "speed": meeting(path, walk, step), "from": run[0], "until": run[1], "seconds": round((run[1] + 1 - run[0]) * E.DT, 1), "fastest": speed, "fastest_step": when}


def bumps(path, walks, events):
    """How many separate times she touched a person outside a nudge, and her own top speed in those touches. The step before each one counts too, that is how she came in.
    A touch that was already there when her brain picked the nudge counts up to that step."""
    picked, nudges, runs = {}, [], []
    for e in events:
        if e["what"] == "decide":
            picked[e["data"]["person"]] = e["step"]
        if e["what"] == "nudge":
            nudges.append((e["data"]["person"], e["step"], picked.get(e["data"]["person"], -1)))
    for who, walk in enumerate(walks):
        for start, end in presses(path, walk):
            last = next((pick for person, k, pick in nudges if person == who and start <= k <= end), end)
            if start <= last:
                runs.append((walk, start, last))
    speeds = [math.hypot(*moved(path, max(j, 0))) for walk, start, end in runs for k in range(start, end + 1) if clear(path[k], walk[k]) <= SKIN for j in (k - 1, k)]
    return len(runs), round(max(speeds, default=0.0), 4)


def visit_table(path):
    if not pathlib.Path(path).exists():
        table = visit_q.new_table()
        visit_q.train(table, visit_env.VisitEnv())
        visit_q.save(table, path)
    return visit_q.load(path)


class PretendEyes:
    """NOT REAL: no picture is read. It answers as wrongly as her real reader did on 508 photos (sim/runs/faces)."""

    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        rows = json.loads((SIM / "runs" / "faces" / "results.json").read_text(encoding="utf-8"))["rows"]
        self.said = {truth: [r["word"] for r in rows if r["truth"] == truth] for truth in ("happy", "sad", "neutral")}

    def word(self, mood):
        return str(self.rng.choice(self.said[face(mood)]))

    def __call__(self, day, who):
        return {"feeling": self.word(day.moods[who]), "doing": "facing", "score": None, "from": PRETEND}


class RealEyes:
    """Her real reader on a picture Blender draws from where she is."""

    def __init__(self, out, script):
        self.out, self.script, self.count = pathlib.Path(out).resolve(), script, 0

    def __call__(self, day, who):
        self.count += 1
        part, picture = self.out.with_suffix(".part.json"), self.out.with_name(f"{self.out.stem}_look{self.count}.png")
        part.write_text(json.dumps(day.file()))
        done = subprocess.run([sys.executable, self.script, "--day", str(part), "--step", str(len(day.path) - 1),
                               "--person", str(who), "--out", str(picture)], stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)
        part.unlink()
        if done.returncode:
            raise SystemExit(f"Her real eyes broke at look {self.count}. {self.script} said:\n{done.stdout}{done.stderr}")
        return {**json.loads(done.stdout.strip().splitlines()[-1]), "picture": picture.name, "from": REAL}


class GentleEnv(split.SafeEnv):
    """A rule, not her pilot: the closer she is to a person, the slower she may go. The rest of the sim lets her slide along someone at full speed."""

    def __init__(self, crowd):
        super().__init__(n_boxes=0, held_out=True, senses="v2")
        self.crowd = crowd

    def _cap(self, vel):
        vel = super()._cap(vel)
        near = E._gaps(self.boxes[len(self.boxes) - self.crowd:], self.pos).min(initial=np.inf) - E.RADIUS
        limit, speed = np.interp(near, [SLOW_NEAR, FULL_SPEED_FROM], [SLOW, E.MAX_SPEED]), np.linalg.norm(vel)
        return vel * (limit / speed) if speed > limit else vel


class Day:
    def __init__(self, pilot, home, eyes, table, moods, battery=0.3, fish=None, seed=0, steps=9000, *, house, brain="hand pilot, NOT REAL"):
        self.pilot, self.home, self.eyes, self.table, self.moods = pilot, home, eyes, table, moods
        self.battery, self.fish, self.steps, self.house, self.brain = battery, fish, steps, house, brain
        self.rng = np.random.default_rng(seed)
        self.nest = np.array(home["nest"], float)
        self.crowd = people.Crowd(home["people"], E.DT, make_way=True)
        self.env = env = GentleEnv(len(home["people"]))
        env.reset(seed=seed)
        env.room, env.boxes = np.array(home["size"], float), homes.boxes(home)
        env.pos, env.goal, env.vel, env.max_steps = self.nest.copy(), np.array([-9.0, -9.0]), np.zeros(2), steps + 1
        self.still = len(env.boxes) - len(home["people"])
        self.plan = mapper.FeelerMap(env.pos)
        space = getattr(pilot, "observation_space", None)
        stack = space.shape[0] // E.LOOK["v2"] if space else 1
        self.looks = collections.deque([np.zeros(E.LOOK["v2"])] * stack, maxlen=stack)
        self.path, self.levels, self.walks, self.events, self.hits, self.power = [], [], [[] for _ in home["people"]], [], [], []
        self.since, self.rest, self.legs = [visit_q.BUCKETS.index("ready")] * len(moods), [0] * len(moods), 0
        self.visiting, self.leaving, self.pressed = None, None, [[-LULL, -LULL - 1]] * len(moods)
        self.save(E.IDLE)
        self.room = room_at(house, self.path[-1])

    @property
    def now(self):
        return len(self.path) - 1

    def say(self, what, why=None, **data):
        self.events.append({"step": self.now, "what": what, "why": why or WHY[what].format(**data), "data": data})

    @property
    def touching(self):
        return {k - 4 - self.still for k in self.env.in_contact if k >= 4 + self.still}

    def save(self, action):
        self.power.append(FLAPS[action])
        self.path.append([round(float(v), 4) for v in (*self.env.pos, self.env.heading, np.linalg.norm(self.env.vel))])
        self.levels.append(round(self.battery, 6))
        for walk, spot, person in zip(self.walks, self.crowd.where(), self.home["people"]):
            row = [round(float(v), 4) for v in spot]
            walk.append([*row, "walk" if walk and walk[-1][:2] != row[:2] else person["pose"]])

    def view(self, goal):
        env = self.env
        self.plan.see(env.pos, env.heading, split.scan(env, split.LIDAR_RAYS, split.LIDAR_RANGE), split.LIDAR_RANGE, split.people_rays(env, len(self.moods)))
        real = env.goal
        env.goal = self.plan.next_stop(env.pos, goal)
        env.nest_seen_at, env.nest_since, env.sight = goal, 0.0, np.inf
        obs = env._obs()
        env.goal, env.nest_seen_at = real, None
        del env.sight
        return obs

    def tick(self, goal=None, action=None):
        env = self.env
        self.looks.append(self.view(goal))
        if self.leaving is not None:
            action = self.back_off(self.leaving)
        elif action is None:
            action = self.pilot.predict(np.concatenate(list(self.looks)), deterministic=True)[0]
        self.crowd.step(env.pos)
        env.boxes[self.still:] = self.crowd.rects
        env.box_vel = np.vstack([np.zeros((self.still, 2)), self.crowd.vel])
        before = self.touching
        env.step(int(action))
        self.battery = max(self.battery - power.battery_ma(int(action)) * E.DT / 3600 / power.USABLE_MAH, 0.0)
        self.save(int(action))
        for k in sorted(self.touching - before):
            speed = meeting(self.path, self.walks[k], self.now)
            self.hits.append((k, self.now, bool(env.bump) and speed > E.GENTLE_SPEED))
        self.pressed = [[start if self.now - end <= LULL else self.now, self.now] if clear(env.pos, spot) <= SKIN else [start, end] for (start, end), spot in zip(self.pressed, self.crowd.poses)]
        self.leaving = next((i for i, (start, end) in enumerate(self.pressed) if end == self.now and end - start >= BRUSH - 1 and i != self.visiting), self.leaving)
        if self.leaving is not None and clear(env.pos, self.crowd.poses[self.leaving]) > APART:
            self.leaving = None
        room = room_at(self.house, self.path[-1])
        if room and room != self.room:
            self.say("room", entered(self.room, room), room=room[0], name=room[1])
            self.room = room
        if self.now == self.fish:
            self.say("fish")
            self.say("chirp", **chirp())

    def back_off(self, who):
        """Not her trained pilot: point her nose or her tail to where she can get farthest from this person, then flap. Straight away can be a wall."""
        env, rays = self.env, split.LIDAR_RAYS
        ways = np.arange(rays) * math.tau / rays
        room = split.lidar(env.pos, 0.0, env.room, env.boxes, rays, split.LIDAR_RANGE) * split.LIDAR_RANGE - E.RADIUS
        ends = env.pos + np.stack([np.cos(ways), np.sin(ways)], 1) * np.clip(room, 0, 2 * APART)[:, None]
        nose = math.remainder(ways[np.argmax([clear(end, self.crowd.poses[who]) for end in ends])] - env.heading, math.tau)
        tail = math.remainder(nose + math.pi, math.tau)
        turn, flap = (nose, E.FORWARD) if abs(nose) < abs(tail) else (tail, E.BACK)
        return flap if abs(turn) < NOSE else E.LEFT if turn > 0 else E.RIGHT

    def over(self):
        return self.now >= self.steps or self.battery <= 0

    def fly_to(self, where, there, limit=LEG, tired=True):
        self.plan.age = 99
        for _ in range(limit):
            if there():
                return True
            if self.over() or (tired and self.battery < LOW):
                return False
            self.tick(where())
        return there()

    def hold(self, steps):
        for _ in range(steps):
            if not self.over():
                self.tick(action=E.IDLE)

    def spot(self, who):
        return np.array(self.crowd.poses[who][:2])

    def gap(self, who):
        return float(np.linalg.norm(self.spot(who) - self.env.pos))

    def sees(self, who, reach):
        """A wall, a tall piece of furniture or another person in between hides them."""
        return E._sees(self.env.pos, self.spot(who), np.delete(self.env.boxes, self.still + who, 0), reach)

    def off(self, who):
        """How far she must turn to look at this person, and how far they would have to turn to face her, in radians."""
        to = self.spot(who) - self.env.pos
        bearing, facing = math.atan2(to[1], to[0]), self.crowd.poses[who][2] - math.pi / 2
        return (math.remainder(bearing - self.env.heading, math.tau), math.remainder(bearing + math.pi - facing, math.tau))

    def face_to_face(self, who):
        return self.sees(who, LOOK) and abs(self.off(who)[1]) < FACES

    def in_front(self, who):
        ok, (x, y, turn) = self.plan._ok(), self.crowd.poses[who]
        spots = [np.array([x + d * math.sin(turn), y - d * math.cos(turn)]) for d in FRONT]
        return next((s for s in spots if ok[self.plan.cell(s)]), spots[-1])

    def skin(self, who):
        """The nearest point on the person, a hair on her side so her own box check doesn't hide it."""
        x0, y0, x1, y1 = self.crowd.rects[who]
        near = np.clip(self.env.pos, [x0, y0], [x1, y1])
        away = self.env.pos - near
        return near + away * min(0.02 / max(np.linalg.norm(away), 1e-9), 1)

    def life(self):
        while not self.over():
            if self.battery < LOW:
                return self.dock()
            seen = [i for i in range(len(self.moods)) if self.now >= self.rest[i] and self.sees(i, NOTICE)]
            if seen:
                self.meet(min(seen, key=self.gap))
            else:
                self.explore(lambda: any(self.now >= self.rest[i] and self.sees(i, NOTICE) for i in range(len(self.moods))))

    def explore(self, met):
        self.legs += 1
        if self.legs % 2:
            self.fly_to(lambda: None, lambda: met() or (self.plan.age == 0 and np.array_equal(self.plan.stop, self.env.pos)))
            if met():
                return
        self.elsewhere(met)

    def elsewhere(self, met, limit=LEG, tired=True):
        ii, jj = np.nonzero(self.plan._ok() & (self.plan.grid == mapper.OPEN))
        spots = self.plan.origin + (np.stack([ii, jj], 1) + 0.5) * mapper.CELL
        far = spots[np.hypot(*(spots - self.env.pos).T) > 2.0]
        goal = (far if len(far) else spots)[self.rng.integers(len(far) or len(spots))]
        self.fly_to(lambda: goal, lambda: met() or np.linalg.norm(goal - self.env.pos) < 0.4, limit, tired)

    def meet(self, who):
        self.rest[who] = self.now + REST // 3
        front = self.in_front(who)
        if not self.fly_to(lambda: front, lambda: self.face_to_face(who)):
            return
        for _ in range(40):
            if abs(self.off(who)[0]) <= AIM or self.over():
                break
            self.tick(action=E.LEFT if self.off(who)[0] > 0 else E.RIGHT)
        if not self.face_to_face(who) or abs(self.off(who)[0]) > AIM:
            return
        self.rest[who] = self.now + REST
        saw = self.eyes(self, who)
        self.say("look", person=who, picture=saw.get("picture"), true_mood=self.moods[who], read=saw["feeling"], distance_m=round(self.gap(who), 3),
                 right=saw["feeling"] == face(self.moods[who]), eyes=saw)
        (label, why), bucket = thought(self.events[-1]["data"]), visit_q.BUCKETS[self.since[who]]
        choice = visit_q.choice(self.table, label, bucket, self.rng)
        self.say("decide", why, person=who, label=label, bucket=bucket, choice=choice)
        self.since[who] = min(self.since[who] + 1, visit_env.GAP)
        if choice == "come_over":
            self.visiting = who
            if self.fly_to(lambda: self.skin(who), lambda: who in self.touching):
                speed = meeting(self.path, self.walks[who], self.now)
                self.say("nudge", person=who, label=label, speed=speed, soft=speed <= E.GENTLE_SPEED)
                self.since[who] = 0
                self.hold(10)
                self.leaving = who
            self.visiting = None
        elif choice == "stay_near":
            spot = self.spot(who) + (self.env.pos - self.spot(who)) * NEAR / self.gap(who)
            if self.fly_to(lambda: spot, lambda: np.linalg.norm(spot - self.env.pos) < E.GOAL_RADIUS):
                self.hold(HOLD)
        elif choice == "wait_and_watch":
            self.hold(HOLD)

    def dock(self):
        def home():
            return np.linalg.norm(self.nest - self.env.pos) < E.GOAL_RADIUS and np.linalg.norm(self.env.vel) < E.GENTLE_SPEED
        while not self.fly_to(lambda: self.nest, lambda: home() or self.leaving is not None, self.steps, tired=False) or not home():
            if self.over():
                return
            self.elsewhere(lambda: False, ASIDE, tired=False)
        self.say("dock", battery=round(self.battery, 4), left_m=round(float(np.linalg.norm(self.nest - self.env.pos)), 3))
        self.say("charging", WAIT, minutes=charge_minutes(self.levels[-1]), charge_ma=CHARGE_MA, status="GUESS")
        self.hold(SHOWN)
        self.hold(1)
        self.battery = self.levels[-1] = 1.0
        self.say("charging", FULL, battery=1.0)
        self.hold(SHOWN)

    def touches(self):
        rows = []
        for who, walk in enumerate(self.walks):
            hits = [(step, hard) for person, step, hard in self.hits if person == who]
            for run in presses(self.path, walk):
                began = [hit for hit in hits if run[0] <= hit[0] <= run[1]] or [(run[0], False)]
                rows += [{"person": who, "hard": hard, **touch(self.path, walk, run, step)} for step, hard in began]
        return sorted(rows, key=lambda t: t["step"])

    def file(self):
        """What the film (sim/blender/film.py) reads as a trip, and the day on top of it."""
        crowd = [{k: p[k] for k in ("pose", "at", "turn", "lift", "rect")} for p in self.home["people"]]
        times, top = bumps(self.path, self.walks, self.events)
        return {**drawn(self.house, crowd), **ALWAYS, "house": self.house, "brain": self.brain, "rules": rules(self.moods, self.levels[0], self.now, times, top), "bumps": times, "bump_top_speed": top,
                "visit_table": {**{name: list(words) for name, words in visit_q.AXES.items()}, "q": self.table.tolist()}, "fish_step": self.fish,
                "heading": "radians, counterclockwise. Hers: 0 looks along +x. People: turn as in people.py, 0 looks along -y",
                "landed": any(e["what"] == "dock" for e in self.events),
                "path": self.path, "power": self.power, "battery": self.levels, "events": self.events, "nest": self.home["nest"], "touches": self.touches(),
                "people": [{**p, "look": "ab"[i % 2], "mood": self.moods[i], "path": self.walks[i]} for i, p in enumerate(crowd)],
                "walks": [[row[:3] for row in now] for now in zip(*self.walks)]}

    def run(self):
        self.life()
        return self.file()


def lies(day):
    """Everything in the file that can't be true, worked out from the saved file alone. It flies the day again on paper: where everyone was, the battery, the touches and every event.
    It can't catch a made-up day whose numbers all agree. It also can't catch moods or a visit table that were swapped everywhere in the file, a face word that was changed together with her choice,
    a look that was left out together with its choice, a second row for the same touch that was left out, a picture that isn't from that moment, a flap back saved as a flap forward, a fast brush that should count as a hard hit,
    a touch row saved twice, heads that turned on the spot, how sure her eyes were, the name of her brain, or the charger's current and its GUESS label."""
    gone = [name for name in NEEDED if name not in day]
    if gone:
        return [f"step 0: this file can't be checked, it has no {', '.join(gone)}. Older code saved it"]
    crowd, found = [p["path"] for p in day["people"]], []

    def check(true, k, what):
        if not true:
            found.append(f"step {k}: {what}")

    sizes = {len(rows) for rows in (day["path"], day["battery"], day["power"], day["walks"], *crowd)}
    if len(sizes) > 1:
        return [f"step {min(sizes)}: the rows end here in one list, and another has {max(sizes)}"]
    check(day["walks"] == [[row[:3] for row in now] for now in zip(*crowd)], 0, "the walks the film reads aren't where the people went")
    check(all(day.get(k) == v for k, v in drawn(day["house"], day["people"]).items() if k not in ("path", "landed")), 0, "the house the film reads isn't the house she flew in")
    for name, value in ALWAYS.items():
        check(day.get(name) == value, 0, f"{name} isn't what this code always saves")
    times, top = bumps(day["path"], crowd, day["events"])
    check((day.get("bumps"), day.get("bump_top_speed")) == (times, top), 0, f"her bumps outside a nudge: the path says {times}, up to {top} m/s")
    check(day["rules"] == rules([p["mood"] for p in day["people"]], day["battery"][0], len(day["path"]) - 1, times, top), 0, "the rules don't say what we made up for this day, or how she bumped into people")
    fish = [e["step"] for e in day["events"] if e["what"] == "fish"]
    check(fish == [day["fish_step"]] * (0 < (day["fish_step"] or 0) < len(day["path"])), day["fish_step"], f"we asked for a fish here, and the file has one at {fish}")
    check_moves(day, crowd, check)
    check_touches(day, crowd, check)
    check_events(day, crowd, check)
    return found


def docked(day, k):
    return math.dist(day["path"][k][:2], day["nest"]) < E.GOAL_RADIUS + 0.05


def overlap(a, b):
    """Which of these boxes are more than a hair inside each other."""
    return (np.minimum(a[..., 2:], b[..., 2:]) - np.maximum(a[..., :2], b[..., :2]) > TINY).all(-1)


def check_moves(day, crowd, check):
    house, path, level = day["house"], np.array(day["path"], float), np.array(day["battery"], float)
    room, steps = np.array(house["room"], float), np.arange(len(path))

    def flag(bad, words):
        for k in np.flatnonzero(bad)[:1]:
            check(False, k, words(k))

    for who, rows, top in [("she", path, E.MAX_SPEED), *((f"person {i}", walk, people.SPEED[1]) for i, walk in enumerate(crowd))]:
        leaps = np.array([0.0, *(math.dist(a[:2], b[:2]) for a, b in zip(rows, rows[1:]))])
        flag(leaps > top * E.DT + TINY, lambda k, who=who, leaps=leaps: f"{who} jumps {leaps[k]:.2f} m")
    walls, at = np.array(house["boxes"], float).reshape(-1, 4), path[:, :2]
    away = np.maximum(np.maximum(walls[:, :2] - at[:, None], at[:, None] - walls[:, 2:]), 0)
    wall = np.minimum(np.hypot(away[..., 0], away[..., 1]).min(1, initial=np.inf), np.minimum(at, room - at).min(1)) - E.RADIUS
    flag(wall < -TINY, lambda k: "she is inside a wall")
    skin = np.array([[clear(spot, person) for spot, person in zip(path, walk)] for walk in crowd]).min(0)
    flag(skin < -TINY, lambda k: "she is inside a person")

    moves = [{flap: move for move, flap in FLAPS.items()}.get(tuple(flap)) for flap in day["power"]]
    turn = np.diff(path[:, 2], prepend=path[0, 2]) - [{E.LEFT: E.TURN_RATE, E.RIGHT: -E.TURN_RATE}.get(move, 0) * E.DT for move in moves]
    flag((np.abs(turn) > TINY) | [move is None for move in moves], lambda k: f"her fins did {day['power'][k]} and her nose didn't follow")
    speed = np.hypot(*np.diff(at, axis=0, prepend=at[:1]).T) / E.DT
    flag((path[:, 3] > speed + 0.003) | ((path[:, 3] < speed - 0.003) & (np.minimum(wall, skin) > SKIN)), lambda k: f"the file says she moves {path[k, 3]} m/s, not {speed[k]:.2f}")

    left = np.maximum(level[:-1] - [power.battery_ma(move or E.IDLE) * E.DT / 3600 / power.USABLE_MAH for move in moves[1:]], 0)
    full = np.isin(steps, [e["step"] for e in day["events"] if e["what"] == "charging" and e["why"] == FULL])
    wrong = np.where(full, (level != 1) | [not docked(day, k) for k in steps], np.abs(level - [level[0], *left]) > 3e-6)
    flag(wrong | (level < 0) | (level > 1), lambda k: f"her battery goes {level[max(k - 1, 0)]:.1%} to {level[k]:.1%} and she is {math.dist(at[k], day['nest']):.2f} m from her nest")

    real = house.get("real", house)
    solids = np.array([w[:4] for w in real["walls"]] + [f["rect"] for f in real["furniture"]], float).reshape(-1, 4)
    boxes = [np.array([people._box("stand", row[:2], row[2]) for row in walk]) for walk in crowd]
    for i, (a, walk, person) in enumerate(zip(boxes, crowd, day["people"])):
        out = (a[:, :2] < -TINY).any(1) | (a[:, 2:] > room + TINY).any(1)
        flag(out | overlap(a[:, None], solids).any(1), lambda k, i=i: f"person {i} is inside a wall or furniture")
        poses = [person["pose"], *("walk" if was[:2] != now[:2] else person["pose"] for was, now in zip(walk, walk[1:]))]
        flag([row[3] != pose for row, pose in zip(walk, poses)], lambda k, i=i, walk=walk: f"person {i} is marked {walk[k][3]}")
        for j, b in enumerate(boxes[:i]):
            both = overlap(a, b)
            flag(both, lambda k, i=i, j=j, both=both: f"person {j} and person {i} are inside each other for {both.sum()} steps")


def check_touches(day, crowd, check):
    for i, walk in enumerate(crowd):
        runs, told = presses(day["path"], walk), [t for t in day["touches"] if t["person"] == i]
        for run in runs:
            check(any(run[0] <= t["step"] <= run[1] for t in told), run[0], f"her touches leave out one on person {i}")
        for t in told:
            real = next((touch(day["path"], walk, run, t["step"]) for run in runs if run[0] <= t["step"] <= run[1]), None)
            check(real and {**t, **real} == t and (not t["hard"] or t["speed"] > E.GENTLE_SPEED), t["step"], f"her touches say {t}, the path says {real}")


def arrival(day, walk, start):
    """The step she got to this person after her brain picked come over, or None if her time or her battery ran out first."""
    for k in range(start, min(start + LEG + 1, len(walk))):
        if clear(day["path"][k], walk[k]) <= HAIR:
            return k
        if day["battery"][k] < LOW:
            return None
    return None


def check_look(day, crowd, k, data, eyes_from, check):
    at, who, eyes = day["path"][k], data["person"], data["eyes"]
    (x, y, turn, _), mood = crowd[who][k], day["people"][who]["mood"]
    far, bearing = math.dist(at[:2], (x, y)), math.atan2(y - at[1], x - at[0])
    check(far <= LOOK + TINY and abs(far - data["distance_m"]) <= TINY, k, f"look: the person is {far:.2f} m away")
    check(abs(math.remainder(bearing - at[2], math.tau)) <= AIM + TINY, k, "look: she points away from them")
    check(abs(math.remainder(bearing + math.pi - turn + math.pi / 2, math.tau)) <= FACES + TINY, k, "look: they face away from her")
    others = {f"person {i}": people._box("stand", walk[k][:2], walk[k][2]) for i, walk in enumerate(crowd) if i != who}
    for name, boxes in {"a wall": day["house"]["boxes"], **{name: [box] for name, box in others.items()}}.items():
        slim = np.array(boxes, float).reshape(-1, 4) + [TINY, TINY, -TINY, -TINY]
        check(not E._blocked(np.array(at[:2]), np.array([x, y]), slim), k, f"look: {name} is in the way")
    check(data["true_mood"] == mood, k, f"look: the mood of person {who} is {mood}")
    check(data["right"] == (data["read"] == face(mood)) and data["read"] == eyes["feeling"], k, "look: right is marked wrong")
    check(eyes["from"] == eyes_from, k, "look: her eyes changed in the middle of the day")
    if eyes["from"].startswith("NOT REAL"):
        check(data["picture"] is None, k, "look: pretend eyes have no picture")
    else:
        camera = at[0] + E.RADIUS * math.cos(at[2]), at[1] + E.RADIUS * math.sin(at[2])
        proof = eyes["from"] == REAL and data["picture"] and eyes["score"] is not None and eyes.get("person") == who and eyes.get("whose") in (who, None) and abs(eyes.get("distance_m", -1) - math.dist(camera, (x, y))) <= TINY
        check(proof, k, "look: real eyes leave a picture, how sure they were, and whose face it was. This look doesn't, or it was someone else's face")


def check_events(day, crowd, check):
    path, level, events = day["path"], day["battery"], day["events"]
    since, table, last = [visit_env.GAP] * len(crowd), day["visit_table"], {}
    eyes_from = next((e["data"]["eyes"]["from"] for e in events if e["what"] == "look"), None)
    for n, e in enumerate(events):
        what, k, data, why = e["what"], e["step"], e["data"], e["why"]
        before, after = (events[j] if 0 <= j < len(events) else {"step": 0, "what": None, "data": {}} for j in (n - 1, n + 1))
        who = data.get("person")
        check(before["step"] <= k, k, f"{what} comes after a later event")
        check(what in (*WHY, "decide", "room", "charging"), k, f"{what}: she can't do that")
        if what in WHY:
            check(why == WHY[what].format(**data), k, f"{what}: the sentence says {why}")
        if what == "look":
            check_look(day, crowd, k, data, eyes_from, check)
            check((after["what"], after["step"], after["data"].get("person")) == ("decide", k, who), k, "look: no choice comes after it")
        if what == "decide":
            check((before["what"], before["step"], before["data"].get("person")) == ("look", k, who), k, "decide: no look at them comes before it")
            if before["what"] == "look":
                (label, reason), bucket = thought(before["data"]), visit_q.BUCKETS[since[who]]
                worth = table["q"][table["labels"].index(label)][table["buckets"].index(bucket)]
                picks = [choice for choice, q in zip(table["choices"], worth) if q == max(worth)]
                check((data["label"], data["bucket"]) == (label, bucket) and data["choice"] in picks, k, f"decide: her table says {picks} for {label} and {bucket}, the file says {data}")
                check(why == reason, k, f"decide: the sentence says {why}")
            since[who] = min(since[who] + 1, visit_env.GAP)
            there = arrival(day, crowd[who], k) if data["choice"] == "come_over" else None
            check(there is None or any(o["what"] == "nudge" and o["data"]["person"] == who and k <= o["step"] <= there + 2 for o in events), there, f"she came over to person {who} and there is no nudge")
        if what == "nudge":
            speed = meeting(path, crowd[who], k)
            check(clear(path[k], crowd[who][k]) <= SKIN, k, "nudge: she is not touching them")
            check(speed == data["speed"], k, f"nudge: she came at {speed} m/s, not {data['speed']}")
            check(data["soft"] == (data["speed"] <= E.GENTLE_SPEED), k, "nudge: soft is marked wrong")
            check(last.get(who, {}).get("choice") == "come_over" and last[who]["label"] == data["label"], k, "nudge: her brain had not picked come over")
            since[who] = 0
        if what in ("dock", "charging"):
            check(docked(day, k) and abs(data.get("battery", level[k]) - level[k]) <= TINY, k, f"{what}: she is {math.dist(path[k][:2], day['nest']):.2f} m from her nest at {level[k]:.0%}")
        if what == "dock":
            check(level[k] < LOW and abs(math.dist(path[k][:2], day["nest"]) - data["left_m"]) <= TINY, k, "dock: her battery wasn't low, or she was not that close")
        if what == "charging" and "minutes" in data:
            check(data["minutes"] == charge_minutes(level[k]) and why == WAIT, k, f"charging: it takes {charge_minutes(level[k])} minutes")
            check(before["what"] == "dock" and before["step"] == k, k, "charging: the dock event is missing")
        if what == "charging" and "minutes" not in data:
            check(why == FULL and level[k] == 1, k, "charging: she is not full")
            check(any("minutes" in o["data"] for o in events[:n]), k, "charging: nothing says we cut out the long wait")
        if what == "fish":
            check(after["what"] == "chirp" and after["step"] == k, k, "fish: no chirp")
        if what == "chirp":
            check(before["what"] == "fish" and before["step"] == k, k, "chirp: no fish")
            check(data == chirp(), k, "chirp: these aren't her firmware's notes")
        if who is not None:
            last[who] = data
    check(day["landed"] == any(e["what"] == "dock" for e in events), len(path) - 1, "landed doesn't match the dock event")
    rooms, was = [], room_at(day["house"], path[0])
    for k, spot in enumerate(path):
        now = room_at(day["house"], spot)
        if now and now != was:
            rooms.append((k, entered(was, now), {"room": now[0], "name": now[1]}))
            was = now
    told = [(e["step"], e["why"], e["data"]) for e in events if e["what"] == "room"]
    check(told == rooms, next((a[0] for a, b in zip([*rooms, (0,)], [*told, None]) if a != b), 0), f"rooms: she flew into {len(rooms)}, the file says {len(told)}, and they have to match one by one")


def stay_longer(home):
    for p in home.get("people", []):
        p["waits"] = [w * STAY for w in p["waits"]]
    return home


def practice_home(seed, plan=None):
    if seed < homes.FIRST_TRAIN_SEED:
        raise ValueError("a day is practice, so its seed is 10000 or more")
    if plan is None:
        home = stay_longer(people.walkers(homes.make_home(seed, homes.WING), 2))
        return home, export_replay.replay({"seed": seed, "level": homes.WING, "size": home["size"], "landed": False, "steps": [[*home["nest"], 0.0, False]]})
    house, home, _ = plan if isinstance(plan, tuple) else real_home.build(real_home.PLANS / f"{plan}.json")
    home = {**home, "seed": seed, "furniture": [f for f in home["furniture"] if f["type"] != "person"]}
    trip = {"seed": seed, "level": 0, "landed": False, "room": home["size"], "boxes": homes.boxes(home).tolist(), "nest": home["nest"],
            "real": {**house, "people": [], "start": home["nest"]}, "path": [[*home["nest"], 0.0]]}
    return stay_longer(people.walkers(home, 2)), trip


def score(day):
    what = [e["what"] for e in day["events"]]
    looks, nudges = ([e["data"] for e in day["events"] if e["what"] == k] for k in ("look", "nudge"))
    return {"looked": bool(looks), "read a face right": any(d["right"] for d in looks), "nudged softly": any(n["soft"] for n in nudges), "hit a person hard": any(h["hard"] for h in day["touches"]),
            "brushed a person faster than the gentle speed": any(h["fastest"] > E.GENTLE_SPEED and not h["hard"] for h in day["touches"]),
            f"a touch over {LONG} s": any(h["seconds"] > LONG for h in day["touches"]), "crossed rooms": "room" in what, "reached the dock": "dock" in what, "chirped": "chirp" in what,
            "read a face wrong": any(not d["right"] for d in looks), "an event that doesn't match the path": bool(lies(day))}


def film_rank(day):
    """How the day for the film is picked. The highest rank wins, and None can't be filmed.
    It needs all six MOMENTS, no lie, no hard hit and no touch over 5 s. Then: most kinds of events (each choice she makes is its own kind),
    most different rooms, fewest touches that weren't nudges, lowest seed."""
    got, events = score(day), day["events"]
    if not all(got[m] for m in MOMENTS) or any(got[b] for b in ("hit a person hard", f"a touch over {LONG} s", "an event that doesn't match the path")):
        return None
    kinds = {(e["what"], e["data"].get("choice")) for e in events}
    rooms = {e["data"]["room"] for e in events if e["what"] == "room"}
    return len(kinds), len(rooms), sum(e["what"] == "nudge" for e in events) - len(day["touches"]), -day["seed"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--table", default=str(SIM / "runs" / "home_day" / "visit_table.json"))
    ap.add_argument("--plan")
    ap.add_argument("--seed", type=int, default=homes.FIRST_TRAIN_SEED)
    ap.add_argument("--days", type=int, default=1)
    ap.add_argument("--out")
    ap.add_argument("--fish", type=int, default=600)
    ap.add_argument("--battery", type=float, default=0.3)
    ap.add_argument("--steps", type=int, default=9000)
    ap.add_argument("--real-eyes", action="store_true")
    ap.add_argument("--her-eyes", default=str(SIM / "blender" / "her_eyes.py"))
    args = ap.parse_args()
    if args.real_eyes and not pathlib.Path(args.her_eyes).exists():
        ap.error(f"--real-eyes can't run: {args.her_eyes} is not here. It comes with the john/readable-faces branch")
    if args.real_eyes and not args.out:
        ap.error("--real-eyes saves her pictures next to the day file, so say where with --out")
    import torch
    from stable_baselines3 import PPO
    torch.set_num_threads(1)
    pilot, table = PPO.load(args.model, device="cpu"), visit_table(args.table)
    print("eyes:", "sim/eyes on Blender pictures" if args.real_eyes else "NOT REAL, pretend answers at the error rates in sim/runs/faces", flush=True)
    plan = args.plan and real_home.build(real_home.PLANS / f"{args.plan}.json")
    rows, ranks, touches, bumped = [], {}, [], []
    for seed in range(args.seed, args.seed + args.days):
        home, trip = practice_home(seed, plan)
        if not home.get("people"):
            print(f"day {seed}: no room to walk, skipped", flush=True)
            continue
        out = args.out and pathlib.Path(args.out)
        if out and args.days > 1:
            out = out.with_stem(f"{out.stem}_{seed}")
        moods = ["happy", "sad"] if plan else np.random.default_rng(seed).choice(["happy", "sad", "plain"], len(home["people"])).tolist()
        day = Day(pilot, home, RealEyes(out, args.her_eyes) if args.real_eyes else PretendEyes(seed), table, moods, args.battery, args.fish, seed, args.steps, house=trip,
                  brain=f"{pathlib.Path(args.model).name} with {SETTINGS}, visits by {pathlib.Path(args.table).name}").run()
        rows.append(score(day))
        ranks[seed] = film_rank(day)
        touches += {(t["person"], t["from"]): t["seconds"] for t in day["touches"]}.values()
        bumped.append((day["bumps"], day["bump_top_speed"]))
        print(f"day {seed}: {len(day['path']) - 1} steps, battery {day['battery'][-1]:.0%}, " + ", ".join(k for k, v in rows[-1].items() if v), f"({day['bumps']} bumps, up to {day['bump_top_speed']:.2f} m/s)", *lies(day), flush=True)
        if out:
            out.write_text(json.dumps(day))
    if not rows:
        raise SystemExit("No day was flown. None of these homes has room for two people to walk in.")
    for k in rows[0]:
        print(f"{k}: {sum(r[k] for r in rows)} of {len(rows)}", flush=True)
    print(f"{len(touches)} touches, the longest {max(touches, default=0)} s")
    print(f"{sum(n for n, _ in bumped)} bumps into a person outside a nudge, her top speed in one was {max(top for _, top in bumped):.2f} m/s")
    print("day to film:", max((s for s in ranks if ranks[s]), key=ranks.get, default="none, no day has all six moments"))


if __name__ == "__main__":
    main()
