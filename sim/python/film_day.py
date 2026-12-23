"""Cuts one saved home day (home_day.py) into a 60 to 90 second film. Every caption is worked out from an event saved at that moment.

    python film_day.py plan DAY.json                         prints the shots, the words and the --frames for sim/blender/film.py
    python film_day.py make DAY.json FRAMES_FOLDER FILM.mp4   puts the words and her own chirp on the pictures
"""
import itertools
import json
import pathlib
import subprocess
import sys
import textwrap

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "runs" / "real_body"))
from belfy_env import GENTLE_SPEED
from pretend_pico import write_wav

FONT = "C:/Windows/Fonts/seguisb.ttf"
FPS, CARD, SHORTEST, LONGEST = 30, 5, 60, 90
SHOW, READ = 4.0, 1.5
AROUND = {"room": (4, 4), "look": (4, 5), "nudge": (5, 4), "fish": (3, 5), "chirp": (3, 5), "dock": (5, 5)}
PICKS = {"come_over": "Her brain picks: go to them.", "stay_near": "Her brain picks: stay near.", "wait_and_watch": "Her brain picks: wait and watch.",
         "give_space": "Her brain picks: give them space."}
ENDING = "Every moment here is from one saved practice day in a simulator.", "The real Belfy has not flown yet."


def tell(e):
    what, d = e["what"], e["data"]
    if what == "room":
        return f"She flies into the {d['name']}."
    if what == "look":
        eyes, says, finds = ("Pretend eyes", "say", "find") if "NOT REAL" in d["eyes"]["from"] else ("Her reader", "says", "finds")
        answer = f"{finds} no face" if d["read"] == "no_face" else f"{says} {d['read']}"
        return f"She looks at person {d['person'] + 1}. {eyes} {answer}." + ("" if d["right"] else f" Really: {'neutral' if d['true_mood'] == 'plain' else d['true_mood']}.")
    if what == "decide":
        return PICKS[d["choice"]]
    if what == "nudge":
        return f"A {'soft nudge' if d['soft'] else 'nudge that was too fast'}, {100 * d['speed']:.0f} cm a second."
    if what == "fish":
        return "A fish from a friend. We sent this one as a test."
    if what == "chirp":
        return "She chirps."
    if what == "dock":
        return f"She's back at her dock. Battery {d['battery']:.0%}."
    if "minutes" in d:
        return f"We skip the wait, about {d['minutes']:.0f} minutes. That's a guess."
    return "Battery full."


def felt(t):
    if t["hard"]:
        return f"She bumped person {t['person'] + 1} too hard."
    return f"She and person {t['person'] + 1} touched at {100 * t['speed']:.0f} cm a second, faster than gentle."


def moments(day):
    first = {}
    for e in day["events"]:
        first.setdefault(e["what"], e)
    nudge = next((e for e in day["events"] if e["what"] == "nudge" and e["data"]["soft"]), None)
    if not nudge:
        raise SystemExit("this day has no soft nudge")
    looks = [e for e in day["events"] if e["what"] == "look" and e["step"] <= nudge["step"] and e["data"]["person"] == nudge["data"]["person"]]
    for what in ("look", "room", "fish", "chirp", "dock"):
        if what not in first or (what == "look" and not looks):
            raise SystemExit(f"this day has no {what}")
    return [looks[-1], nudge, *(first[what] for what in ("room", "fish", "chirp", "dock"))]


def joined(windows):
    shots = []
    for a, b in sorted(windows):
        if shots and a <= shots[-1][1] + 10:
            shots[-1][1] = max(shots[-1][1], b)
        else:
            shots.append([a, b])
    return shots


def length(shots, dt):
    return sum(b - a for a, b in shots) * dt + CARD


def seconds(film):
    return length(film["shots"], film["dt"])


def plan(day):
    dt, end = day["dt"], len(day["path"]) - 1
    keys, wider = moments(day), 0
    told = {}
    for e in day["events"]:
        told.setdefault(e["step"], []).append(tell(e))
    for t in day["touches"]:
        if t["hard"] or t["speed"] > GENTLE_SPEED:
            told.setdefault(t["step"], []).append(felt(t))
    read = round(READ / dt)
    while True:
        shots = joined([max(0, e["step"] - round((AROUND[e["what"]][0] + wider) / dt)), min(end, e["step"] + round((AROUND[e["what"]][1] + wider) / dt))] for e in keys)
        while cut := [(shot, k) for shot in shots for k in told if shot[0] <= k < shot[1] < k + read]:
            for shot, k in cut:
                shot[1] = max(shot[1], k + read)
            shots = joined(shots)
        if shots[-1][1] > end or not any(a <= keys[-1]["step"] < b for a, b in shots):
            raise SystemExit("this day ends too soon to read its last words")
        if length(shots, dt) >= SHORTEST:
            break
        if shots == [[0, end]]:
            raise SystemExit("this day is too short for a film")
        wider += 0.1
    if length(shots, dt) > LONGEST:
        raise SystemExit(f"these moments take {length(shots, dt):.0f} seconds")
    words = []
    for a, b in shots:
        steps = [k for k in sorted(told) if a <= k < b]
        still = []
        for k, after in zip(steps, [*steps[1:], b]):
            still = [(born, text) for born, text in still if k - born < READ / dt] + [(k, text) for text in told[k]]
            words.append({"from": k, "until": min(k + round(SHOW / dt), after, b), "text": " ".join(text for _, text in still)})
    return {"seed": day.get("seed"), "dt": dt, "shots": shots, "words": words}


def when(film, step, dt):
    before = 0
    for a, b in film["shots"]:
        if a <= step < b:
            return (before + step - a) * dt
        before += b - a
    raise ValueError(f"step {step} is not in the film")


def frames(film, dt):
    each = round(FPS * dt)
    return ",".join(f"{a * each}-{b * each - 1}" for a, b in film["shots"])


def sound(day, film, out):
    """Her chirp from her own firmware's notes at every chirp in the film, and silence everywhere else."""
    tune, done = [], 0.0
    for e in day["events"]:
        if e["what"] == "chirp" and any(a <= e["step"] < b for a, b in film["shots"]):
            start = when(film, e["step"], film["dt"]) * 1000
            notes = list(zip(e["data"]["hz"], e["data"]["ms"]))
            tune += [(0, start - done), *notes]
            done = start + sum(ms for _, ms in notes)
    write_wav(out, [*tune, (0, seconds(film) * 1000 - done)])


def write_on(picture, lines, size, middle):
    from PIL import ImageDraw, ImageFont

    draw, font = ImageDraw.Draw(picture, "RGBA"), ImageFont.truetype(FONT, size)
    boxes = [draw.textbbox((picture.width / 2, middle + 1.5 * size * k), line, font, anchor="mm") for k, line in enumerate(lines)]
    x0, y0, x1, y1 = (edge(box[k] for box in boxes) for k, edge in enumerate((min, min, max, max)))
    draw.rounded_rectangle((x0 - size, y0 - size / 2, x1 + size, y1 + size / 2), size / 2, (10, 12, 16, 170))
    for k, line in enumerate(lines):
        draw.text((picture.width / 2, middle + 1.5 * size * k), line, (255, 255, 255), font, anchor="mm")


def wrapped(text, width=62):
    return textwrap.wrap(text, width)


def pictures(film, folder):
    from PIL import Image, ImageEnhance

    each, folder = round(FPS * film["dt"]), pathlib.Path(folder)
    for a, b in film["shots"]:
        for frame in range(a * each, b * each):
            picture = Image.open(folder / f"{frame:04d}.png").convert("RGB")
            for w in film["words"]:
                if w["from"] * each <= frame < w["until"] * each:
                    lines = wrapped(w["text"])
                    write_on(picture, lines, picture.height // 27, picture.height * (0.88 - 0.055 * (len(lines) - 1)))
            yield picture
    last = ImageEnhance.Brightness(picture).enhance(0.35)
    write_on(last, ENDING, last.height // 24, last.height * 0.46)
    for _ in range(CARD * FPS):
        yield last


def make(day, film, folder, out):
    out = pathlib.Path(out)
    sound(day, film, out.with_suffix(".wav"))
    shown = pictures(film, folder)
    first = next(shown)
    ffmpeg = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{first.width}x{first.height}", "-r", str(FPS), "-i", "-",
                               "-i", str(out.with_suffix(".wav")), "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    for picture in itertools.chain([first], shown):
        ffmpeg.stdin.write(picture.tobytes())
    ffmpeg.stdin.close()
    if ffmpeg.wait():
        raise SystemExit("ffmpeg could not make the film")
    out.with_suffix(".wav").unlink()


def main():
    job, file = sys.argv[1:3]
    try:
        day = json.loads(pathlib.Path(file).read_text(encoding="utf-8"))
        film = plan(day)
    except OSError as e:
        raise SystemExit(f"can't open the day: {e}") from e
    except KeyError as e:
        raise SystemExit(f"can't use {file}, it has no {e}. Is it a day from home_day.py?") from e
    if job == "plan":
        print(json.dumps({**film, "seconds": round(seconds(film), 1), "frames": frames(film, film["dt"])}, indent=1))
    else:
        make(day, film, *sys.argv[3:5])


if __name__ == "__main__":
    main()
