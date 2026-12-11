import os, shutil, subprocess, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def fresh_clone_without_vault():
    tmp = Path(tempfile.mkdtemp())
    work = tmp / "HeyBelfy-"
    work.mkdir()
    shutil.copytree(REPO / ".claude", work / ".claude")
    run = lambda *a: subprocess.run(a, cwd=work, check=True, capture_output=True, text=True)
    run("git", "init", "-q")
    run("git", "config", "user.name", "John Nguyen")
    run("git", "config", "user.email", "145785792+ricepillow3000@users.noreply.github.com")
    env = {**os.environ, "HOME": str(tmp), "CLAUDE_PROJECT_DIR": str(work)}
    subprocess.run(["bash", ".claude/hooks/session-start.sh"], cwd=work, env=env, check=True, capture_output=True)
    return work, run


def test_session_start_puts_a_coin_flip_in_a_clone_with_no_vault():
    work, _ = fresh_clone_without_vault()
    hook = work / ".git" / "hooks" / "commit-msg"
    assert hook.exists(), "No vault on this computer, so session-start.sh must copy .claude/hooks/coin-flip.py in as the commit-msg hook"


def test_coin_flip_strips_agent_lines_and_lands_both_sides():
    work, run = fresh_clone_without_vault()
    seen = set()
    for i in range(40):
        (work / "f.txt").write_text(str(i))
        run("git", "add", "f.txt")
        run("git", "commit", "-q", "-m", "I tried a thing\n\nCo-Authored-By: Claude Opus <x@y>\nClaude-Session: https://claude.ai/code/x")
        msg = run("git", "log", "-1", "--format=%B").stdout
        assert "Claude-Session" not in msg and "Opus" not in msg
        tail = msg.strip().splitlines()[-1]
        seen.add(tail == "Co-Authored-By: Claude <noreply@anthropic.com>")
    assert seen == {True, False}, "the coin must land heads and tails, never a pattern"
