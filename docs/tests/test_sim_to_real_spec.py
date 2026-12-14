import pathlib
import re

SPEC = pathlib.Path(__file__).resolve().parents[1] / "superpowers" / "specs" / "2026-12-14-sim-to-real-design.md"


def _section(title):
    text = SPEC.read_text(encoding="utf-8")
    assert f"## {title}" in text, f"the sim-to-real spec lost its '{title}' part"
    return text.split(f"## {title}", 1)[1].split("\n## ", 1)[0]


def test_the_loop_has_a_box_diagram():
    loop = _section("1. The loop")
    for box in ("Python sim", "Brain", "Godot twin", "Real Belfy"):
        assert box in loop, f"the loop diagram is missing the '{box}' box"


def test_every_gap_row_has_a_real_source():
    rows = [r for r in _section("2. Gap table").splitlines() if r.startswith("| ") and not r.startswith("| What")]
    assert len(rows) >= 10, "the gap table should cover at least 10 gaps"
    for r in rows:
        assert len(r.strip("|").split("|")) == 5, f"a gap row needs what / sim now / real / change / source: {r[:50]}"
        assert re.search(r"https?://", r), f"every gap needs a source link: {r[:50]}"


def test_numbers_say_what_their_sources_say():
    table = _section("2. Gap table")
    for wrong, right in (("weighs 27 g", "the datasheet says 29 g"), ("8 to 12 hours", "the page says a couple of days"),
                         ("measured 3.2", "the source only says under 2 degrees per hour")):
        assert wrong not in table, f"'{wrong}' is not what the source says ({right}); open the link before changing a number"


def test_it_says_what_waits_and_what_is_not_needed_yet():
    split = _section("3. Before hardware, later, and not yet")
    for part in ("### Before hardware", "### Can wait", "### Not needed yet (YAGNI)"):
        assert part in split, f"missing '{part}'"
        items = split.split(part, 1)[1].split("\n### ", 1)[0]
        assert "\n- " in items, f"'{part}' has no items under it"
    yagni = split.split("### Not needed yet (YAGNI)", 1)[1]
    for item in (l for l in yagni.splitlines() if l.startswith("- ") and "camera" in l.lower()):
        assert "ready-made" in item, f"ticket 10 puts a camera on Belfy, so YAGNI can't rule one out: {item[:50]}"


def test_every_ticket_has_a_proof_test():
    tickets = [r for r in _section("4. Tickets, in order").splitlines() if re.match(r"\d+\. \*\*", r)]
    assert len(tickets) >= 4, "keep the ordered ticket list"
    for t in tickets:
        assert "Proof:" in t, f"a ticket has no proof test: {t[:50]}"


def test_the_tickets_cover_johns_goal():
    tickets = _section("4. Tickets, in order").lower()
    for need in ("battery", "dock", "rooms of many sizes", "noise, delay and drift", "emotion label",
                 "match body size", "godot buoyancy", "brain on the chip"):
        assert need in tickets, f"John's goal needs a ticket about '{need}'"
