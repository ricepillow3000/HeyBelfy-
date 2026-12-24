"""Checks a finished beam film against the flight it says it shows. make_beam_film.py keeps no film that fails here.

Run: python sim/blender/check_beams.py FOLDER/wide.json
There is one rule: work out from the saved flight what the film must be, then compare. It needs wide.mp4, wide.mp4.proof.txt and wide_pictures (what Blender drew) next to the note.
The flight and the table have to be the ones saved in git, and the flight has to be one of the table's own. The note and the proof have to say exactly what they would say if they were written again now.
Every picture of the video has to be Blender's drawing with the flight's words on it. Along the line where the flight says her beam is, every 3 cm in plain sight has to have the light of that reading (every 16 cm for a beam with gaps), and so does the ball of light at its end.
Measured on the two public videos and on lies drawn by Blender: honest light is at most 23 of 255 off, a beam 5 cm to the side 58 or more, and one that ends 10 cm early 31 to 69 in 4 of 5 pictures. Honest words are at most 20 off, one wrong number 100 or more. No other line of light may start at her skin or go on past a reading: half a meter of an honest room is at most 16 brighter there than its sides, and STRAY is the limit. A solid beam drawn by Blender went over it in 10 of 13 pictures.
BLIND is what it can't see, and it says so every time. It also can't check the lines somebody adds by hand under the proof.
"""
import itertools
import json
import math
import pathlib
import subprocess
import sys

import beam_camera
import beam_story as story
import beam_words
import numpy as np
from plan_house import as_home

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "sim" / "runs" / "real_body"))
import beam_film

SQUARE, SAME, SAME_LIGHT, BALL, PIECE, STRAY, SIDES = 4, 40, 30, 0.03, {True: 3, False: 16}, 20, np.array([-0.115, -0.105, 0.105, 0.115])[:, None, None]
BLIND = "The check can't see an extra beam that is dashed, starts behind her or hides under the words, other paint away from her beam, or a beam 5 cm short. Blender measures the scene and stops the short one."


def git_name(file):
    """The name git has for what is in a file. It is the same on every computer."""
    file = pathlib.Path(file).resolve()
    now, kept = (subprocess.run(["git", "-C", str(file.parent), *ask], check=False, capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout for ask in (("hash-object", file.name), ("rev-parse", f"HEAD:./{file.name}")))
    if not now or now != kept:
        raise SystemExit(f"{file} isn't the one saved in git")
    return now.strip()


def says(flight, stretches, speed, hard):
    """What the film's proof owns up to, in plain words."""
    nose, home = flight.sensors[0], flight.home
    near = min(math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)) for first, last in stretches for x, y, _ in flight.path[first:last] for x0, y0, x1, y1 in home["boxes"]) - flight.radius
    shown = zip([at for moment in story.pictures(stretches, speed) for at in moment], story.held(stretches, speed), strict=True)
    late = [k / story.FPS for k, moments in enumerate(shown) if [story.hit(nose, story.step_of(at)) is None for at in moments] == [True, False]]
    touches = [f"{'It shows' if any(a < last and b >= first for first, last in stretches) else 'The cuts skip'} a {'hard hit' if fastest > hard else 'soft touch'} at flight second {a * story.DT:.1f}."
               for a, b, fastest in beam_film.touches(home["hits"]) if b >= stretches[0][0] and a < stretches[-1][1]]
    return [f"This is a simulator. {story.NOT_YET}",
            f"Her seal look is a drawing. The real Belfy is parts on a bench today, with no balloon yet. She is drawn {200 * flight.radius:.1f} cm across, the size of the body that flew.",
            "The beam follows every saved step, and it shows what she heard, noise and lost readings too. The numbers and the words change together 5 times a second, so people can read them, and each time they all come from one saved step. The words never say why she did something, because the flight can't tell.",
            f"When a reading is lost, or nothing is within {nose.reach_m:g} m, the beam turns pale gray right away. The card can take up to 0.2 seconds to catch up, and the same goes when the reading comes back."
            + (f" Because of that, the number is still the last one shown in {len(late)} pictures here, the first at {late[0]:.2f} and the last at {late[-1]:.2f} seconds." if late else ""),
            "\"Clear ahead\" only talks about where her sensor looks. She can drift backward or sideways at the same time.",
            f"The film runs {speed:g} times as fast as the flight, and the camera stands still in every shot, so all the moving is hers. The speed number is her true one in the simulator, and her size, push and drag there are still our best guesses.",
            "She touches or slides along something in these moments." if near < 0.01 else f"The closest her skin comes to anything in these moments is {100 * near:.0f} cm, worked out from her path and the walls and furniture of the flight.",
            *touches,
            f"A hard hit is one faster than {100 * hard:g} cm a second. Every other touch counts as a soft bump.",
            "The simulator measures one thin line for each sensor, so the beam is a thin line. The real sensor sees a square cone, 27 degrees from corner to corner, so about 19 from side to side. The film doesn't draw that cone, because the simulator doesn't use it.",
            f"The simulator is flat and knows no height, so low furniture stops her sensor like a wall. We picked {story.HIGH:g} m for the drawing, because every beam that hit something in these moments then ends on a drawn wall, person or piece of furniture. Blender checks that on every picture.",
            "The evening light and the colors of the beams are only for the film. The real sensor's light can't be seen.",
            BLIND,
            *(f"Her {sensor.name} sensor is not on the real Belfy yet." for sensor in flight.sensors if not sensor.works),
            *([home["real"]["credits"] + " We changed the plan and picked and placed the furniture ourselves."] if "real" in home else [])]


def note(flight_file, table_file, moments, speed, size):
    """Everything a film's note has to say. It stops when the flight or the table can't be trusted."""
    files = {"flight": pathlib.Path(flight_file).resolve(), "table": pathlib.Path(table_file).resolve()}
    saved = {f"{name}_in_git": git_name(file) for name, file in files.items()}
    flight, table = story.load(files["flight"]), json.loads(files["table"].read_text(encoding="utf-8"))
    row = beam_film.row(flight.home)
    if row["lies"] or not any(row in setting["rows"] for setting in table.values() if isinstance(setting, dict)):
        raise SystemExit(f"{flight_file} isn't one of the flights in {table_file}, or its numbers don't fit together")
    return {**{name: file.relative_to(ROOT).as_posix() for name, file in files.items()}, **saved, "moments": moments, "speed": speed, "size": size, "says": says(flight, story.moments(moments, flight), speed, table["hard_is_over_m_s"])}


def proof(said):
    """The words of the proof next to the video. Lines somebody adds by hand go under these."""
    return "\n".join(["made by: sim/blender/make_beam_film.py", f"from: {said['flight']}", f"from: {said['table']}", *said["says"]]) + "\n"


def frames(source, size, *how):
    """Every picture of a video, or of a folder of drawings."""
    wide, tall = size
    with subprocess.Popen(["ffmpeg", "-loglevel", "error", *how, "-i", str(source), "-f", "rawvideo", "-pix_fmt", "rgb24", "-r", str(story.FPS), "-"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE) as ffmpeg:
        while len(data := ffmpeg.stdout.read(wide * tall * 3)) == wide * tall * 3:
            yield np.frombuffer(data, np.uint8).reshape(tall, wide, 3)
        if data or ffmpeg.wait():
            raise SystemExit(f"{source} doesn't open as pictures of {wide} by {tall}")


def drawn(note_file, size):
    return frames(note_file.with_name(f"{note_file.stem}_pictures") / "%04d.png", size, "-framerate", str(story.FPS))


def far_off(one, two):
    """The biggest difference between two pictures, over little squares, so the blur of the video doesn't count."""
    tall, wide = (side // SQUARE for side in one.shape[:2])
    off = (one.astype(float) - two)[:tall * SQUARE, :wide * SQUARE]
    return np.abs(off.reshape(tall, SQUARE, wide, SQUARE, 3).mean((1, 3))).max()


def linear(color):
    """From picture color to light. The other way is shown()."""
    return (light := (np.asarray(color) / 255) ** 2.2) / (1.02 - light)


def shown(light):
    return 255 * (1.02 * light / (1 + light)) ** (1 / 2.2)


def line(flight, sensor, at):
    """Where the flight says this beam is: every centimeter of it, how far each one is from her skin, and its way."""
    x, y, turn = story.spot_of(flight, at)
    read, way = story.hit(sensor, story.step_of(at)), np.array(story.way_of(sensor, turn))
    along = np.arange(0.005, sensor.reach_m if read is None else read, 0.01)
    return np.array([x, y, story.HIGH]) + (flight.radius + along)[:, None] * way, along, way


def colors(picture, words, view, spots, hide):
    """The picture at these places, and where no words and nothing in hide is. hide has what to leave out as (places, meters around them)."""
    tall, wide = words.shape
    across, down, big = beam_camera.project(view, spots, wide / tall)
    u, v = (across * wide).round(), (down * tall).round()
    fine = (big > 0) & (u >= 0) & (u < wide) & (v >= 0) & (v < tall)
    for places, around in hide:
        x, y, near = beam_camera.project(view, places, wide / tall)
        fine &= (np.hypot(u[..., None] - x * wide, v[..., None] - y * tall) > around * near * wide).all(axis=-1)
    u, v = np.where(fine, u, 0).astype(int), np.where(fine, v, 0).astype(int)
    return picture[v, u].astype(float), fine & ~words[v, u]


def side_of(points, way, eye):
    """How the camera sees each point, and which way is sideways from the line there."""
    sight = (points - eye) / np.linalg.norm(points - eye, axis=-1, keepdims=True)
    side = np.cross(way, sight)
    return sight, side / np.maximum(np.linalg.norm(side, axis=-1, keepdims=True), 1e-9)


def stray_lies(picture, words, flight, at, view):
    """Looks for a line of light that isn't one of her beams, in every direction from her skin and past the end of every reading. Only the first meter counts, because a table edge far away can shine like a beam. Measuring how far every spot is from her own beams is slow, so only the bright lines get that."""
    (x, y, turn), on = story.spot_of(flight, at), [sensor for sensor in flight.sensors if sensor.on]
    left, begin = np.array([(degrees, 0) for degrees in range(360)] + [(sensor.left_deg, read) for sensor in on if (read := story.hit(sensor, story.step_of(at))) is not None]).T
    her, ways = np.array([x, y, story.HIGH]), np.stack([np.cos(turn + np.radians(left)), np.sin(turn + np.radians(left)), 0 * left], axis=-1)[:, None]
    points = her + (flight.radius + begin[:, None] + np.arange(0.01, 1, 0.02))[..., None] * ways
    spots = np.stack([points, *(points + SIDES[..., None] * side_of(points, ways, np.array(view.eye))[1])])
    hers = [(her[None], 1.1 * flight.radius), *((line(flight, sensor, at)[0][::4], 1.5 * story.GLOW) for sensor in on)]

    def shine(rays, hide):
        light, fine = colors(picture, words, view, spots[:, rays], hide)
        return np.where(fine.all(axis=0), (light[0] - light[1:].max(0)).min(-1), 0)

    def bright(shining):
        return np.lib.stride_tricks.sliding_window_view(shining, 25, axis=1).mean(-1).max(1) > STRAY
    maybe = np.flatnonzero(bright(np.maximum(shine(slice(None), []), 0)))
    for k in maybe[bright(shine(maybe, hers))]:
        yield f"there is a beam {left[k]:g} degrees to her left, {begin[k]:.2f} m from her skin, that she doesn't have"


def beam_lies(picture, words, flight, sensor, at, view, boxes):
    """Follows the line where the flight says this beam is, and compares its light with the picture. What is behind a see-through beam is somewhere between what is on its two sides."""
    step, eye = story.step_of(at), np.array(view.eye)
    (points, along, way), read = line(flight, sensor, at), story.hit(sensor, step)
    if not len(along):
        return
    her, (sight, side) = np.array([*story.spot_of(flight, at)[:2], story.HIGH]), side_of(points, way, eye)
    others = [(line(flight, other, at)[0], 1.2 * story.GLOW) for other in flight.sensors if other.on and other is not sensor]

    def in_front(spots):
        """True where neither the home nor she stands between a place and the camera."""
        way_there = spots - eye
        nearest = np.clip(((her - eye) * way_there).sum(-1, keepdims=True) / (way_there ** 2).sum(-1, keepdims=True), 0, 1)
        behind_her = (nearest[..., 0] < 1) & (np.linalg.norm(eye + nearest * way_there - her, axis=-1) < 1.1 * flight.radius)
        return beam_camera.clear(eye, spots, boxes) & ~behind_her
    (middle, fine), (walls, open_walls) = (colors(picture, words, view, spots, others) for spots in (points, points + SIDES * side))
    slant = sight @ way
    skin = along - story.GLOW * slant / np.sqrt(np.maximum(1 - slant ** 2, 1e-9))
    solid, light = np.array([story.solid(sensor, step, meters) for meters in skin])[:, None], linear(story.glow(read, seen=True))
    dark, bright = (shown((1 - solid) * linear(wall) + solid * light) for wall in (walls.min(0), walls.max(0)))
    wrong, in_sight = np.maximum(np.maximum(dark - middle, middle - bright), 0), np.flatnonzero(fine & open_walls.all(axis=0) & in_front(points))
    for piece in np.array_split(in_sight, max(1, len(in_sight) // PIECE[sensor.works])):
        if len(piece) and (off := wrong[piece].mean(0).max()) > SAME_LIGHT:
            yield f"the {sensor.name} beam isn't what she heard, {along[piece[0]]:.2f} m from her skin ({off:.0f} off)"
    ball = points[-1] + np.array([[-BALL], [BALL]]) * side[-1] - 0.04 * sight[-1]
    lit, fine = colors(picture, words, view, ball, others)
    off = np.abs(lit - story.glow(read, seen=True)).max()
    if read is not None and sensor.works and (fine & in_front(ball)).all() and off > SAME_LIGHT:
        yield f"the light at the end of the {sensor.name} beam isn't {read:.2f} m from her skin ({off:.0f} off)"


def check(note_file, ending=".mp4"):
    """Stops with every lie it finds in a film. If there are none, it tells how many pictures it looked at and what it can't see."""
    note_file = pathlib.Path(note_file)
    said, video = json.loads(note_file.read_text(encoding="utf-8")), note_file.with_suffix(ending)
    true = note(ROOT / said["flight"], ROOT / said["table"], said["moments"], said["speed"], said["size"])
    lies = [f"the note is wrong about {key}" for key in {**said, **true} if said.get(key) != true.get(key)]
    if not note_file.with_suffix(".mp4.proof.txt").read_text(encoding="utf-8").startswith(proof(true)):
        lies.append("the proof next to the video doesn't say what it has to")
    flight, (wide, tall) = story.load(ROOT / said["flight"]), said["size"]
    stretches, home = story.moments(said["moments"], flight), as_home(flight.home, "inside")
    steps = story.pictures(stretches, said["speed"])
    every, views, boxes = [at for stretch in steps for at in stretch], beam_camera.plan(home, flight, steps, wide / tall), beam_camera.solids(home)
    must = beam_words.film(drawn(note_file, said["size"]), flight, ROOT / said["table"], stretches, said["speed"])
    for k, (pair, picture) in enumerate(itertools.zip_longest(must, frames(video, said["size"]))):
        if pair is None or picture is None:
            lies.append(f"the video has too {'many' if pair is None else 'few'} pictures")
            break
        raw, done = pair
        if (off := far_off(done, picture)) > SAME:
            lies.append(f"picture {k} isn't Blender's drawing with the flight's words on it ({off:.0f} off)")
        if raw is None:
            continue
        words = (raw != done).any(axis=2)
        lies += [f"picture {k}: {lie}" for found in (stray_lies(picture, words, flight, every[k], views[k]), *(beam_lies(picture, words, flight, sensor, every[k], views[k], boxes) for sensor in flight.sensors if sensor.on)) for lie in found]
    if lies:
        raise SystemExit("\n".join([f"{video} doesn't match its flight, so don't use it. {len(lies)} things are wrong:", *lies[:40]]))
    return f"all {len(every)} pictures match the flight. {BLIND}"


if __name__ == "__main__":
    print(check(sys.argv[1]))
