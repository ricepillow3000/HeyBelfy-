import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC_FILE = ROOT / "docs" / "fun-proof.md"


def _read(path):
    return path.read_text(encoding="utf-8") if path.exists() else ""


HTML = _read(ROOT / "site" / "index.html")
CSS = _read(ROOT / "site" / "style.css")
SOUND = _read(ROOT / "site" / "sound.js")
APP = _read(ROOT / "site" / "app.js")
DOC = _read(DOC_FILE)
LOADED = sorted(set(re.findall(r"""['"`]rive/([\w-]+)\.riv""", APP)))
RML = {name: _read(ROOT / "rive" / name / "scene.rml") for name in LOADED}

NUMBER = re.compile(r"^\d+(\.\d+)?$")
LOOP = r"animation:\s*([\w-]+)[^;}\"]*infinite"
SECTIONS = ["Latency, laptop", "Latency, phone", "Slow machine check", "Idle loops", "Reduced motion", "What you can play with", "Sound", "Playtest sheet"]
WHERE = {"belfy": "belfy", "clippings": "clipping", "desk": "toy", "sea": "seal|ocean"}
SAMPLE_WHERE = {"belfy": "Belfy, always", "desk": "phone toy, held", "sea": "the ocean and seals"}
DEMOS = {"ring-alarm": 'class="glossy button ring-btn"', "pillow": "spot-pillow", "blanket": "spot-blanket", "lamp": "spot-lamp", "plant": "spot-plant", "door": "spot-door", "pixel-belfy": 'class="belfy-px"'}
QUESTIONS = ["poke first", "keep doing", "bugged", "too much", "1 to 5"]


def phone_hidden_toys(css, toys):
    """Toys that the css hides on a phone, read from the css, never typed in here."""
    wide = re.search(r"@media \(min-width:80rem\)\{(.*?)\n\}", css, re.S)
    only_wide = css.count(".toy{display:block}") == 1 and bool(wide) and ".toy{display:block}" in wide.group(1)
    return set(toys) if ".toy{display:none" in css and only_wide else set()


def hidden_on_phone(css, rule):
    """True when the narrow-screen block of the css contains this rule."""
    block = re.search(r"@media \(max-width:47\.99rem\)\{(.*?)\n\}", css, re.S)
    return rule in (block.group(1) if block else "")


def playable(html, sound, css):
    """What you can poke, read from the page, the css and the sound table, so the report can't drift."""
    toys = sorted(set(re.findall(r'class="toy toy-(\w+)', html)) | set(re.findall(r"\.toy-(\w+)", sound)))
    placed = re.findall(r'class="stick tape stick-(\w+)"[^>]*><img class="clip"[^>]*src="img/([\w-]+)\.png"', html)
    clips = ["clip-" + n for _, n in placed]
    phone_clips = ["clip-" + n for pos, n in placed if not (pos in ("bl", "br") and ".stick-bl{display:none}" in css)]
    demos = [name for name, mark in DEMOS.items() if mark in html]
    phone_toys = [t for t in toys if t not in phone_hidden_toys(css, toys)]
    capsule_gone = hidden_on_phone(css, ".capsule{display:none")
    nokia_gone = capsule_gone or hidden_on_phone(css, ".nokia,.nokia-note{display:none")
    stamp_gone = not hidden_on_phone(css, ".j-piece{display:block")
    prop_gone = bool(re.search(r"\.(cat|prop)[^{}]*\{[^{}]*display:none", css))
    peak_gone = ".join-peak{display:none" in css
    note_peaks_gone = ".note-peak{display:none" in css
    mountain = html.count('class="bevel mountain"')
    nokia = html.count('class="bevel nokia"')
    props = len(re.findall(r'<svg class="prop\b', html))
    stamps = len(re.findall(r'class="[^"]*\bj-piece\b', html))
    belfy = int('class="win-logo"' in html)
    cat = ["cat"] if 'class="prop cat"' in html else []
    rows = list(dict.fromkeys(clips))
    phone_rows = list(dict.fromkeys(phone_clips))
    laptop = ["toy-" + t for t in toys] + rows + ["mountain"] * mountain + ["belfy"] * belfy + demos + cat
    phone = ["toy-" + t for t in phone_toys] + phone_rows + ["mountain"] * (mountain and not capsule_gone) + ["belfy"] * belfy + demos + cat * (not prop_gone)
    counts = {
        "toys": (len(toys), len(phone_toys)),
        "clippings": (len(clips), len(phone_clips)),
        "props": (props, 0 if prop_gone else props - peak_gone - 2 * note_peaks_gone),
        "stamps": (stamps, 0 if stamp_gone else stamps),
        "mountain": (mountain, 0 if capsule_gone else mountain),
        "time capsule": (nokia, 0 if nokia_gone else nokia),
        "belfy": (belfy, belfy),
        "demos": (len(demos), len(demos)),
    }
    tiles = len({m.group(1).split()[-1] for a in re.findall(r'<article class="tile .*?</article>', html, re.S) for m in re.finditer(r'<button class="([^"]*)"', a)})
    return laptop, phone, counts, tiles, len(demos)


def sections(doc):
    out = {}
    for block in re.split(r"^## ", doc, flags=re.M)[1:]:
        title, _, body = block.partition("\n")
        out[title.strip()] = body
    return out


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def table(body):
    lines = [l for l in body.splitlines() if l.lstrip().startswith("|")]
    if len(lines) < 3 or not set("".join(cells(lines[1]))) <= set("-: "):
        return None
    head = cells(lines[0])
    rows = [cells(l) for l in lines[2:]]
    return (head, rows) if all(len(r) == len(head) for r in rows) else None


def find(secs, prefix):
    return next((body for title, body in secs.items() if title.startswith(prefix)), None)


def num(cell):
    return float(cell) if NUMBER.match(cell) else None


def label(name):
    return re.sub(r"(?<!^)(?=[A-Z])", " ", name).lower()


def rive_loops(rml):
    """Every endless LinearAnimation in the .rml files as (scene, name), so a new loop needs a row."""
    out = []
    for scene, text in sorted(rml.items()):
        for tag in re.findall(r"<LinearAnimation\b[^>]*>", text):
            if re.search(r'loopValue="(loop|pingPong)"', tag):
                out.append((scene, re.search(r'name="(\w+)"', tag).group(1)))
    return sorted(set(out))


def check(doc, html=HTML, css=CSS, sound=SOUND, app=APP, rml=RML):
    bad = []
    if not doc.strip():
        return ["docs/fun-proof.md is missing or empty"]
    secs = sections(doc)
    tabs = {}
    for name in SECTIONS:
        body = find(secs, name)
        if body is None:
            bad.append(f"missing section: {name}")
        elif (t := table(body)) is None:
            bad.append(f"section '{name}' has no proper table")
        else:
            tabs[name] = t
    first = find(secs, "Read this first") or ""
    if "stand-in" not in first or "playtest" not in first.lower():
        bad.append("'Read this first' must say the numbers are stand-ins and the playtest is the real proof")
    if re.search(r"opus|sonnet|haiku|fable|claude", doc, re.I):
        bad.append("no model names in the report")

    loaded = sorted(set(re.findall(r"""['"`]rive/([\w-]+)\.riv""", app)))
    for path in re.findall(r"""['"`]rive/[^'"`]*""", app):
        if not re.fullmatch(r"""['"`]rive/[\w-]+\.riv""", path):
            bad.append(f"the page builds a rive path I cannot resolve ({path}): name each scene in full so its loops get checked")
    for name in loaded:
        if not rml.get(name):
            bad.append(f"the page loads rive/{name}.riv but rive/{name}/scene.rml was not read, so its loops are unchecked")
        if not (ROOT / "site" / "rive" / f"{name}.riv").exists() and app is APP:
            bad.append(f"the page loads rive/{name}.riv but the file is not in site/rive")
    if app is APP:
        for orphan in sorted(p.stem for p in (ROOT / "site" / "rive").glob("*.riv") if p.stem not in loaded):
            bad.append(f"site/rive/{orphan}.riv is never loaded: delete it, or load it and list its loops")

    laptop, phone, counts, tiles, demos = playable(html, sound, css)
    if tiles != demos:
        bad.append(f"the page has {tiles} kinds of thing to press in the bento tiles but the report knows {demos} demos: a new one needs a row")

    phone_title = next((t for t in secs if t.startswith("Latency, phone")), "")
    if "dpr 2" not in phone_title:
        bad.append("the 'Latency, phone' heading must say dpr 2, that is the gate")
    dpr3 = next((t + body for t, body in secs.items() if t.startswith("Phone at dpr 3")), None)
    if dpr3 is None or "needs a real phone" not in dpr3:
        bad.append("a 'Phone at dpr 3' section must say dpr 3 needs a real phone")

    for name, want in (("Latency, laptop", laptop), ("Latency, phone", phone)):
        if name not in tabs:
            continue
        head, rows = tabs[name]
        if head != ["thing", "what I did", "p50 ms", "max ms"]:
            bad.append(f"{name}: columns must be thing | what I did | p50 ms | max ms")
            continue
        got = [r[0] for r in rows]
        if sorted(got) != sorted(want):
            bad.append(f"{name}: rows must be exactly {sorted(want)}, got {sorted(got)}")
        for r in rows:
            p50, top = num(r[2]), num(r[3])
            if not r[1]:
                bad.append(f"{name}: {r[0]} must say what I did to it")
            if p50 is None or top is None:
                bad.append(f"{name}: {r[0]} needs numbers in ms, got '{r[2]}' and '{r[3]}'")
            elif p50 <= 0 or top <= 0:
                bad.append(f"{name}: {r[0]} is p50 {p50} max {top}, a poke cannot answer in 0 ms")
            elif not p50 <= top <= 100:
                bad.append(f"{name}: {r[0]} is p50 {p50} max {top}, the max must be at most 100 ms")

    if "Slow machine check" in tabs:
        head, rows = tabs["Slow machine check"]
        if head != ["thing", "p50 ms", "max ms"]:
            bad.append("Slow machine check: columns must be thing | p50 ms | max ms")
        else:
            slow = []
            for r in rows:
                p50, top = num(r[1]), num(r[2])
                if p50 is None or top is None:
                    bad.append(f"Slow machine check: {r[0]} needs numbers in ms, got '{r[1]}' and '{r[2]}'")
                elif not 0 < p50 <= top:
                    bad.append(f"Slow machine check: {r[0]} is p50 {p50} max {top}, the p50 must be above 0 and at most the max")
                elif top > 100:
                    slow.append((r[0], r[2]))
            for name, top in slow:
                if name not in first or top not in first:
                    bad.append(f"Slow machine check: {name} is {top} ms, over 100 ms, and 'Read this first' must say so by name and number")
            if slow and re.search(r"rows over 100 ms: none", find(secs, "Slow machine check"), re.I):
                bad.append("Slow machine check: the text says no row is over 100 ms but the table has one")

    for riv in sorted(set(re.findall(r"rive/[\w-]+\.riv", doc))):
        if not (ROOT / "site" / riv).exists():
            bad.append(f"{riv} is in the report but the site has no such file")
    if "start focus" in doc.lower() and "start focus" not in html.lower():
        bad.append("the report names a start focus control the page does not have")

    phone_text = find(secs, "Latency, phone") or ""
    if counts["time capsule"][1] and re.search(r"hides(?:(?!shows)[^.])*time capsule", phone_text):
        bad.append("Latency, phone: the text says the phone hides the time capsule, but the page shows it")
    if not counts["toys"][1] and re.search(r"shows\s+\w+\s+toys", phone_text):
        bad.append("Latency, phone: the text says the phone shows toys, but the page hides all of them")

    if "Idle loops" in tabs:
        head, rows = tabs["Idle loops"]
        if head != ["loop", "where", "period s", "flashes per s"]:
            bad.append("Idle loops: columns must be loop | where | period s | flashes per s")
        else:
            for r in rows:
                period, flash = num(r[2]), num(r[3])
                if not r[1]:
                    bad.append(f"Idle loops: {r[0]} must say where it runs")
                if period is None or period <= 0 or flash is None:
                    bad.append(f"Idle loops: {r[0]} needs a period above 0 and a flash number")
                elif flash > 3:
                    bad.append(f"Idle loops: {r[0]} flashes {flash} times a second, the limit is 3")
            for loop in sorted(set(re.findall(LOOP, css + html))):
                if not any(r[0] == f"{loop} (CSS)" for r in rows):
                    bad.append(f"Idle loops: the page has an endless '{loop}' animation and the list has no '{loop} (CSS)' row")
            for scene, anim in rive_loops(rml):
                if not any(r[0] == label(anim) and re.search(WHERE.get(scene, scene), r[1], re.I) for r in rows):
                    bad.append(f"Idle loops: rive/{scene} has an endless '{anim}' loop and the list has no '{label(anim)}' row for it")
            if not rows:
                bad.append("Idle loops: the list is empty")
            if re.search(r"no endless loop in the page's own css", doc, re.I) and any(r[0].endswith("(CSS)") for r in rows):
                bad.append("Idle loops: the text says there is no endless loop in the page's own CSS, but the list has CSS loop rows")

    if "Reduced motion" in tabs:
        head, rows = tabs["Reduced motion"]
        got = {r[0]: num(r[1]) for r in rows}
        if head != ["case", "changed frames in 5 s"]:
            bad.append("Reduced motion: columns must be case | changed frames in 5 s")
        for case in ("laptop reduced motion", "phone reduced motion"):
            if got.get(case) != 0:
                bad.append(f"Reduced motion: '{case}' must be 0 changed frames, got {got.get(case)}")
        for case in ("laptop motion on (control)", "phone motion on (control)"):
            if not (got.get(case) or 0) > 0:
                bad.append(f"Reduced motion: '{case}' must be above 0, or the method proves nothing")

    if "What you can play with" in tabs:
        head, rows = tabs["What you can play with"]
        got = {r[0]: (num(r[1]), num(r[2])) for r in rows}
        want = counts
        if head != ["thing", "laptop", "phone"]:
            bad.append("What you can play with: columns must be thing | laptop | phone")
        for k, v in want.items():
            if got.get(k) != v:
                bad.append(f"What you can play with: '{k}' should be {v} (laptop, phone) from the page, got {got.get(k)}")
        total = got.get("total")
        if total != (sum(v[0] for v in want.values()), sum(v[1] for v in want.values())):
            bad.append(f"What you can play with: 'total' should add up to {sum(v[0] for v in want.values())} and {sum(v[1] for v in want.values())}, got {total}")

    if "Sound" in tabs:
        head, rows = tabs["Sound"]
        got = {r[0]: num(r[1]) for r in rows}
        if head != ["case", "sounds started"]:
            bad.append("Sound: columns must be case | sounds started")
        if got.get("sound off") != 0:
            bad.append(f"Sound: 'sound off' must start 0 sounds, got {got.get('sound off')}")
        for case in ("sound on", "back on"):
            if not (got.get(case) or 0) > 0:
                bad.append(f"Sound: '{case}' must start sounds, got {got.get(case)}")

    if "Playtest sheet" in tabs:
        head, rows = tabs["Playtest sheet"]
        if len(head) != 3 or head[0] != "question":
            bad.append("Playtest sheet: columns must be question | one column for each founder")
        if len(rows) != len(QUESTIONS):
            bad.append(f"Playtest sheet: needs exactly {len(QUESTIONS)} questions, got {len(rows)}")
        for r, key in zip(rows, QUESTIONS):
            if key not in r[0].lower():
                bad.append(f"Playtest sheet: question '{r[0]}' should be about '{key}'")
            if any(r[1:]):
                bad.append(f"Playtest sheet: '{r[0]}' already has an answer, leave it blank for the founders")
    return bad


def test_the_fun_report_is_complete():
    problems = check(DOC)
    assert not problems, "docs/fun-proof.md is not ready:\n- " + "\n- ".join(problems)


def sample(html=HTML, sound=SOUND, css=CSS, rml=RML):
    """A report that is fine by construction, built from the page itself. Planted breaks mutate this one."""
    laptop, phone, counts, _, _ = playable(html, sound, css)
    play = "\n".join(f"| {k} | {a} | {b} |" for k, (a, b) in counts.items())
    total = (sum(a for a, _ in counts.values()), sum(b for _, b in counts.values()))

    def rows(names):
        return "\n".join(f"| {n} | did it | 20 | 40 |" for n in names)

    loops = "\n".join([f"| {label(n)} | {SAMPLE_WHERE.get(s, s)} | 4 | 1 |" for s, n in rive_loops(rml)] + [f"| {n} (CSS) | the page | 4 | 1 |" for n in sorted(set(re.findall(LOOP, css + html)))])
    slow_rows = "\n".join(f"| {n} | 20 | 40 |" for n in laptop)
    head = "| thing | what I did | p50 ms | max ms |\n|---|---|---|---|"
    H = "## "
    return f"""# Fun proof

{H}Read this first
These are stand-ins. The playtest is the real proof.

{H}Latency, laptop
{head}
{rows(laptop)}

{H}Latency, phone (375x812, dpr 2, touch)
{head}
{rows(phone)}

{H}Phone at dpr 3 (info only, needs a real phone)
Not a gate.

{H}Slow machine check
| thing | p50 ms | max ms |
|---|---|---|
{slow_rows}

{H}Idle loops
| loop | where | period s | flashes per s |
|---|---|---|---|
{loops}

{H}Reduced motion
| case | changed frames in 5 s |
|---|---|
| laptop reduced motion | 0 |
| phone reduced motion | 0 |
| laptop motion on (control) | 90 |
| phone motion on (control) | 40 |

{H}What you can play with
| thing | laptop | phone |
|---|---|---|
{play}
| total | {total[0]} | {total[1]} |

{H}Sound
| case | sounds started |
|---|---|
| sound on | 12 |
| sound off | 0 |
| back on | 12 |

{H}Playtest sheet
| question | John | co-founder |
|---|---|---|
| What did you poke first? | | |
| What did you keep doing? | | |
| What bugged you? | | |
| What felt like too much? | | |
| How fun was it, 1 to 5? | | |
"""


def test_the_sample_report_passes_so_the_planted_breaks_mean_something():
    assert not check(sample()), check(sample())


def _line(doc, prefix, first):
    sec = next(m for m in re.finditer(r"^## " + re.escape(prefix) + r".*$", doc, re.M))
    return next(l for l in doc[sec.end():].splitlines() if l.startswith(f"| {first} |"))


def _first_cell(doc, prefix):
    sec = next(m for m in re.finditer(r"^## " + re.escape(prefix) + r".*$", doc, re.M))
    rows = [l for l in doc[sec.end():].split("\n## ")[0].splitlines() if l.startswith("|")][2:]
    return cells(rows[0])[0]


def _in_section(doc, prefix, line, new):
    start = next(re.finditer(r"^## " + re.escape(prefix) + r".*$", doc, re.M)).end()
    return doc[:start] + doc[start:].replace(line, new, 1)


def _swap(doc, prefix, first, cell, value):
    line = _line(doc, prefix, first)
    parts = line.strip("|").split("|")
    parts[cell] = f" {value} "
    return _in_section(doc, prefix, line, "|" + "|".join(parts) + "|")


def _drop(doc, prefix, first):
    return _in_section(doc, prefix, _line(doc, prefix, first) + "\n", "")


NL = chr(10)


def _over(doc):
    return _swap(doc, "Slow machine check", "belfy", 2, 107.4).replace("These are stand-ins.", "These are stand-ins. belfy 107.4.", 1)


def _phone_says(doc, text):
    head = "## Latency, phone (375x812, dpr 2, touch)" + NL
    return doc.replace(head, head + text + NL, 1)


BREAKS = {
    "a value over 100 ms": lambda d: _swap(d, "Latency, laptop", "belfy", 3, 101),
    "a phone value over 100 ms": lambda d: _swap(d, "Latency, phone", "belfy", 3, 250),
    "a value that is not a number": lambda d: _swap(d, "Latency, laptop", "belfy", 2, "fast"),
    "a p50 above the max": lambda d: _swap(d, "Latency, laptop", "belfy", 2, 99.5),
    "a missing laptop row": lambda d: _drop(d, "Latency, laptop", "belfy"),
    "a missing phone row": lambda d: _drop(d, "Latency, phone", "belfy"),
    "a demo row gone": lambda d: _drop(d, "Latency, laptop", "ring-alarm"),
    "the matterhorn row gone from the phone, where it now shows": lambda d: _drop(d, "Latency, phone", "mountain"),
    "a doc that says no loops while it lists CSS loops": lambda d: d + "\nThere is no endless loop in the page's own CSS.\n",
    "a row with no 'what I did'": lambda d: _swap(d, "Latency, laptop", "mountain", 1, ""),
    "an idle loop over 3 flashes a second": lambda d: _swap(d, "Idle loops", _first_cell(d, "Idle loops"), 3, 4),
    "a CSS loop row gone": lambda d: _drop(d, "Idle loops", "wave (CSS)"),
    "a CSS loop row that only has the name inside a longer one": lambda d: d.replace("| wave (CSS) |", "| fin wave |", 1),
    "the ping pong wave row gone": lambda d: _drop(d, "Idle loops", "wave"),
    "every Rive loop row gone": lambda d: re.sub(r"^\| (blink|wave|carried) \|.*\n", "", d, flags=re.M),
    "a latency of 0 for p50": lambda d: _swap(d, "Latency, laptop", "mountain", 2, 0),
    "a latency of 0 for p50 and max": lambda d: _swap(_swap(d, "Latency, phone", "belfy", 2, 0), "Latency, phone", "belfy", 3, 0),
    "a phone gate that no longer says dpr 2": lambda d: d.replace("Latency, phone (375x812, dpr 2, touch)", "Latency, phone (375x812, touch)", 1),
    "a dpr 3 section gone": lambda d: d.replace("## Phone at dpr 3", "## Something at dpr 3", 1),
    "a dpr 3 section that forgets it needs a real phone": lambda d: d.replace("needs a real phone", "is fine", 1),
    "an idle loop with no period": lambda d: _swap(d, "Idle loops", _first_cell(d, "Idle loops"), 2, 0),
    "a motion that still runs under reduced motion": lambda d: _swap(d, "Reduced motion", "laptop reduced motion", 1, 3),
    "a control that never moved": lambda d: _swap(d, "Reduced motion", "phone motion on (control)", 1, 0),
    "a wrong play count": lambda d: _swap(d, "What you can play with", "toys", 1, 9),
    "a total that does not add up": lambda d: _swap(d, "What you can play with", "total", 2, 99),
    "sound that still plays when off": lambda d: _swap(d, "Sound", "sound off", 1, 4),
    "sound that never plays when on": lambda d: _swap(d, "Sound", "sound on", 1, 0),
    "playtest answers already filled in": lambda d: _swap(d, "Playtest sheet", _first_cell(d, "Playtest sheet"), 1, "the ball"),
    "a playtest question missing": lambda d: _drop(d, "Playtest sheet", _first_cell(d, "Playtest sheet")),
    "a slow machine row over 100 ms that the summary does not name": lambda d: _swap(d, "Slow machine check", "belfy", 2, 107.4),
    "a slow machine section that says no row is over 100 ms while one is": lambda d: _over(d).replace("## Slow machine check" + NL, "## Slow machine check" + NL + "Rows over 100 ms: none." + NL, 1),
    "a phone paragraph that says the time capsule is hidden": lambda d: _phone_says(d, "The phone layout hides the ball and the time capsule."),
    "a phone paragraph that says toys show": lambda d: _phone_says(d, "The phone layout shows two toys in the corners."),
    "a slow machine max that is not a number": lambda d: _swap(d, "Slow machine check", "belfy", 2, "fast"),
    "a slow machine p50 above its max": lambda d: _swap(d, "Slow machine check", "belfy", 1, 90),
    "a slow machine p50 that is not a number": lambda d: _swap(d, "Slow machine check", "belfy", 1, "n/a"),
    "a power on claim for a Rive file the site no longer has": lambda d: d + "\nThe CRT power on plays rive/crt.riv once.\n",
    "a control the page does not have": lambda d: d + "\nI also pressed start focus.\n",
    "a missing section": lambda d: d.replace("## Idle loops", "## Something else", 1),
    "the stand-in note gone": lambda d: d.replace("stand-in", "proof"),
    "a model name": lambda d: d + "\nBuilt with Opus.\n",
}


@pytest.mark.parametrize("name", BREAKS)
def test_planted_break_is_caught(name):
    assert check(BREAKS[name](sample())), f"the check missed: {name}"


def test_a_new_thing_on_the_page_needs_a_row_in_the_report():
    doc = sample()
    assert check(doc, html=HTML + '<svg class="toy toy-cat float"></svg>'), "a new toy slipped in unmeasured"
    assert check(doc, sound=SOUND + "\n  ...press('.toy-kite', 'tap'),"), "a new sound-table toy slipped in unmeasured"
    assert check(doc, html=HTML + '<button class="stick tape stick-tl" type="button"><img class="clip" src="img/seal-new.png"></button>'), "a new clipping slipped in unmeasured"
    assert check(doc, html=HTML + '<svg class="prop dog"></svg>'), "a new prop slipped in unmeasured"
    assert check(doc, html=HTML + '<article class="tile tile-new"><button class="go">go</button></article>'), "a new bento demo slipped in unmeasured"
    assert check(doc, css=CSS + ".a{animation:spin 2s infinite}"), "a new endless loop slipped in unlisted"
    assert check(doc, rml={**RML, "belfy": RML["belfy"] + '<LinearAnimation loopValue="loop" duration="10" name="Spin"/>'}), "a new endless Rive loop slipped in unlisted"
    assert check(doc, app=APP + " fetch('rive/ghost.riv');"), "a rive file the page loads that has no scene to read slipped in"
    assert check(doc, app=APP + " fetch(`rive/${name}.riv`);"), "a built rive path slipped past the loop check"
