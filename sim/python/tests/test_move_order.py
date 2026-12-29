import pathlib
import re
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "sim" / "runs" / "real_body"), str(ROOT / "sim" / "runs" / "power"), str(ROOT / "robot")]

import belfy_env as E
import brain
import power
import real_body

DOES = {"idle": (0, 0), "forward": (1, 0), "back": (-1, 0), "left": (0, 1), "right": (0, -1)}


def signs(ahead, turned):
    return tuple(int(np.sign(np.round(v, 9))) for v in (ahead, turned))


def test_every_list_of_moves_says_the_same_names_in_the_same_order():
    assert brain.MOVES == real_body.MOVES == power.SIM_MOVES == tuple(DOES)


def test_each_move_number_flies_her_the_way_its_name_says_in_the_sim():
    env = E.BlankRoomEnv()
    for seed in range(10000, 10300):
        rng = np.random.default_rng(seed)
        env.reset(seed=seed)
        move, heading = int(rng.integers(5)), rng.uniform(-np.pi, np.pi)
        env.pos, env.vel, env.heading = env.room / 2, np.zeros(2), heading
        env.step(move)
        ahead = env.vel @ [np.cos(heading), np.sin(heading)]
        assert signs(ahead, env.heading - heading) == DOES[brain.MOVES[move]], f"seed {seed}: move {move} from heading {heading:.3f} went {ahead:.3f} m/s ahead and turned {env.heading - heading:.3f}"


def test_each_move_number_flies_her_real_body_the_way_its_name_says():
    env = real_body.RealBodyEnv()
    for seed in range(10000, 10300):
        rng = np.random.default_rng(seed)
        env.reset(seed=seed)
        move, heading = int(rng.integers(5)), rng.uniform(-np.pi, np.pi)
        env.pos, env.vel, env.heading, env.boxes = env.room / 2, np.zeros(2), heading, np.zeros((0, 4))
        env._fly(env.firmware.tick(move, 4.0, 4.0, rng))
        ahead = env.vel @ [np.cos(heading), np.sin(heading)]
        assert signs(ahead, env.heading - heading) == DOES[real_body.MOVES[move]], f"seed {seed}: move {move} from heading {heading:.3f} went {ahead:.5f} m/s ahead and turned {env.heading - heading:.5f}"


def test_godot_turns_each_move_number_into_the_same_push_and_turn():
    line = re.search(r"^const MOVES := \[(.*)\]", (ROOT / "sim" / "godot" / "belfy_brain.gd").read_text(encoding="utf-8"), re.M)[1]
    pushes = [tuple(map(int, pair)) for pair in re.findall(r"Vector2\((-?\d+), (-?\d+)\)", line)]
    assert pushes == list(DOES.values())
