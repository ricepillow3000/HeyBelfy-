import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
IDEA = ROOT / "docs" / "big-idea.md"


def test_the_big_idea_from_our_talk_is_written_down():
    text = IDEA.read_text(encoding="utf-8")
    for must in ("human to human", "journal", "doesn't keep", "not in English", "friendship points", "level up", "race", "forum", "teach", "Tamagotchi", "2026-12-21"):
        assert must.lower() in text.lower(), f"big-idea.md should keep the part about {must!r} from our 2026-12-21 talk"
    assert "## Still to figure out" in text, "keep the open questions apart from what we decided"


def test_the_readme_points_to_the_big_idea():
    assert "`docs/big-idea.md`" in (ROOT / "README.md").read_text(encoding="utf-8"), "list big-idea.md in the README's table so people find it"
