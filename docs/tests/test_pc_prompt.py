import re
import pathlib

PROMPT = pathlib.Path(__file__).resolve().parents[1] / "prompts" / "pc-godot.md"


def test_my_pc_prompt_is_in_the_repo_with_godot_steps_and_safety():
    assert PROMPT.exists(), "keep John's PC master prompt at docs/prompts/pc-godot.md so the PC gets it with git pull"
    text = PROMPT.read_text(encoding="utf-8")
    for must in ("Running Godot on this PC", "--headless", "--shot=", "Safety:", "Nothing from the webcam ever leaves this PC"):
        assert must in text, f"the PC prompt lost: {must}"


def test_prompt_says_the_coin_flip_installs_itself():
    text = PROMPT.read_text(encoding="utf-8")
    assert "last session couldn't find the vault" not in text, "HB-45 put the coin flip in the repo: drop the old vault warning"
    assert "coin flip installs itself" in text


MASTER = PROMPT.parent / "master.md"


def test_my_master_prompt_is_in_the_repo_and_the_pc_prompt_points_to_it():
    assert MASTER.exists(), "copy my master prompt to docs/prompts/master.md so the PC session follows it too"
    master = MASTER.read_text(encoding="utf-8")
    for must in ("PART B. LAUREN'S VERIFY-FIRST WORKFLOW", "PART E. SKILLS JOHN USES"):
        assert must in master, f"master.md lost: {must}; copy it again from my master prompt"
    pc = PROMPT.read_text(encoding="utf-8")
    for must in ("docs/prompts/master.md", "## Skills and the pod", "obra/superpowers"):
        assert must in pc, f"pc-godot.md needs: {must}; add the '## Skills and the pod' section"
    for name, text in (("master.md", master), ("pc-godot.md", pc)):
        assert "—" not in text, f"{name} has an em dash: use a comma, a colon or a new sentence"


def test_local_session_master_prompt_has_everything():
    local = PROMPT.parent / "local-session.md"
    assert local.exists(), "write docs/prompts/local-session.md: the one prompt a local session reads first"
    text = local.read_text(encoding="utf-8")
    for must in ("What we did in the cloud session", "How to work agentically", "Skills: pick, and install what's missing",
                 "Lessons we learned the hard way", "The original master prompt"):
        assert must in text, f"local-session.md lost its section: {must}"
    original = (PROMPT.parent / "master.md").read_text(encoding="utf-8")
    assert original.strip() in text, "paste docs/prompts/master.md word for word at the end of local-session.md"
    assert "—" not in text, "no em dashes in local-session.md: use a comma, colon or new sentence"


def test_local_session_checks_never_leave_the_repo_root():
    text = (PROMPT.parent / "local-session.md").read_text(encoding="utf-8")
    for line in text.splitlines():
        assert not re.match(r"\s*cd\s", line) and "&& cd " not in line, f"wrap it in a subshell so the next check still starts at the repo root: ({line})"


def test_superpowers_installs_from_the_marketplace_it_registers():
    for name in ("local-session.md", "pc-godot.md"):
        text = (PROMPT.parent / name).read_text(encoding="utf-8")
        if "superpowers@superpowers-marketplace" in text:
            assert "marketplace add obra/superpowers-marketplace" in text, \
                f"{name}: obra/superpowers registers 'superpowers-dev'; add obra/superpowers-marketplace before installing superpowers@superpowers-marketplace"
            assert "marketplace add obra/superpowers`" not in text, f"{name}: drop the obra/superpowers marketplace add"
