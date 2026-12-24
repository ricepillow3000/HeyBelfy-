import json
import pathlib
import sys

import pytest

import film_day
from test_film_day import make_day

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "blender"))
import draw_film

FAKE = r"""
import pathlib, sys
args, here = sys.argv[1:], pathlib.Path(__file__).parent
with (here / "calls.txt").open("a") as f:
    f.write(" ".join(args) + "\n")
if "--save" in args:
    home = pathlib.Path(args[args.index("--save") + 1])
    home.write_text("home")
    pathlib.Path(f"{home}.proof.txt").write_text("from: the day")
    sys.exit()
assert pathlib.Path(args[args.index("-b") + 1]).read_text() == "home"
out, first = pathlib.Path(args[args.index("-o") + 1]).parent, 0
trouble = (here / "trouble.txt").read_text().split() if (here / "trouble.txt").exists() else []
for word, value in zip(args, args[1:]):
    if word == "-s":
        first = int(value)
    if word == "-e":
        for frame in range(first, int(value) + 1):
            if f"crash{frame}" in trouble:
                sys.exit("out of memory")
            if f"skip{frame}" not in trouble:
                (out / f"{frame:04d}.png").write_bytes(b"\x89PNG picture" + b"\0\0\0\0IEND\xaeB`\x82")
"""


@pytest.fixture
def film(tmp_path, monkeypatch):
    (tmp_path / "blender.py").write_text(FAKE)
    monkeypatch.setattr(draw_film, "BLENDER", [sys.executable, str(tmp_path / "blender.py")])
    monkeypatch.setattr(draw_film, "LOOK_AGAIN", 0.05)
    day = make_day(10000)
    (tmp_path / "day.json").write_text(json.dumps(day))
    plan = film_day.plan(day)
    return tmp_path, [f for a, b in plan["shots"] for f in range(a * 3, b * 3)]


def draw(folder, day="day.json", **changes):
    draw_film.draw(folder / day, folder / "pictures", **{"samples": 16, "percent": 50, "blenders": 3, **changes})


def calls(folder):
    asked = (folder / "calls.txt").read_text().splitlines()
    (folder / "calls.txt").unlink()
    return asked


def drawn(folder):
    return sorted(int(p.stem) for p in (folder / "pictures").glob("*.png"))


def test_a_few_blenders_draw_every_picture_from_one_saved_home(film, capsys):
    folder, wanted = film
    draw(folder)
    home, *shares = calls(folder)
    assert "--save" in home and "--bare" in home and film_day.frames(film_day.plan(make_day(10000)), 0.1) in home
    assert len(shares) == 3 and drawn(folder) == wanted
    assert "minutes left" in capsys.readouterr().out
    assert (folder / "pictures" / "film.proof.txt").read_text() == "from: the day"


def test_it_picks_up_where_it_stopped_and_draws_a_half_written_picture_again(film):
    folder, wanted = film
    draw(folder)
    calls(folder)
    pictures = folder / "pictures"
    (pictures / f"{wanted[5]:04d}.png").unlink()
    (pictures / f"{wanted[-1]:04d}.png").write_bytes(b"\x89PNG pic")
    draw(folder)
    again = " ".join(calls(folder))
    assert [again.count(f"-s {f} -e {f} -a") for f in (wanted[5], wanted[-1])] == [1, 1]
    assert again.count("-a") == 2 and "--save" not in again and drawn(folder) == wanted
    assert draw_film.whole(pictures / f"{wanted[-1]:04d}.png")
    draw(folder)
    assert not (folder / "calls.txt").exists()


def test_a_missing_picture_is_a_loud_failure(film):
    folder, wanted = film
    (folder / "trouble.txt").write_text(f"skip{wanted[7]}")
    with pytest.raises(SystemExit, match=f"1 picture is missing.*{wanted[7]}"):
        draw(folder)


def test_a_blender_that_stops_early_is_a_loud_failure(film):
    folder, wanted = film
    (folder / "trouble.txt").write_text(f"crash{wanted[0]}")
    with pytest.raises(SystemExit, match="(?s)Blender stopped.*out of memory"):
        draw(folder)


def test_new_words_never_need_new_pictures(film, monkeypatch):
    folder, _ = film
    draw(folder)
    calls(folder)
    real = pathlib.Path.read_bytes
    monkeypatch.setattr(pathlib.Path, "read_bytes", lambda file: b"other words" if file.name == "film_words.py" else real(file))
    draw(folder)
    assert not (folder / "calls.txt").exists()


@pytest.mark.parametrize("change", [{"samples": 32}, {"percent": 100}, {"day": "other.json"}])
def test_pictures_of_another_day_or_size_are_never_mixed_in(film, change):
    folder, _ = film
    (folder / "other.json").write_text(json.dumps(make_day(10001)))
    draw(folder)
    with pytest.raises(SystemExit, match="different"):
        draw(folder, **change)
