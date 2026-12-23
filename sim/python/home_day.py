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
GUESSES = ("CHARGE_MA 200 mA is a GUESS, no charger is built yet", "every current in power.py is a GUESS, nothing is measured on her body",
           "people stay 6 times longer at each stop than in people.py, a GUESS at home life")
SENSES = ("36 distance rays to 6 m that the sim tells apart as person or not, and it tells her where a person she can see stands and faces. "
          "Her real body has one front distance sensor today.")
FIRMWARE = SIM.parent / "hardware" / "prototype-1" / "firmware" / "belfy_pico" / "belfy_pico.ino"


def chirp():
    text = FIRMWARE.read_text(encoding="utf-8")
    return {unit.lower(): [int(v) for v in re.search(rf"CHIRP_{unit}\[\] = {{(.*?)}}", text)[1].split(",")][:-1] for unit in ("HZ", "MS")}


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
        return str(self.rng.choice(self.said["neutral" if mood == "plain" else mood]))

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
    def __init__(self, pilot, home, eyes, table, moods, battery=0.3, fish=None, seed=0, steps=9000, house=None, brain="hand pilot, NOT REAL"):
        self.pilot, self.home, self.eyes, self.table, self.moods = pilot, home, eyes, table, moods
        self.battery, self.fish, self.steps, self.house, self.brain = battery, fish, steps, house, brain
        self.rng = np.random.default_rng(seed)
        self.nest = np.array(home["nest"], float)
        self.crowd = people.Crowd(home["people"], E.DT)
        self.env = env = split.SafeEnv(n_boxes=0, held_out=True, senses="v2")
        env.reset(seed=seed)
        env.room, env.boxes = np.array(home["size"], float), homes.boxes(home)
        env.pos, env.goal, env.vel, env.max_steps = self.nest.copy(), np.array([-9.0, -9.0]), np.zeros(2), steps + 1
        self.still = len(env.boxes) - len(home["people"])
        self.plan = mapper.FeelerMap(env.pos)
        space = getattr(pilot, "observation_space", None)
        stack = space.shape[0] // E.LOOK["v2"] if space else 1
        self.looks = collections.deque([np.zeros(E.LOOK["v2"])] * stack, maxlen=stack)
        self.path, self.levels, self.walks, self.events, self.hits = [], [], [[] for _ in home["people"]], [], []
        self.since, self.rest, self.legs = [visit_q.BUCKETS.index("ready")] * len(moods), [0] * len(moods), 0
        self.touched = set()
        self.save()

    @property
    def now(self):
        return len(self.path) - 1

    def say(self, what, why, **data):
        self.events.append({"step": self.now, "what": what, "why": why, "data": data})

    def save(self):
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
        if action is None:
            action = self.pilot.predict(np.concatenate(list(self.looks)), deterministic=True)[0]
        self.crowd.step(env.pos)
        env.boxes[self.still:] = self.crowd.rects
        env.box_vel = np.vstack([np.zeros((self.still, 2)), self.crowd.vel])
        before = env.in_contact
        env.step(int(action))
        self.battery = max(self.battery - power.battery_ma(int(action)) * E.DT / 3600 / power.USABLE_MAH, 0.0)
        self.save()
        self.touched = {k - 4 - self.still for k in env.in_contact - before if k >= 4 + self.still}
        self.hits += [{"step": self.now, "person": k, "speed": round(env.hit_speed, 4), "hard": bool(env.bump) and env.hit_speed > E.GENTLE_SPEED} for k in self.touched]
        if self.now == self.fish:
            self.say("fish", "a friend sent a fish. The app is not part of this sim, the step came from the command line")
            self.say("chirp", "a fish came", **chirp())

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
        ii, jj = np.nonzero(self.plan._ok() & (self.plan.grid == mapper.OPEN))
        spots = self.plan.origin + (np.stack([ii, jj], 1) + 0.5) * mapper.CELL
        far = spots[np.hypot(*(spots - self.env.pos).T) > 2.0]
        goal = (far if len(far) else spots)[self.rng.integers(len(far) or len(spots))]
        self.fly_to(lambda: goal, lambda: met() or np.linalg.norm(goal - self.env.pos) < 0.4)

    def meet(self, who):
        self.rest[who] = self.now + REST // 3
        front = self.in_front(who)
        if not self.fly_to(lambda: front, lambda: self.face_to_face(who)):
            return
        for _ in range(40):
            if abs(self.off(who)[0]) <= AIM or self.over():
                break
            self.tick(action=E.LEFT if self.off(who)[0] > 0 else E.RIGHT)
        if not self.face_to_face(who):
            return
        self.rest[who] = self.now + REST
        saw = self.eyes(self, who)
        truth, said = {"plain": "neutral"}.get(self.moods[who], self.moods[who]), saw["feeling"]
        self.say("look", f"person {who} is {self.gap(who):.2f} m away and faces her", person=who, picture=saw.get("picture"), true_mood=self.moods[who], read=said,
                 distance_m=round(self.gap(who), 3), right=said == truth, eyes=saw)
        (label, reason), bucket = READS.get(said, UNSURE), visit_q.BUCKETS[self.since[who]]
        choice = visit_q.choice(self.table, label, bucket, self.rng)
        self.say("decide", f"her eyes said {said}, and {reason}" + ("" if said == truth else f". That is wrong, the face is {truth}, and she acts on it anyway"),
                 person=who, label=label, bucket=bucket, choice=choice)
        self.since[who] = 0 if choice == "come_over" else min(self.since[who] + 1, len(visit_q.BUCKETS) - 1)
        if choice == "come_over":
            if self.fly_to(lambda: self.skin(who), lambda: who in self.touched):
                self.say("nudge", f"she came over because her brain chose it for {label}", person=who, speed=round(self.env.hit_speed, 4), soft=self.env.hit_speed <= E.GENTLE_SPEED)
                self.hold(10)
        elif choice == "stay_near":
            spot = self.spot(who) + (self.env.pos - self.spot(who)) * NEAR / self.gap(who)
            if self.fly_to(lambda: spot, lambda: np.linalg.norm(spot - self.env.pos) < E.GOAL_RADIUS):
                self.hold(HOLD)
        elif choice == "wait_and_watch":
            self.hold(HOLD)

    def dock(self):
        def home():
            return np.linalg.norm(self.nest - self.env.pos) < E.GOAL_RADIUS and np.linalg.norm(self.env.vel) < E.GENTLE_SPEED
        if not self.fly_to(lambda: self.nest, home, self.steps, tired=False):
            return
        self.say("dock", f"her battery was under {LOW:.0%}", battery=round(self.battery, 4), left_m=round(float(np.linalg.norm(self.nest - self.env.pos)), 3))
        need = (1 - self.battery) * power.USABLE_MAH / CHARGE_MA * 60
        self.say("charging", "she is on her dock. The long wait is cut out of this file, so the battery jumps to full", minutes=round(need, 1), charge_ma=CHARGE_MA, status="GUESS")
        self.hold(SHOWN)
        self.battery = 1.0
        self.hold(1)
        self.levels[-1] = 1.0
        self.say("charging", "full", battery=1.0)
        self.hold(SHOWN)

    def file(self):
        return {"house": self.house, "brain": self.brain, "senses": SENSES, "dt": E.DT, "heading": "radians, counterclockwise. Hers: 0 looks along +x. People: turn as in people.py, 0 looks along -y",
                "guesses": GUESSES, "path": self.path, "battery": self.levels, "events": self.events, "nest": self.home["nest"], "touches": self.hits,
                "people": [{"look": "ab"[i % 2], "mood": m, "path": self.walks[i]} for i, m in enumerate(self.moods)]}

    def run(self):
        self.life()
        return self.file()


def lies(day):
    """Every event that does not match the path, worked out from the saved file alone."""
    found = []
    for e in day["events"]:
        at, data = day["path"][e["step"]], e["data"]
        if e["what"] in ("look", "nudge"):
            x, y, turn, _ = day["people"][data["person"]]["path"][e["step"]]
            far = math.dist(at[:2], (x, y))
            if e["what"] == "look" and (far > LOOK or abs(far - data["distance_m"]) > 0.01 or abs(math.remainder(math.atan2(y - at[1], x - at[0]) - at[2], math.tau)) > 0.45):
                found.append(f"look at step {e['step']}: the person is {far:.2f} m away or out of her view")
            if e["what"] == "nudge" and people._to_point(people._box("stand", (x, y), turn), at) > E.RADIUS + 1e-3:
                found.append(f"nudge at step {e['step']}: she is not touching them")
        if e["what"] in ("dock", "charging") and math.dist(at[:2], day["nest"]) >= E.GOAL_RADIUS + 0.05:
            found.append(f"{e['what']} at step {e['step']}: she is {math.dist(at[:2], day['nest']):.2f} m from her nest")
        if e["what"] == "fish" and not any(o["what"] == "chirp" and o["step"] == e["step"] for o in day["events"]):
            found.append(f"fish at step {e['step']}: no chirp")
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
    return {"looked": bool(looks), "nudged softly": any(n["soft"] for n in nudges), "hit a person hard": any(h["hard"] for h in day["touches"]),
            "brushed a person faster than the gentle speed": any(h["speed"] > E.GENTLE_SPEED and not h["hard"] for h in day["touches"]),
            "reached the dock": "dock" in what, "chirped": "chirp" in what, "read a face wrong": any(not d["right"] for d in looks), "an event that doesn't match the path": bool(lies(day))}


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
    import torch
    from stable_baselines3 import PPO
    torch.set_num_threads(1)
    pilot, table = PPO.load(args.model, device="cpu"), visit_table(args.table)
    print("eyes:", "sim/eyes on Blender pictures" if args.real_eyes else "NOT REAL, pretend answers at the error rates in sim/runs/faces", flush=True)
    plan = args.plan and real_home.build(real_home.PLANS / f"{args.plan}.json")
    rows = []
    for seed in range(args.seed, args.seed + args.days):
        home, trip = practice_home(seed, plan)
        if not home.get("people"):
            print(f"day {seed}: no room to walk, skipped", flush=True)
            continue
        moods = ["happy", "sad"] if plan else np.random.default_rng(seed).choice(["happy", "sad", "plain"], len(home["people"])).tolist()
        day = Day(pilot, home, RealEyes(args.out, args.her_eyes) if args.real_eyes else PretendEyes(seed), table, moods, args.battery, args.fish, seed, args.steps, trip,
                  f"{pathlib.Path(args.model).name} with {SETTINGS}, visits by {pathlib.Path(args.table).name}").run()
        rows.append(score(day))
        print(f"day {seed}: {len(day['path']) - 1} steps, battery {day['battery'][-1]:.0%}, " + ", ".join(k for k, v in rows[-1].items() if v), *lies(day), flush=True)
        if args.out:
            day["picked"] = args.picked
            pathlib.Path(args.out).write_text(json.dumps(day))
    for k in rows[0]:
        print(f"{k}: {sum(r[k] for r in rows)} of {len(rows)}", flush=True)


if __name__ == "__main__":
    main()
