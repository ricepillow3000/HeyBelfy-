import pytest
from gymnasium.utils.env_checker import check_env

import visit_env as v

WAIT, COME = v.CHOICES.index("wait_and_watch"), v.CHOICES.index("come_over")


def test_each_situation_gets_its_level():
    assert v.level("sad_alone", "come_over", too_soon=False) == 2
    assert v.level("called_her", "come_over", too_soon=False) == 1
    assert v.level("busy", "stay_near", too_soon=False) == 0
    assert all(v.level(mood, "wait_and_watch", too_soon=False) == 0 for mood in v.MOODS)
    assert v.level("happy", "come_over", too_soon=False) == 1
    assert v.level("happy", "give_space", too_soon=False) == 0
    assert v.level("busy", "come_over", too_soon=False) == -2
    assert v.level("own_time", "come_over", too_soon=False) == -2


def test_coming_back_too_soon_is_the_only_way_she_gets_turned_away():
    assert all(v.level(mood, choice, too_soon=False) != -1 for mood in v.MOODS for choice in ("come_over", "stay_near"))
    assert v.level("happy", "come_over", too_soon=True) == -1
    assert v.level("sad_alone", "come_over", too_soon=True) == -1
    assert v.level("busy", "come_over", too_soon=True) == -2, "being too soon never makes bugging someone busy look better"


def test_every_level_is_one_of_five():
    levels = {v.level(mood, choice, soon) for mood in v.MOODS for choice in v.CHOICES for soon in (False, True)}
    assert levels == {-2, -1, 0, 1, 2}


def test_a_visit_costs_a_little_and_being_turned_away_restarts_the_wait():
    env = v.VisitEnv()
    obs, info = env.reset(seed=0)
    while info["mood"] != "sad_alone":
        obs, _, _, _, info = env.step(WAIT)
    obs, reward, _, _, _ = env.step(COME)
    assert 0 < v.VISIT_COST < 1
    assert reward == 2 - v.VISIT_COST
    assert v.BUCKETS[obs[1]] == "visited_last_look"
    obs, again, _, _, _ = env.step(COME)
    assert again <= -1 - v.VISIT_COST
    buckets = []
    for _ in range(v.GAP):
        obs, *_ = env.step(WAIT)
        buckets.append(v.BUCKETS[obs[1]])
    assert buckets == ["visited_2_looks_ago", "visited_3_looks_ago", "ready"]


@pytest.mark.parametrize(("noise", "unsure"), [(0.0, 0.0), (0.2, 0.1)])
def test_the_face_reader_is_wrong_at_the_set_rate(noise, unsure):
    env = v.VisitEnv(noise=noise, unsure=unsure)
    obs, info = env.reset(seed=1)
    wrong = not_sure = 0
    looks = 20000
    for _ in range(looks):
        label = v.LABELS[obs[0]]
        not_sure += label == "not_sure"
        wrong += label not in ("not_sure", info["mood"])
        obs, _, _, done, info = env.step(WAIT)
        if done:
            obs, info = env.reset()
    assert abs(wrong / looks - noise) < 0.01
    assert abs(not_sure / looks - unsure) < 0.01


def test_it_is_a_proper_gymnasium_env():
    check_env(v.VisitEnv(), skip_render_check=True)
