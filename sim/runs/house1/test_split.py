import sys, pathlib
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


def test_scoring_on_two_workers_gives_the_same_score_as_one(tmp_path):
    import os, re, subprocess
    from stable_baselines3 import PPO
    brain = str(tmp_path / "brain.zip")
    PPO("MlpPolicy", split.SafeEnv(n_boxes=0, senses="v2"), seed=0, device="cpu").save(brain)

    def score(workers):
        env = {**os.environ, "WORKERS": workers, "LEVELS": "0", "PLANNER": "map", "GOVERN": "ahead"}
        out = subprocess.run([sys.executable, split.__file__, brain, "4"], env=env, capture_output=True, text=True,
                             stdin=subprocess.DEVNULL, check=True).stdout.splitlines()
        return out[0], re.sub(r"\(\d+s\)$", "", out[1])

    one, two = score("1"), score("2")
    assert "workers=1" in one[0] and "workers=2" in two[0]
    assert one[1].startswith("level 0: ") and one[1] == two[1]
