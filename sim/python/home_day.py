"""One whole day for Belfy at home: she explores, looks at people, picks what to do, nudges softly, chirps for a fish and charges at her dock.
Every event in the file comes from code that ran. lies(day) checks the events against the path.

Run: python home_day.py --model MODEL.zip --plan site85_10aa8e7b --seed 10003 --out DAY.json [--fish 600] [--battery 0.3] [--real-eyes]
 or: python home_day.py --model MODEL.zip --days 20 [--plan site85_10aa8e7b]   (seeds 10000 and up, pretend eyes, prints the table)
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
SKIN, LULL, BRUSH, APART, NOSE, ASIDE = 0.005, 10, 15, 0.3, math.radians(30), 100
GUESSES = ("CHARGE_MA 200 mA is a GUESS, no charger is built yet", "every current in power.py is a GUESS, nothing is measured on her body",
           "people stay 6 times longer at each stop than in people.py, a GUESS at home life")
SENSES = ("36 distance rays to 6 m that the sim tells apart as person or not, and it tells her where a person she can see stands and faces. "
          "Her real body has one front distance sensor today.")
RULES = "turning to face someone, holding still, backing off after a touch and picking where to go are rules in home_day.py. Her trained pilot flies the rest."
LEFT_OUT = "her height and her own expression. The sim has neither, so this file doesn't make one up"
FLAP = json.loads((SIM / "runs" / "real_body" / "body.json").read_text(encoding="utf-8"))["default_power"]["value"]
FLAPS = {E.IDLE: (0, 0), E.FORWARD: (FLAP, FLAP), E.BACK: (-FLAP, -FLAP), E.LEFT: (-FLAP, FLAP), E.RIGHT: (FLAP, -FLAP)}
POWER_FROM = "The sim picks one of 5 moves a step and has no flap power. power is that move as [left, right] at the default power of her firmware"
FIRMWARE = SIM.parent / "hardware" / "prototype-1" / "firmware" / "belfy_pico" / "belfy_pico.ino"


def face(mood):
    return "neutral" if mood == "plain" else mood


def chirp():
    text = FIRMWARE.read_text(encoding="utf-8")
    return {unit.lower(): [int(v) for v in re.search(rf"CHIRP_{unit}\[\] = {{(.*?)}}", text)[1].split(",")][:-1] for unit in ("HZ", "MS")}


def room_at(house, spot):
    """Which room of the house this spot is in, and its name. None in a doorway."""
    rooms = [(r["type"].replace("_", " ").lower(), r["rects"]) for r in house["real"]["rooms"]] if "real" in house else [(f"room {k}", [r]) for k, r in enumerate(house["rooms"])]
    return next(((k, name) for k, (name, rects) in enumerate(rooms) if any(people._to_point(r, spot) == 0 for r in rects)), None)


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


def meeting(path, walk, k):
    """How fast she and this person came together at step k."""
    return round(math.hypot(*((path[max(k - 1, 0)][a] - path[max(k - 2, 0)][a] - walk[k][a] + walk[max(k - 1, 0)][a]) / E.DT for a in (0, 1))), 4)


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
        return {"feeling": self.word(day.moods[who]), "doing": "facing", "score": None, "from": "NOT REAL: pretend eyes"}


class RealEyes:
    """Her real reader on a picture Blender draws from where she is."""

    def __init__(self, out, script):
        self.out, self.script, self.count = pathlib.Path(out).resolve(), script, 0

    def __call__(self, day, who):
        self.count += 1
        part, picture = self.out.with_suffix(".part.json"), self.out.with_name(f"{self.out.stem}_look{self.count}.png")
        part.write_text(json.dumps(day.file()))
        done = subprocess.run([sys.executable, self.script, "--day", str(part), "--step", str(len(day.path) - 1),
                               "--person", str(who), "--out", str(picture)], stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True)
        part.unlink()
        return {**json.loads(done.stdout.strip().splitlines()[-1]), "picture": picture.name, "from": "sim/eyes on a Blender picture"}


class Day:
    def __init__(self, pilot, home, eyes, table, moods, battery=0.3, fish=None, seed=0, steps=9000, *, house, brain="hand pilot, NOT REAL"):
        self.pilot, self.home, self.eyes, self.table, self.moods = pilot, home, eyes, table, moods
        self.battery, self.fish, self.steps, self.house, self.brain = battery, fish, steps, house, brain
        self.rng = np.random.default_rng(seed)
        self.nest = np.array(home["nest"], float)
        self.crowd = people.Crowd(home["people"], E.DT, make_way=True)
        self.env = env = split.SafeEnv(n_boxes=0, held_out=True, senses="v2")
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
        self.visiting, self.leaving, self.pressed = None, None, [0] * len(moods)
        self.room = room_at(house, env.pos)
        self.save(E.IDLE)

    @property
    def now(self):
        return len(self.path) - 1

    def say(self, what, why, **data):
        self.events.append({"step": self.now, "what": what, "why": why, "data": data})

    @property
    def touching(self):
        return {k - 4 - self.still for k in self.env.in_contact if k >= 4 + self.still}

    def save(self, action):
        self.power.append(FLAPS[action])
        self.path.append([round(float(v), 4) for v in (*self.env.pos, self.env.heading, np.linalg.norm(self.env.vel))])
        self.levels.append(round(self.battery, 6))
        for i, (x, y, turn) in enumerate(self.crowd.where()):
            moving = np.linalg.norm(self.crowd.vel[i]) > 0
            self.walks[i].append([round(float(x), 4), round(float(y), 4), round(float(turn), 4), "walk" if moving else self.home["people"][i]["pose"]])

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
        self.hits += [{"step": self.now, "person": k, "speed": round(env.hit_speed, 4), "hard": bool(env.bump) and env.hit_speed > E.GENTLE_SPEED} for k in self.touching - before]
        self.pressed = [k + 1 if clear(env.pos, spot) <= SKIN else 0 for k, spot in zip(self.pressed, self.crowd.poses)]
        self.leaving = next((i for i, k in enumerate(self.pressed) if k >= BRUSH and i != self.visiting), self.leaving)
        if self.leaving is not None and clear(env.pos, self.crowd.poses[self.leaving]) > APART:
            self.leaving = None
        room = room_at(self.house, env.pos)
        if room and room != self.room:
            self.say("room", f"she flew from the {self.room[1]} into the {room[1]}", room=room[0], name=room[1])
            self.room = room
        if self.now == self.fish:
            self.say("fish", "a friend sent a fish. The app is not part of this sim, the step came from the command line")
            self.say("chirp", "a fish came", **chirp())

    def back_off(self, who):
        """Not her trained pilot: point her nose or her tail away from this person, then flap."""
        away = self.env.pos - self.skin(who)
        nose = math.remainder(math.atan2(away[1], away[0]) - self.env.heading, math.tau)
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
        return E._sees(self.env.pos, self.spot(who), self.env.boxes[:self.still], reach)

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
        truth, said = face(self.moods[who]), saw["feeling"]
        self.say("look", f"person {who} is {self.gap(who):.2f} m away and faces her", person=who, picture=saw.get("picture"), true_mood=self.moods[who], read=said,
                 distance_m=round(self.gap(who), 3), right=said == truth, eyes=saw)
        (label, reason), bucket = READS.get(said, UNSURE), visit_q.BUCKETS[self.since[who]]
        choice = visit_q.choice(self.table, label, bucket, self.rng)
        self.say("decide", f"her eyes said {said}, and {reason}" + ("" if said == truth else f". That is wrong, the face is {truth}, and she acts on it anyway"),
                 person=who, label=label, bucket=bucket, choice=choice)
        self.since[who] = 0 if choice == "come_over" else min(self.since[who] + 1, len(visit_q.BUCKETS) - 1)
        if choice == "come_over":
            self.visiting = who
            if self.fly_to(lambda: self.skin(who), lambda: who in self.touching):
                self.say("nudge", f"she came over because her brain chose it for {label}", person=who, speed=round(self.env.hit_speed, 4), soft=self.env.hit_speed <= E.GENTLE_SPEED)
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
        self.say("dock", f"her battery was under {LOW:.0%}", battery=round(self.battery, 4), left_m=round(float(np.linalg.norm(self.nest - self.env.pos)), 3))
        need = (1 - self.battery) * power.USABLE_MAH / CHARGE_MA * 60
        self.say("charging", "she is on her dock. The long wait is cut out of this file, so the battery jumps to full", minutes=round(need, 1), charge_ma=CHARGE_MA, status="GUESS")
        self.hold(SHOWN)
        self.hold(1)
        self.battery = self.levels[-1] = 1.0
        self.say("charging", "full", battery=1.0)
        self.hold(SHOWN)

    def touches(self):
        rows = []
        for who, walk in enumerate(self.walks):
            runs, hits = presses(self.path, walk), [h for h in self.hits if h["person"] == who]
            hits += [{"step": a, "person": who, "speed": meeting(self.path, walk, a), "hard": False} for a, b in runs if not any(a <= h["step"] <= b for h in hits)]
            for h in hits:
                start, end = next((r for r in runs if r[0] <= h["step"] <= r[1]), (h["step"], h["step"]))
                rows.append({**h, "from": start, "until": end, "seconds": round((end + 1 - start) * E.DT, 1)})
        return sorted(rows, key=lambda t: t["step"])

    def file(self):
        """What the film (sim/blender/film.py) reads as a trip, and the day on top of it."""
        crowd = [{k: p[k] for k in ("pose", "at", "turn", "lift")} for p in self.home["people"]]
        real = {"real": {**self.house["real"], "people": crowd}} if "real" in self.house else {}
        return {**self.house, **real, "house": self.house, "brain": self.brain, "senses": SENSES, "rules": RULES, "left_out": LEFT_OUT, "dt": E.DT, "radius": E.RADIUS,
                "heading": "radians, counterclockwise. Hers: 0 looks along +x. People: turn as in people.py, 0 looks along -y", "guesses": GUESSES,
                "landed": any(e["what"] == "dock" for e in self.events), "boxes": self.house["boxes"] + [p["rect"] for p in self.home["people"]],
                "path": self.path, "power": self.power, "power_from": POWER_FROM, "battery": self.levels, "events": self.events, "nest": self.home["nest"], "touches": self.touches(),
                "people": [{**p, "rect": self.home["people"][i]["rect"], "look": "ab"[i % 2], "mood": self.moods[i], "path": self.walks[i]} for i, p in enumerate(crowd)],
                "walks": [[row[:3] for row in now] for now in zip(*self.walks)]}

    def run(self):
        self.life()
        return self.file()


def lies(day):
    """Everything in the file that can't be true, worked out from the saved file alone."""
    path, level, crowd, events = day["path"], day["battery"], [p["path"] for p in day["people"]], day["events"]
    walls, drain, found = np.array(day["house"]["boxes"], float).reshape(-1, 4), power.battery_ma(E.FORWARD) * E.DT / 3600 / power.USABLE_MAH, []

    def check(true, k, what):
        if not true:
            found.append(f"step {k}: {what}")

    def docked(k):
        return math.dist(path[k][:2], day["nest"]) < E.GOAL_RADIUS + 0.05

    for who, rows, top in [("she", path, E.MAX_SPEED), *((f"person {i}", walk, people.SPEED[1]) for i, walk in enumerate(crowd))]:
        leaps = [math.dist(a[:2], b[:2]) for a, b in zip(rows, rows[1:])]
        check(max(leaps) <= top * E.DT + 1e-3, leaps.index(max(leaps)) + 1, f"{who} jumps {max(leaps):.2f} m")
    for k, (was, now) in enumerate(zip(level, level[1:]), 1):
        check(0 <= now <= 1 and was - now <= drain + 2e-6 and (now <= was or docked(k)), k, f"her battery goes {was:.1%} to {now:.1%} and she is {math.dist(path[k][:2], day['nest']):.2f} m from her nest")
    boxes = [np.array([people._box("stand", row[:2], row[2]) for row in walk]) for walk in crowd]
    for i, a in enumerate(boxes):
        for j, b in enumerate(boxes[:i]):
            inside = np.flatnonzero((np.minimum(a[:, 2:], b[:, 2:]) - np.maximum(a[:, :2], b[:, :2]) > 1e-3).all(axis=1))
            check(not len(inside), inside[:1], f"person {j} and person {i} are inside each other for {len(inside)} steps")
        told = {(t["from"], t["until"]): t["seconds"] for t in day["touches"] if t["person"] == i}
        real = {(start, end): round((end + 1 - start) * E.DT, 1) for start, end in presses(path, crowd[i])}
        check(told == real, min(real, default=(0,))[0], f"her touches on person {i} are {real}, the file says {told}")
    for n, e in enumerate(events):
        what, k, data = e["what"], e["step"], e["data"]
        at = path[k]
        check(n == 0 or events[n - 1]["step"] <= k, k, f"{what} comes after a later event")
        if what in ("look", "nudge"):
            person = crowd[data["person"]][k]
            x, y, turn, _ = person
            far, bearing = math.dist(at[:2], (x, y)), math.atan2(y - at[1], x - at[0])
        if what == "look":
            check(far <= LOOK and abs(far - data["distance_m"]) <= 0.01, k, f"look: the person is {far:.2f} m away")
            check(abs(math.remainder(bearing - at[2], math.tau)) <= AIM + 1e-3, k, "look: she points away from them")
            check(abs(math.remainder(bearing + math.pi - turn + math.pi / 2, math.tau)) <= FACES + 1e-3, k, "look: they face away from her")
            check(not E._blocked(np.array(at[:2]), np.array([x, y]), walls), k, "look: a wall is in the way")
            check(data["right"] == (data["read"] == face(day["people"][data["person"]]["mood"])), k, "look: right is marked wrong")
        if what == "nudge":
            chose = [d["data"]["choice"] for d in events[:n] if d["what"] == "decide" and d["data"]["person"] == data["person"]]
            check(clear(at, person) <= SKIN, k, "nudge: she is not touching them")
            check(abs(meeting(path, crowd[data["person"]], k) - data["speed"]) <= 0.02, k, f"nudge: she came at {meeting(path, crowd[data['person']], k)} m/s, not {data['speed']}")
            check(data["soft"] == (data["speed"] <= E.GENTLE_SPEED), k, "nudge: soft is marked wrong")
            check(chose[-1:] == ["come_over"], k, "nudge: her brain had not picked come over")
        if what in ("dock", "charging"):
            check(docked(k) and abs(data.get("battery", level[k]) - level[k]) <= 1e-3, k, f"{what}: she is {math.dist(at[:2], day['nest']):.2f} m from her nest at {level[k]:.0%}")
        if what == "fish":
            check(any(o["what"] == "chirp" and o["step"] == k for o in events), k, "fish: no chirp")
        if what == "room":
            check(room_at(day["house"], at) == (data["room"], data["name"]), k, f"room: she is not in the {data['name']}")
    return found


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
            "brushed a person faster than the gentle speed": any(h["speed"] > E.GENTLE_SPEED and not h["hard"] for h in day["touches"]),
            f"a touch over {LONG} s": any(h["seconds"] > LONG for h in day["touches"]), "crossed rooms": "room" in what, "reached the dock": "dock" in what, "chirped": "chirp" in what,
            "read a face wrong": any(not d["right"] for d in looks), "an event that doesn't match the path": bool(lies(day))}


def film_rank(day):
    """How the day for the film is picked. The rule came first and the 20 days after it. The highest rank wins, and None can't be filmed.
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
    ap.add_argument("--picked", help="how this day was picked and what the practice days did, saved in the file")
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
    rows, ranks, touches = [], {}, []
    for seed in range(args.seed, args.seed + args.days):
        home, trip = practice_home(seed, plan)
        if not home.get("people"):
            print(f"day {seed}: no room to walk, skipped", flush=True)
            continue
        moods = ["happy", "sad"] if plan else np.random.default_rng(seed).choice(["happy", "sad", "plain"], len(home["people"])).tolist()
        day = Day(pilot, home, RealEyes(args.out, args.her_eyes) if args.real_eyes else PretendEyes(seed), table, moods, args.battery, args.fish, seed, args.steps, house=trip,
                  brain=f"{pathlib.Path(args.model).name} with {SETTINGS}, visits by {pathlib.Path(args.table).name}").run()
        rows.append(score(day))
        ranks[seed] = film_rank(day)
        touches += [t["seconds"] for t in day["touches"]]
        print(f"day {seed}: {len(day['path']) - 1} steps, battery {day['battery'][-1]:.0%}, " + ", ".join(k for k, v in rows[-1].items() if v), *lies(day), flush=True)
        if args.out:
            day["picked"] = args.picked
            pathlib.Path(args.out).write_text(json.dumps(day))
    for k in rows[0]:
        print(f"{k}: {sum(r[k] for r in rows)} of {len(rows)}", flush=True)
    print(f"{len(touches)} touches, the longest {max(touches, default=0)} s")
    print("day to film:", max((s for s in ranks if ranks[s]), key=ranks.get, default="none, no day has all six moments"))


if __name__ == "__main__":
    main()
