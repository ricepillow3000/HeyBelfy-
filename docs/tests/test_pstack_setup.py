import hashlib, json, os, re, shutil, subprocess, time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SETTINGS = json.loads((REPO / ".claude" / "settings.json").read_text(encoding="utf-8"))
PSTACK = REPO / ".claude" / "skills" / "pstack"
COINFLIP = REPO / ".claude" / "hooks" / "coinflip-commit.sh"
STOP = REPO / ".claude" / "hooks" / "stop-check.sh"
TRAILER = "Co-Authored-By: Claude <noreply@anthropic.com>"


def test_only_the_official_pstack_marketplace_is_pinned():
    assert SETTINGS.get("extraKnownMarketplaces") == {"cursor-plugins": {"source": {"source": "github", "repo": "cursor/plugins"}, "autoUpdate": True}}, "pin only Lauren Tan's official repo cursor/plugins, never a fork"
    assert SETTINGS.get("enabledPlugins") == {"pstack@cursor-plugins": True}


def test_claude_code_never_adds_its_own_co_author_line():
    assert SETTINGS.get("includeCoAuthoredBy") is False
    assert SETTINGS.get("attribution") == {"commit": "", "pr": "", "sessionUrl": False}, "includeCoAuthoredBy is deprecated: attribution is what turns the automatic lines off now"


def test_pstack_agents_replace_my_old_pod():
    for agent in ("builder", "researcher", "reviewer", "verifier"):
        assert not (REPO / ".claude" / "agents" / f"{agent}.md").exists(), f"pstack runs the work now: remove the old pod's {agent}.md"


def test_my_session_hook_is_still_here():
    starts = [h["command"] for m in SETTINGS["hooks"]["SessionStart"] for h in m["hooks"]]
    assert starts[0] == "$CLAUDE_PROJECT_DIR/.claude/hooks/session-start.sh"


UPSTREAM = REPO / "docs" / "tests" / "pstack_upstream.sha256"


def test_all_of_the_official_pstack_is_here_byte_for_byte():
    header, *rows = UPSTREAM.read_text(encoding="utf-8").splitlines()
    assert "cursor/plugins" in header and "ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108" in header
    official = dict(reversed(r.split("  ", 1)) for r in rows)
    listed = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=PSTACK, capture_output=True, text=True, check=True).stdout
    here = {f for f in listed.split("\0") if f} - {"SKILL.md"}
    assert here == set(official), f"copy the whole harness/pstack/claude-code folder, nothing more or less: missing {sorted(set(official) - here)[:5]}, extra {sorted(here - set(official))[:5]}"
    changed = [p for p, sha in official.items() if hashlib.sha256((PSTACK / p).read_bytes()).hexdigest() != sha]
    assert not changed, f"these differ from Lauren's official files: copy them again unchanged, or if upstream changed, copy the new folder and regenerate docs/tests/pstack_upstream.sha256 and the gate pins together: {changed[:5]}"


def test_a_file_git_ignores_does_not_break_the_copy_check():
    stray = PSTACK / ".DS_Store"
    planted = not stray.exists()
    if planted:
        stray.write_bytes(b"finder junk")
    try:
        test_all_of_the_official_pstack_is_here_byte_for_byte()
    finally:
        if planted:
            stray.unlink()


def test_the_router_skill_points_at_the_official_layout():
    index = (PSTACK / "SKILL.md").read_text(encoding="utf-8")
    assert re.search(r"(?m)^name: pstack$", index) and "cursor/plugins" in index and "ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108" in index
    for path in re.findall(r"`((?:skills|docs)/[^`]+\.md)`", index):
        assert (PSTACK / path).exists(), f"the router names {path}, which isn't in the official folder"
    assert "skills/poteto-mode/SKILL.md" in index and "skills/unslop/SKILL.md" in index
    assert "writing style" in index and "worker.md's PR format" in index, "the router must say my writing style beats worker.md's PR format"
    assert "same text" not in index and "may be newer" in index, "the plugin auto-updates, so say the copy is frozen at ddb8f8d and the plugin may be newer"


def test_claude_md_adds_the_pstack_and_coin_rules_and_keeps_mine():
    rules = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    for heading in ("## Commits (John, 2026-11-28", "## How we write", "## pstack & Verification Workflow", "## 50/50 Commit Coin-Flip Rule"):
        assert heading in rules, f"CLAUDE.md lost or lacks {heading!r}"
    assert "## How John works here" not in rules, "pstack is the workflow now: drop the old verify-first pod section"
    pstack = rules.split("## pstack & Verification Workflow")[1].split("\n## ")[0]
    assert "/pstack:poteto-mode" in pstack and ".claude/skills/pstack/" in pstack and "/pstack:unslop" in pstack
    assert "pstack:poteto-agent" in pstack, "say how to clone pstack's own agent for parallel work"
    for promise in ("Each session takes one ticket", "My hard checks stay", "the git gate", "the no-em-dash writing test", "the Stop hook", "These 3 guards and my writing style override worker.md", "friendly, casual, non-technical, super simple and short", "I keep only its commit rules and plain-words reports", "a `general-purpose` agent told to read"):
        assert promise in pstack, f"CLAUDE.md's pstack section lost {promise!r}: put it back or change this check on purpose"
    for guard in ("Open every PR as a draft", "Code that saves, loads, deletes or signs in gets a fresh reviewer before it lands", "Ask me before changing any file that isn't mine"):
        assert guard in pstack, f"keep the guard {guard!r}, written plainly so pstack's worker.md treats it as an override"
    assert ".claude/agents/" not in pstack and "next to my pod" not in pstack
    coin = rules.split("## 50/50 Commit Coin-Flip Rule")[1].split("\n## ")[0]
    assert ".claude/hooks/coinflip-commit.sh" in coin and TRAILER in coin


def test_the_backup_index_no_longer_sends_work_to_the_old_pod():
    index = (PSTACK / "SKILL.md").read_text(encoding="utf-8")
    assert ".claude/agents/" not in index and "pstack:poteto-agent" in index


def clone_with_coin_hook(tmp_path):
    work = tmp_path / "HeyBelfy-"
    work.mkdir()
    shutil.copytree(REPO / ".claude", work / ".claude")
    run = lambda *a: subprocess.run(a, cwd=work, check=True, capture_output=True, text=True)
    run("git", "init", "-q", "-b", "main")
    run("git", "config", "user.name", "John Nguyen")
    run("git", "config", "user.email", "145785792+ricepillow3000@users.noreply.github.com")
    env = {**os.environ, "HOME": str(tmp_path), "CLAUDE_PROJECT_DIR": str(work)}
    subprocess.run(["bash", ".claude/hooks/session-start.sh"], cwd=work, env=env, check=True, capture_output=True)
    return work, run


def coinflip_commit(work, run, i, *args, env=None):
    (work / "f.txt").write_text(str(i))
    run("git", "add", "f.txt")
    return subprocess.run([str(work / ".claude" / "hooks" / "coinflip-commit.sh"), *args], cwd=work, capture_output=True, text=True, env=env)


def test_coinflip_commit_uses_the_one_coin_and_lands_both_sides(tmp_path):
    assert os.access(COINFLIP, os.X_OK)
    work, run = clone_with_coin_hook(tmp_path)
    seen = set()
    for i in range(40):
        r = coinflip_commit(work, run, i, "-m", f"I tried thing {i}\n\n{TRAILER}")
        assert r.returncode == 0, r.stderr
        msg = run("git", "log", "-1", "--format=%B").stdout
        assert run("git", "log", "-1", "--format=%an <%ae>").stdout.strip() == "John Nguyen <145785792+ricepillow3000@users.noreply.github.com>"
        assert msg.count(TRAILER) <= 1
        seen.add(msg.strip().endswith(TRAILER))
    assert seen == {True, False}, "heads adds the co-author line, tails leaves it off: the coin must land both ways"


def test_coinflip_commit_undoes_a_commit_the_coin_never_saw(tmp_path):
    work, run = clone_with_coin_hook(tmp_path)
    assert coinflip_commit(work, run, 0, "-m", "I started").returncode == 0
    before = run("git", "rev-parse", "HEAD").stdout
    r = coinflip_commit(work, run, 1, "--no-verify", "-m", "I skipped the coin")
    assert r.returncode != 0 and "coin" in r.stderr
    assert run("git", "rev-parse", "HEAD").stdout == before, "--no-verify skips the coin, so the script must take that commit back"
    assert run("git", "diff", "--cached", "--name-only").stdout.strip() == "f.txt", "undo the commit, never the work"


def test_coinflip_commit_refuses_a_first_commit_with_no_coin_hook(tmp_path):
    work, run = clone_with_coin_hook(tmp_path)
    (work / ".git" / "hooks" / "commit-msg").unlink()
    r = coinflip_commit(work, run, 0, "-m", "I started")
    assert r.returncode != 0 and "coin" in r.stderr
    assert subprocess.run(["git", "rev-parse", "-q", "--verify", "HEAD"], cwd=work, capture_output=True).returncode != 0


def test_coinflip_commit_keeps_a_merge_with_both_parents(tmp_path):
    work, run = clone_with_coin_hook(tmp_path)
    coinflip_commit(work, run, "base", "-m", "I started")
    run("git", "checkout", "-q", "-b", "side")
    coinflip_commit(work, run, "side", "-m", "I tried the side")
    run("git", "checkout", "-q", "main")
    coinflip_commit(work, run, "main", "-m", "I tried main")
    subprocess.run(["git", "merge", "-q", "side"], cwd=work, capture_output=True)
    run("git", "add", "f.txt")
    r = subprocess.run([str(work / ".claude" / "hooks" / "coinflip-commit.sh"), "--no-edit"], cwd=work, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert len(run("git", "log", "-1", "--format=%P").stdout.split()) == 2, "merges flip no coin here: hand them straight to git, or the other branch drops out of history"


def test_coinflip_commit_leaves_the_editor_on_the_terminal(tmp_path):
    work, run = clone_with_coin_hook(tmp_path)
    editor = tmp_path / "editor.sh"
    editor.write_text('#!/bin/sh\nif [ -t 1 ]; then echo "I wrote this in a terminal" > "$1"; else echo "no terminal" > "$1"; fi\nprintf "\\n\\nThe editor had a terminal.\\n" >> "$1"\n')
    editor.chmod(0o755)
    (work / "f.txt").write_text("x")
    run("git", "add", "f.txt")
    env = {**os.environ, "GIT_EDITOR": str(editor)}
    subprocess.run(["script", "-qec", f"{work}/.claude/hooks/coinflip-commit.sh", "/dev/null"], cwd=work, env=env, capture_output=True, text=True)
    assert run("git", "log", "-1", "--format=%s").stdout.strip() == "I wrote this in a terminal", "keep git commit's stdout on the screen so vim or nano still work without -m"


def test_coinflip_commit_dry_run_takes_nothing_back(tmp_path):
    work, run = clone_with_coin_hook(tmp_path)
    coinflip_commit(work, run, 0, "-m", "I started")
    r = coinflip_commit(work, run, 1, "--dry-run", "-m", "I only looked")
    assert r.returncode == 0 and "took it back" not in r.stderr, "no new commit means nothing to take back"


def stop_hook_commands():
    return [h["command"] for m in SETTINGS["hooks"]["Stop"] for h in m["hooks"]]


def test_the_stop_hook_is_wired_in():
    assert stop_hook_commands() == ["$CLAUDE_PROJECT_DIR/.claude/hooks/stop-check.sh"]


SUITES = {"docs": "docs/tests/test_docs.py", "brand": "brand/tests/test_brand.py", "github": ".github/scripts/test_github.py", "sim": "sim/python/test_sim.py"}


def fake_repo(tmp_path, broken=None):
    for name, path in SUITES.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(f"def test_x():\n    assert {name != broken}, 'planted break in {name}'\n")
    (tmp_path / "site" / "tests").mkdir(parents=True)
    (tmp_path / "site" / "tests" / "z.test.mjs").write_text(f"import test from 'node:test';\nimport assert from 'node:assert';\ntest('z', () => assert.ok({str(broken != 'site').lower()}, 'planted break in site'));\n")
    return tmp_path


def stop(work, active):
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(work)}
    return subprocess.run([str(STOP)], input=json.dumps({"stop_hook_active": active}), capture_output=True, text=True, env=env)


@pytest.mark.parametrize("broken", [*SUITES, "site"])
def test_the_stop_hook_blocks_a_red_suite_with_exit_2(tmp_path, broken):
    r = stop(fake_repo(tmp_path, broken), False)
    assert r.returncode == 2 and f"planted break in {broken}" in r.stderr, f"the Stop hook must run every suite CI runs, {broken} included"


def test_the_stop_hook_lets_a_green_suite_stop(tmp_path):
    assert stop(fake_repo(tmp_path), False).returncode == 0


def test_the_stop_hook_never_loops(tmp_path):
    assert stop(fake_repo(tmp_path, "docs"), True).returncode == 0, "stop_hook_active means Claude already got one block: let it stop"


def test_the_second_stop_warns_me_when_checks_are_still_red(tmp_path):
    r = stop(fake_repo(tmp_path, "brand"), True)
    msg = json.loads(r.stdout or "{}").get("systemMessage", "")
    assert r.returncode == 0 and "checks still red" in msg and "planted break in brand" in msg, "on the second stop, rerun the checks and print a systemMessage naming the first failure, so red never ends a turn silently"


def test_the_second_stop_stays_quiet_when_checks_are_green(tmp_path):
    r = stop(fake_repo(tmp_path), True)
    assert (r.returncode, r.stdout) == (0, ""), "a green second stop prints nothing"


INSTALL = REPO / ".claude" / "hooks" / "pstack-install.sh"
REPO_MODE = REPO / ".claude" / "skills" / "pstack" / "skills" / "poteto-mode"


def plugin_folder(home, version="0.15.51"):
    folder = home / ".claude" / "plugins" / "cache" / "cursor-plugins" / "pstack" / version
    (folder / "skills" / "poteto-mode").mkdir(parents=True)
    (folder / "skills" / "poteto-mode" / "SKILL.md").write_text("# Poteto mode\n")
    return folder


def fake_claude(tmp_path, installed, fails=False):
    bin_dir, log, home = tmp_path / "bin", tmp_path / "claude.log", tmp_path / "home"
    bin_dir.mkdir()
    home.mkdir()
    plugin = home / ".claude" / "plugins" / "cache" / "cursor-plugins" / "pstack" / "0.15.51"
    made = plugin / "skills" / "poteto-mode"
    (bin_dir / "claude").write_text(f"#!/bin/sh\necho \"$PWD | $*\" >> {log}\n"
                                    f"[ \"$2\" = install ] && [ {int(not fails)} = 1 ] && mkdir -p {made} && echo '# Poteto mode' > {made}/SKILL.md\nexit {1 if fails else 0}\n")
    (bin_dir / "claude").chmod(0o755)
    if installed:
        plugin_folder(home)
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "HOME": str(home), "CLAUDE_PROJECT_DIR": str(REPO)}
    env.pop("CLAUDE_CONFIG_DIR", None)
    return env, log, home, plugin


def running(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
    except FileNotFoundError:
        return not Path("/proc/self").exists()


def still_running(pid_file, within=5):
    pids = {int(n) for n in pid_file.read_text().split()}
    deadline = time.monotonic() + within
    while (left := [pid for pid in pids if running(pid)]) and time.monotonic() < deadline:
        os.sched_yield()
    return left


def run_install(env):
    return subprocess.run([str(INSTALL)], cwd=REPO, env=env, capture_output=True, text=True, timeout=60)


def assert_mode_is_on(out, mode):
    assert "/pstack:poteto-mode is on for every HeyBelfy session" in out, "turn poteto-mode on at every start, so John never types it"
    assert f"read {mode}/SKILL.md in full" in out and f"Read {mode}/worker.md before anything else" in out, f"send the session and its helpers to {mode}"


def test_session_start_installs_the_official_plugin_when_it_is_missing(tmp_path):
    env, log, home, plugin = fake_claude(tmp_path, installed=False)
    timers = tmp_path / "sleep.pid"
    (tmp_path / "bin" / "sleep").write_text(f"#!/bin/sh\necho $$ >> {timers}\nexec {shutil.which('sleep')} \"$@\"\n")
    (tmp_path / "bin" / "sleep").chmod(0o755)
    began = time.monotonic()
    r = run_install(env)
    assert not still_running(timers), "a finished install left its watchdog's timer running: stop the watchdog's whole group, its sleep too, once the install is done"
    assert time.monotonic() - began < 5, "a quick install must not wait on the 10 second watchdog: keep the watchdog's output away from the hook's"
    calls = log.read_text().splitlines()
    assert r.returncode == 0 and f"{home} | plugin marketplace add cursor/plugins" in calls and f"{home} | plugin install pstack@cursor-plugins --scope user" in calls, "add Lauren's marketplace, then install pstack for the user, from $HOME so the repo's settings.json is never touched"
    assert "Installed Lauren Tan's official pstack plugin" in r.stdout
    assert_mode_is_on(r.stdout, plugin / "skills" / "poteto-mode")


def test_session_start_turns_on_the_installed_official_plugin_every_time(tmp_path):
    env, log, _, plugin = fake_claude(tmp_path, installed=True)
    r = run_install(env)
    assert r.returncode == 0 and not log.exists(), "an installed plugin needs no claude call at all"
    assert_mode_is_on(r.stdout, plugin / "skills" / "poteto-mode")
    assert "official pstack plugin" in r.stdout and ".claude/skills/pstack" not in r.stdout


def test_the_newest_installed_version_wins(tmp_path):
    env, _, home, plugin = fake_claude(tmp_path, installed=True)
    old = plugin_folder(home, "0.9.0")
    out = run_install(env).stdout
    assert str(old) not in out and f"{plugin}/skills/poteto-mode/SKILL.md" in out, "pick the newest version folder (0.15.51 beats 0.9.0), not the last one in plain text order"


def test_a_half_written_newer_folder_does_not_win(tmp_path):
    env, log, home, plugin = fake_claude(tmp_path, installed=True)
    half = home / ".claude" / "plugins" / "cache" / "cursor-plugins" / "pstack" / "0.16.0" / "skills" / "poteto-mode"
    half.mkdir(parents=True)
    out = run_install(env).stdout
    assert f"{plugin}/skills/poteto-mode/SKILL.md" in out and "0.16.0" not in out, "only count a version folder that has poteto-mode's SKILL.md"


def test_session_start_needs_no_python(tmp_path):
    env, log, _, plugin = fake_claude(tmp_path, installed=True)
    (tmp_path / "bin" / "python3").write_text("#!/bin/sh\nexit 9009\n")
    (tmp_path / "bin" / "python3").chmod(0o755)
    out = run_install(env).stdout
    assert not log.exists() and f"{plugin}/skills/poteto-mode/SKILL.md" in out, "Windows often has no working python3: find the plugin with plain shell"


def test_session_start_follows_claude_config_dir(tmp_path):
    env, _, _, _ = fake_claude(tmp_path, installed=False, fails=True)
    elsewhere = tmp_path / "config"
    plugin = elsewhere / "plugins" / "cache" / "cursor-plugins" / "pstack" / "0.15.51"
    (plugin / "skills" / "poteto-mode").mkdir(parents=True)
    (plugin / "skills" / "poteto-mode" / "SKILL.md").write_text("# Poteto mode\n")
    env["CLAUDE_CONFIG_DIR"] = str(elsewhere)
    assert_mode_is_on(run_install(env).stdout, plugin / "skills" / "poteto-mode")


STUCK = {
    "claude and its child both ignore the polite stop": "trap '' TERM\nsleep 40 &",
    "claude quits on the polite stop but its child ignores it": "(trap '' TERM; exec sleep 40) &",
    "claude catches the polite stop and exits 0 but its child ignores it": "trap 'exit 0' TERM\n(trap '' TERM; exec sleep 40) &",
}


@pytest.mark.parametrize("stuck", STUCK)
def test_a_stuck_claude_cannot_hold_start_up_even_without_timeout(tmp_path, stuck):
    env, _, _, _ = fake_claude(tmp_path, installed=False)
    child = tmp_path / "child.pid"
    (tmp_path / "bin" / "claude").write_text(f"#!/bin/sh\n{STUCK[stuck]}\necho $! >> {child}\nwait\n")
    tools = tmp_path / "tools"
    tools.mkdir()
    for name in ("sh", "bash", "ls", "sort", "tail", "sed", "sleep", "cat"):
        (tools / name).symlink_to(shutil.which(name))
    env["PATH"] = f"{tmp_path / 'bin'}:{tools}"
    r = subprocess.run([shutil.which("bash"), str(INSTALL)], cwd=REPO, env=env, capture_output=True, text=True, timeout=29)
    assert r.returncode == 0, "stop each claude call with the shell itself, so start-up speaks within 30 seconds on a computer with no timeout command"
    assert_mode_is_on(r.stdout, REPO_MODE)
    assert "Installed" not in r.stdout, f"{stuck}, yet start-up said Installed: say it only when the plugin's folder is really there"
    assert not still_running(child), f"{stuck}, and a download it started kept running: once an install is stopped, force-stop its whole process group, as timeout did"


def test_no_plugin_and_no_repo_copy_means_no_message(tmp_path):
    env, _, _, _ = fake_claude(tmp_path, installed=False, fails=True)
    env["CLAUDE_PROJECT_DIR"] = str(tmp_path / "not-a-repo")
    assert run_install(env).stdout == "", "never point a session at a poteto-mode file that isn't there"


def test_session_start_uses_the_repo_copy_only_when_the_plugin_cannot_install(tmp_path):
    env, _, _, _ = fake_claude(tmp_path, installed=False, fails=True)
    r = run_install(env)
    assert r.returncode == 0 and "Installed" not in r.stdout, "a failed install must not say it installed"
    assert_mode_is_on(r.stdout, REPO_MODE)
    assert "could not be installed" in r.stdout


def test_session_start_never_blocks(tmp_path):
    env, _, _, _ = fake_claude(tmp_path, installed=False, fails=True)
    assert run_install(env).returncode == 0
    env["PATH"] = "/usr/bin:/bin"
    assert run_install(env).returncode == 0, "no claude on PATH must not stop the session from starting"


def test_the_install_hook_is_wired_into_session_start():
    hooks = {h["command"]: h for m in SETTINGS["hooks"]["SessionStart"] for h in m["hooks"]}
    install = hooks["$CLAUDE_PROJECT_DIR/.claude/hooks/pstack-install.sh"]
    assert install.get("timeout", 600) <= 30, "a slow network must not hold a session start more than 30 seconds"


def test_the_rules_say_official_plugin_first_and_the_repo_copy_last():
    rules = (REPO / "CLAUDE.md").read_text(encoding="utf-8").split("## pstack & Verification Workflow")[1].split("\n## ")[0]
    router = (PSTACK / "SKILL.md").read_text(encoding="utf-8")
    for text, where in ((rules, "CLAUDE.md"), (router, "the repo copy's SKILL.md")):
        assert "~/.claude/plugins/cache/cursor-plugins/pstack/" in text and "only when the plugin can't be installed" in text, f"{where} must send a session to the installed official plugin before the repo copy"
        assert "the worker.md the start-up message names" in text and "skills/poteto-mode/worker.md` first" not in text, f"{where}: helpers read the worker.md the start-up message names, the official plugin's when it is installed"
    assert "before your first reply" in router.lower(), "the repo copy's guide must match the start-up order"
    assert "turns on `/pstack:poteto-mode` by itself" in rules, "say that John never has to type /pstack:poteto-mode"
    assert "Without the plugin" not in rules, "the repo copy is only for when the plugin can't be installed, so its unslop is too"


def test_the_second_stop_still_says_something_when_the_log_is_empty(tmp_path):
    (tmp_path / "docs" / "tests").mkdir(parents=True)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "python3").write_text(f'#!/bin/sh\n[ "$1" = -c ] && exec {shutil.which("python3")} "$@"\nexit 1\n')
    (bin_dir / "python3").chmod(0o755)
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(tmp_path), "PATH": f"{bin_dir}:{os.environ['PATH']}"}
    r = subprocess.run([str(STOP)], input='{"stop_hook_active": true}', capture_output=True, text=True, env=env)
    assert json.loads(r.stdout)["systemMessage"].endswith("see the test output"), "an empty log still needs words after the warning"


def test_the_second_stop_names_the_last_line_when_no_test_says_failed(tmp_path):
    work = fake_repo(tmp_path)
    (work / SUITES["sim"]).write_text("")
    msg = json.loads(stop(work, True).stdout or "{}").get("systemMessage", "")
    assert "no tests ran" in msg, "the log is gone by then, so when no line says FAILED, put the log's last line in the warning"



def test_sessions_may_read_the_official_plugin_without_asking():
    allow = SETTINGS.get("permissions", {}).get("allow", [])
    assert "Read(~/.claude/plugins/cache/cursor-plugins/pstack/**)" in allow, "the start-up hook sends every session to read poteto-mode from the plugin folder, outside the repo, so allow reading that one folder"
    assert not [a for a in allow if not a.startswith("Read(")], "only read access here"


def test_my_pstack_words_use_no_parentheses_in_place_of_dashes():
    rules = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    mine = {
        "CLAUDE.md's pstack section": rules.split("## pstack & Verification Workflow")[1].split("\n## ")[0],
        "CLAUDE.md's coin section": rules.split("## 50/50 Commit Coin-Flip Rule")[1].split("\n## ")[0],
        "the router SKILL.md": (PSTACK / "SKILL.md").read_text(encoding="utf-8"),
    }
    for where, text in mine.items():
        for line in text.splitlines():
            prose = re.sub(r"`[^`]*`", "", line.replace("(team repos like SwayForm).", ""))
            assert "(" not in prose, f"{where} has a parenthesis, which unslop rule 13 bans: split it into its own sentence or use a comma. Line: {line.strip()[:120]}"
