import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]


def test_every_session_sees_how_belfy_learns():
    rules = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    title = "## How Belfy learns"
    assert title in rules, "keep John's RL rule in CLAUDE.md so every session sees it"
    part = rules.split(title, 1)[1].split("\n## ", 1)[0]
    for must in ("reinforcement learning", "In simulator work on her brain, always start with RL", "new rooms", "hard hits", "never by points", "before the training starts", "different helper", "Safety stays in plain code"):
        assert must in part, f"John's RL rule lost this part: {must}"


def test_the_learning_playbook_covers_every_kind_of_learning():
    assert "docs/learning-playbook.md" in (ROOT / "CLAUDE.md").read_text(encoding="utf-8"), "point every session to the learning playbook"
    book = (ROOT / "docs" / "learning-playbook.md").read_text(encoding="utf-8")
    for kind in ("Reinforcement learning", "Curriculum learning", "Learning from examples", "Learning from a teacher", "Practice with changing bodies", "Continual learning", "World models"):
        assert f"| {kind} |" in book, f"the playbook lost its row for {kind}"
    for part in ("## The biggest gap", "## What to test next", "## What we couldn't check"):
        assert part in book, f"the playbook lost this part: {part}"
