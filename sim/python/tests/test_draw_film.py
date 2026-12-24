import contextlib
import hashlib
import importlib.util
import json
import pathlib
import shutil
import subprocess
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock

import numpy as np
import pytest

import film_day
from test_film_day import FILM_DAY, make_day

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "blender"))
import draw_film

FAKE = r"""
import hashlib, json, pathlib, sys
args, here = sys.argv[1:], pathlib.Path(__file__).parent
with (here / "calls.txt").open("a") as f:
    f.write(" ".join(args) + "\n")
if "--save" in args:
    home = pathlib.Path(args[args.index("--save") + 1])
    home.write_text("home")
    pathlib.Path(f"{home}.proof.txt").write_text("from: the day\nshows: Simulator, one saved day.")
    home.with_name("who.json").write_text(json.dumps({"kept": True, "day": hashlib.sha256(pathlib.Path(args[args.index("--trip") + 1]).read_bytes()).hexdigest()}))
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
                (out / f"{frame:04d}.png").write_bytes((b"red" if "red" in trouble else b"picture %d" % frame) + b"\0\0\0\0IEND\xaeB`\x82"[: 6 if f"half{frame}" in trouble else 12])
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
    assert (folder / "pictures" / "film.proof.txt").read_text().startswith("from: the day")


def test_it_picks_up_where_it_stopped(film):
    folder, wanted = film
    draw(folder)
    calls(folder)
    pictures = folder / "pictures"
    with (pictures / "drawn.txt").open("a") as kept:
        kept.write("\n0123 half")
    for lost in (wanted[5], wanted[-1]):
        (pictures / f"{lost:04d}.png").unlink()
    draw(folder)
    again = " ".join(calls(folder))
    assert [again.count(f"-s {f} -e {f} -a") for f in (wanted[5], wanted[-1])] == [1, 1]
    assert again.count("-a") == 2 and "--save" not in again and drawn(folder) == wanted
    draw(folder)
    assert not (folder / "calls.txt").exists()


@pytest.mark.parametrize("trouble", ["skip", "half"])
def test_a_missing_or_half_written_picture_is_a_loud_failure(film, trouble):
    folder, wanted = film
    (folder / "trouble.txt").write_text(f"{trouble}{wanted[7]}")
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


@pytest.mark.parametrize("change", [{"samples": 32}, {"percent": 100}, {"day": "other.json"}, {"day": "same shots.json"}])
def test_pictures_of_another_day_or_size_are_never_mixed_in(film, change):
    folder, _ = film
    (folder / "other.json").write_text(json.dumps(make_day(10001)))
    (folder / "same shots.json").write_text(json.dumps({**make_day(10000), "brain": "another one"}))
    draw(folder)
    with pytest.raises(SystemExit, match="different"):
        draw(folder, **change)


@pytest.mark.parametrize("name", ["home.blend", "film.proof.txt", "blender0.log", "0001.png"])
def test_it_never_draws_over_files_it_did_not_make(film, name):
    folder, _ = film
    (folder / "pictures").mkdir()
    (folder / "pictures" / name).write_text("John's own")
    with pytest.raises(SystemExit, match="empty folder"):
        draw(folder)
    assert [(f.name, f.read_text()) for f in (folder / "pictures").iterdir()] == [(name, "John's own")]


def test_two_drawings_never_share_a_folder(film, monkeypatch):
    folder, _ = film
    (folder / "other.json").write_text(json.dumps(make_day(10001)))
    real = draw_film.save_home

    def meanwhile(*asked):
        monkeypatch.setattr(draw_film, "save_home", real)
        for day in ("other.json", "day.json"):
            with pytest.raises(SystemExit, match="still going"):
                draw(folder, day)
        return real(*asked)
    monkeypatch.setattr(draw_film, "save_home", meanwhile)
    draw(folder)


def test_a_picture_changed_after_it_was_drawn_is_never_written_down_as_ours(film):
    folder, wanted = film
    draw(folder)
    picture = folder / "pictures" / f"{wanted[3]:04d}.png"
    picture.write_bytes((folder / "pictures" / f"{wanted[90]:04d}.png").read_bytes())
    changed = picture.read_bytes()
    with pytest.raises(SystemExit, match=f"{picture.name}.* changed"):
        draw(folder)
    assert picture.read_bytes() == changed


class Paper:
    """Stands in for a Pillow picture, so the merge check can make a whole film without Pillow. Its bytes are its file's name and every word put on it."""
    size, width, height = (320, 180), 320, 180

    def __init__(self, said, flat=False):
        self.said, self.flat = said, flat

    def again(self, *_):
        return Paper(self.said, self.flat)

    copy = convert = resize = enhance = again

    def getextrema(self):
        return [(9, 9 if self.flat else 255)]

    def tobytes(self):
        return f"{self.said}\n".encode()

    def paste(self, other, _):
        self.said += f" <{other.said}>"

    def text(self, _, line, *__, **___):
        self.said += f" | {line}"

    def textbbox(self, at, *_, **__):
        return *at, at[0] + 9, at[1] + 9

    def rectangle(self, *_):
        pass

    rounded_rectangle = rectangle


def pillow():
    fake = ModuleType("PIL")
    fake.Image = SimpleNamespace(open=lambda file: Paper(pathlib.Path(file).name, pathlib.Path(file).read_bytes().startswith(b"red")), new=lambda *_: Paper(""))
    fake.ImageDraw, fake.ImageFont = SimpleNamespace(Draw=lambda paper, *_: paper), SimpleNamespace(truetype=lambda *_: None)
    fake.ImageOps, fake.ImageEnhance = SimpleNamespace(expand=lambda paper, *_: paper), SimpleNamespace(Brightness=lambda paper: paper)
    return fake


def save_in_git(folder):
    for ask in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "the day"]):
        subprocess.run(["git", "-C", str(folder), *ask], check=True, capture_output=True)


@pytest.fixture(scope="module")
def drawn_day(tmp_path_factory):
    folder = tmp_path_factory.mktemp("drawn")
    shutil.copytree(FILM_DAY, folder / "day")
    save_in_git(folder / "day")
    (folder / "blender.py").write_text(FAKE)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(draw_film, "BLENDER", [sys.executable, str(folder / "blender.py")])
        patch.setattr(draw_film, "LOOK_AGAIN", 0.05)
        patch.setattr(film_day, "FPS", 10)
        patch.setattr(draw_film, "code_here", lambda _: film_day.code_in_git("HEAD"))
        draw(folder, "day/a10018.json")
    return folder


@pytest.fixture
def studio(drawn_day, tmp_path, monkeypatch):
    """A folder with the real day in git, its drawn pictures and an empty folder for the film, at 1 picture a step. ffmpeg only saves what it is told."""
    folder, real = tmp_path / "studio", subprocess.Popen
    shutil.copytree(drawn_day, folder)
    (folder / "out").mkdir()
    ffmpeg = "import pathlib, sys; pathlib.Path(sys.argv[-1]).write_bytes(sys.stdin.buffer.read()); sys.exit(pathlib.Path('broken').exists())"
    monkeypatch.chdir(folder)
    monkeypatch.setattr(subprocess, "Popen", lambda asked, *more, **how: real([sys.executable, "-c", ffmpeg, *asked[1:]] if asked[0] == "ffmpeg" else asked, *more, **how))
    monkeypatch.setattr(draw_film, "BLENDER", [sys.executable, str(folder / "blender.py")])
    monkeypatch.setattr(draw_film, "LOOK_AGAIN", 0.05)
    monkeypatch.setattr(film_day, "FPS", 10)
    monkeypatch.setattr(draw_film, "code_here", lambda _: film_day.code_in_git("HEAD"))
    monkeypatch.setitem(sys.modules, "PIL", pillow())
    monkeypatch.setitem(sys.modules, "home_day", SimpleNamespace(lies=lambda _: []))
    return folder


def make(folder, name="film.mp4"):
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sys, "argv", ["film_day.py", "make", str(folder / "day" / "a10018.json"), str(folder / "pictures"), str(folder / "out" / name)])
        film_day.main()
    return (folder / "out" / name).read_text(encoding="utf-8").splitlines()


def test_every_picture_of_the_film_is_the_right_one_with_the_right_words(studio):
    day = json.loads((studio / "day" / "a10018.json").read_text(encoding="utf-8"))
    looks = {e["step"]: e["data"]["picture"] for e in day["events"] if e["what"] == "look"}
    shown, wanted = make(studio), [*range(247, 657), *range(2697, 2811)]
    assert [line.split()[0] for line in shown[:len(wanted)]] == [f"{frame:04d}.png" for frame in wanted]
    assert len(shown) == len(wanted) + 90 and all("The real Belfy has not flown yet." in line and "picked from 20" in line for line in shown[len(wanted):])
    assert {frame for frame, line in zip(wanted, shown) if "3 minutes later" in line} == set(range(2697, 2712))
    corners = {frame: line.partition("<")[2].partition(">")[0] for frame, line in zip(wanted, shown) if "<" in line}
    assert {looks[294], looks[378]} == set(corners.values())
    assert all(picture == looks[max(step for step in looks if step <= frame)] for frame, picture in corners.items())
    said = (studio / "out" / "film.mp4.proof.txt").read_text(encoding="utf-8")
    assert "Simulator, one saved day." in said and said.endswith(f"sha256: {hashlib.sha256((studio / 'out' / 'film.mp4').read_bytes()).hexdigest()}\n")


def swapped(folder):
    one, other = folder / "pictures" / "0300.png", folder / "pictures" / "2700.png"
    was = one.read_bytes()
    one.write_bytes(other.read_bytes())
    other.write_bytes(was)


def redraw(folder, trouble):
    shutil.rmtree(folder / "pictures")
    (folder / "trouble.txt").write_text(trouble)
    draw(folder, "day/a10018.json")


def change(name, **new):
    def go(folder):
        file = folder / name
        file.write_text(json.dumps({**json.loads(file.read_text(encoding="utf-8")), **new}), encoding="utf-8")
    return go


def replace(name, old, new):
    return lambda folder: (folder / name).write_bytes((folder / name).read_bytes().replace(old, new))


def other_day(folder):
    change("day/a10018.json", brain="another one")(folder)
    save_in_git(folder / "day")


def forget(folder):
    (folder / "pictures" / "drawn.txt").unlink(missing_ok=True)


FALSE = {"two swapped pictures": swapped, "a red picture": lambda folder: (folder / "pictures" / "0300.png").write_bytes(b"red"), "a film drawn all red": lambda folder: redraw(folder, "red"),
         "a missing picture": lambda folder: (folder / "pictures" / "0500.png").unlink(), "pictures of another day": other_day, "code nobody knows": change("pictures/recipe.json", made_from="other code"),
         "other shots": change("pictures/recipe.json", frames="247-656"), "people somewhere else": change("pictures/who.json", kept=False), "no list of pictures": forget,
         "a day git doesn't have": change("day/a10018.json", brain="another one"), "a table git doesn't have": replace("day/all_20_days.txt", b"The rule", b"Yes. The rule"),
         "no table": lambda folder: (folder / "day" / "all_20_days.txt").unlink(), "another picture of what she saw": replace("day/a10018_look1.png", b"IDAT", b"IDAt")}


@pytest.mark.parametrize("lie", FALSE)
def test_a_false_film_is_never_made(studio, lie):
    FALSE[lie](studio)
    with pytest.raises(SystemExit):
        make(studio)
    assert not any((studio / "out").iterdir())


def test_a_day_with_a_lie_in_it_is_never_made(studio, monkeypatch):
    monkeypatch.setitem(sys.modules, "home_day", SimpleNamespace(lies=lambda day: [f"step 1: day {day['seed']} lies"]))
    with pytest.raises(SystemExit, match="day 10018 lies"):
        make(studio)
    assert not any((studio / "out").iterdir())


def test_a_day_without_its_bump_count_is_refused(studio):
    day = json.loads((studio / "day" / "a10018.json").read_text(encoding="utf-8"))
    del day["bumps"]
    (studio / "day" / "a10018.json").write_text(json.dumps(day))
    with pytest.raises(SystemExit, match="bumps"):
        make(studio)


@pytest.mark.parametrize("name", ["film.mp4", "film.mp4.proof.txt", "film.wav"])
def test_make_never_touches_a_file_it_did_not_make(studio, name):
    (studio / "out" / name).write_text("John's own")
    with contextlib.suppress(SystemExit):
        make(studio)
    assert (studio / "out" / name).read_text() == "John's own"


def test_a_film_ffmpeg_could_not_finish_leaves_nothing_behind(studio):
    (studio / "broken").touch()
    with pytest.raises(SystemExit, match="ffmpeg"):
        make(studio)
    assert not any((studio / "out").iterdir())


def test_pictures_drawn_by_code_that_is_not_in_git_are_refused(studio, monkeypatch):
    monkeypatch.setattr(draw_film, "code_here", lambda _: [b"my own code"])
    redraw(studio, "")
    with pytest.raises(SystemExit, match="isn't in git"):
        make(studio)


def test_the_drawing_code_in_git_is_read_whole():
    names = subprocess.run(["git", "ls-tree", "--name-only", "HEAD", "."], cwd=draw_film.HERE, check=True, capture_output=True, text=True).stdout.split()
    assert len(film_day.code_in_git("HEAD")) == sum(name.endswith(".py") for name in names) - 1 and film_day.code_in_git("no such commit") == []


def older(folder):
    """Makes the folder look like one from before the list of pictures. The code that drew it is in CODE."""
    forget(folder)
    (folder / "code").mkdir()
    (folder / "code" / "film.py").write_bytes(b"draws it\r\n")
    change("pictures/recipe.json", made_from=hashlib.sha256((folder / "day" / "a10018.json").read_bytes() + b"draws it\r\n").hexdigest())(folder)


def prove(folder, monkeypatch):
    monkeypatch.setattr(draw_film, "apart", lambda one, other: 99 * (one.read_bytes() != other.read_bytes()))
    monkeypatch.setattr(film_day, "code_in_git", lambda _: [b"draws it\n"])
    monkeypatch.setattr(draw_film, "newest_commit", lambda _: "the commit of CODE")
    monkeypatch.setattr(draw_film, "code_here", lambda code: [(code / "film.py").read_bytes()])
    draw_film.prove(folder / "day" / "a10018.json", folder / "pictures", folder / "code")


def test_an_older_folder_is_trusted_once_5_of_its_pictures_are_drawn_again(studio, monkeypatch):
    older(studio)
    (studio / "calls.txt").unlink()
    prove(studio, monkeypatch)
    home, again = calls(studio)
    assert str(studio / "code" / "film.py") in home and again.count("-a") <= 5 and make(studio)
    with pytest.raises(SystemExit, match="already"):
        prove(studio, monkeypatch)


@pytest.mark.parametrize("wrong", [lambda folder: [f.write_bytes(b"red") for f in (folder / "pictures").glob("*.png")], change("pictures/who.json", kept=False), replace("pictures/film.proof.txt", b"one saved", b"a real"),
                                   lambda folder: (folder / "pictures" / "0500.png").unlink(), lambda folder: (folder / "code" / "film.py").write_bytes(b"other code")])
def test_an_older_folder_that_does_not_match_is_never_trusted(studio, monkeypatch, wrong):
    older(studio)
    wrong(studio)
    with pytest.raises(SystemExit):
        prove(studio, monkeypatch)
    assert not (studio / "pictures" / "drawn.txt").exists()


def test_two_pictures_are_apart_when_one_corner_is_and_when_their_sizes_differ(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    one = Image.fromarray(np.random.default_rng(0).integers(0, 200, (180, 320, 3), np.uint8))
    one.save(tmp_path / "one.png")
    one.paste((255, 0, 0), (0, 0, 20, 20))
    one.save(tmp_path / "other.png")
    assert draw_film.apart(tmp_path / "one.png", tmp_path / "one.png") == 0 and draw_film.apart(tmp_path / "one.png", tmp_path / "other.png") > 50
    one.resize((160, 90)).save(tmp_path / "small.png")
    assert draw_film.apart(tmp_path / "one.png", tmp_path / "small.png") == 255


@pytest.mark.parametrize("kept", [True, False])
def test_the_drawing_puts_people_where_the_day_says_and_only_calls_a_day_in_git_saved(tmp_path, monkeypatch, kept):
    file = tmp_path / "a10018.json"
    file.write_bytes((FILM_DAY / file.name).read_bytes())
    save_in_git(tmp_path)
    day = json.loads(file.read_text(encoding="utf-8"))
    if not kept:
        file.write_text(json.dumps({**day, "brain": "another one"}))
    for name in ("bpy", "bpy_extras", "bpy_extras.object_utils", "mathutils", "textures"):
        monkeypatch.setitem(sys.modules, name, MagicMock())
    spec = importlib.util.spec_from_file_location("film_without_blender", draw_film.HERE / "film.py")
    film = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(film)
    walks = {}
    monkeypatch.setattr(film, "add_person", lambda i, _, walk, __: walks.update({i: walk}))
    monkeypatch.setattr(film, "add_belfy", lambda *_: (MagicMock(), MagicMock()))
    monkeypatch.setattr(film, "inside", lambda *_: (MagicMock(), []))
    monkeypatch.setattr(film.film_camera, "on_screen", lambda *_: {})
    for name in ("build_house", "flap", "refuse_hidden", "add_light", "set_render", "drop_unused_pictures", "hide_unseen", "set_frame"):
        monkeypatch.setattr(film, name, lambda *_: None)
    monkeypatch.setattr(sys, "argv", ["film.py", "--", "--trip", str(file), "--view", "inside", "--bare", "--save", str(tmp_path / "home.blend")])
    film.main()
    assert len(walks) == 2 and all(np.array_equal(walks[i], [now[i] for now in day["walks"]]) for i in walks)
    assert json.loads((tmp_path / "who.json").read_text())["kept"] is kept
    assert ("one saved day" in (tmp_path / "home.blend.proof.txt").read_text(encoding="utf-8")) is kept
