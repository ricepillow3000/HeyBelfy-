import os, shutil, subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


def fresh_clone_without_vault(tmp):
    work = tmp / "HeyBelfy-"
    work.mkdir()
    shutil.copytree(REPO / ".claude", work / ".claude", ignore=shutil.ignore_patterns("worktrees"))
    run = lambda *a: subprocess.run(a, cwd=work, check=True, capture_output=True, text=True)
    run("git", "init", "-q")
    run("git", "config", "user.name", "John Nguyen")
    run("git", "config", "user.email", "145785792+ricepillow3000@users.noreply.github.com")
    env = {**os.environ, "HOME": str(tmp), "CLAUDE_PROJECT_DIR": str(work)}
    subprocess.run(["bash", ".claude/hooks/session-start.sh"], cwd=work, env=env, check=True, capture_output=True)
    return work, run


@pytest.fixture(scope="module")
def started(tmp_path_factory):
    return fresh_clone_without_vault(tmp_path_factory.mktemp("started"))[0]


@pytest.fixture
def clone(started, tmp_path):
    """My own copy of one started clone, so the start-up hook runs once for all of these."""
    work = shutil.copytree(started, tmp_path / started.name)
    return work, lambda *a: subprocess.run(a, cwd=work, check=True, capture_output=True, text=True)


def test_session_start_puts_a_coin_flip_in_a_clone_with_no_vault(tmp_path):
    work, _ = fresh_clone_without_vault(tmp_path)
    hook = work / ".git" / "hooks" / "commit-msg"
    assert hook.exists(), "No vault on this computer, so session-start.sh must copy .claude/hooks/coin-flip.py in as the commit-msg hook"


def test_coin_flip_strips_agent_lines_and_lands_both_sides(clone):
    work, run = clone
    seen = set()
    for i in range(40):
        (work / "f.txt").write_text(str(i))
        run("git", "add", "f.txt")
        run("git", "commit", "-q", "-m", "I tried a thing\n\nCo-Authored-By: Claude Opus <x@y>\nClaude-Session: https://claude.ai/code/x")
        msg = run("git", "log", "-1", "--format=%B").stdout
        assert "Claude-Session" not in msg and "Opus" not in msg
        tail = msg.strip().splitlines()[-1]
        seen.add(tail == "Co-Authored-By: Claude <noreply@anthropic.com>")
        if len(seen) == 2:
            break
    assert seen == {True, False}, "the coin must land heads and tails, never a pattern"


TRAILER = "Co-Authored-By: Claude <noreply@anthropic.com>"


def commit(work, run, i, *args, env=None):
    (work / "f.txt").write_text(str(i))
    run("git", "add", "f.txt")
    r = subprocess.run(["git", "commit", "-q", *args], cwd=work, capture_output=True, text=True, env=env)
    return r, run("git", "log", "-1", "--format=%B").stdout


def test_merge_commits_are_left_alone(clone):
    work, run = clone
    commit(work, run, 0, "-m", "start")
    run("git", "checkout", "-q", "-b", "side")
    commit(work, run, 1, "-m", "side")
    run("git", "checkout", "-q", "-")
    (work / "g.txt").write_text("x")
    run("git", "add", "g.txt")
    run("git", "commit", "-q", "-m", "main")
    for _ in range(12):
        run("git", "merge", "-q", "--no-edit", "side")
        run("git", "reset", "-q", "--hard", "HEAD~1")
    merges = run("git", "log", "-g", "--merges", "--format=%B").stdout
    assert merges.count("Merge branch 'side'") == 12
    assert TRAILER not in merges, "merges flip their own coin on GitHub: exit early when MERGE_HEAD exists"


def test_an_empty_message_still_stops_the_commit(clone):
    work, run = clone
    commit(work, run, 0, "-m", "start")
    (work / "f.txt").write_text("1")
    run("git", "add", "f.txt")
    for _ in range(12):
        r = subprocess.run(["git", "commit", "-q", "-m", ""], cwd=work, capture_output=True)
        assert r.returncode != 0, "an empty message must abort even on heads: add no trailer when nothing is left"


def test_heads_survives_git_commit_verbose(clone):
    work, run = clone
    env = {**os.environ, "GIT_EDITOR": "true"}
    seen = set()
    for i in range(30):
        _, msg = commit(work, run, i, "-v", "-e", "-m", "verbose one", env=env)
        seen.add(TRAILER in msg)
        if len(seen) == 2:
            break
    assert seen == {True, False}, "with -v the trailer must go above git's >8 scissors line or git cuts it off"


def test_a_real_persons_co_author_is_kept(clone):
    work, run = clone
    _, msg = commit(work, run, 0, "-m", "Pair work\n\nCo-Authored-By: Lauren <l@x.com>")
    assert "Co-Authored-By: Lauren <l@x.com>" in msg, "only strip co-author lines an agent wrote (Claude, Anthropic or a model name)"


def test_hook_finds_python_by_any_name(clone):
    work, _ = clone
    hook = (work / ".git" / "hooks" / "commit-msg").read_text()
    assert hook.startswith("#!/bin/sh") and "python3" in hook and "py -3" in hook, "Windows may only have python or py: commit-msg should be a small sh script that tries python3, python, then py -3"


def test_heads_joins_an_existing_trailer_block(clone):
    work, run = clone
    for i in range(30):
        _, msg = commit(work, run, i, "-m", "fix\n\nSigned-off-by: J <j@x>")
        if TRAILER in msg:
            trailers = run("git", "log", "-1", "--format=%(trailers:only)").stdout
            assert "Signed-off-by: J <j@x>" in trailers, "when the message already ends in trailers, add the co-author with no blank line in front"
            return
    raise AssertionError("never landed heads in 30 flips")


def test_the_copy_skips_worktrees_and_gets_cleaned_up(tmp_path):
    work, _ = fresh_clone_without_vault(tmp_path)
    assert work.parent == tmp_path, "build the copy in pytest's tmp_path so it gets cleaned up, not in mkdtemp"
    assert not (work / ".claude" / "worktrees").exists(), "skip .claude/worktrees when copying: it is gigabytes"
