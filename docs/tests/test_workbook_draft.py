import pathlib
import re

DRAFT = pathlib.Path(__file__).resolve().parents[1] / "workbook-draft-ideas.md"


def test_draft_covers_all_18_sections_and_says_its_not_johns_answers():
    text = DRAFT.read_text(encoding="utf-8")
    assert "not John's answers" in text, "say up top these are Claude's drafts, so John rewrites them in his own words"
    found = sorted({int(n) for n in re.findall(r"^## (\d\d) ", text, re.M)})
    assert found == list(range(1, 19)), f"missing workbook sections: {sorted(set(range(1, 19)) - set(found))}"


def test_founder_alignment_is_left_for_john():
    text = DRAFT.read_text(encoding="utf-8")
    section = text.split("## 18 ", 1)[1]
    for q in ("18.1", "18.2", "18.3"):
        line = next(l for l in section.splitlines() if q in l)
        assert "TBD" in line, f"{q} is personal; leave it TBD for John"
