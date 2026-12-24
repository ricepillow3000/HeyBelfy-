"""Draws every picture for one film day, a few Blenders at a time. Run it again after a stop and it only draws what is missing.

    python sim/blender/draw_film.py DAY.json FOLDER [--samples 16] [--percent 100] [--blenders 2]
    python sim/python/film_day.py make DAY.json FOLDER FILM.mp4

film.py plans every camera once and saves the home as FOLDER/home.blend. All the Blenders open that one, so the cuts are the same no matter how the pictures are shared out.
The pictures have no words on them. film_day.py puts all the words on afterwards, so new words never need new pictures.
"""
import argparse
import contextlib
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time
from itertools import pairwise

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "python"))
import film_day

BLENDER = ["C:/Users/john4/Tools/blender-5.3.1-windows-x64/blender.exe"]
LOOK_AGAIN = 5
GRAPHICS_CARD = f"import sys; sys.path.insert(0, {str(HERE)!r}); import film; film.use_graphics_card()"
PNG_END = b"IEND\xaeB`\x82"
AHEAD_OF_HELPERS = getattr(subprocess, "ABOVE_NORMAL_PRIORITY_CLASS", 0)


def whole(picture):
    if not picture.exists() or picture.stat().st_size < len(PNG_END):
        return False
    with picture.open("rb") as f:
        f.seek(-len(PNG_END), os.SEEK_END)
        return f.read() == PNG_END


def ranges(frames):
    edges = [0, *(k for k, (a, b) in enumerate(pairwise(frames), 1) if b != a + 1), len(frames)]
    return [(frames[a], frames[b - 1]) for a, b in pairwise(edges)]


def save_home(day_file, frames, folder, samples, percent):
    home = folder / "home.blend"
    done = subprocess.run([*BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(HERE / "film.py"), "--", "--trip", str(day_file), "--look", "home", "--view", "inside", "--bare",
                           "--frames", frames, "--samples", str(samples), "--percent", str(percent), "--save", str(home)], check=False, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode or not home.exists():
        raise SystemExit(f"Blender could not build the home:\n{(done.stdout + done.stderr)[-2000:]}")
    shutil.copy(f"{home}.proof.txt", folder / "film.proof.txt")


def share_out(folder, frames, blenders):
    running, size = [], -(-len(frames) // blenders)
    for k in range(0, len(frames), size):
        asked = [word for a, b in ranges(frames[k:k + size]) for word in ("-s", str(a), "-e", str(b), "-a")]
        log = folder / f"blender{len(running)}.log"
        with log.open("w", encoding="utf-8") as said:
            running.append((subprocess.Popen([*BLENDER, "-b", str(folder / "home.blend"), "--python-exit-code", "1", "--python-expr", GRAPHICS_CARD, "-o", str(folder / "####"), *asked],
                                             stdin=subprocess.DEVNULL, stdout=said, stderr=said, creationflags=AHEAD_OF_HELPERS), log))
    return running


def draw(day_file, folder, samples, percent, blenders):
    day_file, folder = pathlib.Path(day_file).resolve(), pathlib.Path(folder).resolve()
    day = json.loads(day_file.read_text(encoding="utf-8"))
    asked = film_day.frames(film_day.plan(day), day["dt"])
    wanted = [frame for part in asked.split(",") for first, last in [part.split("-")] for frame in range(int(first), int(last) + 1)]
    made_from = hashlib.sha256(b"".join(file.read_bytes() for file in (day_file, *sorted(set(HERE.glob("*.py")) - {pathlib.Path(__file__).resolve()})))).hexdigest()
    recipe, kept = json.dumps({"made_from": made_from, "frames": asked, "samples": samples, "percent": percent}), folder / "recipe.json"
    if kept.exists() and kept.read_text(encoding="utf-8") != recipe:
        raise SystemExit(f"{folder} holds pictures of a different day, size or look. Pick an empty folder.")
    folder.mkdir(parents=True, exist_ok=True)
    if not kept.exists():
        if any(folder.glob("*.png")):
            raise SystemExit(f"{folder} holds pictures of a different film. Pick an empty folder.")
        save_home(day_file, asked, folder, samples, percent)
        kept.write_text(recipe, encoding="utf-8")

    def missing():
        return [frame for frame in wanted if not whole(folder / f"{frame:04d}.png")]
    todo, began = missing(), time.monotonic()
    running = share_out(folder, todo, blenders) if todo else []
    try:
        while running:
            for blender, log in running:
                if blender.poll():
                    raise SystemExit(f"Blender stopped:\n{log.read_text(encoding='utf-8', errors='replace')[-2000:]}")
            drawing = [blender for blender, _ in running if blender.poll() is None]
            if not drawing:
                break
            with contextlib.suppress(subprocess.TimeoutExpired):
                drawing[0].wait(LOOK_AGAIN)
            left = len(missing())
            if left < len(todo):
                print(f"{len(wanted) - left} of {len(wanted)} pictures, about {(time.monotonic() - began) / (len(todo) - left) * left / 60:.0f} minutes left", flush=True)
    finally:
        for blender, _ in running:
            blender.kill()
    if lost := missing():
        raise SystemExit(f"{len(lost)} picture{'s are' if len(lost) > 1 else ' is'} missing: {', '.join(map(str, lost[:20]))}")
    print(f"all {len(wanted)} pictures are in {folder}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("day")
    ap.add_argument("folder")
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--percent", type=int, default=100)
    ap.add_argument("--blenders", type=int, default=2)
    a = ap.parse_args()
    draw(a.day, a.folder, a.samples, a.percent, a.blenders)


if __name__ == "__main__":
    main()
