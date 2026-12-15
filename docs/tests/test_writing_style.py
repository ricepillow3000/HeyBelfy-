import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[2]
DASHES = ("—", "–")


def _our_words():
    files = subprocess.run(["git", "ls-files", "*.md", "*.html", "*.js", "*.css"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    return [f for f in files if not f.startswith(".claude/") and not f.startswith("site/vendor/")]


def test_no_em_dashes_in_anything_people_read():
    hits = []
    for f in _our_words():
        for n, line in enumerate((ROOT / f).read_text(encoding="utf-8").splitlines(), 1):
            if any(d in line for d in DASHES):
                hits.append(f"{f}:{n}")
    assert not hits, "John's rule: no em dashes. Use a comma, a colon or a new sentence instead: " + ", ".join(hits)


def test_the_writing_rule_is_written_down():
    rules = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert "## How we write" in rules, "keep John's writing rule in CLAUDE.md so every session sees it"
    assert "no em dashes" in rules
