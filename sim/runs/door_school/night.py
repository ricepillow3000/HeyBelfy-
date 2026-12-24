"""The 10 fresh runs, 5 with guessing and 5 without, 2 at a time, and the one command that scores them. RULE.md says who wins, and was written first.

python night.py practise   a log for each run is in saved/logs. Its last line says finished, or DIED with exit code and when
python night.py score      flies them all on the score homes and the look homes, and prints the tables. It waits until all 5 pairs are done"""
import argparse
import concurrent.futures as futures
import json
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
SAVED = HERE / "saved" / "paddles"
PAIRS = [[(f"nose{kind}_{k}", [str(k), *extra, "--homes", "46500-47099"]) for kind, extra in (("_guess", ["--guess", "0.25"]), ("", []))] for k in range(5)]
RIVALS = ("still", "random", "random held", "forward", "wall")
NO_WINDOW, IDLE = (0x08000000, 0x40) if sys.platform == "win32" else (0, 0)


def git(*order):
    return subprocess.run(["git", *order], cwd=HERE, capture_output=True, text=True, creationflags=NO_WINDOW)


def changed(start):
    """Whether any code, her body or her nose is different from when the first run began. Code git was never told about counts too."""
    loose = git("ls-files", "--others", "--", ":(top)*.py").stdout
    return bool(loose) or git("diff", "--quiet", start, "--", ":(top)*.py", ":(top)sim/runs/real_body", ":(top)sim/runs/sim_to_real").returncode != 0


def practise(pairs, command, logs, saved):
    codes = [json.loads(brain.read_text())["settings"]["code"] for brain in saved.glob("*.json")]
    start = codes[0].removesuffix("-dirty") if codes else git("rev-parse", "HEAD").stdout.strip()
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
        else:
            say(name, f"starts from {start[:7]}")
            with open(logs / f"{name}.log", "a", encoding="utf-8") as log:
                code = subprocess.run([*command, *args], cwd=HERE, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, creationflags=NO_WINDOW | IDLE).returncode
            say(name, "finished" if code == 0 else f"DIED with exit code {code}")

    for pair in pairs:
        with futures.ThreadPoolExecutor() as both:
            list(both.map(go, pair))


def score(saved):
    done = [pair for pair in PAIRS if all((saved / f"{name}.json").exists() for name, _ in pair)]
    if len(done) < len(PAIRS):
        raise SystemExit(f"only {len(done)} of {len(PAIRS)} pairs are finished, and the score homes can only be new once. Look in saved/logs")
    import school
    brains = [str(saved / f"{name}.json") for pair in PAIRS for name, _ in pair]
    for out, homes in (("nose.csv", "48200-48599"), ("look.csv", "47700-47899")):
        school.main(["score", str(HERE / "scores" / out), *RIVALS, *brains, "--homes", homes, "--trips", "whole house"])
        print(f"\nhomes {homes}\n", flush=True)
        school.main(["table", str(HERE / "scores" / out)])


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("do", choices=("practise", "score"))
    if ask.parse_args().do == "score":
        score(SAVED)
    else:
        practise(PAIRS, [sys.executable, "-u", "school.py", "learn", "nose"], HERE / "saved" / "logs", SAVED)
