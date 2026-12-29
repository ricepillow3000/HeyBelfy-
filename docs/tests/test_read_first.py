import json, os, subprocess, sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
HOOK = REPO / ".claude" / "hooks" / "read-first.py"
RETRY = "Read the whole file with the Read tool, no offset or limit, then retry."
LEARNING = str(REPO / "docs" / "learning-playbook.md")
SHORT = "This file is short enough to read whole. Read it again with no offset or limit."


@pytest.fixture
def rig(tmp_path):
    config = tmp_path / "config"
    for version in ("0.9.0", "0.15.51"):
        mode = config / "plugins" / "cache" / "cursor-plugins" / "pstack" / version / "skills" / "poteto-mode"
        mode.mkdir(parents=True)
        (mode / "SKILL.md").write_text("playbook\n", encoding="utf-8")
        (mode / "worker.md").write_text("worker rules\n", encoding="utf-8")
        (mode.parents[1] / "docs" / "harness").mkdir(parents=True)
        (mode.parents[1] / "docs" / "harness" / "claude-code.md").write_text("adapter\n", encoding="utf-8")
    newest = config / "plugins" / "cache" / "cursor-plugins" / "pstack" / "0.15.51"
    (tmp_path / "temp").mkdir()
    transcript = tmp_path / "projects" / "sess-1.jsonl"
    transcript.parent.mkdir()
    transcript.write_text("", encoding="utf-8")
    return {
        "tmp": tmp_path,
        "config": config,
        "skill": str(newest / "skills" / "poteto-mode" / "SKILL.md"),
        "adapter": str(newest / "docs" / "harness" / "claude-code.md"),
        "worker": str(newest / "skills" / "poteto-mode" / "worker.md"),
        "transcript": transcript,
    }


def run_hook(rig, tool="Bash", tool_input=None, raw=None, **extra):
    payload = {"session_id": "sess-1", "transcript_path": str(rig["transcript"]), "cwd": str(rig["tmp"]), "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input or {"command": "ls"}, **extra}
    temp = str(rig["tmp"] / "temp")
    env = {**os.environ, "CLAUDE_CONFIG_DIR": str(rig["config"]), "TMPDIR": temp, "TEMP": temp, "TMP": temp}
    return subprocess.run([sys.executable, str(HOOK)], input=raw if raw is not None else json.dumps(payload), capture_output=True, text=True, env=env, timeout=30, check=False)


def add_lines(path, *entries):
    with open(path, "a", encoding="utf-8") as out:
        out.writelines(json.dumps(entry, separators=(",", ":")) + "\n" for entry in entries)


def read_of(path, use_id, error=False, **page):
    use = {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "id": use_id, "name": "Read", "input": {"file_path": path, **page}}]}}
    result = {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": use_id, "content": "text", **({"is_error": True} if error else {})}]}}
    return use, result


COMPACTION = {"type": "system", "subtype": "compact_boundary", "content": "Conversation compacted"}


def test_blocks_every_tool_before_the_playbook_is_read(rig):
    done = run_hook(rig)
    assert done.returncode == 2
    assert rig["skill"] in done.stderr and rig["adapter"] in done.stderr and RETRY in done.stderr
    assert "0.9.0" not in done.stderr, "require the newest installed pstack, not an old one"


def test_read_is_always_allowed(rig):
    assert run_hook(rig, "Read", {"file_path": rig["skill"]}).returncode == 0


def test_the_apps_task_list_tools_are_always_allowed(rig):
    assert run_hook(rig, "mcp__ccd_turn__update_tasks", {"tasks": []}).returncode == 0


def test_allows_everything_after_both_files_are_read_whole(rig):
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1"), *read_of(rig["adapter"], "t2"))
    assert run_hook(rig).returncode == 0
    assert run_hook(rig, "Edit", {"file_path": "x"}).returncode == 0


def test_a_partial_or_failed_read_does_not_count(rig):
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1", limit=20), *read_of(rig["adapter"], "t2", error=True))
    done = run_hook(rig)
    assert done.returncode == 2 and rig["skill"] in done.stderr and rig["adapter"] in done.stderr


def test_a_compaction_locks_it_again_until_both_are_read_again(rig):
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1"), *read_of(rig["adapter"], "t2"))
    assert run_hook(rig).returncode == 0
    add_lines(rig["transcript"], COMPACTION)
    done = run_hook(rig)
    assert done.returncode == 2 and rig["skill"] in done.stderr and rig["adapter"] in done.stderr
    add_lines(rig["transcript"], *read_of(rig["skill"], "t3"))
    done = run_hook(rig)
    assert done.returncode == 2 and rig["adapter"] in done.stderr and rig["skill"] not in done.stderr
    add_lines(rig["transcript"], *read_of(rig["adapter"], "t4"))
    assert run_hook(rig).returncode == 0


def test_a_helper_agent_must_read_worker_md_in_its_own_transcript(rig):
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1"), *read_of(rig["adapter"], "t2"))
    helper = rig["transcript"].with_suffix("") / "subagents" / "agent-abc123.jsonl"
    helper.parent.mkdir(parents=True)
    add_lines(helper, {"type": "user", "isSidechain": True, "message": {"role": "user", "content": "go"}})
    done = run_hook(rig, agent_id="abc123", agent_type="pstack:poteto-agent")
    assert done.returncode == 2 and rig["worker"] in done.stderr and rig["skill"] not in done.stderr
    add_lines(helper, *read_of(rig["worker"], "w1"))
    assert run_hook(rig, agent_id="abc123", agent_type="pstack:poteto-agent").returncode == 0


SIM_WORK = [
    ("Bash", {"command": "cd sim/runs/door_school && python3 school.py"}),
    ("PowerShell", {"command": "python C:\\Belfy\\sim\\python\\train.py"}),
    ("Edit", {"file_path": "C:\\Belfy\\sim\\godot\\main.gd"}),
    ("Bash", {"command": "python3 swarm/slot.py practise.py base 1"}),
    ("Agent", {"prompt": "Practise her brain in sim/runs/door_school"}),
    ("Bash", {"command": "cd sim && python3 train.py"}),
]


@pytest.mark.parametrize("tool, tool_input", SIM_WORK, ids=["run", "windows path", "edit", "scratch run", "helper brief", "cd sim"])
def test_simulator_work_waits_for_the_learning_playbook(rig, tool, tool_input):
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1"), *read_of(rig["adapter"], "t2"))
    assert run_hook(rig).returncode == 0, "other work doesn't need it"
    done = run_hook(rig, tool, tool_input)
    assert done.returncode == 2 and LEARNING in done.stderr and rig["skill"] not in done.stderr and RETRY in done.stderr
    add_lines(rig["transcript"], *read_of(LEARNING, "t3"))
    assert run_hook(rig, tool, tool_input).returncode == 0
    add_lines(rig["transcript"], COMPACTION, *read_of(rig["skill"], "t4"), *read_of(rig["adapter"], "t5"))
    assert LEARNING in run_hook(rig, tool, tool_input).stderr, "a compaction makes her read it again"


@pytest.mark.parametrize("command", ["python3 -m pytest docs/tests", "ls similar/", "git log --simplify-merges"])
def test_other_work_never_needs_the_learning_playbook(rig, command):
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1"), *read_of(rig["adapter"], "t2"))
    assert run_hook(rig, "Bash", {"command": command}).returncode == 0


def test_a_helper_reads_the_learning_playbook_in_its_own_transcript(rig):
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1"), *read_of(rig["adapter"], "t2"), *read_of(LEARNING, "t3"))
    helper = rig["transcript"].with_suffix("") / "subagents" / "agent-abc123.jsonl"
    helper.parent.mkdir(parents=True)
    add_lines(helper, *read_of(rig["worker"], "w1"))
    ask = {"tool": "Bash", "tool_input": {"command": "ls sim/runs"}, "agent_id": "abc123", "agent_type": "pstack:poteto-agent"}
    assert LEARNING in run_hook(rig, **ask).stderr
    add_lines(helper, *read_of(LEARNING, "w2"))
    assert run_hook(rig, **ask).returncode == 0


def test_the_web_fetch_helper_has_no_read_tool_so_it_is_let_through(rig):
    assert run_hook(rig, "WebFetch", {"url": "https://example.com"}, agent_id="w9", agent_type="web-fetch").returncode == 0


def test_a_short_file_must_be_read_whole(rig):
    short = rig["tmp"] / "short.md"
    short.write_text("line\n" * 2000, encoding="utf-8")
    for page in ({"limit": 50}, {"offset": 10}):
        done = run_hook(rig, "Read", {"file_path": str(short), **page})
        assert done.returncode == 2 and SHORT in done.stderr


@pytest.mark.parametrize("text", ["line\n" * 2001, ("x" * 400 + "\n") * 300], ids=["many lines", "too wide to read in one go"])
def test_a_long_file_may_be_paged(rig, text):
    long = rig["tmp"] / "long.md"
    long.write_text(text, encoding="utf-8")
    assert run_hook(rig, "Read", {"file_path": str(long), "offset": 1, "limit": 100}).returncode == 0


def test_fails_open_with_a_note_when_pstack_is_not_installed(rig, tmp_path):
    rig["config"] = tmp_path / "empty"
    done = run_hook(rig)
    assert done.returncode == 0 and len(done.stderr.strip().splitlines()) == 1


def test_fails_open_with_a_note_on_unreadable_input(rig):
    done = run_hook(rig, raw="not json")
    assert done.returncode == 0 and len(done.stderr.strip().splitlines()) == 1


def test_the_hook_runs_before_every_tool():
    settings = json.loads((REPO / ".claude" / "settings.json").read_text(encoding="utf-8"))
    commands = [(m.get("matcher", "*"), h["command"]) for m in settings["hooks"]["PreToolUse"] for h in m["hooks"]]
    assert ("*", 'python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/read-first.py"') in commands


def test_claude_md_says_the_hook_enforces_it():
    rules = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    pstack = rules.split("## pstack & Verification Workflow")[1].split("\n## ")[0]
    assert ".claude/hooks/read-first.py" in pstack


def test_working_inside_the_sim_folder_counts_as_simulator_work(rig):
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1"), *read_of(rig["adapter"], "t2"))
    assert LEARNING in run_hook(rig, "Bash", {"command": "python3 train.py"}, cwd="C:\\Belfy\\sim").stderr
