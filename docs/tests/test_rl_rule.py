import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]


def test_every_session_sees_how_belfy_learns():
    rules = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    title = "## How Belfy learns"
    assert title in rules, "keep John's RL rule in CLAUDE.md so every session sees it"
    part = rules.split(title, 1)[1].split("\n## ", 1)[0]
    for must in ("reinforcement learning", "In simulator work on her brain, always start with RL", "new rooms", "hard hits", "never by points", "before the training starts", "different helper", "Safety stays in plain code"):
        assert must in part, f"John's RL rule lost this part: {must}"
