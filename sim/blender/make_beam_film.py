"""Makes the beam film from one saved flight, wide for the website and tall for phones. Every beam and number is that flight's own.

    python sim/blender/make_beam_film.py FLIGHT.json TABLE.json FOLDER --moments 75-87.1,150.8-163.3 [--shapes wide,tall] [--speed 2] [--samples 16] [--note "Why these moments"]

FLIGHT is a flight from sim/runs/real_body/trip.py, TABLE the count of every flight flown (beam_film/table.json there). Both have to be saved in git. --moments are the flight seconds to show. Each --note goes at the end of the proof.
--speed is how much faster than the flight it runs. Without it, it takes the lowest speed-up where anyone sees her move within 2 seconds.
FOLDER has to be new or empty. Everything gets made and checked (check_beams.py) in another folder beside it, which takes the name FOLDER as the very last step. If anything goes wrong, FOLDER stays as it was and nothing is kept. A video is called .unchecked until it passes, so no player opens one that a power cut left behind.
"""
import argparse
import json
import pathlib
import subprocess
import tempfile

import beam_story as story
import beam_words
import check_beams

BLENDER = "C:/Users/john4/Tools/blender-5.3.1-windows-x64/blender.exe"
SHAPES = {"wide": [1920, 1080], "tall": [1080, 1920]}


def run(what, command, pictures=()):
    """Runs a program, hands it the pictures, and stops when it fails."""
    with tempfile.TemporaryFile() as log, subprocess.Popen(command, stdin=subprocess.PIPE, stdout=log, stderr=log) as program:
        try:
            for picture in pictures:
                program.stdin.write(picture.tobytes())
            program.stdin.close()
        except OSError:
            program.kill()
        if program.wait():
            log.seek(0)
            raise SystemExit(f"{what} stopped:\n{log.read().decode(errors='replace')[-2000:]}")


def make(folder, shape, size, a):
    """Draws one video, writes its note and its proof, and checks it."""
    said = check_beams.note(a.flight, a.table, a.moments, a.speed, size)
    video, told, flight = folder / f"{shape}.unchecked", folder / f"{shape}.json", story.load(a.flight)
    (folder / f"{shape}_pictures").mkdir()
    run("Blender", [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(pathlib.Path(__file__).resolve().parent / "beam_scene.py"), "--", "--flight", str(a.flight), "--out", str(folder / f"{shape}_pictures"),
                    "--moments", a.moments, "--size", f"{size[0]}x{size[1]}", "--speed", str(a.speed), "--samples", str(a.samples)])
    run("ffmpeg", ["ffmpeg", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", str(story.FPS), "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-f", "mp4", str(video)],
        (done for _, done in beam_words.film(check_beams.drawn(told, size), flight, a.table, story.moments(a.moments, flight), a.speed)))
    told.write_text(json.dumps(said | check_beams.fingerprint(video)), encoding="utf-8")
    (folder / f"{shape}.mp4.proof.txt").write_text(check_beams.proof(said) + "".join(f"{line}\n" for line in a.note), encoding="utf-8")
    print(f"{shape}: all {check_beams.check(told, '.unchecked')} pictures match the flight", flush=True)
    video.rename(folder / f"{shape}.mp4")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("flight", type=pathlib.Path)
    ap.add_argument("table", type=pathlib.Path)
    ap.add_argument("folder", type=pathlib.Path)
    ap.add_argument("--shapes", default="wide,tall")
    ap.add_argument("--moments", required=True)
    ap.add_argument("--speed", type=float)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--note", action="append", default=[])
    a = ap.parse_args()
    a.folder = a.folder.resolve()
    if a.folder.exists() and (not a.folder.is_dir() or any(a.folder.iterdir())):
        raise SystemExit(f"{a.folder} already has something in it, and I never write over it. Pick a new folder.")
    flight = story.load(a.flight)
    a.speed = a.speed or story.pace(flight, story.moments(a.moments, flight))
    a.folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f"{a.folder.name}_unfinished_", dir=a.folder.parent) as unfinished:
        made = pathlib.Path(unfinished) / "film"
        made.mkdir()
        for shape in a.shapes.split(","):
            make(made, shape, SHAPES[shape], a)
        if a.folder.exists():
            a.folder.rmdir()
        made.rename(a.folder)


if __name__ == "__main__":
    main()
