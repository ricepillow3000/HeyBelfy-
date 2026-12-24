import json
import math
import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import flock as F
import night
import school as S
import torch

X = S.cross_house

BODY_R, TICK = F.BODY_R, F.TICK


def toy(level=1, size=(4.1, 2.0), rooms=((0, 0, 2, 2), (2.1, 0, 4.1, 2)), doors=((2, 0.5, 2.1, 1.5),), walls=((2, 0, 2.1, 0.5), (2, 1.5, 2.1, 2))):
    return {"seed": 46_500, "level": level, "size": list(size), "rooms": rooms, "doors": doors, "walls": [list(w) for w in walls], "furniture": [], "decor": []}


@pytest.fixture(scope="module")
def place():
    return F.town(range(46_500, 46_503))


def put(crew, x, y, heading):
    crew.now[0, :] = 0
    crew.now[0, [0, 1, 4]] = x, y, heading
    crew.now[0, 14:18] = 3.9


def test_only_my_homes_are_built():
    for seed in (2000, 2199, 10_000, 46_499, 50_000, 60_399):
        with pytest.raises(SystemExit, match="isn't mine"):
            F.town([seed])


def test_a_flock_flies_like_the_simulator_everyone_uses():
    home = F.homes.make_home(46_500, 8)
    env = F.fast.FastEnv(homes=[{**home, "boxes": F.homes.boxes(home).tolist()}], shake=True, like_chip=True)
    env.reset(seed=46_500)
    crew = F.Flock(F.pack([home]), 1, 0, power=0.6)
    crew.begin([0], [0])
    crew.now[0], crew.looks[0], crew.draft[0] = env.now, env.obs, [*env.air_now, 0]
    crew.drawn[0] = *env.physics, *env.trouble, *env.chip
    crew.rng.bit_generator.state = env.np_random.bit_generator.state
    moves = np.random.default_rng(1).integers(0, 5, 100)
    for move in moves:
        crew.step(np.array([move]))
        for _ in range(F.HOLD):
            env.step(int(move))
    assert crew.now[0].tolist() == env.now.tolist()
    assert crew.looks[0].tolist() == env.obs.tolist()


def test_a_room_counts_once_and_only_with_her_whole_body_in_it():
    t = F.pack([toy()])
    crew = F.Flock(t, 1, 0, power=0.6)
    crew.begin([0], [0])
    crew.been[0], got = 1, []
    for x in (1.0, 2.05, 2.1 + BODY_R - 0.02, 2.05, 1.0, 2.1 + BODY_R + 0.02, 1.0, 3.0):
        put(crew, x, 1.0, 0.0)
        crew.step(np.array([0]))
        got.append(int(crew.news[0]))
    assert got == [0, 0, 0, 0, 0, 1, 0, 0]
    assert crew.over[0]


def test_the_hallway_pieces_of_a_big_home_are_one_room(place):
    assert place.n_rooms.tolist() == [2, 3, 4] * 3


def test_the_way_goes_through_the_door_and_not_through_the_wall():
    t = F.pack([toy(size=(4.1, 5.0), rooms=((0, 0, 2, 5), (2.1, 0, 4.1, 5)), walls=((2, 0, 2.1, 0.5), (2, 1.5, 2.1, 5)))])
    assert F.togo(t, 0, 1, 1.5, 1.0) == pytest.approx(0.6 + BODY_R, abs=0.12)
    assert F.togo(t, 0, 1, 1.5, 4.0) > math.hypot(0.5, 2.5) + BODY_R
    assert F.togo(t, 0, 0, 1.5, 4.0) == 0


def test_told_everything_she_knows_the_door_is_ahead_or_behind():
    crew = F.Flock(F.pack([toy()]), 1, 0, power=0.6)
    crew.begin([0], [0])
    crew.been[0] = 1
    for heading, side in ((0.0, 1), (math.pi, -1)):
        put(crew, 1.0, 1.0, heading)
        told = crew.told()[0]
        assert told[19] * side > 0.8
        assert told[41] == pytest.approx(1.05 * side, abs=0.01)
        assert told[43] * side == pytest.approx(1)


def test_a_narrow_door_is_as_narrow_as_i_ask_and_she_still_fits():
    for home in (toy(), toy(size=(2, 4.1), rooms=((0, 0, 2, 2), (0, 2.1, 2, 4.1)), doors=((0.5, 2, 1.5, 2.1),), walls=((0, 2, 0.5, 2.1), (1.5, 2, 2, 2.1)))):
        t = F.pack([F.narrow(home, 0.71)])
        assert max(t.doors[0, 0, 2] - t.doors[0, 0, 0], t.doors[0, 0, 3] - t.doors[0, 0, 1]) == pytest.approx(0.71)
        middle = (t.doors[0, 0, :2] + t.doors[0, 0, 2:]) / 2
        assert F.fast.fits(*middle, t.size[0], t.boxes[0], BODY_R)
        assert not F.fast.fits(*middle, t.size[0], t.boxes[0], 0.36)
        assert F.togo(t, 0, 1, 1.0, 1.0) < 4


def test_both_posts_of_a_narrowed_door_fill_the_wall():
    for seed in range(46_500, 46_510):
        for level in F.LEVELS:
            home = F.homes.make_home(seed, level)
            slim = F.narrow(home, 0.71)
            posts = slim["walls"][len(home["walls"]):]
            assert len(posts) == 2 * len(home["doors"])
            for k, old in enumerate(home["doors"]):
                wide, thick = max(old[2] - old[0], old[3] - old[1]), min(old[2] - old[0], old[3] - old[1])
                for post in posts[2 * k:2 * k + 2]:
                    assert sorted((post[2] - post[0], post[3] - post[1])) == pytest.approx(sorted((thick, (wide - 0.71) / 2)))
                assert posts[2 * k][:2] == old[:2] and posts[2 * k + 1][2:] == old[2:]


def test_everybody_flies_in_her_own_body():
    crew = F.Flock(F.pack([toy()] * 2), 2, 0, power=0.6, middle=True)
    crew.begin([0, 1], [0, 1])
    crew.now[:, :14], crew.now[:, 14:], crew.now[:, [0, 1, 4]] = 0, 3.9, (0.5, 1.0, 0.0)
    crew.drawn[1, 0] *= 2
    for _ in range(5):
        crew.step(np.ones(2, int))
    assert crew.now[1, 2] > 1.2 * crew.now[0, 2] > 0


def test_she_flaps_as_hard_as_i_ask_on_the_same_body():
    crews = [F.Flock(F.pack([toy()] * 40), 40, 0, power=power, middle=False) for power in (0.6, 1.0, None)]
    for crew in crews:
        crew.begin(range(40), range(40))
        for _ in range(3):
            crew.step(np.zeros(40, int))
        crew.now[:, [0, 1, 4]] = 1.0, 1.0, 0.0
        for _ in range(3):
            crew.step(np.ones(40, int))
    assert (crews[0].drawn == crews[1].drawn).all() and (crews[0].drawn == crews[2].drawn).all()
    assert (crews[0].knobs[:, 0] == 0.6).all() and (crews[1].knobs[:, 0] == 1).all()
    assert all(np.allclose(crew.now[:, 6], crew.knobs[:, 0]) for crew in crews)
    assert 0.6 < crews[2].knobs[:, 0].min() < 0.7 and 0.9 < crews[2].knobs[:, 0].max() < 1
    assert np.allclose(crews[2].told()[:, 46], (crews[2].knobs[:, 0] - 0.8) * 5)


def test_half_of_practice_flies_the_middle_body_and_scores_can_pick():
    t = F.pack([toy()] * 200)
    middle = [*F.NOMINAL, *F.fast.Trouble(), *F.chip(F.body.load())]
    share = []
    for pick in (True, False, None):
        crew = F.Flock(t, 200, 0, middle=pick)
        crew.begin(range(200), range(200))
        share.append((crew.drawn == middle).all(1).mean())
        assert pick or (np.ptp(crew.drawn[:, [0, 1, 2, 3, 12, 13, 15, 16, 17]], 0) > 0).all()
    assert share[:2] == [1, 0] and 0.4 < share[2] < 0.6


def test_never_moving_in_still_air_goes_nowhere(place):
    done = S.trips(place, S.Still(), "nose", 0.6, S.TRIPS["whole house"])
    assert done.rooms.sum() == 0 and done.hits.sum() == 0


def quiet(crew):
    """No noise and no missed readings, so two looks from one spot have to be the same."""
    crew.knobs[:, [F.fast.KNOBS.index("sensor_noise_m"), F.fast.KNOBS.index("sensor_dropout")]] = 0
    return crew


@pytest.mark.parametrize(("heading", "eye"), [(0.53, 0), (0.53 - math.radians(28), 1)])
@pytest.mark.parametrize(("sees", "wall", "says"), [(math.inf, 5.0, 4.0), (2.0, 4.0, 4.0), (math.inf, 4.0, None)])
def test_her_first_look_stops_where_the_next_one_does(heading, eye, sees, wall, says):
    home = toy(size=(wall + 2.1, 3), rooms=((0, 0, wall, 3), (wall + 0.1, 0, wall + 2.1, 3)), doors=((wall, 0.1, wall + 0.1, 1.1),), walls=((wall, 0, wall + 0.1, 0.1), (wall, 1.1, wall + 0.1, 3)))
    crew = quiet(F.Flock(F.pack([home]), 1, 0, "28", middle=True))
    crew.begin([0], [0])
    put(crew, 1.42, 0.56, heading)
    crew.drawn[0, 10] = sees
    F.first_look(crew.rng, crew.town, 0, crew.now[0], crew.drawn[0], crew.draft[0], crew.looks[0], crew.knobs[0])
    first = 4 * crew.looks[0, -10 + eye]
    crew.step(np.array([0]))
    assert first == 4 * crew.looks[0, eye]
    assert first == says if says else 2 < first < 3


@pytest.mark.parametrize("sees", [math.inf, 1.0])
def test_every_first_look_is_the_look_the_simulator_gives_from_there(place, monkeypatch, sees):
    crew, real = quiet(F.Flock(place, 900, 0, "28")), F.Flock.body_of
    monkeypatch.setattr(F.Flock, "body_of", lambda self, rng: [(power, (*drawn[:10], sees, *drawn[11:]), draft) for power, drawn, draft in [real(self, rng)]][0])
    crew.begin(range(900), [k % 9 for k in range(900)])
    first, read = crew.looks[:, -10:].copy(), crew.now[:, 14:18].copy()
    assert not crew.now[:, [2, 3, *range(5, 14)]].any()
    crew.step(np.zeros(900, int))
    assert not first[:, 2:9].any() and (first[:, :2] == 1).any() and (first[:, :2] < 0.25).any()
    assert first[:, [0, 1, 9]].tolist() == crew.looks[:, [0, 1, 9]].tolist()
    assert np.allclose(read, crew.now[:, 14:18])


def test_a_lesson_near_a_door_starts_near_it_and_facing_it(place):
    crew = F.Flock(place, 60, 0)
    crew.begin(range(60), [k % 9 for k in range(60)], near=2.0, facing=0.3, seconds=60)
    told = crew.told()
    assert (told[:, 14] * 4 <= 2.0).mean() > 0.95
    assert (np.abs(np.arctan2(told[:, 18], told[:, 17])) < 0.31).all()


def test_a_saved_brain_picks_the_same_moves_as_the_one_that_learned():
    torch.manual_seed(3)
    net, dice = S.Net(F.LOOKS), np.random.default_rng(0)
    torch.nn.init.normal_(net.will.weight, 0, 1)
    brain = S.Brain(json.loads(json.dumps(net.layers())))
    brain.reset(20)
    memory, moves = [torch.zeros(20, S.SIZE)] * 2, []
    for _ in range(30):
        seen = dice.uniform(-1, 1, (20, F.LOOKS)).astype(np.float32)
        with torch.no_grad():
            will, _, memory = net(torch.as_tensor(seen), torch.zeros(20, F.TOLD), memory)
        assert brain.pick(seen).tolist() == will.argmax(1).tolist()
        moves += will.argmax(1).tolist()
    assert len(set(moves)) == 5


def test_looking_back_over_a_whole_piece_says_the_same_as_move_by_move():
    torch.manual_seed(4)
    net, seen, told, fresh = S.Net(F.LOOKS), torch.rand(9, 5, F.LOOKS), torch.rand(9, 5, F.TOLD), (torch.rand(9, 5) < 0.3).float()
    start = [torch.rand(5, S.SIZE) for _ in range(2)]
    memory, one = start, []
    for t in range(9):
        will, worth, memory = net(seen[t], told[t], [m * (1 - fresh[t])[:, None] for m in memory])
        one.append((will, worth, memory[0]))
    for a, b in zip(net.look_back(seen, told, start, fresh), map(torch.stack, zip(*one))):
        assert torch.allclose(a, b, atol=1e-6)


def test_every_player_gets_the_same_trip_and_a_trip_repeats(place):
    trips = [S.trips(place, S.PLAYERS[name](), "nose", power=0.6, lesson=S.LESSONS[-1]._replace(seconds=30)) for name in ("random", "still", "random")]
    assert (trips[0].met == trips[1].met).all()
    assert trips[0].rooms.tolist() == trips[2].rooms.tolist()
    assert trips[0].ended.tolist() == trips[2].ended.tolist() != trips[1].ended.tolist()


def test_the_range_treats_the_three_homes_of_one_seed_as_one():
    a = np.array([1.0, 1, 1, 0, 0, 0])
    assert S.spread(a) == (0.5, pytest.approx(1.96 * 0.5))


def test_my_wall_pilot_flies_like_the_one_it_was_copied_from(tmp_path):
    plan, seed, wall = X.practice(43_500, 8), 43_500, S.Wall()
    theirs = X.fly_brain(X.start(plan, seed, "today", str(tmp_path)), seed, "wall", "today", 2, X.tuned("wall", "today"))
    env, mine = X.start(plan, seed, "today", str(tmp_path)), []
    obs = env.obs.copy()
    wall.reset(1)
    for _ in range(len(theirs) - 1):
        only_now = np.zeros((1, F.LOOKS), np.float32)
        only_now[0, -10:] = obs[-10:]
        obs, *_ = env.step(int(wall.pick(only_now)[0]))
        mine.append((*env.pos, env.heading))
    assert np.array(mine).tolist() == theirs[1:, :3].tolist()


def test_the_air_turns_slowly_all_the_way_around():
    crew = F.Flock(F.pack([toy()] * 200), 200, 0)
    crew.begin(range(200), range(200))
    began, turn = crew.draft[:, 1].copy(), crew.draft[:, 6]
    around = 2 * np.pi / np.abs(turn)
    assert 60 <= around.min() < 70 and 270 < around.max() <= 300 and 0.4 < (turn > 0).mean() < 0.6
    for _ in range(25):
        crew.step(np.zeros(200, int))
    assert np.allclose(crew.draft[:, 1] - began, turn * 25 * F.HOLD * TICK)


def test_downwind_means_the_air_blows_the_way_she_has_to_go():
    crew = F.Flock(F.pack([toy()] * 3), 3, 0)
    crew.begin(range(3), range(3))
    crew.been[:] = 1
    crew.now[:, [0, 1, 4]] = [[1, 1, 0], [1, 1, 2], [1, 1, -1]]
    crew.draft[:, 1] = 0, np.pi, np.pi / 2
    assert S.wind(crew) == "dus"


def test_practice_stops_after_so_many_tries_not_minutes(tmp_path, place):
    out, how = tmp_path / "nose_0.json", {**S.HOW, "flock": 8, "decisions": 4, "passes": 1, "parts": 1, "copy": 0.5}
    S.learn("nose", 0, 96, range(46_500, 46_501), (0.9,), how, out)
    saved = json.loads(out.read_text())
    assert saved["log"][-1][1] == 96 and saved["settings"]["tries"] == 96
    S.trips(place, S.Brain(saved["layers"]), "nose", 0.6, S.LESSONS[0]._replace(seconds=5))
    early = json.loads((tmp_path / "early" / "nose_0.json").read_text())
    assert early["layers"] != saved["layers"] and early["log"][-1][1] == 32


def test_guessing_where_things_are_teaches_her_memory_and_never_flies(tmp_path):
    how, off = {**S.HOW, "flock": 32, "decisions": 16, "passes": 2, "parts": 1, "lr": 3e-3}, {}
    for guess in (0.0, 1.0):
        out = tmp_path / f"{guess}.json"
        S.learn("nose", 0, 32 * 16 * 30, range(46_500, 46_501), (0.9,), {**how, "guess": guess}, out)
        saved = json.loads(out.read_text())
        off[guess] = saved["log"][-2][6]
        assert not [name for name in saved["layers"] if "guess" in name]
    assert off[1.0] < 0.7 * off[0.0]


class Counter:
    """Goes forward, and remembers how many moves it has made."""

    def reset(self, n):
        self.said = np.zeros((n, 1))

    def pick(self, seen):
        self.said = self.said + 1
        self.most = max(getattr(self, "most", 0), self.said.max())
        return np.ones(len(seen), int)


def test_a_brain_that_forgets_starts_its_memory_again_every_so_many_moves(place):
    who, lesson = Counter(), S.LESSONS[-1]._replace(seconds=60)
    S.trips(place, who, "nose", 0.6, lesson)
    assert who.most == 50
    who.most = 0
    S.trips(place, who, "nose", 0.6, lesson, forget=20)
    assert who.most == 20


def test_what_a_memory_knows_is_scored_one_thing_at_a_time(place):
    share = S.knows(place, Counter(), "nose", 0.6, S.LESSONS[-1]._replace(seconds=60))
    assert len(S.THINGS) == len(share) == F.TOLD
    known = dict(zip(S.THINGS, share))
    assert known["time left"] > 0.99 and known["way to go"] < 0.2


def test_knowing_homes_by_heart_isnt_knowing():
    class ByHeart(Counter):
        def pick(self, seen):
            self.said = np.eye(len(seen)) * 0.01
            return np.ones(len(seen), int)

    share = S.knows(F.town(range(46_500, 46_520)), ByHeart(), "nose", 0.6, S.LESSONS[-1]._replace(seconds=60))
    assert np.nanmax(np.abs(share)) < 0.01, dict(zip(S.THINGS, share.round(2)))


def test_a_hard_hit_costs_as_much_as_a_new_room_pays():
    crew = F.Flock(F.pack([toy()]), 1, 0, power=0.6)
    crew.begin([0], [0])
    crew.been[0] = 1
    put(crew, 1.0, 0.4, -np.pi / 2)
    crew.now[0, 2:4], before = (0, -0.12), F.togo(crew.town, 0, 1, 1.0, 0.4)
    crew.step(np.array([0]))
    assert crew.hits[0] == 1
    assert crew.pay[0] == pytest.approx(-1 + 0.2 * (before - F.togo(crew.town, 0, 1, *crew.now[0, :2])))


def test_only_the_wall_pilot_always_moves_like_the_wall_pilot(place):
    alike = {name: S.trips(place, S.PLAYERS[name](), "nose", 0.6, S.LESSONS[-1]._replace(seconds=120)).alike for name in ("wall", "forward", "still")}
    assert alike["wall"] == 1 and 0 < alike["forward"] < 0.9 and alike["still"] < 0.9


def test_the_half_table_finds_the_speed_where_half_get_out(tmp_path):
    rows = ["door,speed,air,kind,player,homes,hits,rooms", "0.9,0.04,0.05,whole house,told_0,1-2,0,000000", "0.9,0.06,0.05,whole house,told_0,1-2,0,111122", "0.9,0.04,0.05,whole house,told_1,1-2,0,000000", "0.9,0.06,0.05,whole house,told_1,1-2,0,110000",
            "0.9,0.04,0.1,whole house,told_0,1-2,0,000000", "0.9,0.04,0.1,whole house,random,1-2,0,222222"]
    saved = tmp_path / "a.csv"
    saved.write_text("\n".join(rows))
    assert S.half([saved]).splitlines()[2:] == ["| told | 5 | 5.5 | 5.0, over 6 | 4: 0%, 6: 67% |", "| told | 10 | over 4 | over 4 | 4: 0% |"]


def test_the_table_compares_trip_by_trip_and_shows_each_brain(tmp_path):
    rows = ["door,speed,air,kind,player,homes,hits,alike,wind,rooms", "0.9,0.04,0.05,whole house,random,1-2,0,0.2,dddsuu,000111", "0.9,0.04,0.05,whole house,forward,1-2,0,0.6,dddsuu,000222", "0.9,0.04,0.05,whole house,still,1-2,0,0,dddsuu,222222",
            "0.9,0.04,0.05,whole house,told_0,1-2,0,0.7,dddsuu,111222", "0.9,0.04,0.05,whole house,told_1,1-2,3,0.5,dddsuu,111000"]
    saved = tmp_path / "a.csv"
    saved.write_text("\n".join(rows))
    lines = S.table([saved]).splitlines()
    assert "| over random | over forward |" in lines[0]
    assert "| all 2 told | 12 | 75% +-49% | 100% | 50% | 1.00 +-0.00 | +0.50 +-0.98 | +0.00 +-1.96 | 3 | 60% |" in lines[-3]
    assert "| told_0 | 6 | 100% +-0% | 100% | 100% | 1.50 +-0.98 | +1.00 +-0.00 | +0.50 +-0.98 | 0 | 70% |" in lines[-2]
    assert "| told_1 | 6 | 50% +-98% | 100% | 0% | 0.50 +-0.98 | +0.00 +-1.96 | -0.50 +-2.94 | 3 | 50% |" in lines[-1]


def look(tmp_path, *kinds, hits=(0, 0)):
    """A made up score file: every run's rooms a trip in 4 homes of 3 levels, for the kind without guessing and the one with."""
    rows = ["door,power,air,kind,player,homes,hits,alike,wind,rooms"]
    for name, runs, hit in zip(("nose", "nose_guess"), kinds, hits):
        rows += [f"0.9,0.6,0.0,whole house,{name}_{k},1-4,{hit},0,{'dus' * 4},{digits * 3}" for k, digits in enumerate(runs)]
    saved = tmp_path / "a.csv"
    saved.write_text("\n".join(rows))
    return saved


def test_the_table_says_if_guessing_beat_not_guessing(tmp_path, capsys):
    def last(*kinds, **hits):
        S.main(["table", str(look(tmp_path, *kinds, **hits))])
        return capsys.readouterr().out.strip().splitlines()[-1]

    plain, better = ["0111", "1011", "1101"], ["2211", "1221", "2112"]
    assert last(plain, better) == "| 0.9 | 0.6 | 0.0 | whole house | 3 and 3 | +0.75 +-0.10 | +0.75 +-0.00 | 0 | 0 | with guessing |"
    assert last(better, plain).endswith("| -0.75 +-0.10 | -0.75 +-0.00 | 0 | 0 | without guessing |")
    assert last(plain, plain).endswith("| not proven |")
    assert last(["1111", "1111"], ["1111", "3333"]).endswith("| +1.00 +-0.00 | +1.00 +-4.30 | 0 | 0 | not proven |")
    assert last(["1111"] * 3, ["1111", "2222", "3333"]).endswith("| +1.00 +-0.00 | +1.00 +-1.61 | 0 | 0 | not proven |")
    assert last(["1111"] * 2, ["5000"] * 2).endswith("| +0.25 +-0.82 | +0.25 +-0.00 | 0 | 0 | not proven |")
    assert last(plain[:1], better[:1]).endswith("| only 1 run each | 0 | 0 | not proven |")
    assert last(plain, better, hits=(0, 1)).endswith("| 100 | 0 | without guessing, the other hits too much |")
    assert last(better, plain, hits=(1, 0)).endswith("| 0 | 100 | with guessing, the other hits too much |")
    assert last(plain, better, hits=(1, 1)).endswith("| 100 | 100 | nobody, both hit too much |")


def test_a_brain_that_isnt_right_wont_load(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "idle", lambda: None)
    out, how = tmp_path / "nose_0.json", {**S.HOW, "flock": 8, "decisions": 4, "passes": 1, "parts": 1}
    S.learn("nose", 0, 32, range(46_500, 46_501), (0.9,), how, out)
    good = out.read_text()
    assert S.load(out)["layers"] == json.loads(good)["layers"]

    def broken(change):
        saved = json.loads(good)
        out.write_text(change(saved) or json.dumps(saved))
        with pytest.raises(SystemExit) as stop:
            S.load(out)
        return str(stop.value)

    assert "can't be read" in broken(lambda saved: good[:len(good) // 2])
    assert "can't be read" in broken(lambda saved: " ")
    assert "isn't a real number" in broken(lambda saved: saved["layers"]["cell.weight_hh"][3].__setitem__(5, float("nan")))
    assert "will.bias is the wrong size" in broken(lambda saved: saved["layers"].update({"will.bias": saved["layers"]["will.bias"][:1]}))
    assert "cell.weight_hh is the wrong size" in broken(lambda saved: saved["layers"].update({"cell.weight_hh": np.transpose(saved["layers"]["cell.weight_hh"]).tolist()}))
    assert "cell.bias_hh is the wrong size" in broken(lambda saved: saved["layers"].pop("cell.bias_hh") and None)
    assert "eye.weight is the wrong size" in broken(lambda saved: saved["settings"].update(senses="told"))
    assert "smell" in broken(lambda saved: saved["settings"].update(senses="smell"))
    assert "only know told, nose, both" in broken(lambda saved: saved["settings"].update(senses=["nose"]))
    assert "can't be read" in broken(lambda saved: saved.update(layers=[1.0]))
    assert "changed after it was saved" in broken(lambda saved: saved["settings"].update(senses="both"))
    assert "changed after it was saved" in broken(lambda saved: saved["layers"]["will.bias"].__setitem__(0, 0.5))
    monkeypatch.setattr(S, "trips", lambda *_, **__: pytest.fail("she flew before every brain was checked"))
    for order in (["score", str(tmp_path / "x.csv"), "still", str(out)], ["picks", str(out)], ["knows", str(out)]):
        with pytest.raises(SystemExit, match="changed after it was saved"):
            S.main([*order, "--homes", "46500-46500"])


def test_a_run_that_dies_says_so_and_the_next_pair_still_goes(tmp_path, monkeypatch):
    fake = [sys.executable, "-c", "import sys; print('hello', *sys.argv[1:]); sys.exit(int(sys.argv[1]))"]
    monkeypatch.setattr(night, "changed", lambda start: False)
    monkeypatch.setattr(night, "IDLE", 0)
    pairs = [[("bad", ["3"]), ("good", ["0"])], [("later", ["0"])]]
    night.practise(pairs, fake, tmp_path / "logs", tmp_path)
    said = {name: (tmp_path / "logs" / f"{name}.log").read_text() for name in ("bad", "good", "later")}
    assert "hello 3" in said["bad"] and "bad DIED with exit code 3" in said["bad"]
    assert "good finished" in said["good"] and "later finished" in said["later"]
    monkeypatch.setattr(night, "changed", lambda start: True)
    night.practise([[("changed", ["0"])]], fake, tmp_path / "logs", tmp_path)
    assert "didn't start" in (tmp_path / "logs" / "changed.log").read_text()
    (tmp_path / "saved.json").write_text('{"settings": {"code": "a"}}')
    night.practise([[("saved", ["0"])]], fake, tmp_path / "logs", tmp_path)
    assert "already saved" in (tmp_path / "logs" / "saved.log").read_text()


def test_a_run_notices_that_the_code_changed(tmp_path, monkeypatch):
    monkeypatch.setattr(night, "HERE", tmp_path)
    runs = tmp_path / "sim" / "runs"
    code, body, nose, numbers = tmp_path / "a.py", runs / "real_body" / "body.json", runs / "sim_to_real" / "sensor.py", runs / "sim_to_real" / "knobs.json"
    for file in (code, body, nose, numbers):
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("1")
    night.git("init")
    night.git("add", ".")
    start = night.git("write-tree").stdout.strip()
    assert start and not night.changed(start)
    for file in (code, body, nose, numbers):
        file.write_text("22")
        assert night.changed(start), file.name
        file.write_text("1")
        assert not night.changed(start)


def test_a_run_notices_code_that_was_never_committed(tmp_path, monkeypatch):
    """git ignores sim/runs, so a new sensor.py there is easy to forget."""
    monkeypatch.setattr(night, "HERE", tmp_path)
    (tmp_path / ".gitignore").write_text("sim/runs/")
    night.git("init")
    night.git("add", ".")
    start = night.git("write-tree").stdout.strip()
    assert start and not night.changed(start)
    loose = tmp_path / "sim" / "runs" / "sim_to_real" / "sensor.py"
    loose.parent.mkdir(parents=True)
    loose.write_text("1")
    assert night.changed(start)


def test_no_saved_machine_code_can_keep_an_old_nose():
    """numba doesn't notice when a function in another file changes, so a saved copy here would go on flying the old fast.py."""
    assert [name for name, made in vars(F).items() if hasattr(made, "stats") and made.stats.cache_path] == []


def test_going_on_after_a_stop_needs_the_code_the_first_brain_practised_with(tmp_path, monkeypatch):
    monkeypatch.setattr(night, "HERE", tmp_path)
    monkeypatch.setattr(night, "IDLE", 0)
    fake, code, saved, logs = [sys.executable, "-c", "print('hello')"], tmp_path / "a.py", tmp_path / "saved", tmp_path / "logs"
    saved.mkdir()
    night.git("init")

    def commit(words):
        code.write_text(words)
        night.git("add", "a.py")
        assert night.git("-c", "user.name=a", "-c", "user.email=a@a", "commit", "-m", "a").returncode == 0
        return night.git("rev-parse", "HEAD").stdout.strip()

    first = commit("1")
    (saved / "one.json").write_text(json.dumps({"settings": {"code": f"{first}-dirty"}}))
    night.practise([[("two", [])]], fake, logs, saved)
    assert "two finished" in (logs / "two.log").read_text()
    commit("22")
    night.practise([[("three", [])]], fake, logs, saved)
    assert f"three didn't start, because the code isn't the same as in {first[:7]}" in (logs / "three.log").read_text()


def test_the_ten_runs_go_by_turns_and_nothing_is_scored_before_all_are_done(tmp_path):
    assert [name for pair in night.PAIRS for name, _ in pair] == [f"nose{kind}_{k}" for k in range(5) for kind in ("_guess", "")]
    assert all(args[-2:] == ["--homes", "46500-47099"] and ("--guess" in args) == ("guess" in name) for pair in night.PAIRS for name, args in pair)
    for pair in night.PAIRS[:4]:
        for name, _ in pair:
            (tmp_path / f"{name}.json").write_text("{}")
    with pytest.raises(SystemExit, match="4 of 5 pairs"):
        night.score(tmp_path)


def spots_she_fits(t, h, n, rng):
    """Drawn places her body fits, most of them around the doorways, where the squares are tight."""
    boxes, got = t.boxes[h, :t.n_boxes[h]], []
    while len(got) < n:
        door = t.doors[h, rng.integers(len(t.doors[h]))]
        x, y = rng.uniform(0, t.size[h]) if rng.random() < 0.3 or door[2] == 0 else rng.uniform(door[:2] - 0.5, door[2:] + 0.5)
        if F.fast.fits(x, y, t.size[h], boxes, BODY_R):
            got.append((x, y))
    return got


def test_every_spot_she_fits_in_knows_the_way():
    for t in (F.pack([toy()]), F.town(range(46_500, 46_503), doors=F.DOORS)):
        rng = np.random.default_rng(0)
        for h in range(len(t.size)):
            for x, y in [(1.7533, 1.2533)] * (len(t.size) == 1) + spots_she_fits(t, h, 3000, rng):
                far = [F.togo(t, h, k, x, y) for k in range(t.n_rooms[h])]
                assert max(far) < 60, (h, x, y, far)


def test_a_small_move_pays_no_more_than_its_length_allows(place):
    rng = np.random.default_rng(1)
    for h in range(len(place.size)):
        boxes = place.boxes[h, :place.n_boxes[h]]
        for x, y in spots_she_fits(place, h, 2000, rng):
            a, b = x + rng.uniform(-0.1, 0.1), y + rng.uniform(-0.1, 0.1)
            if all(F.fast.fits(x + (a - x) * s, y + (b - y) * s, place.size[h], boxes, BODY_R) for s in np.linspace(0, 1, 50)):
                squares = abs(int(a / F.CELL) - int(x / F.CELL)) + abs(int(b / F.CELL) - int(y / F.CELL))
                for k in range(place.n_rooms[h]):
                    assert abs(F.togo(place, h, k, x, y) - F.togo(place, h, k, a, b)) <= squares * 3.4 * F.CELL + 0.002


@pytest.mark.parametrize("shift", np.arange(0, 0.05, 0.01))
def test_a_door_too_narrow_for_her_stays_shut(shift):
    def far(width):
        a, b = 1 + shift - width / 2, 1 + shift + width / 2
        t = F.pack([toy(doors=((2, a, 2.1, b),), walls=((2, 0, 2.1, a), (2, b, 2.1, 2)))])
        return F.togo(t, 0, 1, 1.0, 1.0)
    assert far(2 * BODY_R + 0.01) < 60
    assert far(2 * BODY_R - 0.01) > 60


def test_her_moves_are_counted_until_her_trip_is_over(place):
    class Turns(Counter):
        def pick(self, seen):
            return super().pick(seen) + 2 * (self.said[0] % 5 == 0)

    done = S.trips(place, Turns(), "nose", 1.0, S.LESSONS[1])
    flown, seen_all = done.picks.sum(1), done.rooms == place.n_rooms - 1
    assert seen_all.any() and not seen_all.all()
    assert (flown[~seen_all] == 150).all() and (flown[seen_all] < 150).all()
    assert (done.picks[~seen_all] == [0, 120, 0, 30, 0]).all()
