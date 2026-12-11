import pathlib
import re

TICKETS = pathlib.Path(__file__).resolve().parents[1] / "tickets.md"


def ticket_ids():
    rows = re.findall(r"^\| HB-(\d+) \|", TICKETS.read_text(encoding="utf-8"), re.M)
    return [int(n) for n in rows]


def test_every_ticket_number_is_used_once():
    ids = ticket_ids()
    twice = sorted({n for n in ids if ids.count(n) > 1})
    assert not twice, f"HB-{twice} show up more than once in docs/tickets.md: new ticket = highest HB number in git log plus one"


def test_no_ticket_number_is_missing():
    ids = ticket_ids()
    missing = sorted(set(range(1, max(ids) + 1)) - set(ids))
    assert not missing, f"HB-{missing} are missing from docs/tickets.md: add a row for each, even a skipped one, before a new ticket"
