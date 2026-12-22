import numpy as np

import belfy_env as E
from brain import Brain
from reward import GENTLE, TICK, Felt, score
from run import run
from test_robot import BRAIN

SCRIPT = [
    Felt(2.0, 0.0, False, False),
    Felt(1.9, 0.1, False, False),
    Felt(1.9, 0.0, False, False),
    Felt(2.0, 0.05, False, False),
    Felt(2.0, 0.3, False, False),
    Felt(2.0, 0.0, True, False),
    Felt(1.95, 0.02, True, False),
    Felt(0.1, 0.05, False, True),
]


def test_every_level_shows_up_in_the_log_for_a_scripted_flight(tmp_path):
    looks = np.random.default_rng(0).uniform(-1, 1, (len(SCRIPT), 21))
    feed = iter(zip(looks, SCRIPT))
    log = tmp_path / "flight.log"
    run(Brain(BRAIN), lambda: next(feed), lambda move: None, log, steps=len(SCRIPT) - 1, reward=score)
    lines = [line.split("\t") for line in log.read_text(encoding="utf-8").splitlines()]
    assert [(int(line[3]), line[4]) for line in lines] == [
        (1, "closer"), (0, "idle"), (-1, "flying_away"), (0, "idle"), (-2, "hard_hit"), (-1, "pushing"), (2, "landed")]
    assert [float(line[2]) for line in lines] == [score(a, 0, b)[0] for a, b in zip(SCRIPT, SCRIPT[1:])]
    assert np.allclose([[float(v) for v in line[5].split()] for line in lines], looks[:-1], atol=1e-6)


def _felt(env, landed=False):
    return Felt(env._goal_distance(), float(np.linalg.norm(env.vel)), bool(env.bump), landed)


def test_the_robot_scores_a_step_just_like_the_sim():
    assert (TICK, GENTLE) == (E.DT, E.GENTLE_SPEED)
    rng = np.random.default_rng(1)
    same, levels = 0, set()
    for seed in range(8):
        env = E.BlankRoomEnv(n_boxes=3, path_progress=True)
        env.reset(seed=seed)
        if seed == 0:
            env.pos, env.vel = env.goal + 0.05, np.zeros(2)
        for _ in range(150):
            before = _felt(env)
            move = 0 if seed == 0 else int(rng.choice(5, p=[0.1, 0.6, 0.1, 0.1, 0.1]))
            _, sim_reward, landed, _, info = env.step(move)
            if info["wall_hit"] != bool(env.bump):
                continue
            assert score(before, move, _felt(env, landed)) == (sim_reward, info["level"], info["reason"])
            same, levels = same + 1, levels | {info["level"]}
            if landed:
                break
    assert same > 500 and levels == {-2, -1, 0, 1, 2}
