"""Draws every picture for one film day, a few Blenders at a time. Run it again after a stop and it only draws what is missing.

    python sim/blender/draw_film.py DAY.json FOLDER [--samples 16] [--percent 100] [--blenders 2]
    python sim/blender/draw_film.py DAY.json FOLDER --prove CODE
    python sim/python/film_day.py make DAY.json FOLDER FILM.mp4

film.py plans every camera once and saves the home as FOLDER/home.blend. All the Blenders open that one, so the cuts are the same no matter how the pictures are shared out.
The pictures have no words on them. film_day.py puts all the words on afterwards, so new words never need new pictures.
Pictures are drawn in a folder of their own first. A finished one is written down in FOLDER/drawn.txt and then moved in, and film_day.py only trusts those, and only when the drawing code was committed first. It never draws in a folder it didn't start, or in one where another drawing is still going.
--prove is for a folder from before that list. CODE is the sim/blender folder that drew it. It builds the home again with that code and draws 5 surprise pictures again. When they match, it writes all the pictures down. It can't tell if one of the others was swapped before that.
"""
import argparse
import contextlib
import hashlib
import json
import os
import pathlib
import random
import subprocess
import sys
import tempfile
import time
from itertools import pairwise

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "python"))
import film_day

BLENDER = ["C:/Users/john4/Tools/blender-5.3.1-windows-x64/blender.exe"]
LOOK_AGAIN = 5
GRAPHICS_CARD = f"import sys; sys.path.insert(0, {str(HERE)!r}); import film; film.use_graphics_card()"
HOME, SAME = ("who.json", "film.proof.txt", "home.blend"), 4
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


def code_here(folder):
    return [file.read_bytes() for file in sorted(folder.glob("*.py")) if file.name != "draw_film.py"]


def newest_commit(folder):
    return subprocess.run(["git", "-C", str(folder), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()


def write_down(folder, files):
    """Adds these files to the folder's list. The list only grows, so a stop halfway spoils no line but its last."""
    with (folder / film_day.LIST).open("a", encoding="utf-8") as kept:
        kept.write("".join(f"\n{film_day.stamp(file)}  {file.name}" for file in files))


@contextlib.contextmanager
def alone(folder):
    """Holds the folder until this drawing ends. Windows lets go of it by itself, even when the drawing is killed."""
    lock = folder / "drawing.lock"
    try:
        held = os.open(lock, os.O_CREAT | os.O_EXCL | getattr(os, "O_TEMPORARY", 0))
    except (FileExistsError, PermissionError) as e:
        raise SystemExit(f"another drawing is still going in {folder}") from e
    try:
        with tempfile.TemporaryDirectory(dir=folder, prefix="drawing_", ignore_cleanup_errors=True) as busy:
            yield pathlib.Path(busy)
    finally:
        os.close(held)
        lock.unlink(missing_ok=True)


def save_home(code, day_file, frames, folder, samples, percent):
    home = folder / "home.blend"
    done = subprocess.run([*BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(code / "film.py"), "--", "--trip", str(day_file), "--look", "home", "--view", "inside", "--bare",
                           "--frames", frames, "--samples", str(samples), "--percent", str(percent), "--save", str(home)], check=False, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode or not home.exists():
        raise SystemExit(f"Blender could not build the home:\n{(done.stdout + done.stderr)[-2000:]}")
    pathlib.Path(f"{home}.proof.txt").replace(folder / "film.proof.txt")


def share_out(folder, home, frames, blenders):
    running, size = [], -(-len(frames) // blenders)
    for k in range(0, len(frames), size):
        asked = [word for a, b in ranges(frames[k:k + size]) for word in ("-s", str(a), "-e", str(b), "-a")]
        log = folder / f"blender{len(running)}.log"
        with log.open("w", encoding="utf-8") as said:
            running.append((subprocess.Popen([*BLENDER, "-b", str(home), "--python-exit-code", "1", "--python-expr", GRAPHICS_CARD, "-o", str(folder / "####"), *asked],
                                             stdin=subprocess.DEVNULL, stdout=said, stderr=said, creationflags=AHEAD_OF_HELPERS), log))
    return running


def finish(running, look=lambda: None):
    """Waits for the Blenders and looks at what they drew now and then. None is left running, whatever happens."""
    try:
        while drawing := [blender for blender, _ in running if blender.poll() is None]:
            with contextlib.suppress(subprocess.TimeoutExpired):
                drawing[0].wait(LOOK_AGAIN)
            look()
            for blender, log in running:
                if blender.poll():
                    raise SystemExit(f"Blender stopped:\n{log.read_text(encoding='utf-8', errors='replace')[-2000:]}")
        look()
    finally:
        for blender, _ in running:
            blender.kill()
            blender.wait()


def draw(day_file, folder, samples, percent, blenders):
    day_file, folder = pathlib.Path(day_file).resolve(), pathlib.Path(folder).resolve()
    film = film_day.plan(json.loads(day_file.read_text(encoding="utf-8")))
    asked, wanted, kept = film_day.frames(film, film["dt"]), film_day.numbers(film), folder / "recipe.json"
    recipe = {"made_from": film_day.made_from(day_file, code_here(HERE)), "frames": asked, "samples": samples, "percent": percent}
    folder.mkdir(parents=True, exist_ok=True)
    if not kept.exists() and any(folder.iterdir()):
        raise SystemExit(f"{folder} holds different files that aren't from here. Pick an empty folder.")
    with alone(folder) as busy:
        if not kept.exists():
            (folder / film_day.LIST).touch()
            kept.write_text(json.dumps({**recipe, "commit": newest_commit(HERE)}), encoding="utf-8")
        was = json.loads(kept.read_text(encoding="utf-8"))
        if any(was.get(name) != said for name, said in recipe.items()) or not (folder / film_day.LIST).exists():
            raise SystemExit(f"{folder} holds pictures of a different day, size or look. Pick an empty folder.")
        if not all(film_day.stamp(folder / name) for name in HOME):
            save_home(HERE, day_file, asked, busy, samples, percent)
            write_down(folder, [busy / name for name in HOME])
            for name in HOME:
                (busy / name).replace(folder / name)
        drawn = film_day.listed(folder)
        if changed := [name for name in (*HOME, *(f"{frame:04d}.png" for frame in wanted)) if (now := film_day.stamp(folder / name)) and now != drawn.get(name)]:
            raise SystemExit(f"{', '.join(changed[:9])} in {folder} changed after it was drawn. Move it away first.")

        def missing():
            return [frame for frame in wanted if not (folder / f"{frame:04d}.png").exists()]
        todo, began = missing(), time.monotonic()

        def look():
            ready = [picture for frame in missing() if whole(picture := busy / f"{frame:04d}.png")]
            write_down(folder, ready)
            for picture in ready:
                with contextlib.suppress(PermissionError):
                    picture.replace(folder / picture.name)
            left = len(missing())
            if left < len(todo):
                print(f"{len(wanted) - left} of {len(wanted)} pictures, about {(time.monotonic() - began) / (len(todo) - left) * left / 60:.0f} minutes left", flush=True)
        if todo:
            finish(share_out(busy, folder / "home.blend", todo, blenders), look)
        if lost := missing():
            raise SystemExit(f"{len(lost)} picture{'s are' if len(lost) > 1 else ' is'} missing: {', '.join(map(str, lost[:20]))}")
    print(f"all {len(wanted)} pictures are in {folder}")


def apart(one, other):
    """How far two pictures are from each other, from 0 to 255, at the dot where they differ the most. The same picture drawn twice is 1 apart, the next one in a film 30 or more."""
    from PIL import Image, ImageChops

    with Image.open(one) as a, Image.open(other) as b:
        return max(high for _, high in ImageChops.difference(a.convert("RGB"), b.convert("RGB")).getextrema()) if a.size == b.size else 255


def prove(day_file, folder, code):
    day_file, folder, code = (pathlib.Path(p).resolve() for p in (day_file, folder, code))
    film, kept = film_day.plan(json.loads(day_file.read_text(encoding="utf-8"))), folder / "recipe.json"
    recipe, wanted = json.loads(kept.read_text(encoding="utf-8")), film_day.numbers(film)
    if (folder / film_day.LIST).exists():
        raise SystemExit(f"{folder} has its list of pictures already")
    if recipe["frames"] != film_day.frames(film, film["dt"]) or recipe["made_from"] != hashlib.sha256(b"".join([day_file.read_bytes(), *code_here(code)])).hexdigest():
        raise SystemExit(f"{folder} was drawn from a different day, other shots or other code than {code}")
    names = ["who.json", "film.proof.txt", *(f"{frame:04d}.png" for frame in wanted)]
    if lost := [name for name in names if not (folder / name).exists()]:
        raise SystemExit(f"{len(lost)} missing: {', '.join(lost[:9])}")
    again = sorted(random.sample(wanted, 5))
    with alone(folder) as busy:
        save_home(code, day_file, recipe["frames"], busy, recipe["samples"], recipe["percent"])
        finish(share_out(busy, busy / "home.blend", again, 1))
        gaps = {frame: apart(folder / f"{frame:04d}.png", busy / f"{frame:04d}.png") for frame in again}
        said = [(where / "film.proof.txt").read_text(encoding="utf-8").partition("shows: ")[2] for where in (folder, busy)]
        print(f"how far apart the 5 pictures are, out of 255: {gaps}")
        if max(gaps.values()) > SAME or film_day.stamp(busy / "who.json") != film_day.stamp(folder / "who.json") or said[0] != said[1]:
            raise SystemExit(f"{folder} doesn't match what {code} draws from this day")
        write_down(busy, [folder / name for name in names])
        (busy / kept.name).write_text(json.dumps({**recipe, "made_from": film_day.made_from(day_file, code_here(code)), "commit": newest_commit(code)}), encoding="utf-8")
        for name in (kept.name, film_day.LIST):
            (busy / name).replace(folder / name)
    print(f"the 5 pictures match, so all {len(wanted)} are written down in {folder / film_day.LIST}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("day")
    ap.add_argument("folder")
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--percent", type=int, default=100)
    ap.add_argument("--blenders", type=int, default=2)
    ap.add_argument("--prove", metavar="CODE")
    a = ap.parse_args()
    if a.prove:
        return prove(a.day, a.folder, a.prove)
    return draw(a.day, a.folder, a.samples, a.percent, a.blenders)


if __name__ == "__main__":
    main()
