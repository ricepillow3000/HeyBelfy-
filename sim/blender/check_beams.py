"""Checks a finished beam film against the flight it says it shows. It works everything out again from the flight file by itself, and never asks the code that drew the film.

Run: python sim/blender/check_beams.py FILM.json [FILM.mp4]
FILM.json holds what make_beam_film.py read back out of every picture: where she was, every beam as Blender held it, and every word with its box.
It prints each lie it finds and stops with an error, or says how many pictures match.
"""
import hashlib
import json
import math
import pathlib
import subprocess
import sys

SAVED_EVERY, PICTURES, HER_HEIGHT = 0.1, 30, 1.0
NEAR, SAME_ANGLE, SAME_SIZE, SLIM = 0.003, math.radians(0.2), 0.01, 0.15
OPENING_PICTURES, LEGEND_PICTURES, HELD = 60, 96, 6
WARM, COOL = [1.0, 0.25, 0.03], [0.07, 0.34, 1.0]
CLOSE, TOUCHES = 0.9, 0.06
STILL_A_GUESS = "measured", "real speed", "like the real"
SAFE_ON_PHONES = 0.07, 0.12, 0.93, 0.78


def moments_of(film):
    """For every picture, where in the flight she is, and the moment its words and numbers have to come from."""
    each = film["speed"] * 1.0 / PICTURES / SAVED_EVERY
    return [(first + k * each, first + k // HELD * HELD * each) for first, last in film["stretches"] for k in range(math.ceil((last - first) / each - 1e-6))]


def between(trip, at):
    k = min(int(at), len(trip["path"]) - 2)
    (x, y, turn), (x1, y1, turn1) = trip["path"][k:k + 2]
    share, swing = at - k, (turn1 - turn + math.pi) % (2 * math.pi) - math.pi
    return x + share * (x1 - x), y + share * (y1 - y), turn + share * swing


def line(trip, step):
    nose, left = ([*trip["heard"][step], "off"])[:2]
    near = [not isinstance(meters, str) and float(f"{meters:.1f}") <= CLOSE for meters in (nose, left)]
    if trip["modes"][step] == "reflex":
        return "Backing off"
    if nose == "lost":
        return "No reading"
    return "Something close" if near[0] else "Something on her left" if near[1] else "Clear ahead"


def disagree(ahead, doing):
    """True when a stranger would see the number and the words say different things."""
    near = ahead not in ("lost", "3 m+") and float(ahead.split()[0]) <= CLOSE
    return {"Clear ahead": near or ahead == "lost", "Something close": not near, "No reading": ahead != "lost"}.get(doing, False)


def apart(a, b):
    return max(abs(x - y) for x, y in zip(a, b, strict=True))


def angle_between(a, b):
    return abs((a - b + math.pi) % (2 * math.pi) - math.pi)


def right_color(color, meters):
    if meters <= 0.45:
        return apart(color, WARM) < 0.01
    if meters >= 2.0:
        return apart(color, COOL) < 0.01
    return (color[0] > color[2]) == (meters < 1.15) or 1.0 < meters < 1.3


def beam_lies(trip, sensor, beam, heard, her):
    x, y, turn = her
    hit, aim = not isinstance(heard, str), turn + math.radians(sensor["left_deg"])
    way, long = (math.cos(aim), math.sin(aim)), heard if hit else sensor["reach_m"]
    tip = [x + trip["radius"] * way[0], y + trip["radius"] * way[1], HER_HEIGHT]
    end = [tip[0] + long * way[0], tip[1] + long * way[1], HER_HEIGHT]
    off = [b - a for a, b in zip(beam["from"], beam["to"])]
    if apart(beam["from"], tip) > NEAR:
        yield "doesn't start at the sensor"
    if abs(math.hypot(*off) - long) > NEAR:
        yield f"is {math.hypot(*off):.2f} m long, and the saved step says {long:.2f}"
    if long > 0.02 and (angle_between(math.atan2(off[1], off[0]), aim) > SAME_ANGLE or abs(off[2]) > NEAR):
        yield "points the wrong way"
    if beam["thick_m"] > SLIM:
        yield "is wide, and the simulator only measured a thin line"
    if beam["hit"] != hit or (beam["strength"] > 0.5 and not hit):
        yield f"looks like a hit, and the saved reading is {heard}" if not hit else "looks empty, and something was there"
    works = sensor["status"] == "working"
    if beam["dashed"] == works:
        yield "should be dashed, she doesn't have it yet" if not works else "is dashed, and she has it"
    if (beam["end_light"] is not None) != (hit and works) or (beam["end_light"] and apart(beam["end_light"], end) > NEAR):
        yield "has its end light in the wrong place"
    if hit and beam["gap_m"] > TOUCHES:
        yield f"stops in empty air, {beam['gap_m']:.2f} m from the nearest drawn thing ({beam['on']})"
    if hit and not right_color(beam["color"], long):
        yield "has the wrong color for that distance"


def picture_lies(film, trip, k, at, held, said):
    step, read, words = int(at + 1e-6), int(held + 1e-6), said["words"]
    if said["picture"] != k or abs(said["at"] - at) > 1e-3:
        yield "shows another moment of the flight"
        return
    her = between(trip, at)
    if apart(said["her"][:3], (*her[:2], HER_HEIGHT)) > NEAR or angle_between(said["her"][3], her[2]) > SAME_ANGLE:
        yield "shows her where she is not"
    if abs(said["her_size_m"] - 2 * trip["radius"]) > SAME_SIZE:
        yield "shows her in the wrong size"
    if said["room_m"] < trip["radius"] - 0.02:
        yield "shows a body that cuts into something"
    flew = [(sensor, trip["heard"][step][i]) for i, sensor in enumerate(trip["sensors"]) if sensor["on"]]
    if [beam["name"] for beam in said["beams"]] != [sensor["name"] for sensor, _ in flew]:
        yield "has beams that don't match the sensors that were on"
    else:
        for (sensor, heard), beam in zip(flew, said["beams"]):
            yield from (f"has a {beam['name']} beam that {lie}" for lie in beam_lies(trip, sensor, beam, heard, her))
    if not 1 <= film["speed"] <= 12:
        yield "runs too fast to be fair"
    if any(word in json.dumps(words).lower() for word in STILL_A_GUESS):
        yield "sells something that is still a guess as real"
    if words.get("steady") != f"Simulator, {film['speed']:g}x speed":
        yield "doesn't say it is a simulator and tell the speed-up"
    legend = [["Distance sensor", "She has it now"] if sensor["status"] == "working" else ["Second sensor", "Coming next"] for sensor in trip["sensors"]]
    if words.get("opening") != ("Her nose sensor sees what's ahead." if k < OPENING_PICTURES else None):
        yield "has the wrong opening words, or shows them at the wrong time"
    if words.get("legend") != (legend if 0 <= k - OPENING_PICTURES < LEGEND_PICTURES else None):
        yield "has a legend that doesn't match her sensors, or that shows at the wrong time"
    if abs(said["words_at"] - held) > 1e-3:
        yield "has words and numbers that don't change together 5 times a second"
    heard = trip["heard"][read][0]
    ahead = f"{trip['sensors'][0]['reach_m']:g} m+" if heard == "empty" else heard if isinstance(heard, str) else f"{heard:.1f} m"
    for name, true in (("speed", f"{100 * trip['speed'][read]:.1f}"), ("ahead", ahead), ("doing", line(trip, read))):
        if words.get(name) != true:
            yield f"has the {'line' if name == 'doing' else name} {words.get(name)!r}, and the saved step says {true!r}"
    if disagree(words.get("ahead", "lost"), words.get("doing")):
        yield f"has a number and words that disagree: {words.get('ahead')} and {words.get('doing')}"
    x0, y0, x1, y1 = said["her_box"]
    if any(a < x1 and c > x0 and b < y1 and d > y0 for a, b, c, d in said["boxes"]):
        yield "has words that cover her"
    if film["size"][0] < film["size"][1] and any(a < SAFE_ON_PHONES[0] or b < SAFE_ON_PHONES[1] or c > SAFE_ON_PHONES[2] or d > SAFE_ON_PHONES[3] for a, b, c, d in said["boxes"]):
        yield "has words outside the safe part of a phone"


def lies(film):
    found = [f"the {name} file changed after the film was made" for name in ("flight", "table") if hashlib.sha256(pathlib.Path(film[name]).read_bytes()).hexdigest() != film[f"{name}_sha256"]]
    trip, table = (json.loads(pathlib.Path(film[name]).read_text(encoding="utf-8")) for name in ("flight", "table"))
    at = moments_of(film)
    if len(at) != len(film["pictures"]):
        found.append(f"there are {len(film['pictures'])} pictures, and those moments need {len(at)}")
    for k, ((moment, held), said) in enumerate(zip(at, film["pictures"])):
        found += [f"picture {k} {lie}" for lie in picture_lies(film, trip, k, moment, held, said)]
    if film["stretches"] != sorted(film["stretches"]):
        found.append("the film jumps back in time")
    flown = [flight for setting in table.values() if isinstance(setting, dict) for flight in setting["rows"]]
    hard, soft = ([flight[kind] > 0 for flight in flown] for kind in ("hard_hits", "soft_touches"))
    thanks = " ".join(word for word in trip.get("real", {}).get("credits", "").split() if "http" not in word).rstrip(",")
    if film["ending"] != {"credit": thanks and f"{thanks}, changed by us", "steady": "Simulator", "ending": [[str(len(hard)), "simulated flight" + "s" * (len(hard) != 1)], ["All" if all(soft) and len(soft) > 1 else str(soft.count(True)), "had soft bumps"], [str(hard.count(True)), "had a hard hit"], ["", "The real Belfy hasn't flown yet."]]}:
        found.append("the end card doesn't match the table, or misses its floor plan credit")
    return found


def video_lies(film, video):
    said = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=width,height,nb_read_frames", "-of", "csv=p=0", str(video)],
                          check=True, capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.strip()
    wanted = f"{film['size'][0]},{film['size'][1]},{len(film['pictures']) + film['ending_pictures']}"
    return [] if said == wanted else [f"the video is {said} (wide, tall, pictures) and should be {wanted}"]


def main():
    film = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    found = lies(film) + [lie for video in sys.argv[2:] for lie in video_lies(film, video)]
    if found:
        raise SystemExit("\n".join([f"{len(found)} lies", *found[:40]]))
    print(f"all {len(film['pictures'])} pictures match {film['flight']}")


if __name__ == "__main__":
    main()
