import json, math, sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "python"))
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import belfy_env as E
import split


def place(room, boxes, pos, heading):
    env = split.SafeEnv(n_boxes=0)
    env.reset(seed=0)
    env.govern = "ahead"
    env.room, env.boxes = np.array(room, float), np.array(boxes, float).reshape(-1, 4)
    env.pos, env.heading, env.vel = np.array(pos, float), heading, np.zeros(2)
    env.goal, env.max_steps = np.array([-9.0, -9.0]), 10 ** 6
    return env


def drive(env, actions):
    hard, top = 0, 0.0
    for a in actions:
        top = max(top, float(np.linalg.norm(env.vel)))
        env.step(a)
        hard += bool(env.hit_hard)
    return hard, top


def test_sliding_down_a_tight_hallway_stays_fast():
    env = place([8.0, 0.66], [], [0.5, 0.33], 0.0)
    drive(env, [E.FORWARD] * 60)
    assert np.linalg.norm(env.vel) > 0.25, "walls beside her are not in her way"


def test_nosing_into_a_wall_she_already_touches_she_still_slides_fast():
    env = place([8.0, 4.0], [], [0.5, E.RADIUS], np.radians(-10))
    drive(env, [E.FORWARD] * 60)
    assert np.linalg.norm(env.vel) > 0.25, "she cannot newly hit a wall she is already on"


def test_walls_she_felt_last_trip_do_not_slow_her_in_the_next_one(monkeypatch):
    monkeypatch.setattr(split.SafeEnv, "govern", "ahead")

    def trip(env, seed):
        env.reset(seed=seed)
        return [env.step(a)[0] for a in ([E.FORWARD] * 8 + [E.LEFT]) * 12]

    for seed in range(10_000, 10_010):
        used, new = (split.SafeEnv(n_boxes=3, senses="v2") for _ in range(2))
        trip(used, seed + 500)
        used.walkers = 1
        assert np.array_equal(trip(used, seed), trip(new, seed)), seed


def test_driving_straight_at_a_wall_she_touches_it_gently():
    env = place([4.0, 4.0], [], [1.0, 2.0], 0.0)
    hard, top = drive(env, [E.FORWARD] * 120)
    assert env.pos[0] > 4.0 - E.RADIUS - 1e-6, "she reached the wall"
    assert top > 0.25, "she was fast on the way"
    assert hard == 0


def test_she_kisses_a_wall_like_a_roomba_without_a_bump():
    env = place([4.0, 4.0], [], [1.0, 2.0], 0.0)
    bumps = 0
    for _ in range(160):
        env.step(E.FORWARD)
        bumps += env.bump
    assert env.pos[0] > 4.0 - E.RADIUS - 1e-6, "she reached the wall"
    assert bumps == 0, "a kiss is under the speed her bump sensor feels"


def test_wandering_among_boxes_never_hits_hard():
    rng = np.random.default_rng(7)
    boxes = [[1.0, 1.0, 1.6, 1.5], [2.4, 2.2, 3.0, 3.0], [0.8, 2.8, 1.3, 3.3]]
    total, fastest = 0, 0.0
    for trip in range(12):
        env = place([4.0, 4.0], boxes, [2.0, 0.6], rng.uniform(-np.pi, np.pi))
        hard, top = drive(env, rng.choice([E.FORWARD] * 6 + [E.LEFT, E.RIGHT, E.IDLE], size=300))
        total, fastest = total + hard, max(fastest, top)
    assert fastest > 0.25
    assert total == 0


def test_the_rule_reads_her_lidar_so_a_corner_between_feelers_slows_her(monkeypatch):
    corner, pos, fast = [[1.5, 2.2, 1.6, 3.0]], [1.1, 2.0], np.array([0.3, 0.0])
    monkeypatch.setattr(split, "LIDAR_RAYS", 36)
    assert np.linalg.norm(place([4.0, 4.0], corner, pos, 0.0)._cap(fast)) < 0.25, "36 rays see the corner in her path"
    monkeypatch.setattr(split, "LIDAR_RAYS", 8)
    assert np.allclose(place([4.0, 4.0], corner, pos, 0.0)._cap(fast), fast), "a corner her rays miss cannot slow her"


def test_she_counts_the_nest_as_seen_only_inside_her_lidar_range_with_a_clear_line():
    nest, none = np.array([5.0, 2.0]), np.zeros((0, 4))
    eye = split.NestEye(2.0)
    eye.look(np.array([1.0, 2.0]), nest, none)
    assert eye.seen_at is None, "4 m away is past her lidar"
    eye.look(np.array([3.5, 2.0]), nest, [[4.0, 1.0, 4.2, 3.0]])
    assert eye.seen_at is None, "a box is in the way"
    eye.look(np.array([3.5, 2.0]), nest, none)
    assert np.allclose(eye.seen_at, nest)
    eye.look(np.array([1.0, 2.0]), nest, none)
    assert np.allclose(eye.seen_at, nest) and eye.since > 0, "she remembers where she last saw it"


def test_a_big_house_gets_the_clock_of_a_big_house():
    class Still:
        observation_space = type("Space", (), {"shape": (E.LOOK["v2"],)})

        def predict(self, obs, deterministic):
            return E.IDLE, None

    home = {"seed": 0, "size": [12.0, 10.0], "walls": [], "furniture": [], "decor": [], "start": [1.0, 1.0], "nest": [11.0, 9.0]}
    log = split.fly(Still(), home)
    assert not log["landed"]
    assert log["steps"] == round(E.MAX_STEPS * E.BAR_SPEED / E.MAX_SPEED * E.room_scale([12.0, 10.0]))


def test_the_exam_switch_picks_the_unseen_exam_houses(monkeypatch):
    assert split.houses(3) == [2000, 2001, 2002]
    monkeypatch.setenv("SEEDS", "EXAM")
    assert split.houses(3) == [1000, 1001, 1002]


def test_a_trip_counts_every_hard_hit_and_every_slide(monkeypatch):
    seen = []

    class Watched(split.SafeEnv):
        def step(self, action):
            out = super().step(action)
            seen.append((bool(self.hit_hard), bool(self.slid)))
            return out

    class Weaver:
        observation_space = type("Space", (), {"shape": (E.LOOK["v2"],)})

        def predict(self, obs, deterministic):
            return (E.FORWARD if len(seen) % 7 else E.LEFT), None

    monkeypatch.setattr(split, "SafeEnv", Watched)
    log = split.fly(Weaver(), split.homes.make_home(10_000, 7))
    assert [log["hard"], log["slid"]] == np.sum(seen, axis=0).tolist() and min(log["hard"], log["slid"]) > 1


def test_a_miss_says_why():
    class Still:
        observation_space = type("Space", (), {"shape": (E.LOOK["v2"],)})

        def predict(self, obs, deterministic):
            return E.IDLE, None

    home = {"seed": 0, "size": [6.0, 4.0], "walls": [], "furniture": [], "decor": [], "start": [1.0, 1.0], "nest": [5.0, 3.0]}
    log = split.fly(Still(), home)
    assert log["end"] == "stuck" and abs(log["left"] - math.dist(home["start"], home["nest"])) < 1e-9
    assert split.why({"landed": True, "hard": 1, "end": "landed"}) == "landed"
    assert split.why({"landed": False, "hard": 1, "end": "clock"}) == "hard hit"
    assert split.why({"landed": False, "hard": 0, "end": "stuck"}) == "stuck"
    assert split.why({"landed": False, "hard": 0, "end": "clock"}) == "clock"


def test_messy_sensor_knob_off_changes_nothing_and_on_stays_in_range(monkeypatch):
    env = place([4.0, 4.0], [], [1.0, 2.0], 0.3)
    clean = split.lidar(env.pos, env.heading, env.room, env.boxes, 36, 6.0) * 6.0
    assert np.array_equal(split.scan(env, 36, 6.0), clean)
    assert np.array_equal(env._feelers(), E.BlankRoomEnv._feelers(env))
    monkeypatch.setattr(split, "NOISE", 0.05)
    monkeypatch.setattr(split, "DROP", 0.2)
    messy = split.scan(env, 36, 6.0)
    assert not np.array_equal(messy, clean)
    assert (messy >= 0).all() and (messy <= 6.0).all()
    assert (messy == 6.0).any(), "a dropped ray reads its full range"
    feel = env._feelers()
    assert not np.array_equal(feel, E.BlankRoomEnv._feelers(env)) and (feel >= 0).all() and (feel <= 1).all()


class Ahead:
    observation_space = type("Space", (), {"shape": (E.LOOK["v2"] * 4,)})

    def predict(self, obs, deterministic):
        return E.FORWARD, None


def test_people_knob_off_flies_the_same_house(monkeypatch):
    assert split.house(2000, 10) == split.homes.make_home(2000, 10)
    monkeypatch.setattr(split, "PEOPLE", 4)
    crowded = split.house(2000, 10)
    assert len(crowded["people"]) == 4 and crowded["walls"] == split.homes.make_home(2000, 10)["walls"]


def test_people_round_her_are_boxes_she_feels_and_every_touch_is_counted():
    rects = [[2.0, 1.2, 2.3, 1.8], [0.7, 1.2, 1.0, 1.8], [1.2, 2.0, 1.8, 2.3], [1.2, 0.7, 1.8, 1.0]]
    crowd = [{"pose": "stand", "at": [(r[0] + r[2]) / 2, (r[1] + r[3]) / 2], "turn": 0.0, "lift": 0.0, "rect": r, "room": 0} for r in rects]
    home = {"seed": 0, "level": 0, "size": [3.0, 3.0], "walls": [], "rooms": [[0.0, 0.0, 3.0, 3.0]], "doors": [], "furniture": [], "decor": [],
            "start": [1.5, 1.5], "nest": [2.7, 2.7], "people": crowd}
    log = split.fly(Ahead(), home)
    assert not log["landed"]
    boxes = np.array(rects)
    assert min(E._gaps(boxes, np.array(s[:2])).min() for s in log["path"]) >= E.RADIUS - E.TOUCH - 1e-6, "she never flies into a person"
    assert log["touch"] > 0 and log["people"] == 4
    alone = split.fly(Ahead(), {**home, "people": [], "walls": rects})
    assert alone["touch"] == 0 and alone["people"] == 0, "the same boxes as walls are not people"


def test_a_trip_file_keeps_her_exact_path_her_people_and_the_printed_line(tmp_path, monkeypatch):
    monkeypatch.setattr(split, "PEOPLE", 4)
    home = split.house(2000, 10)
    log = split.fly(Still(), home)
    line = split.trip_line(2000, log)
    out = split.save(log, home, line, tmp_path)
    saved = json.loads(out.read_text())
    assert out.name == "L10_seed2000.json"
    assert saved["line"] == line and line.startswith("trip seed=2000 end=stuck") and " people=4 touch=0 person_hard=0" in line
    assert saved["people"] == home["people"] and saved["size"] == home["size"] and (saved["seed"], saved["level"]) == (2000, 10)
    assert len(saved["steps"]) == log["steps"] + 1 and saved["steps"][0][:2] == home["start"]


def test_without_people_the_trip_line_is_the_old_one():
    log = {"landed": True, "hard": 0, "slid": 2, "end": "landed", "steps": 5, "clock": 9, "left": 0.2, "people": 0, "touch": 0, "person_hard": 0}
    assert split.trip_line(7, log) == "trip seed=7 end=landed steps=5/9 hard=0 slid=2 left=0.20m"


class Still:
    observation_space = type("Space", (), {"shape": (E.LOOK["v2"] * 4,)})

    def predict(self, obs, deterministic):
        return E.IDLE, None


class Watcher(Still):
    def __init__(self):
        self.looks = []

    def predict(self, obs, deterministic):
        self.looks.append(obs[-E.LOOK["v2"]:].copy())
        return E.IDLE, None


def test_walkers_knob_off_flies_the_same_house(monkeypatch):
    assert split.house(2000, 9) == split.homes.make_home(2000, 9)
    monkeypatch.setattr(split, "WALKERS", 4)
    home = split.house(2000, 9)
    assert len(home["people"]) == 3 and all("route" in p for p in home["people"])
    assert home["walls"] == split.homes.make_home(2000, 9)["walls"]


def crossing():
    env = split.SafeEnv(n_boxes=0, held_out=True, senses="v2")
    env.reset(seed=0)
    ahead = np.array([math.cos(env.heading), math.sin(env.heading)])
    side = np.array([-ahead[1], ahead[0]])
    start = np.array([4.0, 4.0])
    route = [(start + 1.2 * ahead - 1.8 * side).tolist(), (start + 1.2 * ahead + 1.8 * side).tolist()]
    turn = split.people._facing(route[0], route[1])
    walker = {"pose": "stand", "at": route[0], "turn": turn, "lift": 0.0, "rect": split.people._box("stand", route[0], turn), "room": 0,
              "route": route, "stops": [0, 1], "waits": [0.0, 0.0], "speed": 1.0}
    return {"seed": 0, "level": 0, "size": [8.0, 8.0], "walls": [], "rooms": [[0.0, 0.0, 8.0, 8.0]], "doors": [], "furniture": [], "decor": [],
            "start": start.tolist(), "nest": (start - 2.0 * ahead).tolist(), "people": [walker]}


def test_walkers_stay_out_of_her_brains_feelers_even_when_one_crosses_right_in_front_of_her():
    home, eyes = crossing(), Watcher()
    log = split.fly(eyes, home)
    feel = slice(7, 7 + len(E.FEELER_ANGLES))
    room = np.array(home["size"])
    crossed = []
    for k, look in enumerate(eyes.looks):
        x, y, heading = log["path"][k][:3]
        empty = split.lidar(np.array([x, y]), heading, room, np.zeros((0, 4)), len(E.FEELER_ANGLES), E.FEELER_RANGE)
        assert np.allclose(look[feel], empty, atol=1e-6), f"step {k}: her brain never feels the walker"
        now = split.people._box("stand", log["walks"][k][0][:2], log["walks"][k][0][2])
        crossed.append(not np.allclose(empty, split.lidar(np.array([x, y]), heading, room, np.array([now]), len(E.FEELER_ANGLES), E.FEELER_RANGE)))
    assert any(crossed), "the walker crossed right in front of her, so feelers that saw people would have felt it"
    assert len({tuple(w[0]) for w in log["walks"]}) > 10, "the walker walked"


def test_her_speed_rule_still_slows_her_for_a_walker_her_brain_does_not_feel():
    env, alone = place([4.0, 4.0], [[1.6, 1.8, 1.9, 2.2]], [1.0, 2.0], 0.0), place([4.0, 4.0], [], [1.0, 2.0], 0.0)
    env.walkers = 1
    assert np.allclose(env._feelers(), alone._feelers()), "her brain does not feel the walker"
    assert env._room_ahead(np.array([0.3, 0.0])) < 0.5 < alone._room_ahead(np.array([0.3, 0.0])), "her speed rule still sees the walker ahead"


def test_flying_at_a_walker_she_stops_short_and_never_leans_on_them(monkeypatch):
    monkeypatch.setattr(split, "LIDAR_RAYS", 36)
    gaps = {}
    for walkers in (0, 1):
        env = place([4.0, 4.0], [[2.0, 1.8, 2.3, 2.4]], [1.0, 2.0], 0.0)
        env.walkers = walkers
        drive(env, [E.FORWARD] * 160)
        gaps[walkers] = env._clearance()
    assert gaps[0] < 0.01, "she still nudges up to a box"
    assert gaps[1] > 0.08, "she leaves a walker some room"


def test_a_walker_right_up_against_her_makes_her_drift_back(monkeypatch):
    monkeypatch.setattr(split, "LIDAR_RAYS", 36)
    env = place([4.0, 4.0], [[1.3, 1.8, 1.6, 2.4]], [1.0, 2.0], 0.0)
    env.walkers = 1
    drive(env, [E.IDLE] * 30)
    assert env._clearance() > 0.08


def test_a_trip_file_keeps_every_walkers_spot_at_every_step(tmp_path, monkeypatch):
    monkeypatch.setattr(split, "WALKERS", 4)
    home = split.house(2000, 9)
    log = split.fly(Still(), home)
    crowd = split.people.Crowd(home["people"], E.DT)
    replayed = [crowd.where()]
    for step in log["path"][:-1]:
        crowd.step(np.array(step[:2]))
        replayed.append(crowd.where())
    assert log["walks"] == replayed and len(log["walks"]) == log["steps"] + 1
    line = split.trip_line(2000, log)
    assert " people=3 " in line
    saved = json.loads(split.save(log, home, line, tmp_path).read_text())
    assert saved["walks"] == log["walks"] and saved["people"] == home["people"]


def test_her_map_is_told_which_lidar_rays_hit_a_person():
    env = split.SafeEnv(n_boxes=0, held_out=True, senses="v2")
    env.reset(seed=0)
    env.room, env.pos, env.heading = np.array([8.0, 8.0]), np.array([4.0, 4.0]), 0.0
    env.boxes = np.array([[6.0, 0.0, 6.2, 8.0], [5.0, 3.8, 5.3, 4.2]])
    rays = split.people_rays(env, 1)
    assert rays[0], "the ray straight ahead hits the person"
    assert rays.sum() < len(rays) / 2 and not rays[len(rays) // 2], "rays that hit a wall or the room's edge are not people"
    assert not split.people_rays(env, 0).any(), "with nobody in the house no ray is a person"
