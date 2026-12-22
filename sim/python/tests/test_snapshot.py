"""A snapshot picture shows where Belfy flew, which furniture is solid, and a red dot where she bumped."""
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("matplotlib")

import gate
import homes
import snapshot
import belfy_env
from belfy_env import IDLE, FORWARD, RADIUS

MODELS = Path(snapshot.__file__).resolve().parents[1] / "models"


class Loaded(Exception):
    pass


def hit_dots(fig):
    return next(c for c in fig.axes[0].collections if c.get_label() == "hits")


def distance_to(rect, p):
    return np.hypot(max(rect[0] - p[0], 0, p[0] - rect[2]), max(rect[1] - p[1], 0, p[1] - rect[3]))


def test_a_trip_that_bumps_shows_a_red_dot_where_it_bumped():
    trip = snapshot.fly(lambda obs: FORWARD, level=5, seed=2000)
    assert trip["hits"] >= 1
    dots = hit_dots(snapshot.draw([trip], "t"))
    assert np.allclose(dots.get_offsets(), trip["hit_at"])
    w, h = trip["home"]["size"]
    solid = homes.boxes(trip["home"])
    for x, y in trip["hit_at"]:
        edge = min(x, w - x, y, h - y, *(distance_to(b, (x, y)) for b in solid))
        assert edge <= RADIUS + 1e-6


def test_a_clean_trip_shows_no_red_dot():
    trip = snapshot.fly(lambda obs: IDLE, level=5, seed=2000)
    assert trip["hits"] == 0
    assert len(hit_dots(snapshot.draw([trip], "t")).get_offsets()) == 0


def test_solid_and_visual_pieces_are_drawn_apart():
    trip = snapshot.fly(lambda obs: IDLE, level=5, seed=2000)
    home = trip["home"]
    ax = snapshot.draw([trip], "t").axes[0]
    marks = [p.get_gid() for p in ax.patches]
    solid = len(homes.boxes(home)) - len(home["walls"])
    assert marks.count("solid") == solid
    assert marks.count("visual") == len(home["furniture"]) - solid


def test_the_walls_between_rooms_are_drawn():
    trip = snapshot.fly(lambda obs: IDLE, level=homes.HALL, seed=2000)
    walls = trip["home"]["walls"]
    drawn = [(*p.get_xy(), p.get_width(), p.get_height()) for p in snapshot.draw([trip], "t").axes[0].patches if p.get_gid() == "wall"]
    assert walls
    assert np.allclose(drawn, [(x0, y0, x1 - x0, y1 - y0) for x0, y0, x1, y1 in walls])


def test_the_trip_flies_in_the_home_it_was_given():
    home = homes.make_home(2000, 5)
    trip = snapshot.fly(lambda obs: IDLE, level=5, seed=2000)
    assert trip["home"] == home
    env = belfy_env.BlankRoomEnv(senses="v2", held_out=True, homes=[snapshot.layout(home)])
    env.reset(seed=2000)
    assert np.allclose(env.goal, home["nest"])
    assert np.allclose(trip["path"][0], env.pos)
    x, y = trip["path"][0]
    w, h = home["size"]
    assert min(x, w - x, y, h - y, *(distance_to(b, (x, y)) for b in homes.boxes(home))) >= RADIUS - 1e-6


def recorder():
    looks = []

    def pick(obs):
        looks.append(obs.copy())
        return FORWARD

    return pick, looks


def test_a_trip_sees_what_gate_run_episode_shows_her():
    home = homes.make_home(2000, 5)
    pick, seen = recorder()
    trip = snapshot.fly(pick, level=5, seed=2000, stack=4)
    env = belfy_env.BlankRoomEnv(senses="v2", held_out=True, homes=[snapshot.layout(home)])
    ref_pick, ref_seen = recorder()
    _, hits, steps, path, _, _ = gate.run_episode(env, ref_pick, 2000, 4)
    assert len(seen) == len(ref_seen) == steps
    assert all(np.allclose(a, b) for a, b in zip(seen, ref_seen))
    assert np.allclose(trip["path"], path)
    assert (trip["hits"], trip["steps"]) == (hits, steps)


@pytest.mark.parametrize("bumps, said", [(1, "1 bump,"), (2, "2 bumps,")])
def test_the_title_counts_bumps_in_plain_english(bumps, said):
    trip = snapshot.fly(lambda obs: IDLE, level=5, seed=2000)
    title = snapshot.draw([dict(trip, hits=bumps)], "t").axes[0].get_title()
    assert said in title


def fake_sb3(monkeypatch, load):
    sb3 = ModuleType("stable_baselines3")
    sb3.PPO = type("PPO", (), {"load": staticmethod(load)})
    monkeypatch.setitem(sys.modules, "stable_baselines3", sb3)


@pytest.mark.parametrize("name", ["absolute", "../runs/x.zip"])
def test_snapshot_loads_brains_only_from_our_models_folder(tmp_path, monkeypatch, name):
    called = []
    fake_sb3(monkeypatch, lambda path, **kw: called.append(path))
    brain = str(tmp_path / "not_ours_hb180.zip") if name == "absolute" else name
    with pytest.raises(SystemExit, match="load brains only from"):
        snapshot.load(brain)
    assert called == []


def test_a_brain_inside_our_models_folder_reaches_the_loader(monkeypatch):
    def load(path, **kw):
        raise Loaded(path)

    fake_sb3(monkeypatch, load)
    with pytest.raises(Loaded) as hit:
        snapshot.load("passed-backup/ok_hb180.zip")
    assert Path(str(hit.value)).resolve().is_relative_to(MODELS.resolve())


@pytest.mark.parametrize("inputs, stack", [(62, 2), (31, 1)])
def test_load_gives_the_brain_and_how_many_looks_it_stacks(monkeypatch, inputs, stack):
    model = SimpleNamespace(observation_space=SimpleNamespace(shape=(inputs,)))
    fake_sb3(monkeypatch, lambda path, **kw: model)
    assert snapshot.load("passed-backup/ok_hb180.zip") == (model, stack)


def test_a_brain_with_old_21_sense_input_is_refused_plainly(monkeypatch):
    model = SimpleNamespace(observation_space=SimpleNamespace(shape=(21,)))
    fake_sb3(monkeypatch, lambda path, **kw: model)
    with pytest.raises(SystemExit, match="31"):
        snapshot.load("passed-backup/ok_hb180.zip")


def test_main_flies_with_the_whole_stack_and_saves_the_picture(tmp_path, monkeypatch):
    shapes = []

    def predict(obs, deterministic):
        shapes.append(obs.shape)
        return FORWARD, None

    monkeypatch.setattr(snapshot, "load", lambda name: (SimpleNamespace(predict=predict), 4))
    out = tmp_path / "s.png"
    snapshot.main(["passed-backup/fake.zip", "--level", "5", "--seeds", "2000", "--out", str(out)])
    assert shapes
    assert set(shapes) == {(4 * 31,)}
    assert out.stat().st_size > 0
