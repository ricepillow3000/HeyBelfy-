"""Render gallery pictures of a real home with godot --write-movie and give each its proof card.

Run: python render_gallery.py --plan site85_10aa8e7b --out C:/Users/john4/Claude/Projects/HeyBelfy/sim/runs/gallery --prefix 1218-HB-346-r1
"""
import argparse
import pathlib
import shutil
import subprocess
import tempfile

import real_home as R

VIEWS = ("living", "bedroom", "overview")
FRAMES = 20


def render(plan, view, out):
    fixture = R.godot_fixture(R.PLANS / f"{plan}.json")
    with tempfile.TemporaryDirectory() as tmp:
        movie = pathlib.Path(tmp) / "frame.png"
        cmd = ["godot", "--path", str(R.GODOT), "--resolution", "1920x1080", "--fixed-fps", "10", "--quit-after", str(FRAMES),
               "--write-movie", str(movie), "-s", "res://gallery.gd", "--", f"--house=res://fixtures/{fixture.name}", f"--view={view}"]
        subprocess.run(cmd, check=True, stdin=subprocess.DEVNULL, capture_output=True)
        last = sorted(pathlib.Path(tmp).glob("frame*.png"))[-1]
        shutil.move(last, out)
    return fixture


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", default="site85_10aa8e7b")
    ap.add_argument("--out", required=True)
    ap.add_argument("--prefix", required=True)
    args = ap.parse_args()
    for view in VIEWS:
        png = pathlib.Path(args.out) / f"{args.prefix}-{args.plan}-{view}.png"
        fixture = render(args.plan, view, png)
        card = f"made by: {pathlib.Path(__file__).resolve().as_posix()} (godot --write-movie of {(R.GODOT / 'gallery.gd').as_posix()}, view {view})\nfrom: {fixture.resolve().as_posix()}\n"
        pathlib.Path(f"{png}.proof.txt").write_text(card, encoding="utf-8", newline="\n")
        print("wrote", png)


if __name__ == "__main__":
    main()
