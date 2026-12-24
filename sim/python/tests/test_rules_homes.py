import copy
import importlib.util
import io
import json
import math
import os
import pickle
import re
import runpy
import shutil
import struct
import sys
import zlib
from dataclasses import replace
from pathlib import Path
from types import ModuleType, SimpleNamespace

import numpy as np
import pytest
from test_gate import EASY
from test_real_home import _toy_plan
from test_train import run_cli

import belfy_env as E
import belfy_mood
import export_brain
import fetch_cc0_assets
import fetch_real_home
import gate
import homes
import people
import real_home
import visit_q
from export_replay import replay
from fly_log import fly
from lessons import LESSONS, refusal
from random_worlds import FIRST, gap_to, rngs

SIM = Path(E.__file__).resolve().parents[1]
JUNK = [None, True, "7", "", [], {}, [1.0], {"a": 1}, float("nan"), float("inf"), float("-inf"), 10 ** 400, -(10 ** 400)]


def random_home(rng, seed, levels=range(homes.LEVELS + 1)):
    return homes.make_home(seed, int(rng.choice(list(levels))))


def test_her_own_walking_map_reaches_every_room_of_every_house():
    for seed, rng in rngs(16):
        home = random_home(rng, seed)
        d, spots = E.path_distance_map(np.array(home["nest"]), homes.boxes(home), home["size"])
        there = np.isfinite(d)
        for n, (x0, y0, x1, y1) in enumerate(home["rooms"]):
            assert (there & (spots > (x0, y0)).all(-1) & (spots < (x1, y1)).all(-1)).any(), f"seed {seed} level {home['level']}: no walk from room {n} to the nest"
        assert np.hypot(*(spots[there] - home["start"]).T).min() < 0.05, f"seed {seed} level {home['level']}: no walk from the start {home['start']} to the nest"


def test_every_room_size_is_a_whole_number_of_5_cm_squares():
    for seed, rng in rngs(60):
        home = random_home(rng, seed)
        squares = np.array(home["size"]) * 20
        assert np.allclose(squares, np.round(squares), rtol=0, atol=1e-6), f"seed {seed} level {home['level']}: {home['size']} m"
    env = E.BlankRoomEnv(room_sizes=True)
    for seed, _ in rngs(100):
        env.reset(seed=seed)
        assert np.allclose(env.room * 20, np.round(env.room * 20), rtol=0, atol=1e-6), f"seed {seed}: {env.room} m"


def test_every_house_is_open_for_her_real_body_too_even_with_people_standing_around(monkeypatch):
    made = [people.add(random_home(rng, seed), 4) for seed, rng in rngs(50)]
    monkeypatch.setattr(E, "RADIUS", 0.349)
    for home in made:
        assert homes.problems(home) == [], f"seed {home['seed']} level {home['level']}: her real 0.349 m body can't get around"


def random_crowd(rng, home):
    count = int(rng.integers(1, 5))
    return (people.walkers if rng.random() < 0.5 else people.add)(home, count)


def test_boxes_always_come_as_walls_then_furniture_then_people():
    met = 0
    for seed, rng in rngs(10):
        home = random_crowd(rng, random_home(rng, seed, (5, 7, 8, 9)))
        crowd = [p["rect"] for p in home.get("people", [])]
        solid = [p["rect"] for p, hard in zip(home["furniture"], homes.solid(home)) if hard]
        got, soft = homes.boxes(home).tolist(), homes.soft(home)
        assert got == home["walls"] + solid + crowd, f"seed {seed} level {home['level']}: the boxes are out of order"
        beds = [p["rect"] for p in home["furniture"] if p["type"] == "bed"]
        assert len(soft) == len(got) and [box for box, feel in zip(got, soft) if feel] == beds, f"seed {seed} level {home['level']}: the soft boxes are not the beds"
        met += len(crowd)
    assert met > 5


def test_walkers_never_crash_and_every_leg_of_their_walk_is_open_and_has_a_length():
    walked = 0
    for seed, rng in rngs(14):
        home = random_home(rng, seed, (0, 5, 7, 8, 9, 9, 10))
        count = int(rng.integers(1, 7))
        if home["doors"] and rng.random() < 0.5:
            home = {**home, "furniture": [*home["furniture"], {"type": "bookshelf", "rect": home["doors"][rng.integers(len(home["doors"]))], "wall": "S", "level": 3, "height": 2.0}]}
        crowd = people.walkers(home, count).get("people", [])
        assert len(crowd) <= count
        solid = home["walls"] + [f["rect"] for f in home["furniture"]]
        for p in crowd:
            route = np.array(p["route"])
            legs = np.roll(route, -1, axis=0) - route
            assert (np.hypot(*legs.T) > 1e-6).all(), f"seed {seed} level {home['level']}: two spots in a row are the same in {p['route']}"
            for a, leg in zip(route, legs):
                line = a + np.linspace(0, 1, 40)[:, None] * leg
                nearest = min(np.maximum(np.abs(line[:, 0] - (x0 + x1) / 2) - (x1 - x0) / 2, np.abs(line[:, 1] - (y0 + y1) / 2) - (y1 - y0) / 2).min() for x0, y0, x1, y1 in solid)
                assert nearest >= people.HALF - 1e-6, f"seed {seed} level {home['level']}: the leg from {a.tolist()} by {leg.tolist()} passes {nearest:.3f} m from something solid"
            walked += len(route)
    assert walked > 100


def test_walkers_never_step_into_her_a_wall_a_piece_or_each_other_even_while_she_chases_them():
    chased = 0
    for seed, rng in rngs(12):
        home = people.walkers(random_home(rng, seed, (8, 9, 10)), 4)
        (w, h), her, turn = home["size"], np.array(home["start"]), 0.0
        solid = np.array([*home["walls"], *(f["rect"] for f in home["furniture"]), [-1, -1, 0, h + 1], [w, -1, w + 1, h + 1], [-1, -1, w + 1, 0], [-1, h, w + 1, h + 1]])
        crowd = people.Crowd(home["people"], E.DT, make_way=seed % 2 == 0)
        for step in range(900):
            if step % 20 == 0:
                turn = np.arctan2(*(np.array(crowd.poses[rng.integers(len(crowd.poses))][:2]) - her)[::-1]) if rng.random() < 0.7 else rng.uniform(-np.pi, np.pi)
            ahead = her + E.MAX_SPEED * E.DT * np.array([np.cos(turn), np.sin(turn)])
            her = ahead if gap_to([*solid, *crowd.rects], ahead).min() >= E.RADIUS else her
            crowd.step(her)
            gap = gap_to(crowd.rects, her).min()
            assert gap >= E.RADIUS - 1e-9, f"seed {seed} step {step}: a walker is {gap:.3f} m from her middle at {her.tolist()}"
            for i, rect in enumerate(crowd.rects):
                body = rect + [1e-6, 1e-6, -1e-6, -1e-6]
                others = np.delete(crowd.rects, i, 0) if crowd.make_way else crowd.rects[:0]
                assert people._gaps(body, np.vstack([solid, others])).min() >= 0, f"seed {seed} step {step}: walker {i} at {rect.tolist()} is inside something"
            chased += gap < E.RADIUS + people.SPACE
    assert chased > 1000, chased


def test_a_persons_box_holds_every_corner_of_their_body_whichever_way_they_turn():
    def corners(at, turn, xs, zs):
        spun = [complex(*at) + np.exp(1j * turn) * complex(x, -z) for x in xs for z in zs]
        return np.array([[c.real, c.imag] for c in spun])

    for seed, rng in rngs(400):
        at, turn = rng.uniform(0, 10, 2).tolist(), float(rng.uniform(-np.pi, np.pi))
        for pose, (x0, z0, x1, z1) in people.FOOT.items():
            body, box = corners(at, turn, (x0, x1), (z0, z1)), np.array(people._box(pose, at, turn))
            assert np.allclose(box, [*body.min(0), *body.max(0)], atol=2e-6), f"seed {seed}: a {pose} person at {at} turned {turn} has box {box}, body {body}"
        _, look, mood = real_home.PEOPLE[seed % 2]
        lo, hi = real_home.glb_bounds(real_home.GODOT / "models" / f"person{'_b' if look == 'b' else ''}_{mood}.glb")
        body = corners(at, turn, (lo[0], hi[0]), (lo[2], hi[2]))
        box = np.array(real_home.person_box({"look": look, "mood": mood, "at": at, "turn": turn})[0])
        assert np.allclose(box, [*body.min(0), *body.max(0)], atol=6e-4), f"seed {seed}: the {mood} person at {at} turned {turn} has box {box}, body {body}"


def rect_wkt(x0, y0, x1, y1):
    return f"POLYGON (({x0} {y0}, {x1} {y0}, {x1} {y1}, {x0} {y1}, {x0} {y0}))"


def toy_flat(rng):
    w, h, wide = (round(float(v), 2) for v in (rng.uniform(3.6, 6.0), rng.uniform(3.4, 5.0), rng.uniform(3.0, 4.5)))
    door, front = (round(float(rng.uniform(0.2, h - 1.2)), 2) for _ in range(2))
    return _toy_plan([("area", "LIVING_ROOM", rect_wkt(0, 0, w, h), 2.6), ("area", "BEDROOM", rect_wkt(w + 0.15, 0, w + 0.15 + wide, h), 2.6),
                      ("separator", "WALL", rect_wkt(w, 0, w + 0.15, h), 2.6), ("opening", "DOOR", rect_wkt(w, door, w + 0.15, door + 0.9), 2.0),
                      ("opening", "ENTRANCE_DOOR", rect_wkt(-0.15, front, 0, front + 0.9), 2.0)])


def test_furniture_and_people_in_a_made_up_flat_never_cut_off_floor_or_leave_a_gap_too_narrow_for_her(monkeypatch):
    placed = 0
    for seed, rng in [*rngs(10)][7:]:
        plan = toy_flat(rng)
        monkeypatch.setattr(real_home, "load_plan", lambda path, plan=plan: plan)
        _, home, _ = real_home.build("toy")
        solid = homes.boxes(home)
        for p in (f["rect"] for f in home["furniture"] if f["type"] == "person"):
            gaps = people._gaps(p, solid[~np.isclose(solid, p).all(axis=1)])
            tight = [round(float(g), 3) for g in gaps if real_home.STEP <= g < 2 * E.RADIUS]
            assert not tight, f"seed {seed}: the person at {p} leaves a {tight} m gap"
            placed += 1
        free, (gx, gy) = E.free_grid(solid, home["size"]), np.meshgrid(*E._axes(home["size"]), indexing="ij")
        nest = np.unravel_index(np.argmin(np.where(free, np.hypot(gx - home["nest"][0], gy - home["nest"][1]), np.inf)), free.shape)
        lost = (free & ~homes._flood(free, *nest)).sum() / free.sum()
        assert lost < 0.01, f"seed {seed}: {lost:.1%} of the open floor is cut off from the nest"
    assert placed >= 3


def walking_log(rng, home):
    steps = int(rng.integers(2, 30))
    where = [[*p["at"], p["turn"]] for p in home["people"]]
    return {"seed": home["seed"], "level": home["level"], "size": home["size"], "landed": False, "steps": [[*home["start"], 0.0, False]] * steps,
            "people": home["people"], "walks": [copy.deepcopy(where) for _ in range(steps)]}


def test_a_trip_file_missing_any_step_or_any_person_is_refused():
    for seed, rng in rngs(4):
        home = people.walkers(homes.make_home(seed, 9), 3)
        log = walking_log(rng, home)
        trip = replay(log)
        crowd = [p["rect"] for p in home["people"]]
        assert crowd and trip["boxes"][-len(crowd):] == crowd and trip["boxes"][:len(home["walls"])] == home["walls"], f"seed {seed}: the boxes are out of order"
        for _ in range(12):
            broken, k, j = copy.deepcopy(log), int(rng.integers(len(log["steps"]))), int(rng.integers(len(crowd)))
            hurt = ["step", "walk", "spot", "extra", "person"][rng.integers(5)]
            if hurt == "extra":
                broken["walks"][k].append(broken["walks"][k][j])
            else:
                del {"step": broken["steps"], "walk": broken["walks"], "spot": broken["walks"][k], "person": broken["people"]}[hurt][j if hurt in ("spot", "person") else k]
            with pytest.raises(ValueError):
                replay(broken)
                pytest.fail(f"seed {seed}: a trip with a missing or extra {hurt} at step {k}, person {j} was let through")


class Counted:
    def __init__(self, scores, steps, stage=0):
        self.scores, self.num_timesteps, self.stage = scores, steps, stage

    def learn(self, steps, reset_num_timesteps):
        self.num_timesteps += steps
        self.stage += 1

    def save(self, path):
        Path(path).write_text(f"new brain {self.stage}")


def random_score(rng):
    return gate.Result(float(rng.choice([80.0, 90.0, 95.0])), float(rng.choice([0.1, 0.5])), float(rng.choice([50.0, 60.0])), bool(rng.integers(2)), "")


def test_the_brain_kept_is_the_best_of_any_run_and_the_earliest_of_equals(tmp_path, monkeypatch):
    monkeypatch.setattr(gate, "CHECK_EVERY", 1)
    monkeypatch.setattr(gate, "exam", lambda model, lesson, **k: model.scores[model.stage])
    for seed, rng in rngs(400):
        scores = [random_score(rng) for _ in range(rng.integers(1, 9))]
        monkeypatch.setattr(gate, "train_model", lambda lesson, s, steps, scores=scores: Counted(scores, steps))
        monkeypatch.setattr(gate, "load_model", lambda path: SimpleNamespace(stage=int(path.read_text().split()[-1])))
        model, at = gate.train_best(EASY, 0, len(scores), tmp_path / "keep.zip")
        better = [sum((s.passed, s.success, -s.hits, -s.steps) > (t.passed, t.success, -t.hits, -t.steps) for s in scores) for t in scores]
        want = better.index(0)
        assert (model.stage, at) == (want, want + 1), f"seed {seed}: kept chunk {model.stage} of {scores}, the best is {want}"
        assert (tmp_path / "keep.zip").read_text() == f"new brain {want}", f"seed {seed}: the saved file is not the best chunk"


class Crash(Exception):
    pass


def test_an_exam_that_fails_or_crashes_anywhere_never_touches_the_old_brain(tmp_path, monkeypatch):
    for name, value in (("exams_path", lambda folder: tmp_path / "exams.jsonl"), ("changed_files", lambda folder: []), ("commit_sha", lambda folder: "abc"), ("RUNS", tmp_path / "runs"),
                        ("MODELS", tmp_path / "models"), ("LESSONS", [replace(EASY, train_steps=3)]), ("CHECK_EVERY", 1), ("load_model", lambda path: SimpleNamespace(stage=-1))):
        monkeypatch.setattr(gate, name, value)
    real_log, ended = gate.log_line, {"passed": 0, "failed": 0, "crashed": 0}
    old = tmp_path / "models" / "easy_seed0.zip"
    old.parent.mkdir()
    for seed, rng in rngs(200):
        shutil.rmtree(tmp_path / "runs", ignore_errors=True)
        (tmp_path / "exams.jsonl").unlink(missing_ok=True)
        old.write_bytes(b"the old brain")
        calls, die_at = [], int(rng.integers(1, 20))

        def risky(real):
            def call(*args, **kwargs):
                calls.append(real)
                if len(calls) == die_at:
                    raise Crash
                return real(*args, **kwargs)
            return call

        class Model(Counted):
            save, learn = risky(Counted.save), risky(Counted.learn)

        monkeypatch.setattr(gate, "tree_hash", lambda folder, seed=seed: f"tree{seed}")
        monkeypatch.setattr(gate, "train_model", risky(lambda lesson, s, steps: Model(None, steps)))
        monkeypatch.setattr(gate, "exam", risky(lambda model, lesson, rng=rng, **k: random_score(rng)))
        monkeypatch.setattr(gate, "log_line", risky(real_log))
        try:
            end = "passed" if gate.main(["easy", "--seeds", "0", "--no-tb"]) == 0 else "failed"
        except Crash:
            end = "crashed"
        ended[end] += 1
        kept = old.read_bytes()
        assert (kept == b"the old brain") == (end != "passed"), f"seed {seed}: the exam {end} at call {len(calls)} and the brain file holds {kept}"
    assert min(ended.values()) > 20, ended


def test_training_refuses_every_held_out_seed_and_its_own_seeds_are_never_held_out():
    held = [*range(1000, 1100), *range(2000, 2200)]
    env = E.BlankRoomEnv()
    house = {"size": [4.0, 4.0], "boxes": [], "nest": [1.0, 1.0]}
    pool = E.BlankRoomEnv(homes=[house])
    for seed in held:
        with pytest.raises(ValueError):
            env.reset(seed=seed)
            pytest.fail(f"training opened held out room {seed}")
        house["seed"] = seed
        with pytest.raises(ValueError):
            pool.reset(seed=FIRST)
            pytest.fail(f"training opened held out house {seed}")
    for seed, rng in rngs(2000):
        own = homes.train_seed(rng)
        assert own >= FIRST and own not in held, f"seed {seed} drew training seed {own}"


def test_every_file_agrees_on_the_held_out_seeds():
    assert E.EXAM_SEEDS == homes.EXAM == range(1000, 1100) and E.VALIDATION_SEEDS == homes.VALID == range(2000, 2200)
    assert max(homes.EXAM) < min(homes.VALID) and max(homes.VALID) < homes.FIRST_TRAIN_SEED
    score = (SIM / "runs" / "real_body" / "score.py").read_text(encoding="utf-8")
    judged, practice = (range(int(a), int(b)) for a, b in re.findall(r"range\((\d[\d_]*), (\d[\d_]*)\)", score))
    assert judged == homes.VALID and min(practice) >= homes.FIRST_TRAIN_SEED, f"score.py judges on {judged} and practises on {practice}"


def test_a_lesson_trains_only_when_every_lesson_before_it_has_passed(tmp_path):
    for lesson in LESSONS:
        for seed in range(3):
            (tmp_path / f"{lesson.name}_seed{seed}.zip").touch()
    for passed in np.ndindex(*(2,) * len(LESSONS)):
        lessons = [replace(lesson, passed=bool(p)) for lesson, p in zip(LESSONS, passed)]
        for k, lesson in enumerate(lessons):
            refused = refusal(lesson, lessons, tmp_path, [0, 1, 2])
            missing = [l.name for l in lessons[:k] if not l.passed]
            assert bool(refused) == bool(missing), f"passed {dict(zip([l.name for l in lessons], passed))}: {lesson.name} {'was refused' if refused else 'may train'}, not yet passed before it: {missing}"
            assert not missing or missing[0] in refused, f"{refused!r} should send him to {missing[0]} first"


def random_word(rng):
    whole = str(int(10 ** rng.uniform(0, 9)))
    tricks = [whole, f"{int(whole):_}", f"-{whole}", f"+{whole}", f" {whole} ", f"{whole}.0", f"{whole}e3", f"0x{whole}", f"_{whole}", f"{whole}_", "0", "00", "", " ", "9" * 5000,
              whole.translate({48 + k: 0x660 + k for k in range(10)}), "\u00b2", "find-bed", "nan", "None", "../x", "\0"]
    return tricks[rng.integers(len(tricks))] if rng.random() < 0.8 else "".join(rng.choice(list("0123456789_-+.eE x\u00b2"), rng.integers(1, 8)))


def test_any_word_given_to_train_is_a_step_count_or_a_plain_refusal(monkeypatch):
    learned = 0
    for seed, rng in rngs(120):
        word = random_word(rng)
        first = rng.random() < 0.5
        try:
            want = int(word)
        except ValueError:
            want = 0
        try:
            log, steps = run_cli(monkeypatch, *([word] if first else ["find_bed", word]))
        except SystemExit as stop:
            assert want <= 0 and all(l.name in str(stop) for l in LESSONS), f"seed {seed}: {word!r} was refused with {stop}"
            continue
        assert steps == want > 0 and log == ("dodge_boxes_seed0" if first else "find_bed_seed0"), f"seed {seed}: {word!r} trained {log} for {steps} steps"
        learned += 1
    assert learned > 20


def test_no_path_trick_loads_a_brain_from_outside_the_models_folder(tmp_path, monkeypatch):
    loaded = []

    class FakePPO:
        observation_space = SimpleNamespace(shape=(E.LOOK["v2"],))

        @staticmethod
        def load(path, **_):
            loaded.append(Path(path))
            raise Crash

    for name in ("matplotlib.pyplot", "matplotlib.collections", "matplotlib.patches", "matplotlib"):
        fake = ModuleType(name)
        fake.use, fake.LineCollection, fake.Circle, fake.Rectangle = lambda kind: None, None, None, None
        monkeypatch.setitem(sys.modules, name, fake)
    monkeypatch.setitem(sys.modules, "stable_baselines3", SimpleNamespace(PPO=FakePPO))
    monkeypatch.delitem(sys.modules, "snapshot", raising=False)
    import snapshot
    monkeypatch.delitem(sys.modules, "snapshot")
    script = shutil.copy(export_brain.__file__, tmp_path / "python.py")
    root = tmp_path / "sim"
    (root / "python").mkdir(parents=True)
    script = shutil.move(script, root / "python" / "export_brain.py")
    models = root / "models"
    monkeypatch.setattr(snapshot, "MODELS", models)
    for folder in (tmp_path, root, models, models / "sub", root / "models2"):
        folder.mkdir(exist_ok=True)
        (folder / "a.zip").touch()
    parts = ["..", "..", ".", "sub", "models", "models2", "a.zip", "a.zip", str(tmp_path), str(models), ""]
    for seed, rng in rngs(120):
        trick = ["/", "\\"][int(rng.random() < 0.2)].join(rng.choice(parts, rng.integers(1, 6)))
        for run in (lambda: snapshot.load(trick), lambda: runpy.run_path(str(script), run_name="__main__")):
            monkeypatch.setattr(sys, "argv", ["export_brain.py", trick])
            with pytest.raises((Crash, SystemExit)):
                run()
        for path in loaded:
            assert path.resolve().is_relative_to(models.resolve()), f"seed {seed}: {trick!r} loaded {path}"
    assert len(loaded) > 40


def random_save(rng):
    keys = ["pout", "forgive", "last_hi"]
    data = {k: rng.choice([1, -1]) * 10 ** rng.uniform(-3, 300) if rng.random() < 0.5 else rng.uniform(0, 100) for k in keys}
    for key in keys:
        if rng.random() < 0.3:
            data[key] = JUNK[rng.integers(len(JUNK))]
        if rng.random() < 0.05:
            del data[key]
    text = json.dumps(data)
    hurt = rng.integers(6)
    if hurt == 0:
        text = text[:rng.integers(len(text))]
    elif hurt == 1:
        at = rng.integers(len(text))
        text = text[:at] + "".join(map(chr, rng.integers(0, 0x3000, rng.integers(1, 5)))) + text[at + 1:]
    elif hurt == 2:
        text = ["[", '{"pout":'][rng.integers(2)] * int(10 ** rng.uniform(0, 5))
    return text


def test_any_junk_in_her_mood_save_gives_her_a_mood_in_range():
    for seed, rng in rngs(3000):
        text, now = random_save(rng), float(rng.choice([0.0, 1.0, 1.8e9]))
        mood = belfy_mood.load_state(text, now)
        assert 0 <= mood["pout"] <= 100 and 15 <= mood["forgive"] <= 40 and -math.inf < mood["last_hi"] <= now, f"seed {seed}: {text[:200]!r} at {now} gave {mood}"
        pout, forgive = belfy_mood.say_hi(mood["pout"], mood["forgive"], belfy_mood.days_between(mood["last_hi"], now))
        assert 0 <= pout <= 100 and 15 <= forgive <= 40 and belfy_mood.mood_name(pout), f"seed {seed}: a hello after {text[:200]!r} gave {pout}, {forgive}"


def test_a_visit_table_with_any_broken_cell_name_or_missing_piece_is_refused(tmp_path):
    path = tmp_path / "visit_q.json"
    for seed, rng in rngs(300):
        table = rng.normal(0, 10 ** rng.uniform(-3, 3), visit_q.SHAPE)
        visit_q.save(table, path)
        assert np.array_equal(visit_q.load(path), table), f"seed {seed}: a good table came back different"
        data = json.loads(path.read_text(encoding="utf-8"))
        i, j, k = (int(rng.integers(n)) for n in visit_q.SHAPE)
        hurt = ["cell", "drop cell", "extra cell", "drop row", "drop label", "name", "key", "cut"][rng.integers(8)]
        if hurt == "cell":
            data["q"][i][j][k] = JUNK[rng.integers(len(JUNK))]
        elif hurt == "drop cell":
            del data["q"][i][j][k]
        elif hurt == "extra cell":
            data["q"][i][j].insert(k, 0.0)
        elif hurt == "drop row":
            del data["q"][i][j]
        elif hurt == "drop label":
            del data["q"][i]
        elif hurt in ("name", "key"):
            key = ["labels", "buckets", "choices"][rng.integers(3)]
            data[key].reverse() if hurt == "name" else data.pop(key)
        text = json.dumps(data)
        path.write_text(text[:rng.integers(len(text))] if hurt == "cut" else text, encoding="utf-8")
        with pytest.raises(ValueError):
            visit_q.load(path)
            pytest.fail(f"seed {seed}: a table with a broken {hurt} at {i, j, k} was loaded")


def training(monkeypatch):
    parts = {"cloudpickle": {"dump": pickle.dump, "load": pickle.load}, "torch": {"set_num_threads": lambda n: None, "get_rng_state": lambda: b"dice"},
             "stable_baselines3": {"PPO": None}, "stable_baselines3.common": {}, "stable_baselines3.common.env_util": {"make_vec_env": None},
             "stable_baselines3.common.logger": {"configure": None}, "stable_baselines3.common.vec_env": {"VecFrameStack": type("Stack", (), {})}}
    for name, inside in parts.items():
        module = ModuleType(name)
        module.__dict__.update(inside)
        monkeypatch.setitem(sys.modules, name, module)
    spec = importlib.util.spec_from_file_location("train_with_fakes", SIM / "python" / "train.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_save_killed_at_any_byte_leaves_the_last_whole_save(tmp_path, monkeypatch):
    train = training(monkeypatch)
    left, died = [0], 0

    class Dying(io.FileIO):
        def write(self, data):
            left[0] -= len(data)
            if left[0] < 0:
                super().write(bytes(data)[:left[0]])
                raise Crash
            return super().write(data)

    def step(real):
        def call(*args):
            left[0] -= 1
            if left[0] < 0:
                raise Crash
            return real(*args)
        return call

    monkeypatch.setattr(train, "open", lambda path, mode: Dying(path, mode) if "w" in mode else open(path, mode), raising=False)
    monkeypatch.setattr(train, "os", SimpleNamespace(fsync=step(os.fsync), replace=step(os.replace)))
    for seed, rng in rngs(150):
        folder = tmp_path / str(seed)
        folder.mkdir()
        last = None
        for turn in range(4):
            brain = rng.bytes(int(rng.integers(1, 3000)))
            model = SimpleNamespace(save=lambda f, brain=brain: f.write(brain), env=turn)
            left[0] = int(rng.integers(0, 6000)) if rng.random() < 0.7 else 10 ** 9
            try:
                train.save_run(model, folder, "run")
                last = brain
            except Crash:
                died += 1
            saved = train.saved_run(folder, "run")
            assert (saved and saved["brain"]) == last, f"seed {seed} save {turn}: a save killed part way lost the last whole one"
    assert died > 60


def test_only_one_run_at_a_time_ever_holds_a_training_folder(tmp_path, monkeypatch):
    train = training(monkeypatch)
    for seed, rng in rngs(40):
        folder, holder, lock = tmp_path / str(seed), None, None
        for turn in range(12):
            who = int(rng.integers(3))
            if who == holder:
                lock.close()
                holder = None
            elif holder is None:
                holder, lock = who, train.only_run(folder)
            else:
                with pytest.raises(SystemExit, match="another run"):
                    train.only_run(folder)
                    pytest.fail(f"seed {seed} turn {turn}: run {who} got in while run {holder} was training")
        if holder is not None:
            lock.close()


def test_every_number_godot_shares_with_python_is_the_same():
    other = {"LOOK_V2": E.LOOK["v2"], "STEP_SECONDS": E.DT, "BRAIN_DT": E.DT}
    shared = set()
    for path in sorted((SIM / "godot").glob("*.gd")):
        for name, value in re.findall(r"^const ([A-Z_0-9]+) := ([0-9.]+)(?=\s|$)", path.read_text(encoding="utf-8"), re.M):
            ours = other.get(name, getattr(E, name, getattr(belfy_mood, name, None)))
            if isinstance(ours, (int, float)):
                shared.add(name)
                assert float(value) == ours, f"{name} is {value} in {path.name} and {ours} in Python"
    assert shared >= {"SIGHT_RANGE", "MEMORY_SECONDS", "LOOK_V2", "STEP_SECONDS", "GENTLE_SPEED", "BRAIN_DT", "POUT_MAX"}, f"only {sorted(shared)} were found"


def test_godot_names_every_mood_and_places_every_nest_like_python():
    mood = (SIM / "godot" / "belfy_mood.gd").read_text(encoding="utf-8").split("func mood_name", 1)[1].split("\nstatic func", 1)[0]
    floors = [(float(a), b) for a, b in re.findall(r'if pout >= ([0-9.]+):\s+return "([^"]+)"', mood)]
    rest = re.findall(r'^\treturn "([^"]+)"', mood, re.M)[-1]
    for seed, rng in rngs(2000):
        pout = float(rng.choice([rng.uniform(0, 100), rng.integers(0, 101)]))
        godot = next((name for floor, name in floors if pout >= floor), rest)
        assert godot == belfy_mood.mood_name(pout), f"seed {seed}: a pout of {pout} is {godot} in Godot and {belfy_mood.mood_name(pout)} in Python"
    margin = float(re.search(r"^const NEST_MARGIN := ([0-9.]+)", (SIM / "godot" / "main.gd").read_text(encoding="utf-8"), re.M).group(1))
    env, edge = E.BlankRoomEnv(room_sizes=True), []
    for seed, _ in rngs(400):
        env.reset(seed=seed)
        edge.append(min(*env.goal, *(env.room - env.goal)))
    assert margin <= min(edge) < margin + 0.02, f"Python's nests come as close as {min(edge):.3f} m to a wall, Godot's stop at {margin}"


class Reply(io.BytesIO):
    status = 206

    def __init__(self, body, **headers):
        super().__init__(body)
        self.headers = {k.replace("_", "-"): v for k, v in headers.items()}


def test_a_furniture_download_cut_at_any_byte_keeps_the_old_file(tmp_path, monkeypatch):
    model = {"buffers": [{"uri": "model.bin", "byteLength": 4}], "bufferViews": [{"buffer": 0, "byteLength": 4}], "images": [{"uri": "tex.jpg"}]}
    at = "https://dl.polyhaven.org/"
    index = {"gltf": {"1k": {"gltf": {"url": at + "model.gltf", "include": {"model.bin": {"url": at + "model.bin"}, "tex.jpg": {"url": at + "tex.jpg"}}}}}}
    net = {F: json.dumps(v).encode() for F, v in ((fetch_cc0_assets.API + "Thing", index), (at + "model.gltf", model))} | {at + "model.bin": b"\1\2\3\4", at + "tex.jpg": b"\xff\xd8pix"}
    monkeypatch.setattr(fetch_cc0_assets, "MODELS_OUT", tmp_path / "out")
    out = tmp_path / "out" / "thing.glb"
    out.parent.mkdir()
    for seed, rng in rngs(300):
        victim = list(net)[rng.integers(len(net))]
        cut = int(rng.integers(len(net[victim])))
        monkeypatch.setattr(fetch_cc0_assets._OPENER, "open", lambda req, timeout: Reply(net[req.full_url][:cut if req.full_url == victim else None], Content_Length=str(len(net[req.full_url]))))
        out.write_bytes(b"old")
        with pytest.raises(OSError):
            fetch_cc0_assets.fetch_model("Thing", tmp_path / "work")
            pytest.fail(f"seed {seed}: {victim} cut at byte {cut} was taken as whole")
        assert out.read_bytes() == b"old", f"seed {seed}: {victim} cut at byte {cut} changed the old file"
    victim = None
    assert fetch_cc0_assets.fetch_model("Thing", tmp_path / "work").read_bytes()[:4] == b"glTF"


def test_a_floor_plan_download_cut_at_any_byte_is_refused_and_keeps_the_old_file(tmp_path, monkeypatch):
    from test_fetch_real_home import _row, _zip

    want = "a" * 32
    body = _zip([_row(1, "b" * 32), _row(85, want, "ONE")] + [_row(90, "c" * 32)] * 30 + [_row(85, want, "TWO")])
    out, asked = tmp_path / "home.json", []

    def urlopen(req, timeout):
        if req.get_method() == "HEAD":
            return Reply(b"", Content_Length=str(len(body)))
        a, b = map(int, req.get_header("Range").split("=")[1].split("-"))
        whole = body[a:b + 1]
        asked.append(len(whole))
        return Reply(whole[:int(len(whole) * share)] if len(asked) == victim else whole, Content_Range=f"bytes {a}-{b}/{len(body)}")

    monkeypatch.setattr(fetch_real_home.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(sys, "argv", ["fetch_real_home.py", "--site", "85", "--apartment", want, "--out", str(out)])
    victim = share = 0
    fetch_real_home.main()
    whole, reads = out.read_text(encoding="utf-8"), len(asked)
    assert [r["unit_usage"] for r in json.loads(whole)["rows"]] == ["ONE", "TWO"]
    for seed, rng in rngs(300):
        victim, share = int(rng.integers(1, reads + 1)), rng.uniform(0, 1)
        asked.clear()
        out.write_text("old", encoding="utf-8")
        try:
            fetch_real_home.main()
        except (OSError, LookupError, struct.error, zlib.error):
            assert out.read_text(encoding="utf-8") == "old", f"seed {seed}: read {victim} cut at {share:.3f} changed the old file"
        else:
            assert out.read_text(encoding="utf-8") == whole, f"seed {seed}: read {victim} cut at {share:.3f} was saved with rows missing"


def test_a_brain_of_any_input_size_flies_with_its_own_senses_or_gets_a_plain_refusal(monkeypatch):
    home, made = homes.make_home(FIRST, 0), []

    class Spy(E.BlankRoomEnv):
        def __init__(self, **kwargs):
            made.append(kwargs["senses"])
            super().__init__(**kwargs)

    monkeypatch.setattr(E, "BlankRoomEnv", Spy)
    monkeypatch.setattr(E, "MAX_STEPS", 2)
    for size in (*range(1, 200), np.lcm(*E.LOOK.values())):
        class Still:
            observation_space = SimpleNamespace(shape=(size,))

            def predict(self, obs, deterministic, size=size):
                assert len(obs) == size, f"a {size} number brain was handed {len(obs)} numbers"
                return E.IDLE, None

        fits = [name for name, look in E.LOOK.items() if size % look == 0]
        made.clear()
        if len(fits) == 1:
            fly(Still(), home)
            assert made == fits, f"a {size} number brain flew with {made} senses"
        else:
            with pytest.raises(ValueError, match=f"{size} numbers"):
                fly(Still(), home)
