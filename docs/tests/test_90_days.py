import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = (ROOT / "docs" / "90-days.md").read_text(encoding="utf-8")
ROWS = re.findall(r"^\| \[(.)\] \| (.+)$", DOC, re.M)


def test_all_17_tasks_are_listed():
    assert len(ROWS) == 17, f"the 90-day plan has 17 tasks, found {len(ROWS)}"


def test_progress_line_matches_the_boxes():
    done = sum(1 for mark, _ in ROWS if mark == "x")
    partly = sum(1 for mark, _ in ROWS if mark == "~")
    assert f"**Progress: {done} / 17 done**" in DOC, f"progress line should say {done} / 17"
    if partly:
        assert f"({partly} more partly done)" in DOC, f"progress line should say {partly} more partly done"


def test_every_ticked_box_points_to_a_file_that_exists():
    for mark, rest in ROWS:
        if mark != "x":
            continue
        proof = rest.rstrip(" |").split(" | ")[-1]
        paths = re.findall(r"`([^`]+\.[a-z]+)`", proof)
        assert paths, f"ticked task has no proof file: {rest[:50]}"
        for p in paths:
            assert (ROOT / p).exists() or (ROOT / "sim/python" / p).exists(), f"proof file {p} doesn't exist; untick the box or add it"
