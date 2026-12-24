"""Cuts one saved home day (home_day.py) into a 60 to 90 second film. Every caption is worked out from an event saved at that moment.

    python film_day.py plan DAY.json                         prints the shots, the words and the --frames for sim/blender/film.py
    python film_day.py make DAY.json FRAMES_FOLDER FILM.mp4   puts the words, the bottom line, the end card and her own chirp on the pictures, and writes FILM.mp4.proof.txt

FRAMES_FOLDER comes from sim/blender/draw_film.py. Its pictures have no words, so new words never need new pictures. Its who.json says if git held the day, and where everyone is in each picture, so the words go where nobody is.
all_20_days.txt lies next to the day, so the end card can say the day was picked, and how well she read faces on all of the days.

make never writes over a file. It stops when home_day.py finds a lie in the day, when git doesn't hold the day, its table and what she saw just as they are here, or when recipe.json and drawn.txt don't say these are the pictures drawn from this day, with these shots, by drawing code git knows.
It can't catch someone who draws a false picture and writes it into drawn.txt too, or saves a false picture of what she saw in git.
"""
import hashlib
import io
import itertools
import json
import pathlib
import re
import subprocess
import sys
import tarfile
import tempfile
import textwrap

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "runs" / "real_body"))
DRAWING = pathlib.Path(__file__).resolve().parents[1] / "blender"
sys.path.insert(0, str(DRAWING))
import film_words
from belfy_env import GENTLE_SPEED
from plan_house import floor_plan_credit
from pretend_pico import write_wav

FONT = "C:/Windows/Fonts/seguisb.ttf"
FPS, CARD, HOLD, SHORTEST, LONGEST = 30, 9, 16, 60, 90
SHOW, READ, TRIP, SKIP = 4.0, 1.5, 15.0, 6.0
AROUND = {"room": (4, 4), "look": (4, 5), "nudge": (5, 4), "fish": (3, 5), "chirp": (3, 5), "dock": (5, 5)}
PICKS = {"come_over": "Her brain picks: go to them.", "stay_near": "Her brain picks: stay near.", "wait_and_watch": "Her brain picks: wait and watch.",
         "give_space": "Her brain picks: give them space."}
OPENING = "Meet Belfy, a floating companion robot. This is a simulator, not real life."
GAP = "In the simulator people are boxes, so a gap shows."
FISH = "A fish from a friend. We sent this one as a test."
SLOWER = {OPENING: 3.0, GAP: 3.0, FISH: 3.0}
SPOTS = ("low", 0.5, 62), ("low", 0.24, 30), ("low", 0.76, 30), ("high", 0.5, 62), ("high", 0.24, 30), ("high", 0.76, 30)
TOPS = tuple(("high", across, 30) for across in (0.5, 0.4, 0.6, 0.3, 0.7, 0.24, 0.76))
LETTER, LINE, STAY_PUT, BIG, FOOTER = 1 / 27, 1.5, 0.05, 2.25, 0.9
TABLE = "all_20_days.txt"
FLAT, LIST = 40, "drawn.txt"
REAL_SAD = "On straight-on photos of real people she got only 3 of 39 sad faces."


def tell(e):
    """What the film says about one saved event, or nothing where the wait for a full battery only begins."""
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
        return FISH
    if what == "chirp":
        return "She chirps."
    if what == "dock":
        return f"She's back above her dock. Battery {d['battery']:.0%}, our guess. No charging dock is built yet."
    return "" if "minutes" in d else "We skip the wait here. Battery full, our guess."


def later(gap):
    """How much of the day a cut jumps over, in words."""
    much, unit = (round(gap / 60), "minute") if gap >= 59.5 else (round(gap), "second")
    return f"{much} {unit}{'s' * (much != 1)} later"


def felt(t):
    if t["hard"]:
        return f"She bumped person {t['person'] + 1} too hard."
    return f"She and person {t['person'] + 1} touched at {100 * t.get('fastest', t['speed']):.0f} cm a second, faster than gentle."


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


def card(day, table):
    """The lines of the end card, all worked out from the saved day and the table of every day it was picked from."""
    right = [e["data"]["right"] for e in day["events"] if e["what"] == "look"]
    lines = ["This is one saved simulator day."]
    if table:
        sad = re.search(r"^Sad faces: (\d+ of \d+) read right\.$", table, re.MULTILINE)
        row, whole = re.search(rf"^{day['seed']} +(\d+) of (\d+) ", table, re.MULTILINE), re.search(r"^All (\d+) days: (\d+) faces read right.* out of (\d+) looks", table, re.MULTILINE)
        if not (row and whole and sad) or [int(n) for n in row.groups()] != [sum(right), len(right)] or f"The rule picked day {day['seed']}." not in table:
            raise SystemExit(f"the table of all days doesn't match day {day['seed']}")
        days, good, looks = whole.groups()
        rows = re.findall(r"^\d+ +(\d+) of (\d+) ", table, re.MULTILINE)
        if [len(rows), *(sum(map(int, counts)) for counts in zip(*rows))] != [int(days), int(good), int(looks)]:
            raise SystemExit("the days in the table don't add up to its total")
        lines = [f"This is one saved simulator day, picked from {days}.", f"She read {sum(right)} of {len(right)} faces right that day, and {good} of {looks} over all {days} days.", f"She read {sad[1]} sad faces right over those days."]
    times, fast = day["bumps"], f", at up to {100 * day['bump_top_speed']:.0f} cm a second"
    return [*lines, f"Outside her nudges, she bumped into people {times} time{'s' * (times != 1)}{fast * bool(times)}.", REAL_SAD, "Her simulator senses and speed are better than the real Belfy's today.", "The real Belfy has no camera and hasn't flown yet.", *filter(None, [floor_plan_credit(day)])]


def arrival(day, decide):
    """The step she touches the person she just picked to go to, if that is soon enough to wait for."""
    who, k = decide["data"]["person"], decide["step"]
    after = (e["step"] for e in day["events"] if e["what"] == "nudge" and e["data"]["person"] == who and k <= e["step"] <= k + TRIP / day["dt"])
    return next(after, None) if decide["data"]["choice"] == "come_over" else None


def joined(windows, skip):
    shots = []
    for a, b in sorted(windows):
        if shots and a <= shots[-1][1] + skip:
            shots[-1][1] = max(shots[-1][1], b)
        else:
            shots.append([a, b])
    return shots


def length(shots, dt):
    return sum(b - a for a, b in shots) * dt + CARD


def seconds(film):
    """The end card stays for HOLD. The shots are picked with CARD, so a longer look at the card never needs new pictures."""
    return length(film["shots"], film["dt"]) + HOLD - CARD


def plan(day, table=""):
    dt, end = day["dt"], len(day["path"]) - 1
    skip = round(SKIP / dt)
    keys, wider = moments(day), 0
    told = {}
    came = [(e["step"], e["step"] + round(SLOWER[FISH] / dt)) for e in day["events"] if e["what"] == "fish"]
    for e in filter(tell, day["events"]):
        k = next((read for fish, read in came if e["what"] == "room" and fish <= e["step"] < read), e["step"])
        told.setdefault(k, []).append((tell(e), e["data"].get("eyes", {}).get("picture")))
    for t in day["touches"]:
        if t["hard"] or t.get("fastest", t["speed"]) > GENTLE_SPEED:
            told.setdefault(t["step"] if t["hard"] else t.get("fastest_step", t["step"]), []).append((felt(t), None))
    read = round(READ / dt)
    stay = {k: k + read for k in told} | {e["step"]: there + read for e in day["events"] if e["what"] == "decide" and (there := arrival(day, e))}
    told[keys[1]["step"]].append((GAP, None))
    stay[keys[1]["step"]] += round(SLOWER[GAP] / dt) - read
    while True:
        shots = joined(([max(0, e["step"] - round((AROUND[e["what"]][0] + wider) / dt)), min(end, e["step"] + round((AROUND[e["what"]][1] + wider) / dt))] for e in keys), skip)
        while cut := [(shot, k) for shot in shots for k in stay if shot[0] <= k < shot[1] < stay[k]]:
            for shot, k in cut:
                shot[1] = max(shot[1], stay[k])
            shots = joined(shots, skip)
        if shots[-1][1] > end or not any(a <= keys[-1]["step"] < b for a, b in shots):
            raise SystemExit("this day ends too soon to read its last words")
        if length(shots, dt) >= SHORTEST:
            break
        if shots == [[0, end]]:
            raise SystemExit("this day is too short for a film")
        wider += 0.1
    if length(shots, dt) > LONGEST:
        raise SystemExit(f"these moments take {length(shots, dt):.0f} seconds")
    told.setdefault(shots[0][0], []).insert(0, (OPENING, None))
    words = []
    for a, b in shots:
        steps = [k for k in sorted(told) if a <= k < b]
        still = []
        for k, after in zip(steps, [*steps[1:], b]):
            still = [(born, *line) for born, *line in still if k - born < SLOWER.get(line[0], READ) / dt] + [(k, *line) for line in told[k]]
            sees = [picture for _, _, picture in still if picture]
            words.append({"from": k, "until": min(k + round(SHOW / dt), after, b), "text": " ".join(text for _, text, _ in still), **({"sees": sees[-1]} if sees else {})})
    jumps = [{"from": b, "until": min(b + read, end), "text": later((b - a) * dt), "big": True} for (_, a), (b, end) in itertools.pairwise(shots)]
    return {"seed": day.get("seed"), "dt": dt, "shots": shots, "words": words, "later": jumps, "card": card(day, table)}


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


def numbers(film):
    each = round(FPS * film["dt"])
    return [frame for a, b in film["shots"] for frame in range(a * each, b * each)]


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


def lines_box(lines, size, middle, across, shape):
    """Each line's own box and the plate behind them all, in dots."""
    from PIL import Image, ImageDraw, ImageFont

    draw, font = ImageDraw.Draw(Image.new("RGB", (1, 1))), ImageFont.truetype(FONT, size)
    boxes = [draw.textbbox((across, middle + LINE * size * k), line, font, anchor="mm") for k, line in enumerate(lines)]
    x0, y0, x1, y1 = (edge(box[k] for box in boxes) for k, edge in enumerate((min, min, max, max)))
    shift = max(0, size - x0) - max(0, x1 + size - shape[0])
    return across + shift, (x0 - size + shift, y0 - size / 2, x1 + size + shift, y1 + size / 2)


def write_on(picture, lines, size, middle, across=None):
    from PIL import ImageDraw, ImageFont

    across, plate = lines_box(lines, size, middle, across or picture.width / 2, picture.size)
    draw, font = ImageDraw.Draw(picture, "RGBA"), ImageFont.truetype(FONT, size)
    draw.rounded_rectangle(plate, size / 2, (10, 12, 16, 170))
    for k, line in enumerate(lines):
        draw.text((across, middle + LINE * size * k), line, (255, 255, 255), font, anchor="mm")


def hidden(box, them):
    """How much of them this box covers, from 0 to 1."""
    across, down = min(box[2], them[2]) - max(box[0], them[0]), min(box[3], them[3]) - max(box[1], them[1])
    return max(across, 0) * max(down, 0) / max((them[2] - them[0]) * (them[3] - them[1]), 1e-6)


def place(word, who, each, wide, tall, up=()):
    """Where the words and the picture of what she saw go: the spot that covers her, her dock, a face, a body or the words already up the least. The words stay at the bottom unless that is clearly worse. Big words go at the top, as near the middle as they can without touching the lamps or her dock."""
    now = [who[str(f)] for f in range(word["from"] * each, word["until"] * each, each) if str(f) in who]
    big, taken, out = "big" in word, [*up], {}

    def cost(box):
        crowd = sum(3 * sum(hidden(box, them) for them in (seen["her"], seen.get("dock"), *seen["faces"], *seen.get("keep", []) * big) if them) + 0.3 * sum(hidden(box, them) for them in seen["bodies"]) for seen in now)
        return crowd / max(len(now), 1) + 9 * sum(hidden(box, other) + hidden(other, box) for other in taken)
    if "sees" in word:
        high, edge = tall * 2 // 5, tall // 40
        across = high * 3 // 4 + 2 * max(2, edge // 5)
        spots = [(left, (left / wide, edge / tall, (left + across) / wide, (edge + high + tall / 12) / tall)) for left in (wide - across - edge, edge)]
        out["picture"] = min(spots, key=lambda spot: cost(spot[1]))
        taken.append(out["picture"][1])
    size, found = round(tall * LETTER * (BIG if big else 1)), []
    for k, (where, across, width) in enumerate(TOPS if big else SPOTS):
        lines = textwrap.wrap(word["text"], width)
        middle = tall * FOOTER - size * (1 + LINE * (len(lines) - 1)) if where == "low" else 1.9 * size
        x, plate = lines_box(lines, size, middle, across * wide, (wide, tall))
        box = (plate[0] / wide, plate[1] / tall, plate[2] / wide, plate[3] / tall)
        found.append((cost(box) + STAY_PUT * (k > 0 and not big), k, (lines, size, middle, x), box))
    out["words"] = min(found)[2:]
    return out


def corner(picture, file, left):
    from PIL import Image, ImageOps

    size, edge = picture.height * 2 // 5, picture.height // 40
    saw = ImageOps.expand(Image.open(file).convert("RGB").resize((size * 3 // 4, size)), max(2, edge // 5), (255, 255, 255))
    picture.paste(saw, (left, edge))
    write_on(picture, ["What she saw"], picture.height // 36, edge + saw.height + picture.height // 36, left + saw.width / 2)


def end_card(picture, lines):
    from PIL import ImageEnhance

    dark = ImageEnhance.Brightness(picture).enhance(0.35)
    write_on(dark, lines[:-1], dark.height // 26, dark.height * 0.28)
    write_on(dark, lines[-1:], dark.height // 40, dark.height * 0.8)
    return dark


def bottom_line(picture, left, right):
    from PIL import ImageDraw, ImageFont

    wide, tall = picture.size
    draw, font, middle, edge = ImageDraw.Draw(picture, "RGBA"), ImageFont.truetype(FONT, round(tall * LETTER)), tall * (1 + FOOTER + 0.008) / 2, 0.015 * wide
    draw.rectangle((0, tall * (FOOTER + 0.008), wide, tall), (10, 12, 16, 170))
    draw.text((edge, middle), left, (255, 255, 255), font, anchor="lm")
    draw.text((wide - edge, middle), right, (255, 255, 255), font, anchor="rm")


def pictures(day, film, folder, seen):
    from PIL import Image

    each, folder, places = round(FPS * film["dt"]), pathlib.Path(folder), {}
    who = json.loads((folder / "who.json").read_text(encoding="utf-8"))
    if "kept" not in who:
        raise SystemExit(f"the pictures in {folder} already have words on them. Draw them again with draw_film.py")
    left = film_words.title(day, who["kept"]) + film_words.pretend(day)
    for a, b in film["shots"]:
        for frame in range(a * each, b * each):
            bare = Image.open(folder / f"{frame:04d}.png").convert("RGB")
            if max(high - low for low, high in bare.getextrema()) < FLAT:
                raise SystemExit(f"picture {frame} in {folder} is one flat color")
            picture = bare.copy()
            bottom_line(picture, left, film_words.told(day, frame / FPS))
            for w in (*film["later"], *film["words"]):
                if w["from"] * each <= frame < w["until"] * each:
                    known = w["from"], w["text"]
                    up = [places[j["from"], j["text"]]["words"][1] for j in film["later"] if j is not w and j["from"] <= w["from"] < j["until"]]
                    spots = places[known] = places.get(known) or place(w, who, each, *picture.size, up)
                    if "sees" in w:
                        corner(picture, pathlib.Path(seen) / w["sees"], spots["picture"][0])
                    write_on(picture, *spots["words"][0])
            yield picture
    last = end_card(bare, film["card"])
    for _ in range(HOLD * FPS):
        yield last


def note(day, film, folder, file, out):
    """What the film owes whoever watches: all that the pictures' own note says, where the film jumps, and what the numbers on its end card count."""
    folder, file, out = (pathlib.Path(p).resolve().as_posix() for p in (folder, file, out))
    shows = pathlib.Path(folder, "film.proof.txt").read_text(encoding="utf-8").partition("shows: ")[2].strip()
    at, counts = [[film_words.clock(k * film["dt"]) for k in shot] for shot in film["shots"]], re.findall(r"\d+ of \d+", film["card"][1])
    jumps = "".join(f"jumps from {a} to {b} on the simulator's clock and " for (_, a), (b, _) in itertools.pairwise(at))
    said = [shows, f"It {jumps}ends at {at[-1][1]}."] + [f"{' and '.join(counts)} count her looks where her reader matched the mood we gave that person."] * bool(counts)
    said += ["The chirp sound was added afterwards."] + [f"{credit}." for credit in [floor_plan_credit(day)] if credit]
    return f"made by: python {pathlib.Path(__file__).resolve().as_posix()} make {file} {folder} {out}\nfrom: {file}\nshows: {' '.join(said)}\n"


def stamp(file):
    return hashlib.sha256(file.read_bytes()).hexdigest() if file.exists() else None


def listed(folder):
    return {line[1]: line[0] for line in map(str.split, (folder / LIST).read_text(encoding="utf-8").splitlines()) if len(line) == 2}


def code_in_git(commit):
    done = subprocess.run(["git", "-C", str(DRAWING), "archive", commit, "."], check=False, capture_output=True)
    if done.returncode:
        return []
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as saved:
        return [saved.extractfile(name).read() for name in sorted(saved.getnames()) if re.fullmatch(r"(?!draw_film\.)\w+\.py", name)]


def made_from(file, code):
    """One number for the day and the code that draws it, the same on every computer."""
    return hashlib.sha256(b"".join(text.replace(b"\r\n", b"\n") for text in (file.read_bytes(), *code))).hexdigest()


def check_pictures(file, film, folder):
    try:
        recipe, drawn = json.loads((folder / "recipe.json").read_text(encoding="utf-8")), listed(folder)
    except OSError as e:
        raise SystemExit(f"{folder} has no list of the pictures draw_film.py drew") from e
    if recipe["frames"] != frames(film, film["dt"]) or recipe["made_from"] != made_from(file, code_in_git(recipe["commit"])):
        raise SystemExit(f"the pictures in {folder} show a different day or other shots than {file}, or the code that drew them isn't in git")
    wanted = ["who.json", "film.proof.txt", *(f"{frame:04d}.png" for frame in numbers(film))]
    if wrong := [name for name in wanted if name not in drawn or stamp(folder / name) != drawn[name]]:
        raise SystemExit(f"{len(wrong)} files in {folder} are missing or aren't the ones that were drawn: {', '.join(wrong[:9])}")


def make(file, folder, out):
    import home_day

    file, folder, out = (pathlib.Path(p).resolve() for p in (file, folder, out))
    proof = pathlib.Path(f"{out}.proof.txt")
    if out.exists() or proof.exists():
        raise SystemExit(f"{out} or its proof note is already there. Pick a new name")
    day, film = load(file)
    if lies := home_day.lies(day):
        raise SystemExit("\n".join([f"{file} says things that can't be true:", *lies]))
    if loose := [f.name for f in (file, file.with_name(TABLE), *(file.with_name(w["sees"]) for w in film["words"] if "sees" in w)) if not film_words.in_git(f)]:
        raise SystemExit(f"git doesn't hold {', '.join(loose)} just as it is here")
    check_pictures(file, film, folder)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix="unfinished_", ignore_cleanup_errors=True) as unfinished:
        new, tune, said = (pathlib.Path(unfinished, name) for name in ("film", "tune", "note"))
        sound(day, film, tune)
        shown = pictures(day, film, folder, file.parent)
        first = next(shown)
        with subprocess.Popen(["ffmpeg", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{first.width}x{first.height}", "-r", str(FPS), "-i", "-",
                               "-i", str(tune), "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", "-f", "mp4", str(new)], stdin=subprocess.PIPE) as ffmpeg:
            for picture in itertools.chain([first], shown):
                ffmpeg.stdin.write(picture.tobytes())
        if ffmpeg.returncode:
            raise SystemExit("ffmpeg could not make the film")
        said.write_text(f"{note(day, film, folder, file, out)}sha256: {stamp(new)}\n", encoding="utf-8")
        proof.hardlink_to(said)
        try:
            out.hardlink_to(new)
        except OSError:
            proof.unlink()
            raise


def load(file):
    file = pathlib.Path(file)
    try:
        day = json.loads(file.read_text(encoding="utf-8"))
        return day, plan(day, file.with_name(TABLE).read_text(encoding="utf-8"))
    except OSError as e:
        raise SystemExit(f"can't open the day or its table: {e}") from e
    except KeyError as e:
        raise SystemExit(f"can't use {file}, it has no {e}. Is it a day from home_day.py?") from e


def main():
    job, file = sys.argv[1:3]
    if job == "plan":
        film = load(file)[1]
        print(json.dumps({**film, "seconds": round(seconds(film), 1), "frames": frames(film, film["dt"])}, indent=1))
    else:
        make(file, *sys.argv[3:5])


if __name__ == "__main__":
    main()
