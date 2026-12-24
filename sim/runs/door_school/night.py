"""The 10 fresh runs, 5 with guessing and 5 without, 2 at a time, and the one command that scores them. RULE.md says who wins, and was written first.

python night.py practise   a log for each run is in saved/logs. Its last line says finished, or DIED with exit code and when
python night.py score      flies them all on the score homes and the look homes, and prints the tables. It waits until all 5 pairs are done,
                           and it stops if a brain, the code, her body or her nose isn't exactly what practice used"""
import argparse
import concurrent.futures as futures
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

try:
    import msvcrt
except ImportError:
    import fcntl
    msvcrt = None

HERE = pathlib.Path(__file__).resolve().parent
SAVED, LOGS = HERE / "saved" / "paddles", HERE / "saved" / "logs"
PAIRS = [[(f"nose{kind}_{k}", [str(k), *extra, "--homes", "46500-47099"]) for kind, extra in (("_guess", ["--guess", "0.25"]), ("", []))] for k in range(5)]
LEARN = ("learn", "nose")
RIVALS = ("still", "random", "random held", "forward", "wall")
NO_WINDOW, IDLE = (0x08000000, 0x40) if sys.platform == "win32" else (0, 0)


def git(*order):
    return subprocess.run(["git", *order], cwd=HERE, capture_output=True, text=True, creationflags=NO_WINDOW)


def changed(start):
    """Whether any code, her body, her nose or a setting is different from when the first run began. New files count too, also the ones git ignores."""
    watched = ":(top)*.py", ":(top)sim/runs/real_body", ":(top)sim/runs/sim_to_real"
    new = git("ls-files", "--others", "--", *watched, ":(top,exclude,glob)**/__pycache__/**").stdout
    return bool(new) or git("diff", "--quiet", start, "--", *watched).returncode != 0


def version():
    """The commit this folder is at, with -dirty behind it if something git knows about isn't committed."""
    said = git("describe", "--always", "--dirty", "--abbrev=40", "--exclude=*")
    said.check_returncode()
    return said.stdout.strip()


def loose_ends():
    """A brain saved now couldn't say which code it flew."""
    return version().endswith("-dirty")


def claim(brain):
    """Takes a brain's name for as long as the file it gives back stays open, or gives nothing if another program has it. The system lets go when a program ends, however it ends."""
    brain.parent.mkdir(parents=True, exist_ok=True)
    held = open(brain.with_suffix(".lock"), "a+b")
    try:
        if msvcrt:
            held.seek(0)
            msvcrt.locking(held.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        held.close()
        return None
    return held


def fly(order, log=None):
    """Runs it with a new, empty folder for its machine code. numba keeps numbers from another file in there, like FLAP_ARM from real_body.py, and doesn't notice when they change."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as machine:
        return subprocess.run(order, cwd=HERE, stdin=subprocess.DEVNULL, stdout=log, stderr=log and subprocess.STDOUT, env={**os.environ, "NUMBA_CACHE_DIR": machine}, creationflags=NO_WINDOW | IDLE).returncode


def odd(name, args, logs, saved):
    """Why this isn't exactly the brain its run should have made, or nothing."""
    import school
    try:
        brain = school.load(saved / f"{name}.json")
    except SystemExit as why:
        return str(why)
    made, asked = brain["settings"], json.loads(json.dumps(school.plan(*school.order(school.read([*LEARN, *args])))))
    if other := [what for what in asked if made.get(what) != asked[what]]:
        return f"{name} was asked for something else: {', '.join(other)}"
    if made.get("practised") != school.full(asked):
        return f"{name} is half done: it made {made.get('practised')} of {school.full(asked)} moves"
    if made["code"].endswith("-dirty"):
        return f"{name} practised with code that was never committed"
    log = logs / f"{name}.log"
    last = log.read_text(encoding="utf-8").rpartition(f"{name} starts from ")[2] if log.exists() else ""
    if not any(line.startswith(f"{name} finished at ") for line in last.splitlines()) or f"{name} DIED" in last:
        return f"{name}'s log doesn't say that its last run finished"
    if last.rpartition("fingerprint ")[2].split()[:1] != [brain["fingerprint"]]:
        return f"{name} isn't the brain its log says it saved last"
    return None


def code_of(pairs, logs, saved):
    """The code that every saved brain practised with, or nothing if none is saved yet. Stops everything if one isn't exactly what its run should have made."""
    jobs = [job for pair in pairs for job in pair]
    for name, _ in jobs:
        held = claim(saved / f"{name}.json")
        if not held:
            raise SystemExit(f"{name} is still being practised by another program. Wait until it's done, then start again. I started nothing")
        held.close()
        if (saved / f"{name}.tmp").exists():
            raise SystemExit(f"{name}.tmp in {saved} is a save that never got its name. Look at it first. I started nothing")
    done = [job for job in jobs if (saved / f"{job[0]}.json").exists()]
    for job in done:
        if wrong := odd(*job, logs, saved):
            raise SystemExit(f"{wrong}. I left it alone and started nothing")
    codes = {json.loads((saved / f"{name}.json").read_text())["settings"]["code"] for name, _ in done}
    if len(codes) > 1:
        raise SystemExit(f"the brains practised with different code: {', '.join(sorted(codes))}. I started nothing")
    return codes.pop() if codes else None


def practise(pairs, command, logs, saved):
    start = code_of(pairs, logs, saved) or git("rev-parse", "HEAD").stdout.strip()
    logs.mkdir(parents=True, exist_ok=True)

    def say(name, words):
        with open(logs / f"{name}.log", "a", encoding="utf-8") as log:
            log.write(f"{name} {words} at {time.strftime('%d %b %H:%M:%S')}\n")

    def go(job):
        name, args = job
        if (saved / f"{name}.json").exists():
            say(name, "is already saved, so I skipped it")
        elif changed(start):
            say(name, f"didn't start, because the code isn't the same as in {start[:7]}")
        elif loose_ends():
            say(name, "didn't start, because something here isn't committed")
        else:
            say(name, f"starts from {start[:7]}")
            with open(logs / f"{name}.log", "a", encoding="utf-8") as log:
                code = fly([*command, *args], log)
            if code:
                say(name, f"DIED with exit code {code}")

    for pair in pairs:
        with futures.ThreadPoolExecutor() as both:
            list(both.map(go, pair))


def score(saved, logs):
    done = [pair for pair in PAIRS if all((saved / f"{name}.json").exists() for name, _ in pair)]
    if len(done) < len(PAIRS):
        raise SystemExit(f"only {len(done)} of {len(PAIRS)} pairs are finished, and the score homes can only be new once. Look in saved/logs")
    if changed(code := code_of(PAIRS, logs, saved)):
        raise SystemExit(f"the code, her body, her nose or a setting isn't the same as when they practised, in {code}. I started nothing")
    import school
    brains = [str(saved / f"{name}.json") for pair in PAIRS for name, _ in pair]
    for out, homes in (("nose.csv", "48200-48599"), ("look.csv", "47700-47899")):
        if fly([sys.executable, "-u", "school.py", "score", str(HERE / "scores" / out), *RIVALS, *brains, "--homes", homes, "--trips", "whole house"]):
            raise SystemExit(f"scoring on homes {homes} died, look above")
        print(f"\nhomes {homes}\n", flush=True)
        school.main(["table", str(HERE / "scores" / out)])


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("do", choices=("practise", "score"))
    if ask.parse_args().do == "score":
        score(SAVED, LOGS)
    else:
        practise(PAIRS, [sys.executable, "-u", "school.py", *LEARN], LOGS, SAVED)
