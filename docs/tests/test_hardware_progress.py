import pathlib

HARDWARE = pathlib.Path(__file__).resolve().parents[2] / "hardware" / "prototype-1"
README = (HARDWARE / "README.md").read_text(encoding="utf-8")


def test_readme_links_every_progress_page():
    pages = [p.relative_to(HARDWARE).as_posix() for p in sorted((HARDWARE / "progress").glob("*/README.md"))]
    assert "progress/2026-12-22-hey-belfy/README.md" in pages, "write the page for the night Belfy first answered"
    missing = [p for p in pages if f"]({p})" not in README]
    assert not missing, f"link these in hardware/prototype-1/README.md so people find them: {missing}"


def test_readme_knows_belfy_ran_for_real():
    assert "hasn't run on a real board" not in README, "her code ran on the real Pico on Dec 22, 2026: update the README"
