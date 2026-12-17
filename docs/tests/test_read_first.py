import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
GATE = REPO / ".claude" / "hooks" / "read-first.sh"
CAP = 10000


def setup(tmp_path, versions=("0.15.51",)):
    project, home = tmp_path / "project", tmp_path / "home"
    (project / ".claude").mkdir(parents=True)
    (project / "CLAUDE.md").write_text("# How I work\n" + "rule\n" * 40)
    (project / ".claude" / "workflow.md").write_text("# Workflow\n" + "step\n" * 40)
    for v in versions:
        base = home / ".claude" / "plugins" / "cache" / "cursor-plugins" / "pstack" / v
        (base / "skills" / "poteto-mode").mkdir(parents=True)
        (base / "docs" / "harness").mkdir(parents=True)
        (base / "skills" / "poteto-mode" / "SKILL.md").write_text("# Poteto mode\n" + "line\n" * 112)
        (base / "docs" / "harness" / "claude-code.md").write_text("# Claude Code\n" + "map\n" * 60)
    env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home), "CLAUDE_PROJECT_DIR": str(project), "TMPDIR": str(tmp_path / "tmp")}
    env.pop("CLAUDE_CONFIG_DIR", None)
    (tmp_path / "tmp").mkdir()
    plugin = home / ".claude" / "plugins" / "cache" / "cursor-plugins" / "pstack" / versions[-1] if versions else None
    files = [project / "CLAUDE.md", project / ".claude" / "workflow.md"]
    if plugin:
        files += [plugin / "skills" / "poteto-mode" / "SKILL.md", plugin / "docs" / "harness" / "claude-code.md"]
    return env, files


def hook(env, event, session="s1", **extra):
    payload = {"hook_event_name": event, "session_id": session, **extra}
    return subprocess.run(["bash", str(GATE)], input=json.dumps(payload), env=env, capture_output=True, text=True, timeout=30, check=False)


def tool(env, name, session="s1", **tool_input):
    return hook(env, "PreToolUse", session, tool_name=name, tool_input=tool_input)


def read(env, path, session="s1", **extra):
    return hook(env, "PostToolUse", session, tool_name="Read", tool_input={"file_path": str(path), **extra}, tool_response={})


def test_before_reading_every_tool_is_locked_and_the_message_lists_each_file(tmp_path):
    env, files = setup(tmp_path)
    hook(env, "SessionStart", source="startup")
    for name, args in (("Bash", {"command": "ls"}), ("Edit", {"file_path": "x"}), ("Agent", {"prompt": "go"}), ("Grep", {"pattern": "x"})):
        r = tool(env, name, **args)
        assert r.returncode == 2, f"{name} must wait until the 4 files are read"
        for f in files:
            assert str(f) in r.stderr, f"name {f} so the session knows exactly what to read"
        assert "no offset or limit" in r.stderr, "say a whole read is needed"


def test_reading_the_required_files_is_the_only_thing_allowed_first(tmp_path):
    env, files = setup(tmp_path)
    assert tool(env, "Read", file_path=str(files[2])).returncode == 0, "reading a required file is always allowed"
    assert tool(env, "Read", file_path=str(tmp_path / "other.md")).returncode == 2, "read the workflow before anything else, even other files"


def test_once_all_four_are_read_in_full_everything_unlocks(tmp_path):
    env, files = setup(tmp_path)
    for f in files[:-1]:
        read(env, f)
    still = tool(env, "Bash", command="ls")
    assert still.returncode == 2 and str(files[-1]) in still.stderr and str(files[0]) not in still.stderr, "list only the files still unread"
    read(env, files[-1])
    assert tool(env, "Bash", command="ls").returncode == 0, "all 4 read in full unlocks every tool"


def test_a_partial_read_does_not_count(tmp_path):
    env, files = setup(tmp_path)
    for f in files:
        read(env, f, offset=1, limit=20)
    assert tool(env, "Bash", command="ls").returncode == 2, "a read that stops early is not a full read"
    for f in files:
        read(env, f, offset=1, limit=2000)
    assert tool(env, "Bash", command="ls").returncode == 0, "a limit past the last line is a full read"


def test_the_session_cannot_finish_a_reply_without_reading(tmp_path):
    env, files = setup(tmp_path)
    r = hook(env, "Stop", stop_hook_active=False)
    assert r.returncode == 2 and str(files[0]) in r.stderr, "a chat-only reply still has to read first"
    assert hook(env, "Stop", stop_hook_active=True).returncode == 0, "never trap the session in a stop loop"


def test_a_fresh_start_or_memory_squeeze_locks_it_again(tmp_path):
    env, files = setup(tmp_path)
    for f in files:
        read(env, f)
    r = hook(env, "SessionStart", source="compact")
    assert r.returncode == 0 and all(str(f) in r.stdout for f in files) and len(r.stdout) < CAP, "say what to read, short enough that Claude Code shows all of it"
    assert tool(env, "Bash", command="ls").returncode == 2, "after a squeeze the session forgot the text, so it reads again"


def test_each_session_reads_for_itself(tmp_path):
    env, files = setup(tmp_path)
    for f in files:
        read(env, f, session="a")
    assert tool(env, "Bash", session="a", command="ls").returncode == 0
    assert tool(env, "Bash", session="b", command="ls").returncode == 2, "a second session on the same computer reads too"


def test_it_uses_the_newest_pstack_and_still_works_without_it(tmp_path):
    env, files = setup(tmp_path, versions=("0.9.0", "0.15.51"))
    r = tool(env, "Bash", command="ls")
    assert "0.15.51" in r.stderr and "0.9.0" not in r.stderr, "pick the newest pstack folder by version, not by text order"
    env, files = setup(tmp_path / "bare", versions=())
    r = tool(env, "Bash", command="ls")
    assert r.returncode == 2 and "SKILL.md" not in r.stderr and str(files[0]) in r.stderr, "with no plugin, still read how we work"


def test_settings_wire_the_lock_to_every_tool_reply_and_start():
    hooks = json.loads((REPO / ".claude" / "settings.json").read_text())["hooks"]
    command = "$CLAUDE_PROJECT_DIR/.claude/hooks/read-first.sh"
    for event, matcher in (("SessionStart", None), ("PreToolUse", None), ("PostToolUse", "Read"), ("Stop", None)):
        groups = [g for g in hooks.get(event, []) if g.get("matcher") == matcher or (matcher is None and g.get("matcher") in (None, "", "*"))]
        assert any(h["command"] == command for g in groups for h in g["hooks"]), f"wire read-first.sh into {event}"


def test_the_start_up_message_fits_without_being_cut():
    out = subprocess.run(["bash", str(REPO / ".claude" / "hooks" / "pstack-install.sh")], capture_output=True, text=True, timeout=60, check=False).stdout
    assert len(out) < CAP, f"Claude Code cuts start-up text over {CAP} characters down to a 2 KB preview, so never print whole files ({len(out)})"


def test_the_lock_never_changes_a_single_byte_of_the_official_pstack(tmp_path):
    env, files = setup(tmp_path)
    plugin = tmp_path / "home" / ".claude" / "plugins"
    before = {p: p.read_bytes() for p in plugin.rglob("*") if p.is_file()}
    hook(env, "SessionStart", source="startup")
    tool(env, "Bash", command="ls")
    for f in files:
        read(env, f)
    hook(env, "Stop", stop_hook_active=False)
    after = {p: p.read_bytes() for p in plugin.rglob("*") if p.is_file()}
    assert after == before, "only read Lauren's official pstack, never write, add or delete a file in it"


def test_symbols_like_arrows_never_crash_it_even_on_windows_text_settings(tmp_path):
    env, files = setup(tmp_path)
    env["PYTHONIOENCODING"] = "cp1252"
    files[2].write_text("# Poteto mode \u2190 \u274c \u0110\n", encoding="utf-8")
    payload = json.dumps({"hook_event_name": "PostToolUse", "session_id": "s1", "tool_name": "Read", "tool_input": {"file_path": str(files[2])}, "tool_response": {"file": {"content": "\u2190 \u274c"}}}, ensure_ascii=False)
    r = subprocess.run(["bash", str(GATE)], input=payload.encode("utf-8"), env=env, capture_output=True, timeout=30, check=False)
    assert r.returncode == 0, "read the hook input as UTF-8, or a file with an arrow in it can never be marked read"
    for f in files[:2] + files[3:]:
        read(env, f)
    r = subprocess.run(["bash", str(GATE)], input=json.dumps({"hook_event_name": "PreToolUse", "session_id": "s1", "tool_name": "Bash", "tool_input": {"command": "echo \u274c"}}, ensure_ascii=False).encode("utf-8"), env=env, capture_output=True, timeout=30, check=False)
    assert r.returncode == 0, "all 4 read, so a command with a symbol in it goes through"
    r = subprocess.run(["bash", str(GATE)], input=json.dumps({"hook_event_name": "PreToolUse", "session_id": "s2", "tool_name": "Bash", "tool_input": {"command": "echo \u274c"}}, ensure_ascii=False).encode("utf-8"), env=env, capture_output=True, timeout=30, check=False)
    assert r.returncode == 2, "a crash must never let an unread session through"


def test_reading_all_four_at_the_same_time_unlocks_every_time(tmp_path):
    env, files = setup(tmp_path)
    for n in range(8):
        with ThreadPoolExecutor(len(files)) as pool:
            list(pool.map(lambda f, n=n: read(env, f, session=f"p{n}"), files))
        assert tool(env, "Bash", session=f"p{n}", command="ls").returncode == 0, "parallel reads must not erase each other's marks"


def test_the_marks_live_in_my_own_claude_folder_not_the_shared_temp_folder(tmp_path):
    env, files = setup(tmp_path)
    read(env, files[0])
    assert not any((tmp_path / "tmp").iterdir()), "another user on the same computer could own the temp folder and lock me out"
    assert any((tmp_path / "home" / ".claude").rglob("s1*")), "keep the marks under my own .claude folder"


def test_helpers_never_unlock_the_main_session_or_get_stuck_after_a_squeeze(tmp_path):
    env, files = setup(tmp_path)
    for f in files:
        hook(env, "PostToolUse", tool_name="Read", tool_input={"file_path": str(f)}, tool_response={}, agent_id="helper1")
    assert tool(env, "Bash", command="ls").returncode == 2, "a helper's reads don't count for the main session"
    assert hook(env, "PreToolUse", tool_name="Bash", tool_input={"command": "ls"}, agent_id="helper1").returncode == 0, "a helper started before a squeeze keeps working, and helpers read worker.md on their own"
