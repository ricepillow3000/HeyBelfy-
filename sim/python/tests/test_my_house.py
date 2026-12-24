import functools
import json
import os
import pathlib
import re
import subprocess

import belfy_env as E
import homes
import lidar
import my_house as M
import numpy as np
import pytest
import real_home as R

SAME = ("KITCHEN", "LIVING_ROOM", "CORRIDOR", "BATHROOM", "BALCONY")
TEXT = M.EXAMPLE.read_text(encoding="utf-8")
SLIPS = [
    ("units: cm", "units: mc", ["Line 4", "'mc'", "units: cm"]),
    ("walls: 11", "walls: 110", ["Line 5", "110 cm", "digit"]),
    ("room bedroom 2: 407 x 363", "room bedroom 2 407 x 363", ["Line 12", "colon"]),
    ("room bedroom 1: 400 x 448", "room bedroom 1: 4OO x 448", ["Line 11", "4OO", "letter O"]),
    ("room bathroom: 237 x 160", "room bathroom: 2.37 x 1.60", ["Line 10", "meters", "237 cm"]),
    ("corridor bottom wall 33, wide 90", "corridor bottom wall 33, wide 9", ["Line 27", "9 cm wide", "digit"]),
    ("bedroom 1 left wall 350", "bedroom 1 left wall 15", ["bedroom 1 and the bedroom 2 overlap", "Line 23", "top end"]),
    ("door: corridor left wall 84, bathroom right wall 76, wide 73\n", "", ["bathroom", "no door"]),
    ("window in bedroom 2: right wall 71", "window in bedroom 2: rigth wall 71", ["Line 33", "'rigth'", "Did you mean right?"]),
    ("wide 175, up 50, high 240", "wide 175, up 240, high 50", ["Line 30", "240 cm", "swap"]),
    ("fridge in kitchen:", "fridge in kitchn:", ["Line 39", "'kitchn'", "Did you mean kitchen?"]),
    ("bed in bedroom 1: 149 x 204, left 120, bottom 0, high 153", "bed in bedroom 1: 149 x 204, left 120, bottom 0, high 153\nbed in bedroom 1: 149 x 204, left 120, bottom 0, high 153",
     ["Line 55", "same spot", "bed on line 54", "twice"]),
    ("82 x 181, left 0, top 62", "82 x 181, left 0, top 262", ["Line 45", "sofa", "104 cm", "bottom wall of the living room"]),
    ("block in bedroom 1: 44 x 94, right 0, bottom 0", "block in bedroom 1: 44 x 194, right 0, bottom 0", ["Line 17", "block", "door on line 26"]),
    ("charger in living room: left 374, top 242", "charger in living room: left 42, top 97", ["Line 73", "charger", "sofa on line 45"]),
    ("units: cm", "units: inches", ["Line 4", "'units: inches'", "8.9 meters"]),
    ("corridor bottom wall 33, wide 90", "corridor bottom wall 33", ["Line 27", "no width", "wide 80"]),
    ("room living room: 416 x 339", "room living room: 339 x 416", ["Line 21", "77 cm outside", "swap", "line 8"]),
    ("shelf in living room: 100 x 26, left 147, top 0, high 208", "shelf in living room: 100 x 26 x 208, left 147, top 0", ["Line 50", "two numbers", "'high 208'"]),
    ("bottom 92, high 178", "bottom 92, high 5'10", ["Line 39", "5'10", "one number in cm"]),
    ("charger in living room: left 374, top 242", "charger in living room: 374, top 242", ["Line 73", "What is 374?", "'left 374'"]),
    ("units: cm\n", "", ["'units: cm' or 'units: inches'"]),
    ("walls: 11", "walls:", ["Line 5", "Put a number after 'walls'"]),
    ("room corridor: 169 x 169", "room corridor: 169 169", ["Line 9", "can't read '169 169'", "82 x 181"]),
    ("room living room: 416 x 339", "room living room: 416,5 x 339", ["Line 8", "'416,5'", "dot"]),
    ("block in bathroom: 168 x 16, right 0, top 0", "block in bathroom: 237 x 160, right 0, top 0", ["Line 15", "fills the whole bathroom"]),
    ("heater in living room: right wall 140, wide 100", "heater in living room: 100 x 20, right 0, top 140", ["Line 71", "takes no size", "wide 90"]),
    ("left 374, top 242", "right 20, top 242", ["Line 73", "20 cm from the right wall of the living room", "35 cm"]),
    ("wide 73\n", "wide 73\ndoor: living room right wall 45, bedroom 1 left wall 84, wide 80, thick 18\n", ["Line 26", "bedroom 1 40 cm away"]),
    ("room balcony: 237 x 514", "room balcony: 237 x 1514", ["Line 13", "1514 cm", "--big-rooms"]),
]


@functools.cache
def _real():
    return R.build(R.PLANS / "site210_3c3b1d6c.json")


@functools.cache
def _mine(copy=None):
    return M.build(M.read(TEXT), "example", copy)


def _sides(house):
    """Every wall of the rooms both homes name the same way, measured from the kitchen's corner."""
    boxes = {r["type"]: np.array(r["rects"]) for r in house["rooms"] if r["type"] in SAME}
    ends = {k: np.concatenate([b[:, :2].min(0), b[:, 2:].max(0)]) for k, b in boxes.items()}
    return {k: ends[k] - np.tile(ends["KITCHEN"][:2], 2) for k in SAME}, ends["KITCHEN"][:2]


def _said(text):
    with pytest.raises(M.Mistakes) as found:
        M.build(M.read(text), "broken")
    return str(found.value)


def test_every_wall_of_the_rebuilt_apartment_is_within_5_cm():
    (real, _), (mine, _) = _sides(_real()[0]), _sides(_mine()[0])
    off = {k: np.abs(real[k] - mine[k]).max() for k in SAME}
    assert max(off.values()) <= 0.05 + 1e-9, off


def test_her_distance_sensor_reads_the_same_in_both():
    (_, real, _), (_, mine, _) = _real(), _mine()
    a, b = (_sides(built()[0])[1] for built in (_real, _mine))
    dice, gaps = np.random.default_rng(0), []
    ra, rb = (np.array(homes.boxes({**h, "furniture": [p for p in h["furniture"] if p["type"] != "person"]})) for h in (real, mine))
    while len(gaps) < 500:
        at = dice.uniform([0, 0], real["size"])
        there = at - a + b
        if E.legal_points(*at[:, None], ra, real["size"]).all() and E.legal_points(*there[:, None], rb, mine["size"]).all():
            gaps.append(np.abs(np.subtract(*(lidar.lidar(p, 0.0, h["size"], boxes, 36, 4.0) * 4 for p, h, boxes in ((at, real, ra), (there, mine, rb))))))
    gaps = np.array(gaps)
    assert np.median(gaps) <= 0.03 and (gaps <= 0.1).mean() >= 0.9, (np.median(gaps), (gaps <= 0.1).mean())


def test_the_rebuilt_apartment_passes_the_checks_of_a_real_home():
    house, home, grid = _mine()
    failed = [f"{name}: {got}" for name, got, ok in R.checks(house, home, grid) if not ok and "people" not in name]
    assert not failed, failed
    assert [w["kind"] for w in home["on_walls"]] == ["window"] * 5 + ["mirror", "heater"]


@pytest.mark.parametrize("old, new, words", SLIPS, ids=[s[1][:40] or "left out" for s in SLIPS])
def test_it_says_what_is_wrong(old, new, words):
    assert TEXT.count(old) == 1
    said = _said(TEXT.replace(old, new))
    assert all(w in said for w in words), said
    assert len(said.splitlines()) <= 3, f"one slip, so not a wall of text:\n{said}"


def test_inches_give_the_same_house():
    inches = "\n".join(" ".join(f"{float(w.rstrip(',')) / 2.54:.3f}" + "," * w.endswith(",") if w.rstrip(",").replace(".", "").isdigit() and k and words[k - 1] != "bedroom" else w
                                for k, w in enumerate(words)) for words in (line.split() for line in TEXT.splitlines() if not line.startswith("#")))
    same = M.build(M.read(inches.replace("units: cm", "units: inches")), "example")
    a, b = _sides(same[0])[0], _sides(_mine()[0])[0]
    assert all(np.allclose(a[k], b[k], atol=1e-6) for k in SAME)


def test_no_two_copies_are_the_same_and_she_can_fly_them_all():
    base, copies = _mine()[1], [_mine(n)[1] for n in range(8)]
    assert len({json.dumps(c["walls"]) for c in copies}) == 8 and all(c["walls"] != base["walls"] for c in copies)
    chairs = lambda h: [p["rect"] for p in h["furniture"] if "chair" in p["type"]]
    assert all(chairs(c) != chairs(base) for c in copies)
    assert any(p["type"] == "door" for c in copies for p in c["furniture"]) and not any(p["type"] == "door" for p in base["furniture"])
    for c in copies:
        assert c["seed"] >= homes.FIRST_TRAIN_SEED
        env = E.BlankRoomEnv(senses="v2", homes=[c])
        env.reset(seed=c["seed"])
        env.step(E.FORWARD)


def test_every_wall_of_a_copy_is_3_to_5_cm_off():
    drawn = M.lay_out(M.read(TEXT))
    for n in range(20):
        copy = {k: list(v) for k, v in drawn.items()}
        M._shake(copy, np.random.default_rng(n))
        off = np.abs(np.array(list(copy.values())) - np.array(list(drawn.values())))
        assert (off >= 0.03 - 1e-9).all() and (off <= 0.05 + 1e-9).all(), off


def test_a_second_door_between_two_rooms_is_fine_when_it_fits():
    M.lay_out(M.read(TEXT.replace("wide 73\n", "wide 73\ndoor: living room right wall 45, bedroom 1 left wall 44, wide 80, thick 18\n")))


def test_a_very_long_room_is_fine_when_john_says_so():
    assert M.read(TEXT.replace("237 x 514", "237 x 1514"), longest=20.0)["rooms"]["balcony"]["size"][1] == pytest.approx(15.14)


def test_the_windows_are_as_high_as_he_wrote():
    assert [(w["sill"], w["top"]) for w in _mine()[0]["windows"]] == [(0.5, 2.4)] * 5


def test_the_picture_shows_every_room_with_its_name_and_size():
    drawn = M.picture(M.read(TEXT.replace("bedroom 2", "tom & mia")))
    boxes = re.findall(r'width="(\S+)" height="(\S+)"', drawn)
    for name, size in (("kitchen", "416 x 308"), ("tom &amp; mia", "407 x 363"), ("balcony", "237 x 514")):
        assert f">{name}</text>" in drawn and f">{size} cm</text>" in drawn and tuple(size.split(" x ")) in boxes, name


@pytest.fixture
def mine(tmp_path, monkeypatch):
    """A fresh repo with no .gitignore, like an older branch, and his house in its private folder."""
    for name in [n for n in os.environ if n.startswith("GIT_")]:
        monkeypatch.delenv(name)
    folder = tmp_path.resolve() / "sim" / "my_house"
    folder.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", tmp_path], check=True)
    monkeypatch.setattr(M, "PRIVATE", folder)
    (folder / "home.txt").write_text(TEXT, encoding="utf-8")
    return folder / "home.txt"


def _git(mine, *args):
    return subprocess.run(["git", *args], cwd=mine.parents[2], capture_output=True, text=True, check=True).stdout


def test_git_cant_see_his_house_even_on_a_branch_without_the_ignore_file(mine):
    assert "home.txt" in _git(mine, "add", "-A", "-n")
    M.main([str(mine), "--copies", "2"])
    M.main([str(mine), "--copies", "2"])
    assert sorted(p.name for p in mine.parent.iterdir()) == ["home.json", "home.svg", "home.txt", "home_homes.json"]
    assert _git(mine, "add", "-A", "-n") == "", "git can see John's house"
    assert (mine.parents[2] / ".git/info/exclude").read_text(encoding="utf-8").splitlines().count("sim/my_house/") == 1
    flying = json.loads(mine.with_name("home_homes.json").read_text(encoding="utf-8"))
    assert len(flying) == 3 and all({"seed", "size", "boxes", "nest"} <= set(h) for h in flying)


def test_it_saves_nothing_when_git_already_holds_his_house(mine):
    _git(mine, "add", "-f", "sim/my_house/home.txt")
    with pytest.raises(SystemExit, match="git rm --cached"):
        M.main([str(mine)])
    assert [p.name for p in mine.parent.iterdir()] == ["home.txt"]


def test_it_saves_nothing_when_another_ignore_file_lets_his_house_in(mine):
    (mine.parents[2] / ".gitignore").write_text("!sim/my_house/\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="still see"):
        M.main([str(mine)])
    assert [p.name for p in mine.parent.iterdir()] == ["home.txt"]


def test_a_save_that_dies_halfway_leaves_the_last_house_whole(mine, monkeypatch):
    M.main([str(mine)])
    names = ("home.json", "home_homes.json", "home.svg")
    before = [mine.with_name(n).read_bytes() for n in names]

    def dies(path, text, **_):
        path.write_bytes(text[:50].encode())
        raise OSError("the disk is full")

    monkeypatch.setattr(pathlib.Path, "write_text", dies)
    with pytest.raises(OSError, match="full"):
        M.main([str(mine)])
    assert [mine.with_name(n).read_bytes() for n in names] == before


def test_it_warns_about_a_door_she_cant_fit_through(mine, capsys):
    mine.write_text(TEXT.replace("bathroom right wall 76, wide 73", "bathroom right wall 76, wide 45"), encoding="utf-8")
    M.main([str(mine)])
    said = capsys.readouterr().out
    assert "door on line 25 is 45 cm wide" in said and "70 cm" in said and "can't get into the bathroom" in said and "home.svg" in said


def test_it_never_writes_over_the_file_john_wrote(mine):
    typed = mine.with_suffix(".json")
    typed.write_text(TEXT, encoding="utf-8")
    with pytest.raises(SystemExit, match=r"\.txt"):
        M.main([str(typed)])
    assert typed.read_text(encoding="utf-8") == TEXT


def test_an_empty_file_says_what_to_start_with():
    assert "Write one like 'room kitchen: 416 x 308'" in _said("units: cm")


def test_it_refuses_a_house_file_git_could_push():
    with pytest.raises(SystemExit, match="sim/my_house"):
        M.main([str(M.EXAMPLE.with_name("home.txt"))])
