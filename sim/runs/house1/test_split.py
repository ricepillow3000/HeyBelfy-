import math, sys, pathlib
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
        speed = float(np.linalg.norm(env.vel))
        env.step(a)
        top = max(top, speed)
        hard += env.bump and speed > E.GENTLE_SPEED
    return hard, top


def test_sliding_down_a_tight_hallway_stays_fast():
    env = place([8.0, 0.66], [], [0.5, 0.33], 0.0)
    drive(env, [E.FORWARD] * 60)
    assert np.linalg.norm(env.vel) > 0.25, "walls beside her are not in her way"


def test_nosing_into_a_wall_she_already_touches_she_still_slides_fast():
    env = place([8.0, 4.0], [], [0.5, E.RADIUS], np.radians(-10))
    drive(env, [E.FORWARD] * 60)
    assert np.linalg.norm(env.vel) > 0.25, "she cannot newly hit a wall she is already on"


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


def test_a_miss_says_why():
    class Still:
        observation_space = type("Space", (), {"shape": (E.LOOK["v2"],)})

        def predict(self, obs, deterministic):
            return E.IDLE, None

    home = {"seed": 0, "size": [6.0, 4.0], "walls": [], "furniture": [], "decor": [], "start": [1.0, 1.0], "nest": [5.0, 3.0]}
    log = split.fly(Still(), home)
    assert log["end"] == "stuck" and abs(log["left"] - math.dist(home["start"], home["nest"])) < 1e-9
    assert split.why({"landed": True, "hits": [0.3], "end": "landed"}) == "landed"
    assert split.why({"landed": False, "hits": [0.05, 0.3], "end": "clock"}) == "hard hit"
    assert split.why({"landed": False, "hits": [0.05], "end": "stuck"}) == "stuck"
    assert split.why({"landed": False, "hits": [], "end": "clock"}) == "clock"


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
