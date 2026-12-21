import json
import pathlib
import subprocess
import sys

import numpy as np
import pytest

from brain import Brain
from run import run

ROBOT = pathlib.Path(__file__).resolve().parent
GODOT = ROBOT.parent / "sim" / "godot"
BRAIN = GODOT / "brain" / "belfy_brain.json"
FIXTURE = json.loads((GODOT / "fixtures" / "obs_cases.json").read_text(encoding="utf-8"))


def test_the_robot_picks_the_fixture_move_for_every_case():
    brain = Brain(BRAIN)
    picks, scores = [], []
    for case in FIXTURE["cases"]:
        brain.reset()
        obs = brain.observe(case["obs"])
        picks.append(brain.pick(obs))
        scores.append(brain.scores(obs))
    assert picks == [c["action"] for c in FIXTURE["cases"]]
    assert np.allclose(scores, [c["scores"] for c in FIXTURE["cases"]], atol=1e-6)


def test_the_robot_keeps_her_last_looks_oldest_first_like_sb3(tmp_path):
    stack = FIXTURE["stack"]
    path = tmp_path / "brain.json"
    path.write_text(json.dumps(stack["brain"]), encoding="utf-8")
    brain = Brain(path)
    seen = [brain.observe(look).tolist() for look in stack["obs"]]
    assert np.allclose(seen, stack["inputs"], atol=2e-6)
    assert [brain.pick(obs) for obs in seen] == stack["picks"]


def test_the_robot_needs_only_numpy_and_plain_python():
    code = "import sys; before = set(sys.modules); import brain, run, reward; print(*sorted(set(sys.modules) - before))"
    loaded = subprocess.run([sys.executable, "-c", code], cwd=ROBOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.split()
    extra = {name.split(".")[0] for name in loaded} - set(sys.stdlib_module_names) - {"numpy", "brain", "run", "reward", "belfy_reward"}
    assert "numpy" in {name.split(".")[0] for name in loaded}
    assert not extra, f"a Pi has only numpy, so the robot can't load {sorted(extra)}"


def _fly(tmp_path, steps, reward=None):
    brain = Brain(BRAIN)
    looks = np.random.default_rng(0).uniform(-1, 1, (steps + 1, 21))
    feed = ((look, None) for look in looks)
    sent = []
    log = tmp_path / "flight.log"
    run(brain, lambda: next(feed), sent.append, log, steps=steps, reward=reward)
    return sent, [line.split("\t") for line in log.read_text(encoding="utf-8").splitlines()], looks


def test_the_loop_sends_each_move_and_logs_one_line_per_step(tmp_path):
    sent, lines, looks = _fly(tmp_path, 5)
    assert len(sent) - 1 == len(lines) == 5
    assert [int(line[1]) for line in lines] == sent[:-1]
    assert [line[0] for line in lines] == ["0", "1", "2", "3", "4"]
    assert {tuple(line[2:5]) for line in lines} == {("-", "-", "-")}, "with no reward table the reward, level and reason stay empty"
    assert np.allclose([[float(v) for v in line[5].split()] for line in lines], looks[:5], atol=1e-6), "each line keeps the look its move came from"


def test_she_goes_idle_when_the_flight_ends_or_a_sensor_breaks(tmp_path):
    sent, _, _ = _fly(tmp_path, 3)
    assert sent[-1] == 0
    brain, sent = Brain(BRAIN), []
    reads = iter([([0.5] * 21, None), ([0.5] * 21, None), ([float("nan")] * 21, None)])
    with pytest.raises(ValueError):
        run(brain, lambda: next(reads), sent.append, tmp_path / "broken.log")
    assert len(sent) == 3 and sent[-1] == 0, "a broken sensor stops the flight with her motors at idle"


def test_the_reward_slot_scores_each_step_from_before_move_and_after(tmp_path):
    calls = []

    def reward(before, move, after):
        calls.append((before, move, after))
        return 0.5, 1, "closer"

    sent, lines, _ = _fly(tmp_path, 3, reward)
    assert [move for _, move, _ in calls] == sent[:-1]
    assert all(np.array_equal(calls[i][2], calls[i + 1][0]) for i in range(2)), "one step's after is the next step's before"
    assert {tuple(line[2:5]) for line in lines} == {("0.5", "1", "closer")}


def test_a_second_flight_adds_to_the_log_and_keeps_the_first(tmp_path):
    _fly(tmp_path, 2)
    _, lines, _ = _fly(tmp_path, 3)
    assert [line[0] for line in lines] == ["0", "1", "0", "1", "2"]


def _first(brain, **change):
    return {**brain, "layers": [{**brain["layers"][0], **change}, *brain["layers"][1:]]}


BROKEN = {
    "wrong input count": lambda b: {**b, "inputs": 83},
    "no looks": lambda b: {**b, "n_stack": 0},
    "no layers": lambda b: {**b, "layers": []},
    "64 moves": lambda b: {**b, "layers": b["layers"][:-1]},
    "unknown act": lambda b: {**b, "layers": [*b["layers"][:-1], {**b["layers"][-1], "act": "relu"}]},
    "short bias": lambda b: _first(b, b=b["layers"][0]["b"][1:]),
    "ragged rows": lambda b: _first(b, w=[b["layers"][0]["w"][0][1:], *b["layers"][0]["w"][1:]]),
    "nan weight": lambda b: _first(b, w=[[float("nan")] * 84] * 64),
    "not a dict": lambda b: [b],
    "too big a number": lambda b: _first(b, b=[10**400] * 64),
}


@pytest.mark.parametrize("break_it", BROKEN.values(), ids=BROKEN)
def test_a_brain_that_does_not_fit_is_refused(tmp_path, break_it):
    path = tmp_path / "brain.json"
    path.write_text(json.dumps(break_it(json.loads(BRAIN.read_text(encoding="utf-8")))), encoding="utf-8")
    with pytest.raises(ValueError, match="export_brain.py"):
        Brain(path)


def test_a_look_of_the_wrong_size_or_with_a_broken_number_is_refused():
    brain = Brain(BRAIN)
    for look in ([0.0] * 20, [0.0] * 20 + [float("nan")]):
        with pytest.raises(ValueError):
            brain.observe(look)
