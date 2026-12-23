"""Draw pictures of one scored trip in Godot, with a proof card beside each picture.
Run: python film_people.py RESULTS.txt TRIP.json OUT_DIR   (TRIP.json is a file split.py wrote with TRIPS=..., RESULTS.txt the run's printout)"""
import json, math, pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "python"))
import export_replay
import people

GODOT = pathlib.Path(__file__).resolve().parents[2] / "godot"


def check_scored(log, results):
    if log["line"] not in pathlib.Path(results).read_text(encoding="utf-8").splitlines():
        raise ValueError(f"the trip line '{log['line']}' is not in {results}, so this is not a scored trip")


def rects_at(log, k):
    if not log.get("walks"):
        return [p["rect"] for p in log["people"]]
    return [people._box(p["pose"], w[:2], w[2]) for p, w in zip(log["people"], log["walks"][k])]


def gap_to(r, at):
    return math.hypot(max(r[0] - at[0], 0, at[0] - r[2]), max(r[1] - at[1], 0, at[1] - r[3]))


def shot_steps(log):
    steps = log["steps"]
    gaps = [[gap_to(r, step[:2]) for r in rects_at(log, k)] for k, step in enumerate(steps)]
    nearest = [min(range(len(steps)), key=lambda k: gaps[k][j]) for j in range(len(log["people"]))]
    return sorted({0, *nearest, len(steps) - 1})


def what(log, k):
    near = ", ".join(f"{gap_to(r, log['steps'][k][:2]):.2f} m from person {i} ({p['pose']})" for i, (p, r) in enumerate(zip(log["people"], rects_at(log, k))))
    return f"step {k} of {len(log['steps']) - 1} of '{log['line']}'; her middle is {near}"


def proof_card(png, command, files, shows):
    card = pathlib.Path(f"{png}.proof.txt")
    card.write_text("\n".join([f"made by: {command}", *(f"from: {pathlib.Path(f).resolve()}" for f in files), f"shows: {shows}"]) + "\n", encoding="utf-8")
    return card


def main():
    results, trip, out = map(pathlib.Path, sys.argv[1:4])
    log = json.loads(trip.read_text(encoding="utf-8"))
    check_scored(log, results)
    out.mkdir(parents=True, exist_ok=True)
    replay_file = out / f"{trip.stem}_replay.json"
    replay_file.write_text(json.dumps(export_replay.replay(log)), encoding="utf-8")
    steps = shot_steps(log)
    shots = (out / trip.stem).resolve()
    run = ["godot", "--path", str(GODOT), "--", f"--replay={replay_file.resolve().as_posix()}", f"--shots={shots.as_posix()}",
           f"--at={','.join(map(str, steps))}", "--quit-at-end"]
    done = subprocess.run(run, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=3600)
    godot_log = out / f"{trip.stem}_godot_log.txt"
    godot_log.write_text(" ".join(run) + "\n" + done.stdout + done.stderr, encoding="utf-8")
    command = f"{sys.executable} {' '.join(sys.argv)} (which ran: {' '.join(run)})"
    for k in steps:
        for view in ("wide", "close"):
            png = shots / f"step{k:05d}_{view}.png"
            if f"saved {png.as_posix()}" not in done.stdout or not png.exists():
                raise RuntimeError(f"Godot did not save {png}, see {godot_log}")
            proof_card(png, command, [results, trip, replay_file, godot_log], what(log, k))
            print("drew", png, flush=True)


if __name__ == "__main__":
    main()
