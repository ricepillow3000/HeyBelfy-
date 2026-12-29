import functools
import hashlib
import json
import math
import pathlib
import subprocess
import sys
import zlib
from unittest import mock

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "blender"))
import beam_camera
import beam_story as story
from beam_flights import KEPT, made_up

with mock.patch.dict(sys.modules, {"PIL": mock.MagicMock()}):
    import beam_words
    import check_beams
    import make_beam_film

MOMENTS, WALL, SIZE = "75.6-76.4,162-162.6", (120, 105, 90), [480, 270]
NOSE, TABLE = KEPT / "nose.json", KEPT / "table.json"
FLIGHT, BOTH = story.load(NOSE), story.load(KEPT / "both.json")
REELS, glow, held, words = {}, story.glow, story.held, story.words
RUN, FRAMES, git_name, flown = make_beam_film.run, check_beams.frames, functools.cache(check_beams.git_name), functools.cache(lambda home: ROW(json.loads(home)))
ROW = check_beams.beam_film.row


def keep(file, pictures):
    """A stand-in for a video file. It holds a name made from its pictures, so other pictures always give another file."""
    pictures = np.stack(list(pictures))
    name = hashlib.sha256(pictures).digest()
    REELS[name] = pictures
    file.write_bytes(name)


def play(source, size, *_):
    yield from REELS[(source.parent / "reel" if "%" in source.name else source).read_bytes()]


def camera(home, flight, steps, aspect):
    """Stands 2.5 m to her side in every shot."""
    views = []
    for shot, stretch in enumerate(steps):
        x, y, turn = story.spot_of(flight, stretch[0])
        away, ahead = (-2.5 * math.sin(turn), 2.5 * math.cos(turn)), (0.8 * math.cos(turn), 0.8 * math.sin(turn))
        views += [beam_camera.View(shot, (x + away[0], y + away[1], 1.65), (ahead[0] - away[0], ahead[1] - away[1], -0.65), 24)] * len(stretch)
    return views


def draw(flight, moments, size, speed, true=None):
    """What Blender draws: her beams as thick lines on a plain wall, from where the camera of the true flight stands."""
    steps, (wide, tall) = story.pictures(story.moments(moments, flight), speed), size
    for at, view in zip(sum(steps, []), camera(None, true or flight, steps, wide / tall)):
        picture = np.full((tall, wide, 3), WALL, np.uint8)
        for sensor in (sensor for sensor in flight.sensors if sensor.on):
            points, along, way = check_beams.line(flight, sensor, at)
            slant = (points - view.eye) @ way / np.linalg.norm(points - view.eye, axis=1)
            for across, down, big, far in zip(*beam_camera.project(view, points, wide / tall), along - story.GLOW * slant / np.sqrt(1 - slant ** 2)):
                solid, half = story.solid(sensor, story.step_of(at), far), 0.04 * big * wide
                rows, columns = (slice(max(0, round(middle - out)), max(0, round(middle + out) + 1)) for middle, out in ((down * tall, half), (across * wide, half if sensor.works else 0)))
                picture[rows, columns] = check_beams.shown((1 - solid) * check_beams.linear(WALL) + solid * check_beams.linear(story.glow(story.hit(sensor, story.step_of(at)), seen=True)))
        yield picture


def tools(what, command, pictures=()):
    given = dict(zip(command, command[1:]))
    if what == "Blender":
        keep(pathlib.Path(given["--out"]) / "reel", draw(story.load(given["--flight"]), given["--moments"], [int(side) for side in given["--size"].split("x")], float(given["--speed"])))
    else:
        keep(pathlib.Path(command[-1]), pictures)


def painted(raw, *lines):
    """Words as rows of black and white squares, other squares for other words."""
    done, top = raw.copy(), 60 if len(raw) > 300 else 212
    for k, line in enumerate(lines):
        done[top + 8 * k:top + 8 * k + 4, 40:168] = 255 * np.repeat(np.unpackbits(np.frombuffer(zlib.crc32(line.encode()).to_bytes(4), np.uint8)), 4)[:, None]
    return done


@pytest.fixture(autouse=True)
def stand_ins(monkeypatch):
    """No Blender, ffmpeg or Pillow here. The tests in sim/blender/tests use the real ones."""
    for where, name, stand_in in [(beam_camera, "plan", camera), (beam_camera, "solids", lambda home: np.empty((0, 6))), (check_beams, "frames", play), (make_beam_film, "run", tools), (make_beam_film, "SHAPES", {"wide": SIZE, "tall": SIZE[::-1]}),
                                  (check_beams, "git_name", git_name), (check_beams.beam_film, "row", lambda home: flown(json.dumps(home))), (beam_words, "ENDING", 14),
                                  (beam_words, "write", lambda raw, flight, at, k, speed: painted(raw, *story.words(flight, at).values(), story.steady(speed))),
                                  (beam_words, "close", lambda raw, lines, credit: painted(raw // 3, credit, *map(" ".join, lines)))]:
        monkeypatch.setattr(where, name, stand_in)


def make(folder, *more, flight=NOSE, table=TABLE, moments=MOMENTS):
    with mock.patch.object(sys, "argv", ["make", str(flight), str(table), str(folder), "--moments", moments, "--speed", "3", *more]):
        make_beam_film.main()


def test_an_honest_film_gets_its_name_with_a_note_and_a_proof(tmp_path, capsys):
    (tmp_path / "film").mkdir()
    make(tmp_path / "film", "--note", "I picked these by hand.")
    told = [line.split(": ", 1) for line in capsys.readouterr().out.splitlines()]
    assert [file.name for file in tmp_path.iterdir()] == ["film"] and [shape for shape, _ in told] == ["wide", "tall"]
    assert all(line == check_beams.check(tmp_path / "film" / f"{shape}.json") and line.startswith("all 14 pictures match the flight") for shape, line in told)
    assert len(REELS[(tmp_path / "film" / "wide.mp4").read_bytes()]) == 14 + 14
    said = (tmp_path / "film" / "wide.mp4.proof.txt").read_text(encoding="utf-8").splitlines()
    assert said[:3] == ["made by: sim/blender/make_beam_film.py", "from: sim/runs/real_body/beam_film/nose.json", "from: sim/runs/real_body/beam_film/table.json"]
    assert "The cuts skip a soft touch at flight second 131.7." in said and said[-1] == "I picked these by hand."
    assert all("can't see an extra beam that is dashed" in line for line in (told[0][1], told[1][1], "\n".join(said)))


def sensed(change):
    return FLIGHT._replace(sensors=[FLIGHT.sensors[0]._replace(heard=[change(read) for read in FLIGHT.sensors[0].heard]), *FLIGHT.sensors[1:]])


def moved(change):
    return FLIGHT._replace(path=[change(*spot) for spot in FLIGHT.path])


def trip(folder, **changes):
    return made_up(folder, **FLIGHT.home | {name: change(FLIGHT.home[name]) for name, change in changes.items()})


def counted(folder, change):
    file = folder / "table.json"
    file.write_text(json.dumps(change(json.loads(TABLE.read_text(encoding="utf-8")))))
    return file


def put(step, value):
    return lambda saved: [*saved[:step], value, *saved[step + 1:]]


FILES = {
    "3 a flight with a hard hit in a shown moment": lambda folder: {"flight": trip(folder, hits=put(760, 0.5))},
    "3b a flight with a hard hit in a cut": lambda folder: {"flight": trip(folder, hits=put(1000, 0.5))},
    "5 a table without its hard hits": lambda folder: {"table": counted(folder, lambda saved: {name: part for name, part in saved.items() if name != "both"})},
    "5b the table of another home": lambda folder: {"table": counted(folder, lambda saved: {**saved, "home": "another", "nose": {"rows": [{"soft_touches": 0, "hard_hits": 0}] * 1000}, "both": 0})},
    "7 speeds three times her path": lambda folder: {"flight": trip(folder, speed=lambda saved: [3 * speed for speed in saved])},
    "10 her second sensor marked working": lambda folder: {"flight": trip(folder, sensors=lambda saved: [saved[0], saved[1] | {"status": "working"}])},
    "11 a smaller body": lambda folder: {"flight": trip(folder, radius=lambda _: 0.15)},
    "12 a place that is not a number": lambda folder: {"flight": trip(folder, path=put(760, [math.nan, 2.0, 0.0]))},
}
PICTURES = {
    "1 a speed that is a tenth more": {"told": {"words": lambda flight, at: (said := words(flight, at)) | {"speed": f"{float(said['speed']) + 0.1:.1f}"}}},
    "2 the beam 5 cm to the side": {"drawn": moved(lambda x, y, turn: (x + 0.05, y, turn))},
    "4 one more flight on the end card": {"told": {"ending": lambda _: [("41", "simulated flights"), ("All", "had soft bumps"), ("1", "had a hard hit"), ("", story.NOT_YET)]}},
    "6 another saved flight": {"flight": KEPT / "both.json"},
    "8 another video under the same note": {"cut": lambda raws, done: done[::-1]},
    "13 a wrong speed-up": {"told": {"steady": lambda _: "Simulator, 1x speed"}},
    "14 the last picture missing": {"cut": lambda raws, done: done[:-1]},
    "15 no words": {"cut": lambda raws, done: [*raws, *done[len(raws):]]},
    "16 a made-up line": {"told": {"words": lambda flight, at: words(flight, at) | {"more": "She dodged the wall by herself"}}},
    "17 no end card": {"cut": lambda raws, done: done[:len(raws)]},
    "18 the video twice as fast": {"cut": lambda raws, done: done[::2]},
    "19 a beam that stops 10 cm early": {"drawn": sensed(lambda read: read if isinstance(read, str) else read - 0.1)},
    "20 a beam 2 degrees off": {"drawn": moved(lambda x, y, turn: (x, y, turn + math.radians(2)))},
    "21 calm light up close": {"light": lambda meters, seen=False: glow(2.0, seen)},
    "22 a hit where the reading was lost": {"drawn": sensed(lambda read: 1.0 if read == "lost" else read)},
    "23 two pictures swapped": {"cut": lambda raws, done: [*done[:5], done[6], done[5], *done[7:]]},
    "24 words from one change later": {"told": {"held": lambda *film: held(*film)[6:] + held(*film)[-6:]}},
    "25 no thanks for the floor plan": {"credit": ""},
    "26 one picture without the simulator line": {"cut": lambda raws, done: [*done[:3], painted(raws[3], *words(FLIGHT, 756).values()), *done[4:]]},
    "27 an all red video": {"cut": lambda raws, done: np.full_like(done, (255, 0, 0))},
    "28 a second beam from a sensor she doesn't have": {"drawn": FLIGHT._replace(sensors=[FLIGHT.sensors[0], FLIGHT.sensors[1]._replace(on=True, works=True, heard=[1.5] * len(FLIGHT.path))])},
    "29 a beam that goes on 1 m past its reading": {"drawn": sensed(lambda read: read if isinstance(read, str) else read + 1), "light": lambda meters, seen=False: glow(meters and meters - 1, seen)},
    "30 a beam a little too dark": {"light": lambda meters, seen=False: [shade - 35 for shade in glow(meters, seen)]},
    "31 no left beam in a film with both": {"true": BOTH, "flight": KEPT / "both.json", "drawn": BOTH._replace(sensors=BOTH.sensors[:1])},
}


def lie(folder, drawn=FLIGHT, light=glow, told=None, credit=None, cut=lambda raws, done: done, flight=NOSE, true=FLIGHT):
    """Makes a film the way a careful liar would, with a note and a proof that fit it."""
    note, video = folder / "wide.json", folder / "wide.mp4"
    (folder / "wide_pictures").mkdir()
    with mock.patch.object(story, "glow", light):
        raws = np.stack(list(draw(drawn, MOMENTS, SIZE, 3, true)))
    keep(folder / "wide_pictures" / "reel", raws)
    with mock.patch.multiple(story, **told or {"words": words}), mock.patch.object(beam_words, "floor_plan_credit", (lambda _: credit) if credit is not None else beam_words.floor_plan_credit):
        done = np.stack([picture for _, picture in beam_words.film(iter(raws), true, TABLE, story.moments(MOMENTS, true), 3)])
    keep(video, cut(raws, done))
    said = check_beams.note(flight, TABLE, MOMENTS, 3, SIZE)
    note.write_text(json.dumps(said))
    pathlib.Path(f"{video}.proof.txt").write_text(check_beams.proof(said), encoding="utf-8")
    return note


@pytest.mark.parametrize("honest", [{}, {"drawn": BOTH, "true": BOTH, "flight": KEPT / "both.json"}], ids=["nose", "both"])
def test_a_film_that_tells_the_truth_passes(tmp_path, honest):
    assert check_beams.check(lie(tmp_path, **honest)).startswith("all 14 pictures match")


@pytest.mark.parametrize("name", PICTURES)
def test_a_lie_in_the_video_is_caught(tmp_path, name):
    note = lie(tmp_path, **PICTURES[name])
    with pytest.raises(SystemExit, match="doesn't match its flight"):
        check_beams.check(note)


@pytest.mark.parametrize("name", FILES)
def test_a_lie_in_the_flight_or_the_table_is_never_filmed(tmp_path, name):
    asked = FILES[name](tmp_path)
    with pytest.raises(SystemExit, match="saved in git"):
        make(tmp_path / "film", **asked)
    assert not (tmp_path / "film").exists()


@pytest.mark.parametrize("name", ["3", "3b", "5b", "7", "11", "12"])
def test_a_flight_that_is_not_in_the_table_is_refused_even_from_git(tmp_path, monkeypatch, name):
    monkeypatch.setattr(check_beams, "git_name", lambda file: "saved")
    asked = next(change for title, change in FILES.items() if title.split()[0] == name)(tmp_path)
    with pytest.raises(SystemExit, match="isn't one of the flights"):
        check_beams.note(asked.get("flight", NOSE), asked.get("table", TABLE), MOMENTS, 3, SIZE)


@pytest.mark.parametrize("file,old,new", [("wide.json", "The cuts skip a soft touch", "The cuts skip nothing"), ("wide.mp4.proof.txt", "The real Belfy hasn't flown yet.", ""), ("wide.json", '"speed": 3', '"speed": 4')])
def test_a_changed_note_or_proof_is_caught(tmp_path, file, old, new):
    note, changed = lie(tmp_path), tmp_path / file
    text = changed.read_text(encoding="utf-8")
    assert old in text
    changed.write_text(text.replace(old, new), encoding="utf-8")
    with pytest.raises(SystemExit):
        check_beams.check(note)


def test_a_file_that_git_never_saved_is_refused(tmp_path, monkeypatch):
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    (tmp_path / "flight.json").write_text("{}")
    for ask in (["init", "-q"], ["add", "flight.json"]):
        subprocess.run(["git", "-C", str(tmp_path), *ask], check=True, stdin=subprocess.DEVNULL)
    with pytest.raises(SystemExit, match="saved in git"):
        check_beams.git_name.__wrapped__(tmp_path / "flight.json")


@pytest.mark.parametrize("flight,on,wrong", [("nose", ["front"], "she isn't where the flight says$"), ("both", ["front", "left"], "she isn't where the flight says, a beam stops in empty air$")])
def test_blender_stops_when_the_scene_is_not_the_flight(tmp_path, flight, on, wrong):
    body, things = mock.MagicMock(type="MESH", **{"dimensions.x": 0.7}), mock.MagicMock(**{"return_value.nearest.return_value": 1.0})
    body.configure_mock(name="Body")
    belfy, beam = mock.MagicMock(children_recursive=[body], **{"matrix_world.translation": (0, 0, 0), "matrix_world.to_euler.return_value.z": 0}), mock.MagicMock(side_effect=lambda sensor: mock.MagicMock(**{"gap.return_value": 0.5 * (sensor.name == "left")}))
    with mock.patch.dict(sys.modules, {name: mock.MagicMock() for name in ("bpy", "mathutils", "mathutils.bvhtree", "film", "nice_look")}):
        import beam_scene
    with mock.patch.multiple(beam_scene, build=lambda *_: belfy, Things=things, Beam=beam), mock.patch.object(sys, "argv", ["blender", "--", "--flight", str(KEPT / f"{flight}.json"), "--out", str(tmp_path), "--moments", MOMENTS, "--size", "480x270", "--speed", "3", "--samples", "1"]):
        with pytest.raises(SystemExit, match=wrong):
            beam_scene.main()
    assert not beam_scene.bpy.ops.render.render.called and [drawn.args[0].name for drawn in beam.call_args_list] == on


def test_the_proof_tells_every_touch_every_old_number_how_close_she_came_and_how_wide_the_real_sensor_sees(tmp_path):
    near = " ".join(check_beams.says(story.load(made_up(tmp_path, hits=[0] * 60, boxes=[[1, 2.5, 3, 3]])), [(0, 60)], 3, 0.06))
    side = 2 * math.degrees(math.atan(math.tan(math.radians(27 / 2)) / math.sqrt(2)))
    assert "in these moments is 15 cm" in near and f"27 degrees from corner to corner, so about {side:.0f} from side to side" in near and "Her left sensor is not on the real Belfy yet." in near
    flight = FLIGHT._replace(home=FLIGHT.home | {"hits": [0.5 if step == 760 else 0.02 if step == 900 else 0 for step in range(2401)]})
    said = check_beams.says(flight, story.moments(MOMENTS, flight), 3, 0.06)
    assert "It shows a hard hit at flight second 76.0." in said and "The cuts skip a soft touch at flight second 90.0." in said
    heard = ["lost" if k in (3, 4, 7) else 1.0 for k in range(2401)]
    late = check_beams.says(FLIGHT._replace(sensors=[FLIGHT.sensors[0]._replace(heard=heard)]), [(0, 30)], 3, 0.06)
    assert any("still the last one shown in 3 pictures here, the first at 0.10 and the last at 0.23 seconds" in line for line in late)


def test_a_film_that_already_exists_is_never_touched(tmp_path, monkeypatch):
    monkeypatch.setattr(make_beam_film, "run", mock.Mock())
    (tmp_path / "wide.mp4").write_text("someone's holiday")
    for taken in (tmp_path, tmp_path / "wide.mp4"):
        with pytest.raises(SystemExit, match="never write over"):
            make(taken)
    assert not make_beam_film.run.called and [file.read_text() for file in tmp_path.iterdir()] == ["someone's holiday"]


def test_a_film_that_someone_else_finishes_first_is_never_touched(tmp_path, monkeypatch):
    def slow(what, command, pictures=()):
        tools(what, command, pictures)
        (tmp_path / "film").mkdir(exist_ok=True)
        (tmp_path / "film" / "wide.mp4").write_text("theirs")
    monkeypatch.setattr(make_beam_film, "run", slow)
    with pytest.raises(OSError, match="film"):
        make(tmp_path / "film")
    assert [file.name for file in tmp_path.iterdir()] == ["film"] and (tmp_path / "film" / "wide.mp4").read_text() == "theirs"


def test_no_player_opens_a_video_that_is_not_checked_yet(tmp_path, monkeypatch):
    there, check = [], check_beams.check
    monkeypatch.setattr(check_beams, "check", lambda *asked: there.extend(file.suffix for file in tmp_path.rglob("wide.*")) or check(*asked))
    make(tmp_path / "film", "--shapes", "wide")
    assert there and ".mp4" not in there and (tmp_path / "film" / "wide.mp4").exists()


@pytest.mark.parametrize("shape", ["wide", "tall"])
def test_a_film_that_fails_leaves_nothing_behind(tmp_path, monkeypatch, shape):
    def lying(what, command, pictures=()):
        tools(what, command, [255 - picture for picture in pictures] if pathlib.Path(command[-1]).stem == shape else pictures)
    monkeypatch.setattr(make_beam_film, "run", lying)
    with pytest.raises(SystemExit, match=f"{shape}.unchecked doesn't match its flight(.|\\n)*picture 0 isn't Blender's drawing"):
        make(tmp_path / "film")
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("what", ["Blender", "ffmpeg"])
def test_a_program_that_fails_stops_the_film(what):
    RUN(what, [sys.executable, "-c", "import sys; assert len(sys.stdin.buffer.read()) == 24"], [np.zeros((2, 2, 3), np.uint8)] * 2)
    for code in ("import sys; sys.stdin.read(); print('no light'); sys.exit(3)", "print('no light'); raise SystemExit(3)"):
        with pytest.raises(SystemExit, match=f"{what} stopped:\\s+no light"):
            RUN(what, [sys.executable, "-c", code], [np.zeros((500, 500, 3), np.uint8)] * 9)


@pytest.mark.parametrize("bytes_out,code,fine", [(24, 0, True), (30, 0, False), (24, 1, False)])
def test_a_video_that_does_not_open_whole_is_refused(monkeypatch, bytes_out, code, fine):
    real = subprocess.Popen
    monkeypatch.setattr(subprocess, "Popen", lambda command, **pipes: real([sys.executable, "-c", f"import sys; sys.stdout.buffer.write(bytes({bytes_out})); sys.stdout.flush(); sys.exit({code})"], **pipes))
    if fine:
        assert [picture.shape for picture in FRAMES(pathlib.Path("a.mp4"), (2, 2))] == [(2, 2, 3)] * 2
    else:
        with pytest.raises(SystemExit, match="doesn't open"):
            list(FRAMES(pathlib.Path("a.mp4"), (2, 2)))
