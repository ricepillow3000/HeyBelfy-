import functools
import html.parser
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
SCENES = {name: _read(ROOT / "rive" / name / "scene.rml") or _read(ROOT / "rive" / name / "build.mjs") for name in LOADED}

NUMBER = re.compile(r"^\d+(\.\d+)?$")
LOOP = r"animation:\s*([\w-]+)[^;}\"]*infinite"
SECTIONS = ["Latency, laptop", "Latency, phone", "Slow machine check", "Idle loops", "Reduced motion", "What you can play with", "Sound", "Playtest sheet"]
PLACES = {
    ("clippings", "HarpPup"): "a clipping",
    ("clippings", "Rock"): "a clipping",
    ("clippings", "Swim"): "a clipping",
    ("room", "TimeMachine"): "the time machine",
}
KINDS = ["toys", "clippings", "props", "time machine", "belfy", "demos"]
SINGLES = {
    "win-logo": ("belfy", "belfy"),
    "time-machine": ("time machine", "time-machine"),
    "gif": ("demos", "gif"),
    "ring-btn": ("demos", "ring-alarm"),
    "alarm-phone": ("demos", "alarm-phone"),
    "belfy-px": ("demos", "pixel-belfy"),
    "phone": ("demos", "phone"),
    "px-seal": ("toys", "pixel-seal"),
}
LAPTOP = {"width": 1440, "height": 900, "hover": "hover"}
PHONE = {"width": 375, "height": 812, "hover": "none"}
VOID = {"br", "hr", "img", "input", "link", "meta", "source", "wbr"}
QUESTIONS = ["poke first", "keep doing", "bugged", "too much", "1 to 5"]


class Page(html.parser.HTMLParser):
    """Keeps each element with a class, and each button, together with everything it sits inside."""

    def __init__(self, text):
        super().__init__()
        self.inside, self.paths = [], []
        self.feed(text)

    def handle_startendtag(self, tag, attrs):
        path = [*self.inside, (tag, {k: v or "" for k, v in attrs})]
        if "class" in path[-1][1] or tag == "button":
            self.paths.append(path)
        return path

    def handle_starttag(self, tag, attrs):
        path = self.handle_startendtag(tag, attrs)
        if tag not in VOID:
            self.inside = path

    def handle_endtag(self, tag):
        opened = [i for i, (name, _) in enumerate(self.inside) if name == tag]
        if opened:
            self.inside = self.inside[: opened[-1]]


def media_fits(head, screen):
    return head.startswith("@media") and any(query_fits(f"@media {part}", screen) for part in head.removeprefix("@media").split(","))


def query_fits(head, screen):
    if head.split() == ["@media", "print"]:
        return False
    if re.sub(r"\([^()]*\)|\b(?:and|screen)\b|\s", "", head) != "@media":
        raise ValueError(f"I cannot read this screen rule: {head}")
    turned = "landscape" if screen["width"] > screen["height"] else "portrait"
    plain = {"orientation": turned, "hover": screen["hover"], "prefers-reduced-motion": "no-preference", "forced-colors": "none", "scripting": "enabled"}
    for feature, value in re.findall(r"\(\s*([\w-]+)\s*:\s*([^()]+?)\s*\)", head):
        edge, _, side = feature.partition("-")
        if feature in plain:
            fits = plain[feature] == value
        elif edge in ("min", "max") and side in ("width", "height"):
            size = float(value.removesuffix("rem")) * 16
            fits = screen[side] >= size if edge == "min" else screen[side] <= size
        else:
            raise ValueError(f"I cannot read this screen rule: {head}")
        if not fits:
            return False
    return True


PIECE = re.compile(r"\.([\w-]+)|\[([\w-]+)\]|:not\((\.[\w-]+|\[[\w-]+\])\)")


@functools.cache
def read_part(part):
    name = re.match(r"\*|[\w-]*", part).group()
    rest = part[len(name):]
    return name, PIECE.findall(rest), not PIECE.sub("", rest)


def fits_part(part, element):
    tag, attrs = element
    name, pieces, readable = read_part(part)
    if not readable or name not in ("", "*", tag):
        return False
    classes = attrs.get("class", "").split()
    return all(c in classes if c else a in attrs if a else not fits_part(no, element) for c, a, no in pieces)


def fits_selector(selector, path):
    *above, last = selector.replace(">", " ").split()
    parents = reversed(path[:-1])
    return fits_part(last, path[-1]) and all(any(fits_part(part, e) for e in parents) for part in reversed(above))


def hiding_rules(css, screen):
    """The css rules for this screen that set display or visibility, weakest first."""
    rules, heads = [], []
    for text, brace in re.findall(r"([^{}]*)([{}])", css):
        if brace == "{":
            heads.append(text.strip())
            continue
        head = heads.pop()
        if head.startswith("@") or not all(media_fits(h, screen) for h in heads):
            continue
        for prop, value, loud in re.findall(r"(?<![\w-])(display|visibility)\s*:\s*([\w-]+)\s*(!important)?", text):
            for selector in filter(None, (s.strip() for s in head.split(","))):
                tags = len(re.findall(r"(?:^|[\s>])\w", selector))
                rules.append((bool(loud), len(PIECE.findall(selector)), tags, len(rules), selector, prop, value))
    return sorted(rules)


def is_shown(path, rules, known):
    """True when neither this nor anything around it is hidden. known remembers the answers for one screen."""
    if not path:
        return True
    me = id(path[-1])
    if me not in known:
        style = {prop: value for *_, selector, prop, value in rules if fits_selector(selector, path)}
        hidden = "hidden" in path[-1][1] or style.get("display") == "none" or style.get("visibility") == "hidden"
        known[me] = not hidden and is_shown(path[:-1], rules, known)
    return known[me]


def thing(path):
    """The (kind, row name) of something you can poke, or None."""
    attrs = path[-1][1]
    classes = attrs.get("class", "").split()
    if "toy" in classes:
        return "toys", next((c for c in classes if c.startswith("toy-")), "toy")
    if "clip" in classes:
        return "clippings", "clip-" + pathlib.PurePosixPath(attrs.get("src", "")).stem
    if "prop" in classes:
        return "props", next((c for c in classes if c != "prop"), "prop")
    return next((SINGLES[c] for c in classes if c in SINGLES), None)


@functools.cache
def playable(page, sound, css):
    """What you can poke, read from the page, the css and the sound table, so the report can't drift."""
    paths = Page(page).paths
    found = [(path, thing(path)) for path in paths if thing(path)]
    named = {name for _, (_, name) in found}
    only_sound = [("toys", t) for t in sorted(set(re.findall(r"\.(toy-\w+)", sound)) - named)]
    seen = []
    for screen in (LAPTOP, PHONE):
        rules, known = hiding_rules(css, screen), {}
        seen.append([what for path, what in found if is_shown(path, rules, known)] + only_sound)
    laptop, phone = ([name for _, name in dict.fromkeys(things)] for things in seen)
    counts = {}
    for kind in KINDS:
        rows = [[name for k, name in things if k == kind] for things in seen]
        counts[kind] = tuple(len(set(r) if kind in ("toys", "demos") else r) for r in rows)
    in_tiles = [path for path in paths if path[-1][0] == "button" and any(tag == "article" and "tile" in a.get("class", "").split() for tag, a in path)]
    unknown = sorted({path[-1][1].get("class", "no class") for path in in_tiles if not thing(path)})
    return laptop, phone, counts, unknown


def sections(doc):
    out = {}
    for block in re.split(r"^## ", doc, flags=re.MULTILINE)[1:]:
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


def scene_loops(scene, text):
    """Every endless loop in one scene as (place, name), and True when a loop is written in a way I can't read."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    pieces = re.findall(r"<Artboard\b[^>]*>|<LinearAnimation\b[^>]*>|\bartboard\(\{[^}]*\}|\banimation\(\{[^}]*\}", text)
    out, board = set(), ""
    unread = len(re.findall(r"\bloop", text)) != sum(len(re.findall(r"\bloop", p)) for p in pieces)
    for piece in pieces:
        name = re.search(r"""\bname(?:=|:\s*)["'](\w+)["']""", piece)
        loop = re.search(r"""\bloop(?:Value)?(?:=|:\s*)["'](loop|pingPong|oneShot)["']""", piece)
        if not name or ("loop" in piece and not loop):
            unread = True
        elif "rtboard" in piece:
            board = name.group(1)
        elif loop and loop.group(1) != "oneShot":
            out.add((PLACES.get((scene, board), f"{scene} {board}"), label(name.group(1))))
    return out, unread


def rive_loops(scenes):
    """Every endless loop in every scene as (place, name), so a new loop needs a row."""
    return sorted(set().union(*(scene_loops(scene, text)[0] for scene, text in scenes.items())))


def check(doc, html=HTML, css=CSS, sound=SOUND, app=APP, scenes=SCENES):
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
    if re.search(r"opus|sonnet|haiku|fable|claude", doc, re.IGNORECASE):
        bad.append("no model names in the report")

    loaded = sorted(set(re.findall(r"""['"`]rive/([\w-]+)\.riv""", app)))
    for path in re.findall(r"""['"`]rive/[^'"`]*""", app):
        if not re.fullmatch(r"""['"`]rive/[\w-]+\.riv""", path):
            bad.append(f"the page builds a rive path I cannot resolve ({path}): name each scene in full so its loops get checked")
    for name in loaded:
        if not scenes.get(name):
            bad.append(f"the page loads rive/{name}.riv but I found no rive/{name}/scene.rml or build.mjs, so its loops are unchecked")
        elif scene_loops(name, scenes[name])[1]:
            bad.append(f"rive/{name} has a loop written in a way I cannot read, so its loops are unchecked")
        if not (ROOT / "site" / "rive" / f"{name}.riv").exists() and app is APP:
            bad.append(f"the page loads rive/{name}.riv but the file is not in site/rive")
    if app is APP:
        for orphan in sorted(p.stem for p in (ROOT / "site" / "rive").glob("*.riv") if p.stem not in loaded):
            bad.append(f"site/rive/{orphan}.riv is never loaded: delete it, or load it and list its loops")

    laptop, phone, counts, unknown = playable(html, sound, css)
    if unknown:
        bad.append(f"the bento tiles have buttons the report does not know ({', '.join(unknown)}): a new one needs a row")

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
            if slow and re.search(r"rows over 100 ms: none", find(secs, "Slow machine check"), re.IGNORECASE):
                bad.append("Slow machine check: the text says no row is over 100 ms but the table has one")

    for riv in sorted(set(re.findall(r"rive/[\w-]+\.riv", doc))):
        if not (ROOT / "site" / riv).exists():
            bad.append(f"{riv} is in the report but the site has no such file")
    if "start focus" in doc.lower() and "start focus" not in html.lower():
        bad.append("the report names a start focus control the page does not have")

    phone_text = find(secs, "Latency, phone") or ""
    for kind in ("time machine", "props"):
        if counts[kind][1] and re.search(rf"hides(?:(?!shows)[^.])*{kind}", phone_text):
            bad.append(f"Latency, phone: the text says the phone hides the {kind}, but the page shows it")
    for kind in ("toys", "clippings"):
        if not counts[kind][1] and re.search(rf"shows(?:(?!hides)[^.])*{kind}", phone_text):
            bad.append(f"Latency, phone: the text says the phone shows {kind}, but the page hides all of them")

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
            page_loops = sorted(set(re.findall(LOOP, css + html)))
            for loop in page_loops:
                if not any(r[0] == f"{loop} (CSS)" for r in rows):
                    bad.append(f"Idle loops: the page has an endless '{loop}' animation and the list has no '{loop} (CSS)' row")
            for r in rows:
                if r[0] not in [f"{loop} (CSS)" for loop in page_loops] and not any(r[0] == loop and r[1].lower().startswith(place.lower()) for place, loop in rive_loops(scenes)):
                    bad.append(f"Idle loops: '{r[0]}' ({r[1]}) is in the list but that loop left the page")
            for place, loop in rive_loops(scenes):
                if not any(r[0] == loop and r[1].lower().startswith(place.lower()) for r in rows):
                    bad.append(f"Idle loops: the list has no '{loop}' row whose where starts with '{place}', and that loop never ends")
            if not rows:
                bad.append("Idle loops: the list is empty")
            if re.search(r"no endless loop in the page's own css", doc, re.IGNORECASE) and any(r[0].endswith("(CSS)") for r in rows):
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
        if sorted(r[0] for r in rows) != sorted([*want, "total"]):
            bad.append(f"What you can play with: rows must be exactly {[*want, 'total']}, got {[r[0] for r in rows]}")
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


def sample(html=HTML, sound=SOUND, css=CSS, scenes=SCENES):
    """A report that is fine by construction, built from the page itself. Planted breaks mutate this one."""
    laptop, phone, counts, _ = playable(html, sound, css)
    play = "\n".join(f"| {k} | {a} | {b} |" for k, (a, b) in counts.items())
    total = (sum(a for a, _ in counts.values()), sum(b for _, b in counts.values()))

    def rows(names):
        return "\n".join(f"| {n} | did it | 20 | 40 |" for n in names)

    loops = "\n".join([f"| {loop} | {place}, always | 4 | 1 |" for place, loop in rive_loops(scenes)] + [f"| {n} (CSS) | the page | 4 | 1 |" for n in sorted(set(re.findall(LOOP, css + html)))])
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
    sec = next(m for m in re.finditer(r"^## " + re.escape(prefix) + r".*$", doc, re.MULTILINE))
    return next(l for l in doc[sec.end():].splitlines() if l.startswith(f"| {first} |"))


def _first_cell(doc, prefix):
    sec = next(m for m in re.finditer(r"^## " + re.escape(prefix) + r".*$", doc, re.MULTILINE))
    rows = [l for l in doc[sec.end():].split("\n## ")[0].splitlines() if l.startswith("|")][2:]
    return cells(rows[0])[0]


def _in_section(doc, prefix, line, new):
    start = next(re.finditer(r"^## " + re.escape(prefix) + r".*$", doc, re.MULTILINE)).end()
    return doc[:start] + doc[start:].replace(line, new, 1)


def _swap(doc, prefix, first, cell, value):
    line = _line(doc, prefix, first)
    parts = line.strip("|").split("|")
    parts[cell] = f" {value} "
    return _in_section(doc, prefix, line, "|" + "|".join(parts) + "|")


def _drop(doc, prefix, first):
    return _in_section(doc, prefix, _line(doc, prefix, first) + "\n", "")


def _drop_loop(doc, loop, place):
    line = next(row for row in doc.splitlines() if row.startswith(f"| {loop} | {place}"))
    return _in_section(doc, "Idle loops", line + "\n", "")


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
    "a missing gif row": lambda d: _drop(d, "Latency, laptop", "gif"),
    "a missing gif row on the phone": lambda d: _drop(d, "Latency, phone", "gif"),
    "a missing time machine row": lambda d: _drop(d, "Latency, laptop", "time-machine"),
    "a missing time machine row on the phone": lambda d: _drop(d, "Latency, phone", "time-machine"),
    "the cat row gone from the phone": lambda d: _drop(d, "Latency, phone", "cat"),
    "a mountain row, which left the page": lambda d: _in_section(d, "Latency, laptop", "| belfy |", "| mountain | did it | 20 | 40 |\n| belfy |"),
    "a ball row, which is a mine now": lambda d: d.replace("| toy-mine |", "| toy-ball |"),
    "a cat row on the laptop, where the cat is hidden": lambda d: _in_section(d, "Latency, laptop", "| belfy |", "| cat | did it | 20 | 40 |\n| belfy |"),
    "a clipping row on the laptop, where the clippings are hidden": lambda d: _in_section(d, "Latency, laptop", "| belfy |", "| clip-seal-rock | did it | 20 | 40 |\n| belfy |"),
    "a folder row on the phone, where the folders are hidden": lambda d: _in_section(d, "Latency, phone", "| belfy |", "| toy-folder | did it | 20 | 40 |\n| belfy |"),
    "a clipping row on the phone, where the clippings are hidden": lambda d: _in_section(d, "Latency, phone", "| belfy |", "| clip-seal-rock | did it | 20 | 40 |\n| belfy |"),
    "a doc that says no loops while it lists CSS loops": lambda d: d + "\nThere is no endless loop in the page's own CSS.\n",
    "a row with no 'what I did'": lambda d: _swap(d, "Latency, laptop", "toy-mine", 1, ""),
    "an idle loop over 3 flashes a second": lambda d: _swap(d, "Idle loops", _first_cell(d, "Idle loops"), 3, 4),
    "a CSS loop row gone": lambda d: _drop(d, "Idle loops", "blink (CSS)"),
    "a CSS loop row that only has the name inside a longer one": lambda d: d.replace("| blink (CSS) |", "| quick blink |", 1),
    "a CSS loop row for a loop that left the page": lambda d: _in_section(d, "Idle loops", "| blink (CSS) |", "| wave (CSS) | Belfy fin | 1 | 2.5 |\n| blink (CSS) |"),
    "a Rive loop row for a drawing that left the page": lambda d: _in_section(d, "Idle loops", "| blink (CSS) |", "| waves back | the ocean | 4.8 | 0.5 |\n| blink (CSS) |"),
    "the clipping carried row gone": lambda d: _drop_loop(d, "carried", "a clipping"),
    "every Rive loop row gone": lambda d: re.sub(r"^\| (carried|orbit|float|seconds) \|.*\n", "", d, flags=re.MULTILINE),
    "the time machine orbit row gone": lambda d: _drop_loop(d, "orbit", "the time machine"),
    "the time machine float row gone": lambda d: _drop_loop(d, "float", "the time machine"),
    "the time machine seconds row gone": lambda d: _drop_loop(d, "seconds", "the time machine"),
    "a latency of 0 for p50": lambda d: _swap(d, "Latency, laptop", "toy-mine", 2, 0),
    "a latency of 0 for p50 and max": lambda d: _swap(_swap(d, "Latency, phone", "belfy", 2, 0), "Latency, phone", "belfy", 3, 0),
    "a phone gate that no longer says dpr 2": lambda d: d.replace("Latency, phone (375x812, dpr 2, touch)", "Latency, phone (375x812, touch)", 1),
    "a dpr 3 section gone": lambda d: d.replace("## Phone at dpr 3", "## Something at dpr 3", 1),
    "a dpr 3 section that forgets it needs a real phone": lambda d: d.replace("needs a real phone", "is fine", 1),
    "an idle loop with no period": lambda d: _swap(d, "Idle loops", _first_cell(d, "Idle loops"), 2, 0),
    "a motion that still runs under reduced motion": lambda d: _swap(d, "Reduced motion", "laptop reduced motion", 1, 3),
    "a control that never moved": lambda d: _swap(d, "Reduced motion", "phone motion on (control)", 1, 0),
    "a wrong play count": lambda d: _swap(d, "What you can play with", "toys", 1, 9),
    "a play count row for the stamps, which are gone": lambda d: _in_section(d, "What you can play with", "| total |", "| stamps | 0 | 0 |\n| total |"),
    "a play count row for the mountain, which is gone": lambda d: _in_section(d, "What you can play with", "| total |", "| mountain | 0 | 0 |\n| total |"),
    "a total that does not add up": lambda d: _swap(d, "What you can play with", "total", 2, 99),
    "sound that still plays when off": lambda d: _swap(d, "Sound", "sound off", 1, 4),
    "sound that never plays when on": lambda d: _swap(d, "Sound", "sound on", 1, 0),
    "playtest answers already filled in": lambda d: _swap(d, "Playtest sheet", _first_cell(d, "Playtest sheet"), 1, "the mine"),
    "a playtest question missing": lambda d: _drop(d, "Playtest sheet", _first_cell(d, "Playtest sheet")),
    "a slow machine row over 100 ms that the summary does not name": lambda d: _swap(d, "Slow machine check", "belfy", 2, 107.4),
    "a slow machine section that says no row is over 100 ms while one is": lambda d: _over(d).replace("## Slow machine check" + NL, "## Slow machine check" + NL + "Rows over 100 ms: none." + NL, 1),
    "a phone paragraph that says the time machine is hidden": lambda d: _phone_says(d, "The phone layout hides the mine and the time machine."),
    "a phone paragraph that says the props are hidden": lambda d: _phone_says(d, "The phone layout hides the props."),
    "a phone paragraph that says clippings show": lambda d: _phone_says(d, "The phone layout shows two clippings in the corners."),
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
    assert check(doc, html=HTML + '<article class="tile tile-new"><button type="button">go</button></article>'), "a tile button with no class slipped in unmeasured"
    assert check(doc, html=HTML.replace('class="time-machine"', 'class="hill"')), "the time machine became a new kind of button and nobody noticed"
    assert check(doc, css=CSS + ".a{animation:spin 2s infinite}"), "a new endless loop slipped in unlisted"
    assert check(doc, scenes={**SCENES, "clippings": SCENES["clippings"] + '<LinearAnimation loopValue="loop" duration="10" name="Spin"/>'}), "a new endless Rive loop slipped in unlisted"
    assert check(doc, scenes={**SCENES, "room": SCENES["room"] + "ab.animation({ name: 'spin', duration: 9, loop: 'pingPong' });"}), "a new endless loop in the room slipped in unlisted"
    assert check(doc, scenes={**SCENES, "room": SCENES["room"] + "ab.animation({ name: 'spin', duration: 9, loop: how });"}), "a loop I cannot read slipped past the loop check"
    assert check(doc, scenes={**SCENES, "room": ""}), "a scene with no source slipped past the loop check"
    assert check(doc, app=APP + " fetch('rive/ghost.riv');"), "a rive file the page loads that has no scene to read slipped in"
    assert check(doc, app=APP + " fetch(`rive/${name}.riv`);"), "a built rive path slipped past the loop check"


PAGE_CHANGES = {
    "the toys go away on a phone": lambda css: css + "@media (max-width:47.99rem){.toys{display:none}}",
    "the toys go away on a narrow or short screen": lambda css: css + "@media (max-width:47.99rem),(max-height:20rem){.toys{display:none}}",
    "the time machine is invisible on a laptop": lambda css: css + "@media (min-width:80rem){.time-machine{visibility:hidden}}",
    "the folders show on a phone": lambda css: css.replace(".desk-icons{display:none}", ""),
    "the clippings show on a phone": lambda css: css.replace(".stick:not([popover]){display:none}", ""),
    "the clippings show on a laptop": lambda css: css.replace(".win-founder .stick{display:none}", ""),
    "the cat shows on a laptop": lambda css: css.replace("  .cat{display:none}\n", ""),
    "the cat goes away": lambda css: css + ".cat{display:none}",
}


@pytest.mark.parametrize("name", PAGE_CHANGES)
def test_the_rows_follow_what_the_css_shows(name):
    css = PAGE_CHANGES[name](CSS)
    assert css != CSS, "the planted css change did nothing"
    assert check(sample(), css=css), f"the check missed: {name}"
    assert not check(sample(css=css), css=css), "a report made for the changed page should pass"


@pytest.mark.parametrize("section", ["Latency, laptop", "Latency, phone", "Idle loops", "What you can play with"])
def test_losing_any_one_row_is_caught(section):
    doc = sample()
    lines = [row for row in find(sections(doc), section).splitlines() if row.startswith("|")][2:]
    missed = [row for row in lines if not check(_in_section(doc, section, row + "\n", ""))]
    assert lines and not missed, f"the check missed these lost rows: {missed}"
