"""Makes the beam film from one saved flight, wide for the website and tall for phones. Every beam and number is that flight's own.

    python sim/blender/make_beam_film.py FLIGHT.json TABLE.json FOLDER --moments 75-87.1,150.8-163.3 [--shapes wide,tall] [--speed 2] [--percent 100] [--samples 16] [--blenders 2] [--note "Why these moments"]

FLIGHT is a flight from sim/runs/real_body/trip.py, TABLE the count of every flight flown (beam_film/table.json there). --moments are the flight seconds to show, and they always show in the order they happened. Each --note goes into the proof note.
--speed is how much faster than the flight it runs. Without it, it takes the lowest speed-up where anyone sees her move within 2 seconds.
FOLDER gets wide.mp4 and tall.mp4, their pictures, a .json for each with everything the film shows, and a proof note beside each file. check_beams.py has to pass, or it stops.
Stop it any time and run it again: it only draws what is missing.
"""
import argparse
import hashlib
import itertools
import json
import math
import pathlib
import subprocess

import beam_camera
import beam_story as story
import beam_words
import check_beams
from PIL import Image
from plan_house import floor_plan_credit

HERE = pathlib.Path(__file__).resolve().parent
BLENDER = "C:/Users/john4/Tools/blender-5.3.1-windows-x64/blender.exe"
SHAPES = {"wide": (1920, 1080), "tall": (1080, 1920)}
ENDING, MELT = 3.0, 12
RECIPE = ("beam_story.py", "beam_camera.py", "beam_scene.py", "film.py", "nice_look.py", "plan_house.py")


def sha(file):
    return hashlib.sha256(pathlib.Path(file).read_bytes()).hexdigest()


def record(flight_file, table, stretches, speed, size, pictures, ending):
    return {"flight": str(pathlib.Path(flight_file).resolve()), "flight_sha256": sha(flight_file), "table": str(pathlib.Path(table).resolve()), "table_sha256": sha(table),
            "stretches": [list(s) for s in stretches], "speed": speed, "size": list(size), "ending_pictures": round(ENDING * story.FPS), "ending": ending, "pictures": pictures}


def draw(flight_file, folder, stretches, size, a):
    """Runs the Blenders, each on its own share of the pictures."""
    folder.mkdir(parents=True, exist_ok=True)
    seconds = ",".join(f"{first * story.DT:g}-{last * story.DT:g}" for first, last in stretches)
    recipe, kept = json.dumps([sha(flight_file), seconds, size, a.speed, a.samples, a.percent, [sha(HERE / name) for name in RECIPE]]), folder / "recipe.json"
    if kept.exists() and kept.read_text(encoding="utf-8") != recipe:
        raise SystemExit(f"{folder} holds pictures of another film. Pick an empty folder.")
    kept.write_text(recipe, encoding="utf-8")
    running = []
    for k in range(a.blenders):
        log = (folder / f"blender{k}.log").open("w", encoding="utf-8")
        running.append((subprocess.Popen([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(HERE / "beam_scene.py"), "--", "--flight", str(flight_file), "--out", str(folder), "--moments", seconds,
                                          "--size", f"{size[0]}x{size[1]}", "--speed", str(a.speed), "--samples", str(a.samples), "--percent", str(a.percent), "--share", f"{k + 1}/{a.blenders}"],
                                         stdin=subprocess.DEVNULL, stdout=log, stderr=log), log))
    for blender, log in running:
        failed = blender.wait()
        log.close()
        if failed:
            raise SystemExit(f"Blender stopped:\n{pathlib.Path(log.name).read_text(encoding='utf-8', errors='replace')[-2000:]}")


def finish(flight, folder, table, stretches, a, video):
    """Puts the words on every picture, adds the end card and writes the video. Gives back what every picture says."""
    files, said, encoder = sorted(folder.glob("[0-9]*.png")), [], None

    def send(picture):
        nonlocal encoder
        if not encoder:
            encoder = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{picture.width}x{picture.height}", "-r", str(story.FPS), "-i", "-",
                                        "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video)], stdin=subprocess.PIPE)
        encoder.stdin.write(picture.tobytes())
    for k, (file, held) in enumerate(zip(files, story.held(stretches, a.speed), strict=True)):
        seen, raw = json.loads(file.with_suffix(".json").read_text(encoding="utf-8")), Image.open(file).convert("RGB")
        done, words = beam_words.write(raw, flight, held, k, a.speed)
        said.append(seen | words | {"words_at": held})
        send(done)
    card, last = beam_words.close(raw, story.ending(table), floor_plan_credit(flight.home))
    for k in range(round(ENDING * story.FPS)):
        send(Image.blend(done, card, min(1, (k + 1) / MELT)))
    encoder.stdin.close()
    if encoder.wait():
        raise SystemExit("ffmpeg could not make the film")
    return said, last["words"], card.size


def proof(file, came_from, *notes):
    pathlib.Path(f"{file}.proof.txt").write_text("\n".join([f"made by: {pathlib.Path(__file__).resolve()}", *(f"from: {pathlib.Path(source).resolve()}" for source in came_from), *notes]) + "\n", encoding="utf-8")


def closest(flight, stretches):
    """The smallest gap between her round skin and any box of the flight. The flight's own touches miss a slow slide along a wall."""
    return min(math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)) for first, last in stretches for x, y, _ in flight.path[first:last] for x0, y0, x1, y1 in flight.home["boxes"]) - flight.radius


def skipped(flight, stretches, hard):
    """Every touch that a cut between two moments leaves out, in words."""
    hits, told = flight.home.get("hits", []), []
    for one, two in zip(stretches, stretches[1:]):
        for touched, steps in itertools.groupby(range(one[1], min(two[0], len(hits))), key=lambda k: hits[k] > 0):
            if touched:
                steps = list(steps)
                told.append(f"a {'hard hit' if max(hits[k] for k in steps) > hard else 'soft touch'} at flight second {steps[0] * story.DT:.1f}")
    return told


def notes(flight, table, speed, stretches):
    home = flight.home
    hard = json.loads(pathlib.Path(table).read_text(encoding="utf-8")).get("hard_is_over_m_s", 0.06)
    near = closest(flight, stretches)
    shown = zip([at for moment in story.pictures(stretches, speed) for at in moment], story.held(stretches, speed), strict=True)
    late = [k / story.FPS for k, moments in enumerate(shown) if [story.hit(flight.sensors[0], story.step_of(at)) is None for at in moments] == [True, False]]
    return [f"This is a simulator. {story.NOT_YET}",
            f"Her seal look is a drawing. The real Belfy is parts on a bench today, with no balloon yet. She is drawn {200 * flight.radius:.1f} cm across, the size of the body that flew.",
            "The beam follows every saved step, and it shows what she heard, noise and lost readings too. The numbers and the words change together 5 times a second, so people can read them, and each time they all come from one saved step. The words never say why she did something, because the flight can't tell.",
            f"When a reading is lost, or nothing is within {flight.sensors[0].reach_m:g} m, the beam turns pale gray right away. The card can take up to 0.2 seconds to catch up, and the same goes when the reading comes back."
            + (f" Because of that, the number is still the last one shown in {len(late)} pictures here, the first at {late[0]:.2f} and the last at {late[-1]:.2f} seconds." if late else ""),
            "\"Clear ahead\" only talks about where her sensor looks. She can drift backward or sideways at the same time.",
            f"The film runs {speed:g} times as fast as the flight, and the camera stands still in every shot, so all the moving is hers. The speed number is her true one in the simulator, and her size, push and drag there are still our best guesses.",
            "She touches or slides along something in these moments." if near < 0.01 else f"The closest her skin comes to anything in these moments is {100 * near:.0f} cm, worked out from her path and the walls and furniture of the flight.",
            *([f"The cuts skip {' and '.join(missed)}."] if (missed := skipped(flight, stretches, hard)) else []),
            f"A hard hit is one faster than {100 * hard:g} cm a second. Every other touch counts as a soft bump.",
            "The simulator measures one thin line for each sensor, so the beam is a thin line. The real sensor sees a cone about 27 degrees wide. The film doesn't draw that cone, because the simulator doesn't use it.",
            f"The simulator is flat and knows no height, so low furniture stops her sensor like a wall. We picked {beam_camera.HIGH:g} m for the drawing, because every beam that hit something in these moments then ends on a drawn wall, person or piece of furniture. The checker looks at that on every picture.",
            "The evening light and the colors of the beams are only for the film. The real sensor's light can't be seen.",
            *(f"Her {sensor.name} sensor is not on the real Belfy yet." for sensor in flight.sensors if not sensor.works),
            *([home["real"]["credits"] + " We changed the plan and picked and placed the furniture ourselves."] if "real" in home else [])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("flight")
    ap.add_argument("table")
    ap.add_argument("folder", type=pathlib.Path)
    ap.add_argument("--shapes", default="wide,tall")
    ap.add_argument("--moments", required=True)
    ap.add_argument("--speed", type=float)
    ap.add_argument("--percent", type=int, default=100)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--blenders", type=int, default=2)
    ap.add_argument("--note", action="append", default=[])
    a = ap.parse_args()
    flight, stretches = story.load(a.flight), sorted(story.moments(a.moments))
    a.speed = a.speed or story.pace(flight, stretches)
    if not 1 <= a.speed <= story.FASTEST:
        ap.error(f"the film may run 1 to {story.FASTEST} times as fast as the flight")
    for shape in a.shapes.split(","):
        pictures, video, told = (a.folder / name for name in (f"{shape}_pictures", f"{shape}.mp4", f"{shape}.json"))
        draw(a.flight, pictures, stretches, SHAPES[shape], a)
        said, ending, size = finish(flight, pictures, a.table, stretches, a, video)
        film = record(a.flight, a.table, stretches, a.speed, size, said, ending)
        told.write_text(json.dumps(film), encoding="utf-8")
        if found := check_beams.lies(film) + check_beams.video_lies(film, video):
            raise SystemExit("\n".join([f"{video} doesn't match its flight, so don't use it:", *found[:20]]))
        proof(video, (a.flight, a.table), *notes(flight, a.table, a.speed, stretches), *a.note)
        proof(told, (a.flight, a.table))
        print(f"{video} matches its flight on all {len(said)} pictures", flush=True)


if __name__ == "__main__":
    main()
