"""The scoreboard flies a brain on every level of validation rooms only and reports one row per level."""
import dataclasses
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

import belfy_env
import homes
import lessons
import scoreboard
from belfy_env import IDLE

ROWS = [{"level": level, "home": 50.0, "bumps": 1.0, "steps": 1.0, "trips": 2} for level in range(homes.LEVELS + 1)]
SIZES = ([6, 4], [4, 5], [8, 3])
HEADER = "level  home%  bumps  steps  trips\n"


def fake_trip(level, seed, act=0):
    k = (seed - 2000) % 3
    return {"reached": (k + level + act) % 4 != 1, "hits": level + act + (1, 7, 3)[k], "steps": (100, 40, 70)[k] + 10 * level, "home": {"size": SIZES[k]}}


def expected(level, seeds, act=0):
    trips = [fake_trip(level, s, act) for s in seeds]
    n = len(trips)
    scales = [belfy_env.room_scale(np.array(t["home"]["size"])) for t in trips]
    return {
        "level": level,
        "home": 100 * (sum(t["reached"] for t in trips) / n),
        "bumps": sum(t["hits"] for t in trips) / n,
        "steps": sum(t["steps"] / scale for t, scale in zip(trips, scales)) / n,
        "trips": n,
    }


def table(seeds, act):
    rows = [expected(level, seeds, act) for level in range(homes.LEVELS + 1)]
    return HEADER + "".join(f"{r['level']:5d}  {r['home']:5.1f}  {r['bumps']:5.2f}  {r['steps']:5.0f}  {r['trips']:5d}\n" for r in rows)


@pytest.fixture
def flown(monkeypatch):
    calls = []

    def fly(pick, level, seed, stack):
        calls.append((pick, level, seed, stack))
        return fake_trip(level, seed)

    monkeypatch.setattr(scoreboard.snapshot, "fly", fly)
    return calls


@pytest.mark.parametrize("seeds", [[2000, 1000], [1000, 2000], [2000, 2200], [2000, 1000, 2001], [1999, 2000], [2199, 2200]])
def test_the_scoreboard_never_flies_exam_rooms(flown, seeds):
    with pytest.raises(ValueError, match="2000 to 2199"):
        scoreboard.score(lambda obs: IDLE, 1, seeds)
    assert flown == []


def test_one_row_per_level_with_every_trip():
    rows = scoreboard.score(lambda obs: IDLE, 1, [2000, 2001])
    assert [r["level"] for r in rows] == list(range(homes.LEVELS + 1))
    assert all(r["trips"] == 2 and r["home"] == 0.0 and r["bumps"] == 0 for r in rows)


def test_each_row_flies_its_own_level_with_the_given_brain_and_stack(flown):
    pick = lambda obs: IDLE
    scoreboard.score(pick, 3, [2000, 2001, 2002])
    assert flown == [(pick, level, seed, 3) for level in range(homes.LEVELS + 1) for seed in (2000, 2001, 2002)]


@pytest.mark.parametrize("seeds", [[2000], [2000, 2001], [2000, 2001, 2002], [2005, 2006, 2007, 2008]])
def test_every_row_averages_every_trip_of_its_own_level(flown, seeds):
    rows = scoreboard.score(lambda obs: IDLE, 3, seeds)
    assert rows == [pytest.approx(expected(level, seeds)) for level in range(homes.LEVELS + 1)]


def test_three_trips_that_get_home_yes_no_yes_are_two_thirds_home(flown):
    row = scoreboard.score(lambda obs: IDLE, 3, [2000, 2001, 2002])[0]
    assert [fake_trip(0, s)["reached"] for s in (2000, 2001, 2002)] == [True, False, True]
    assert (row["home"], row["bumps"], row["trips"]) == (pytest.approx(200 / 3), pytest.approx(11 / 3), 3)


def test_steps_are_scaled_per_room(flown):
    row = scoreboard.score(lambda obs: IDLE, 3, [2000, 2001])[0]
    big, small = belfy_env.room_scale(np.array([6, 4])), belfy_env.room_scale(np.array([4, 5]))
    assert big != small
    assert row["steps"] == pytest.approx((100 / big + 40 / small) / 2)


def test_draw_has_a_bar_per_brain_per_level_and_the_bars():
    pytest.importorskip("matplotlib")
    fig = scoreboard.draw({"a": ROWS, "b": ROWS})
    first, second = fig.axes[:2]
    assert len(first.patches) == len(second.patches) == 2 * (homes.LEVELS + 1)
    assert [line.get_ydata()[0] for line in first.lines] == [lessons.LESSONS[-1].min_success]
    assert [line.get_ydata()[0] for line in second.lines] == [lessons.LESSONS[-1].max_hits]
    assert [line.get_linestyle() for ax in (first, second) for line in ax.lines] == ["--", "--"]


@pytest.fixture
def stricter_last_lesson():
    last = lessons.LESSONS[-1]
    lessons.LESSONS[-1] = dataclasses.replace(last, min_success=91.0, max_hits=0.7)
    yield lessons.LESSONS[-1]
    lessons.LESSONS[-1] = last


def test_the_goal_lines_follow_the_last_lesson(stricter_last_lesson):
    goal = stricter_last_lesson
    pytest.importorskip("matplotlib")
    first, second = scoreboard.draw({"a": ROWS}).axes[:2]
    assert [line.get_ydata()[0] for line in first.lines] == [goal.min_success]
    assert [line.get_ydata()[0] for line in second.lines] == [goal.max_hits]


def test_draw_centers_each_levels_bars_on_its_tick_and_keeps_the_legend_off_the_bars():
    pytest.importorskip("matplotlib")
    full = [{"level": level, "home": 100.0, "bumps": 6.0, "steps": 1.0, "trips": 2} for level in range(homes.LEVELS + 1)]
    fig = scoreboard.draw({f"brain-{i}-long-name.zip": full for i in range(6)})
    fig.canvas.draw()
    for ax in fig.axes[:2]:
        for level in range(homes.LEVELS + 1):
            centers = [p.get_x() + p.get_width() / 2 for p in ax.patches[level::homes.LEVELS + 1]]
            assert np.mean(centers) == pytest.approx(level)
        spans = sorted((p.get_x(), p.get_x() + p.get_width()) for p in ax.patches)
        assert all(right <= next_left + 1e-9 for (_, right), (next_left, _) in zip(spans, spans[1:]))
    legend = fig.axes[0].get_legend().get_window_extent()
    assert not any(legend.overlaps(p.get_window_extent()) for ax in fig.axes[:2] for p in ax.patches)


def test_draw_bars_show_each_brains_home_and_bumps_side_by_side():
    pytest.importorskip("matplotlib")
    a = [{"level": level, "home": 10.0 + level, "bumps": 0.5 + level, "steps": 1.0, "trips": 2} for level in range(homes.LEVELS + 1)]
    b = [{"level": level, "home": 60.0 + level, "bumps": 0.1 + level, "steps": 1.0, "trips": 2} for level in range(homes.LEVELS + 1)]
    fig = scoreboard.draw({"a": a, "b": b})
    n = homes.LEVELS + 1
    first, second = fig.axes[:2]
    assert first.get_position().x1 <= second.get_position().x0
    assert [t.get_text() for t in first.get_legend().get_texts()] == ["a", "b"]
    for ax, key, ylabel in zip((first, second), ("home", "bumps"), ("home % per trip", "bumps per trip")):
        heights = [p.get_height() for p in ax.patches]
        assert heights == pytest.approx([r[key] for r in a] + [r[key] for r in b])
        left = [p.get_x() for p in ax.patches]
        assert len(set(left)) == 2 * n
        assert all(x_b > x_a for x_a, x_b in zip(left[:n], left[n:]))
        assert (ax.get_xlabel(), ax.get_ylabel()) == ("level", ylabel)


class Brain:
    def __init__(self, index):
        self.index, self.calls = index, []

    def predict(self, obs, deterministic):
        self.calls.append((obs.shape, deterministic))
        return np.array(self.index), None


@pytest.fixture
def brains(monkeypatch):
    loaded, models, seeds = [], [], []

    def load(name):
        loaded.append(name)
        models.append(Brain(len(models)))
        return models[-1], 3

    def fly(pick, level, seed, stack):
        seeds.append(seed)
        return fake_trip(level, seed, int(pick(np.zeros(31 * stack))))

    monkeypatch.setattr(scoreboard.snapshot, "load", load)
    monkeypatch.setattr(scoreboard.snapshot, "fly", fly)
    return loaded, models, seeds


class Figure:
    def suptitle(self, title):
        self.title = title

    def savefig(self, path, **kw):
        Path(path).write_bytes(b"png")


@pytest.fixture
def no_picture(monkeypatch):
    fig = Figure()

    def draw(results):
        fig.results = results
        return fig

    monkeypatch.setattr(scoreboard, "draw", draw)
    return fig


@pytest.fixture
def git(monkeypatch):
    asked = []

    def run(cmd, capture_output, text, cwd):
        asked.append((cmd, cwd))
        return SimpleNamespace(stdout="abc1234\n" if capture_output and text else "")

    monkeypatch.setattr(scoreboard, "subprocess", SimpleNamespace(run=run))
    return asked


@pytest.mark.parametrize("flags, trips", [([], 100), (["--trips", "1"], 1), (["--trips", "200"], 200)])
def test_main_flies_each_brain_with_its_own_deterministic_picks_and_prints_every_row(brains, no_picture, git, tmp_path, capsys, monkeypatch, flags, trips):
    (tmp_path / "elsewhere").mkdir()
    monkeypatch.chdir(tmp_path / "elsewhere")
    loaded, models, seeds = brains
    out = tmp_path / "board.png"
    names = ["passed-backup/a.zip", "b.zip"]
    assert scoreboard.main([*names, *flags, "--out", str(out)]) == 0
    flown = list(homes.VALID)[:trips]
    assert loaded == names
    assert len(models) == 2
    assert seeds == flown * ((homes.LEVELS + 1) * 2)
    assert [m.calls for m in models] == [[((93,), True)] * ((homes.LEVELS + 1) * trips)] * 2
    assert capsys.readouterr().out == f"{names[0]}\n{table(flown, 0)}{names[1]}\n{table(flown, 1)}saved {out}\n"
    assert list(no_picture.results) == names
    for act, name in enumerate(names):
        assert no_picture.results[name] == [pytest.approx(expected(level, flown, act)) for level in range(homes.LEVELS + 1)]
    assert out.stat().st_size > 0
    assert no_picture.title == "a.zip, b.zip @ abc1234"
    assert git == [(["git", "describe", "--always", "--dirty"], Path(scoreboard.__file__).parent)]


def test_main_saves_the_real_picture(brains, tmp_path):
    pytest.importorskip("matplotlib")
    out = tmp_path / "board.png"
    assert scoreboard.main(["a.zip", "b.zip", "--trips", "2", "--out", str(out)]) == 0
    assert out.read_bytes().startswith(b"\x89PNG")


@pytest.mark.parametrize("trips", ["-1", "0", "201"])
def test_main_refuses_a_trip_count_outside_the_validation_rooms(flown, tmp_path, monkeypatch, trips):
    monkeypatch.setattr(scoreboard.snapshot, "load", lambda name: (object(), 3))
    with pytest.raises(SystemExit):
        scoreboard.main(["passed-backup/fake.zip", "--trips", trips, "--out", str(tmp_path / "board.png")])
    assert flown == []
