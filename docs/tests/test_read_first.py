import json, os, re, shutil, subprocess, sys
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
        (mode / "SKILL.md").write_text("playbook\n" * 30, encoding="utf-8")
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


def read_of(path, use_id, error=False, cut=None, **page):
    lines = list(enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1))
    first = page.get("offset", 1) - 1
    shown = "\n".join(f"{number}\t{line}" for number, line in lines[first:][:page.get("limit")][:cut])
    use = {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "id": use_id, "name": "Read", "input": {"file_path": path, **page}}]}}
    result = {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": use_id, "content": shown, **({"is_error": True} if error else {})}]}}
    return use, result


def read_both(rig):
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1"), *read_of(rig["adapter"], "t2"))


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


def test_a_read_that_was_cut_short_does_not_count_and_the_message_says_to_page(rig):
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1", cut=12), *read_of(rig["adapter"], "t2"))
    done = run_hook(rig)
    assert done.returncode == 2 and rig["skill"] in done.stderr and rig["adapter"] not in done.stderr
    assert "cut short" in done.stderr and "offset and limit" in done.stderr


def test_pages_count_only_when_together_they_cover_the_whole_file(rig):
    add_lines(rig["transcript"], *read_of(rig["adapter"], "t1"), *read_of(rig["skill"], "t2", cut=12), *read_of(rig["skill"], "t3", offset=14))
    assert rig["skill"] in run_hook(rig).stderr, "line 13 was never read"
    add_lines(rig["transcript"], *read_of(rig["skill"], "t4", offset=13, limit=1))
    assert run_hook(rig).returncode == 0


def test_a_huge_record_is_never_read_whole(rig):
    read_both(rig)
    with open(rig["transcript"], "r+b") as out:
        out.seek(200_000_000)
        out.write(b"\n")
    done = run_hook(rig)
    assert done.returncode == 2 and rig["skill"] in done.stderr, "it only looks near the end, so a read that far back is asked for again"
    read_both(rig)
    assert run_hook(rig).returncode == 0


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


def test_a_helper_agent_must_read_worker_md_and_the_playbook_in_its_own_transcript(rig):
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1"), *read_of(rig["adapter"], "t2"))
    helper = rig["transcript"].with_suffix("") / "subagents" / "agent-abc123.jsonl"
    helper.parent.mkdir(parents=True)
    add_lines(helper, {"type": "user", "isSidechain": True, "message": {"role": "user", "content": "go"}})
    done = run_hook(rig, agent_id="abc123", agent_type="pstack:poteto-agent")
    assert done.returncode == 2 and rig["worker"] in done.stderr and rig["skill"] in done.stderr
    add_lines(helper, *read_of(rig["worker"], "w1"))
    done = run_hook(rig, agent_id="abc123", agent_type="pstack:poteto-agent")
    assert done.returncode == 2 and rig["skill"] in done.stderr, "worker.md alone isn't the playbook"
    add_lines(helper, *read_of(rig["skill"], "w2"))
    assert run_hook(rig, agent_id="abc123", agent_type="pstack:poteto-agent").returncode == 0


SIM_WORK = [
    ("Bash", {"command": "cd sim/runs/door_school && python3 school.py"}),
    ("PowerShell", {"command": "python C:\\Belfy\\sim\\python\\train.py"}),
    ("Edit", {"file_path": "C:\\Belfy\\sim\\godot\\main.gd"}),
    ("Bash", {"command": "python3 swarm/slot.py practise.py base 1"}),
    ("Agent", {"prompt": "Practise her brain in sim/runs/door_school"}),
    ("Bash", {"command": "cd sim && python3 train.py"}),
    ("Bash", {"command": "$PY $SLOT practise_door.py base --name plain > practise_plain.log 2>&1"}),
    ("Bash", {"command": "cd /tmp/scratch && python3 score.py door_1 base_1"}),
    ("Bash", {"command": "python3 score_hidden.py 24"}),
    ("PowerShell", {"command": "python train_bodies.py --tries 12"}),
    ("Bash", {"command": "python3 race.py 4 wrong"}),
    ("Bash", {"command": "cat ../door-note-1228/lane.sh"}),
    ("Write", {"file_path": "/tmp/quick.py", "content": "import belfy_env\n"}),
    ("Bash", {"command": "cd x\nsim/run.sh"}),
    ("Bash", {"command": "ls\tsim"}),
]


@pytest.mark.parametrize("tool, tool_input", SIM_WORK, ids=["run", "windows path", "edit", "scratch run", "helper brief", "cd sim", "practise door", "scratch score", "score hidden", "train script", "race", "lane script", "new script", "after a new line", "after a tab"])
def test_simulator_work_waits_for_the_learning_playbook(rig, tool, tool_input):
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1"), *read_of(rig["adapter"], "t2"))
    assert run_hook(rig).returncode == 0, "other work doesn't need it"
    done = run_hook(rig, tool, tool_input)
    assert done.returncode == 2 and LEARNING in done.stderr and rig["skill"] not in done.stderr and RETRY in done.stderr
    add_lines(rig["transcript"], *read_of(LEARNING, "t3"))
    assert run_hook(rig, tool, tool_input).returncode == 0
    add_lines(rig["transcript"], COMPACTION, *read_of(rig["skill"], "t4"), *read_of(rig["adapter"], "t5"))
    assert LEARNING in run_hook(rig, tool, tool_input).stderr, "a compaction makes her read it again"


@pytest.mark.parametrize("command", [
    "python3 -m pytest docs/tests", "ls similar/", "git log --simplify-merges", "cd site && node --test tests/*.test.mjs", "python3 brand/cast.py out",
    "grep -n 'scoreboard' site/app.js", "python3 constrain.py", "sed -i 's/practice/practise/' site/index.html", "grep -n 'a simulation' site/index.html"])
def test_other_work_never_needs_the_learning_playbook(rig, command):
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1"), *read_of(rig["adapter"], "t2"))
    assert run_hook(rig, "Bash", {"command": command}).returncode == 0


def test_a_helper_reads_the_learning_playbook_in_its_own_transcript(rig):
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1"), *read_of(rig["adapter"], "t2"), *read_of(LEARNING, "t3"))
    helper = rig["transcript"].with_suffix("") / "subagents" / "agent-abc123.jsonl"
    helper.parent.mkdir(parents=True)
    add_lines(helper, *read_of(rig["worker"], "w1"), *read_of(rig["skill"], "w3"))
    ask = {"tool": "Bash", "tool_input": {"command": "ls sim/runs"}, "agent_id": "abc123", "agent_type": "pstack:poteto-agent"}
    assert LEARNING in run_hook(rig, **ask).stderr
    add_lines(helper, *read_of(LEARNING, "w2"))
    assert run_hook(rig, **ask).returncode == 0


def test_the_web_fetch_helper_has_no_read_tool_so_it_is_let_through(rig):
    assert run_hook(rig, "WebFetch", {"url": "https://example.com"}, agent_id="w9", agent_type="web-fetch").returncode == 0


def test_the_playbook_files_may_always_be_paged(rig):
    for path in (rig["skill"], rig["adapter"], rig["worker"], LEARNING):
        assert run_hook(rig, "Read", {"file_path": path, "offset": 13, "limit": 20}).returncode == 0, path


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


@pytest.mark.parametrize("name, code", [("messy.py", "from belfy_env import BelfyEnv"), ("run.sh", "from belfy_env import BelfyEnv"), ("go.sh", "cd sim && python3 train.py"), ("lane.sh", "python3 $SLOT practise_door.py base")])
def test_a_scratch_script_that_uses_the_simulator_counts_as_simulator_work(rig, name, code):
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1"), *read_of(rig["adapter"], "t2"))
    scratch = rig["tmp"] / "scratch"
    scratch.mkdir()
    script, command = scratch / name, f"cd {scratch.as_posix()} && ./{name} 4"
    script.write_text("import json\n", encoding="utf-8")
    assert run_hook(rig, "Bash", {"command": command}).returncode == 0, "a script with nothing to do with her brain is free"
    script.write_text(f"import json\n{code}\n", encoding="utf-8")
    assert LEARNING in run_hook(rig, "Bash", {"command": command}).stderr
    assert LEARNING in run_hook(rig, "Bash", {"command": f"./{name}"}, cwd=str(scratch)).stderr


INSTALL = "claude plugin install pstack@cursor-plugins --scope user"
ADD = "claude plugin marketplace add cursor/plugins"


def without_pstack(rig, how):
    if how == "never installed":
        rig["config"] = rig["tmp"] / "empty"
    else:
        for version in ("0.9.0", "0.15.51"):
            (rig["config"] / "plugins" / "cache" / "cursor-plugins" / "pstack" / version / "skills" / "poteto-mode" / "worker.md").unlink()


@pytest.mark.parametrize("how", ["never installed", "half installed"])
def test_a_missing_pstack_blocks_work_but_not_the_way_out(rig, how):
    without_pstack(rig, how)
    done = run_hook(rig, "Edit", {"file_path": "x"})
    assert done.returncode == 2 and ADD in done.stderr and INSTALL in done.stderr
    for tool, args in (("Read", {"file_path": "x"}), ("AskUserQuestion", {"questions": []}), ("ToolSearch", {"query": "select:AskUserQuestion"}), ("SubagentHandback", {"message": "stuck"}),
                       ("Bash", {"command": INSTALL}), ("PowerShell", {"command": ADD}), ("Bash", {"command": f"{ADD} && {INSTALL}"})):
        assert run_hook(rig, tool, args).returncode == 0, f"{tool} {args} is part of the way out"


@pytest.mark.parametrize("command", [f"{INSTALL} && touch x", f"{INSTALL}\ntouch x", f"echo hi; {INSTALL}", "claude plugin install other@place --scope user", f"{INSTALL} $(touch x)"])
def test_the_install_command_carries_nothing_else_through(rig, command):
    without_pstack(rig, "never installed")
    assert run_hook(rig, "Bash", {"command": command}).returncode == 2


def test_a_half_installed_newer_pstack_does_not_lock_a_working_older_one(rig):
    half = rig["config"] / "plugins" / "cache" / "cursor-plugins" / "pstack" / "0.99.0" / "skills" / "poteto-mode"
    half.mkdir(parents=True)
    (half / "worker.md").write_text("x", encoding="utf-8")
    read_both(rig)
    assert run_hook(rig).returncode == 0


def test_a_new_pstack_that_moved_a_file_is_told_apart_from_no_pstack(rig):
    newer = rig["config"] / "plugins" / "cache" / "cursor-plugins" / "pstack" / "0.99.0" / "skills" / "poteto-mode"
    newer.mkdir(parents=True)
    for name in ("SKILL.md", "worker.md"):
        (newer / name).write_text("x\n", encoding="utf-8")
    read_both(rig)
    done = run_hook(rig)
    assert done.returncode == 2 and str(newer.parents[1] / "docs" / "harness" / "claude-code.md") in done.stderr, "name the file that is missing"
    assert "isn't installed" not in done.stderr and str(newer / "worker.md") not in done.stderr and "tell John" in done.stderr


@pytest.mark.parametrize("raw", ["not json", "[]", "{}", json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}})])
def test_a_broken_hook_message_blocks(rig, raw):
    done = run_hook(rig, raw=raw)
    assert done.returncode == 2 and done.stderr.strip()


def test_reading_and_asking_still_work_when_the_transcript_is_not_named(rig):
    for tool in ("Read", "AskUserQuestion"):
        assert run_hook(rig, raw=json.dumps({"tool_name": tool, "tool_input": {}})).returncode == 0


def test_a_missing_transcript_blocks_until_there_is_one(rig):
    rig["transcript"].unlink()
    done = run_hook(rig)
    assert done.returncode == 2 and rig["skill"] in done.stderr and str(rig["transcript"]) in done.stderr
    assert run_hook(rig, "AskUserQuestion", {"questions": []}).returncode == 0, "John can still be asked"
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1"), *read_of(rig["adapter"], "t2"))
    assert run_hook(rig).returncode == 0


def test_a_helper_started_by_a_workflow_is_locked_too(rig):
    helper = rig["transcript"].with_suffix("") / "subagents" / "workflows" / "wf_1" / "agent-abc123.jsonl"
    helper.parent.mkdir(parents=True)
    helper.write_text("", encoding="utf-8")
    assert run_hook(rig, agent_id="abc123", agent_type="general-purpose").returncode == 2
    add_lines(helper, *read_of(rig["worker"], "w1"), *read_of(rig["skill"], "w2"))
    assert run_hook(rig, agent_id="abc123", agent_type="general-purpose").returncode == 0


def test_a_half_written_transcript_line_does_not_open_the_lock(rig):
    with open(rig["transcript"], "a", encoding="utf-8") as out:
        out.write('{"message":{"content":[{"type":"tool_use","name":"Read","id":"t0"\n')
    assert run_hook(rig).returncode == 2
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1"), *read_of(rig["adapter"], "t2"))
    assert run_hook(rig).returncode == 0


def wired_command():
    settings = json.loads((REPO / ".claude" / "settings.json").read_text(encoding="utf-8"))
    hooks = [(m.get("matcher", "*"), h) for m in settings["hooks"]["PreToolUse"] for h in m["hooks"]]
    return next(h["command"] for matcher, h in hooks if matcher == "*" and "read-first" in h["command"])


def test_the_lock_calls_python_itself_and_has_time_to_finish():
    settings = json.loads((REPO / ".claude" / "settings.json").read_text(encoding="utf-8"))
    hook = next(h for m in settings["hooks"]["PreToolUse"] for h in m["hooks"] if "read-first" in h["command"])
    assert hook["command"].startswith('python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/read-first.py"'), "a second shell before Python made every tool call slower"
    assert "read-first.sh" in hook["command"], "with no working python3, the backup still locks"
    assert hook["timeout"] >= 60, "a hook that runs out of time lets the tool through"


def run_wired(rig, tool, pythons):
    bin_dir = rig["tmp"] / "bin"
    bin_dir.mkdir(exist_ok=True)
    for name in ("python3", "python", "py"):
        works = f'exec "{Path(sys.executable).as_posix()}" "$@"' if name in pythons else "exit 49"
        (bin_dir / name).write_text(f"#!/bin/sh\n{works}\n", encoding="utf-8", newline="\n")
        (bin_dir / name).chmod(0o755)
    env = {**os.environ, "CLAUDE_PROJECT_DIR": REPO.as_posix(), "CLAUDE_CONFIG_DIR": str(rig["config"]), "PATH": os.pathsep.join([str(bin_dir), os.environ["PATH"]])}
    payload = json.dumps({"session_id": "s", "transcript_path": str(rig["transcript"]), "tool_name": tool, "tool_input": {"content": '"tool_name":"Read"'}}, separators=(",", ":"))
    return subprocess.run([shutil.which("bash"), "-c", wired_command()], input=payload, env=env, capture_output=True, text=True, timeout=60, check=False)


@pytest.mark.parametrize("pythons", [["python3"], ["python"], []], ids=["python3", "only python", "no python"])
def test_the_lock_holds_before_every_tool_whatever_python_is_called(rig, pythons):
    done = run_wired(rig, "Bash", pythons)
    assert done.returncode == 2, "any other exit code lets the tool through"
    assert (rig["skill"] in done.stderr) == bool(pythons) and ("Install Python" in done.stderr) != bool(pythons)
    assert run_wired(rig, "Read", pythons).returncode == 0


def test_the_learning_playbook_only_tells_you_what_works():
    book = Path(LEARNING).read_text(encoding="utf-8")
    assert not re.search(r"\bpython ", book), "bare python hangs on John's PC: write python3"
    assert "`practise_door.py` and the queue aren't in git" in book and "John's PC" in book
    assert "sim/python/score_book.tmp" in (REPO / ".gitignore").read_text(encoding="utf-8").splitlines()


def test_claude_md_says_the_hook_enforces_it():
    rules = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    pstack = rules.split("## pstack & Verification Workflow")[1].split("\n## ")[0]
    assert ".claude/hooks/read-first.py" in pstack
    for promise in ("If pstack isn't installed, every tool is blocked", "Every helper reads worker.md and poteto-mode's SKILL.md whole", ".claude/hooks/test-staged.py", "5 minutes", "can't promise"):
        assert promise in pstack, f"CLAUDE.md's pstack section lost {promise!r}"


def test_working_inside_the_sim_folder_counts_as_simulator_work(rig):
    add_lines(rig["transcript"], *read_of(rig["skill"], "t1"), *read_of(rig["adapter"], "t2"))
    assert LEARNING in run_hook(rig, "Bash", {"command": "python3 train.py"}, cwd="C:\\Belfy\\sim").stderr
