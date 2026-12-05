import datetime as dt
import pathlib
import re

DOC = (pathlib.Path(__file__).resolve().parents[1] / "roadmap.md").read_text(encoding="utf-8")


def _weeks():
    section = DOC.split("## Phase 0 and 1, week by week", 1)[1].split("\n## ", 1)[0]
    return [r for r in section.splitlines() if r.startswith("| Mon ")]


def test_weeks_are_mondays_in_order_with_no_gaps():
    dates = [dt.datetime.strptime(re.match(r"\| Mon (\d+ \w+ \d{4})", r).group(1), "%d %b %Y").date() for r in _weeks()]
    assert len(dates) >= 12, "keep at least 12 weeks planned ahead"
    for d in dates:
        assert d.weekday() == 0, f"{d} is not a Monday"
    for a, b in zip(dates, dates[1:]):
        assert (b - a).days == 7, f"gap or repeat between {a} and {b}; slide the rows, don't skip a week"


def test_every_week_has_learn_build_done_and_post():
    for r in _weeks():
        cells = [c.strip() for c in r.strip("|").split("|")]
        assert len(cells) == 5 and all(cells), f"a week is missing Learn/Build/Done when/Post: {r[:40]}"


def test_phases_follow_the_founders_timeline():
    for phase in ("0 Foundations", "1 Virtual Belfy", "2 Learning Belfy", "3 Alarm Belfy", "4 Real Belfy", "5 Product"):
        assert f"| {phase} |" in DOC, f"phase '{phase}' fell out of the timeline"
