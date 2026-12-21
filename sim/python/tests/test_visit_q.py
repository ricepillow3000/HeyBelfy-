import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

import visit_env as v
import visit_q as q

FEWEST_VISITS, MOST_VISITS = 0.05, 0.25
TIE_SLACK, PICKS = 0.03, 4000
END_REWARD = {0: 0.6, 4: 1.0}
CHAIN, SLIP, LIMIT, CHAIN_DISCOUNT, CHAIN_EPISODES = 5, 0.2, 2, 0.7, 20000
Q_SLACK = 0.05
FLAT_SHARE = 0.1
ARM_WINDOW, ARM_SLACK = 400, 0.06

GOOD = {"labels": list(q.LABELS), "buckets": list(q.BUCKETS), "choices": list(q.CHOICES), "q": np.zeros(q.SHAPE).tolist()}


def first_cell_is(value):
    cells = np.zeros(q.SHAPE).tolist()
    cells[0][0][0] = value
    return json.dumps({**GOOD, "q": cells})


BROKEN = {
    "not json": "not json",
    "a list": "[]",
    "missing q": json.dumps({key: GOOD[key] for key in ("labels", "buckets", "choices")}),
    "old labels": json.dumps({**GOOD, "labels": list(q.LABELS[:-1])}),
    "choices swapped": json.dumps({**GOOD, "choices": list(reversed(q.CHOICES))}),
    "wrong shape": json.dumps({**GOOD, "q": [[0.0]]}),
    "ragged": json.dumps({**GOOD, "q": [[[0.0] * 4, [0.0] * 3]] * 6}),
    "a word": first_cell_is("x"),
    "a dict": first_cell_is({}),
    "infinite": first_cell_is(float("inf")),
    "not a number": first_cell_is(float("nan")),
    "yes or no": first_cell_is(True),
    "a number in quotes": first_cell_is("1.5"),
    "too big for a float": first_cell_is(10**400),
}


@pytest.fixture(scope="module")
def trained():
    table = q.new_table()
    curve = q.train(table, v.VisitEnv())
    return table, curve


@pytest.fixture
def brain(trained):
    return trained[0]


def every_choice(table):
    rng = np.random.default_rng(0)
    return {(label, bucket): q.choice(table, label, bucket, rng) for label in q.LABELS for bucket in q.BUCKETS}


def test_the_update_is_the_q_learning_rule():
    table = q.new_table()
    here, there = (0, 1), (3, 1)
    table[there] = [1.0, 3.0, 2.0, 0.0]
    table[(*here, 2)] = 0.5
    q.learn(table, here, 2, reward=1.0, next_obs=there, ended=False, rate=0.1, discount=0.5)
    assert table[(*here, 2)] == pytest.approx(0.5 + 0.1 * (1.0 + 0.5 * 3.0 - 0.5))
    table[(*here, 2)] = 0.5
    q.learn(table, here, 2, reward=1.0, next_obs=there, ended=True, rate=0.1, discount=0.5)
    assert table[(*here, 2)] == pytest.approx(0.5 + 0.1 * (1.0 - 0.5)), "a real end has no future to add"
    others = table.copy()
    others[(*here, 2)] = 0.0
    assert np.count_nonzero(others) == 3, "only the one cell moves"


def test_she_stays_curious_one_time_in_ten():
    assert q.EPSILON_FLOOR == 0.1


@pytest.mark.parametrize(("start", "floor"), [(q.EPSILON_START, q.EPSILON_FLOOR), (q.RATE_START, q.RATE_FLOOR)])
def test_exploring_and_learning_start_high_and_settle_at_their_floor(start, floor):
    values = [q.faded(start, floor, episode) for episode in range(q.EPISODES)]
    assert values[0] == start
    assert all(later <= earlier for earlier, later in zip(values, values[1:]))
    assert values[-1] == min(values) == floor


def test_ties_are_broken_at_random_not_always_the_first_choice():
    rng = np.random.default_rng(3)
    picks = [q.pick(q.new_table(), (0, 1), rng, epsilon=0.0) for _ in range(PICKS)]
    shares = np.bincount(picks, minlength=len(q.CHOICES)) / PICKS
    assert np.all(np.abs(shares - 1 / len(q.CHOICES)) < TIE_SLACK), shares


def test_curious_picks_never_come_over_to_busy_people_or_their_own_time():
    rng = np.random.default_rng(6)
    for label in q.LABELS:
        obs = (q.LABELS.index(label), q.BUCKETS.index("ready"))
        tried = {q.CHOICES[q.pick(q.new_table(), obs, rng, epsilon=1.0)] for _ in range(PICKS)}
        assert tried == set(q.CHOICES) - ({"come_over"} if label in ("busy", "own_time") else set()), label


def test_with_no_exploring_she_always_takes_the_best_choice():
    table = q.new_table()
    table[0, 1, 2] = 1.0
    rng = np.random.default_rng(4)
    assert {q.pick(table, (0, 1), rng, epsilon=0.0) for _ in range(PICKS)} == {2}


def test_the_same_seed_learns_the_same_table():
    first, second = q.new_table(), q.new_table()
    q.train(first, v.VisitEnv(), episodes=50, seed=7)
    q.train(second, v.VisitEnv(), episodes=50, seed=7)
    assert np.array_equal(first, second)


class Arms:
    def __init__(self, pays):
        self.pays = pays

    def reset(self, seed=None):
        if seed is not None:
            self.rng = np.random.default_rng(seed)
        return (0,), {}

    def step(self, action):
        return (0,), self.pays[action], True, False, {}


def test_training_learns_fast_at_first_then_slows_to_the_floor():
    table = np.zeros((1, 1))
    q.train(table, Arms((1.0,)), episodes=3, safe=lambda obs: (0,))
    expected = 1 - np.prod([1 - q.faded(q.RATE_START, q.RATE_FLOOR, episode) for episode in range(3)])
    assert table[0, 0] == pytest.approx(expected)


def test_training_explores_less_and_less_down_to_the_floor():
    curve = np.array(q.train(np.zeros((1, 2)), Arms((1.0, 0.0)), safe=lambda obs: (0, 1)))
    expected = np.array([1 - q.faded(q.EPSILON_START, q.EPSILON_FLOOR, episode) / 2 for episode in range(q.EPISODES)])
    for window in (slice(0, ARM_WINDOW), slice(-ARM_WINDOW, None)):
        assert abs(curve[window].mean() - expected[window].mean()) < ARM_SLACK, window


def chain_moves(state, action):
    step = 1 if action else -1
    return ((1 - SLIP, state + step), (SLIP, state - step))


class Chain:
    def reset(self, seed=None):
        if seed is not None:
            self.rng = np.random.default_rng(seed)
        self.state, self.steps = int(self.rng.integers(1, CHAIN - 1)), 0
        return (self.state,), {}

    def step(self, action):
        (_, ahead), (_, behind) = chain_moves(self.state, action)
        self.state = behind if self.rng.random() < SLIP else ahead
        self.steps += 1
        return (self.state,), END_REWARD.get(self.state, 0.0), self.state in END_REWARD, self.steps >= LIMIT, {}


def exact_chain_q():
    truth = np.zeros((CHAIN, 2))
    for _ in range(1000):
        worth = truth.max(axis=1)
        truth = np.array([[0.0 if state in END_REWARD else
                           sum(odds * (END_REWARD.get(nxt, 0.0) + (0.0 if nxt in END_REWARD else CHAIN_DISCOUNT * worth[nxt]))
                               for odds, nxt in chain_moves(state, action))
                           for action in (0, 1)] for state in range(CHAIN)])
    return truth


def test_on_a_tiny_world_solved_exactly_she_learns_the_true_values_and_best_moves():
    truth = exact_chain_q()
    middle = slice(1, CHAIN - 1)
    assert set(truth[middle].argmax(axis=1)) == {0, 1}, "the exact answer mixes left and right, so the check has teeth"
    table = np.zeros((CHAIN, 2))
    q.train(table, Chain(), episodes=CHAIN_EPISODES, discount=CHAIN_DISCOUNT, safe=lambda obs: (0, 1))
    assert list(table[middle].argmax(axis=1)) == list(truth[middle].argmax(axis=1))
    assert np.abs(table[middle] - truth[middle]).max() < Q_SLACK, (table[middle], truth[middle])


def test_her_reward_goes_up_while_learning_then_levels_off(trained):
    tenths = np.array(trained[1]).reshape(10, -1).mean(axis=1)
    rise = tenths[-1] - tenths[0]
    assert rise > 0, tenths
    assert abs(tenths[-1] - tenths[-2]) < FLAT_SHARE * rise, tenths


def test_a_brand_new_brain_has_no_favorite():
    rng = np.random.default_rng(5)
    assert {q.choice(q.new_table(), "sad_alone", "ready", rng) for _ in range(PICKS)} == set(q.CHOICES)


def test_she_comes_over_to_someone_sad_and_alone(brain):
    assert every_choice(brain)["sad_alone", "ready"] == "come_over"


def test_she_comes_when_called(brain):
    assert every_choice(brain)["called_her", "ready"] == "come_over"


def test_she_says_hi_to_happy_people(brain):
    assert every_choice(brain)["happy", "ready"] == "come_over"


def test_she_waits_before_trying_again(brain):
    choices = every_choice(brain)
    for bucket in q.BUCKETS[:-1]:
        assert choices["sad_alone", bucket] != "come_over", bucket


def test_she_gives_busy_people_and_their_own_time_space(brain):
    choices = every_choice(brain)
    for label in ("busy", "own_time"):
        for bucket in q.BUCKETS:
            assert choices[label, bucket] == "give_space", (label, bucket)


def test_she_is_there_for_the_little_things_not_all_the_time(brain):
    assert q.TRAIN_SEED != v.EVAL_SEED, "she is graded on moments she never trained on"
    assert FEWEST_VISITS < v.evaluate(brain)["visits"] < MOST_VISITS


def test_grading_never_explores():
    table = q.new_table()
    table[..., q.CHOICES.index("give_space")] = 1.0
    assert v.evaluate(table)["visits"] == 0.0


def test_save_then_load_gives_the_same_choices(brain, tmp_path):
    path = tmp_path / "visit_q.json"
    q.save(brain, path)
    again = q.load(path)
    assert every_choice(again) == every_choice(brain)
    assert np.array_equal(again, brain)
    assert set(json.loads(path.read_text(encoding="utf-8"))) == {"labels", "buckets", "choices", "q"}


def test_saving_over_an_old_table_replaces_it(brain, tmp_path):
    path = tmp_path / "visit_q.json"
    q.save(q.new_table(), path)
    q.save(brain, path)
    assert np.array_equal(q.load(path), brain)
    assert [p.name for p in tmp_path.iterdir()] == ["visit_q.json"]


@pytest.mark.parametrize("name", BROKEN)
def test_a_broken_or_mismatched_table_is_refused(tmp_path, name):
    path = tmp_path / "visit_q.json"
    path.write_text(BROKEN[name], encoding="utf-8")
    with pytest.raises(ValueError):
        q.load(path)


def test_the_good_table_in_these_checks_loads(tmp_path):
    path = tmp_path / "visit_q.json"
    path.write_text(json.dumps(GOOD), encoding="utf-8")
    assert np.array_equal(q.load(path), q.new_table())


def test_a_table_saved_with_a_windows_bom_still_loads(tmp_path):
    path = tmp_path / "visit_q.json"
    path.write_text("\ufeff" + json.dumps(GOOD), encoding="utf-8")
    assert np.array_equal(q.load(path), q.new_table())


def test_saving_the_wrong_shape_is_refused_and_keeps_the_old_table(brain, tmp_path):
    path = tmp_path / "visit_q.json"
    q.save(brain, path)
    with pytest.raises(ValueError):
        q.save(np.zeros((3, 3)), path)
    assert np.array_equal(q.load(path), brain)


def test_the_brain_needs_only_numpy_so_it_runs_on_a_pi(tmp_path):
    table = str(tmp_path / "pi.json")
    script = (f"import sys; sys.modules['gymnasium'] = None; import numpy as np, visit_q as q; t = q.new_table(); "
              f"t[0, -1, -1] = 1.0; q.save(t, {table!r}); print(q.choice(q.load({table!r}), 'sad_alone', 'ready', np.random.default_rng()))")
    run = subprocess.run([sys.executable, "-c", script], cwd=Path(q.__file__).parent, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert run.returncode == 0, run.stderr
    assert run.stdout.strip() == "come_over"
