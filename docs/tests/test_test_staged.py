import os, re, shlex, shutil, socket, subprocess, sys, time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
HOOK = REPO / ".claude" / "hooks" / "test-staged.py"
GATE_FAST = (
    'f=.claude/hooks/test-staged.py; g="git rev-parse --path-format=absolute"; d=$($g --git-common-dir); m=$($g --git-dir); t=$(git rev-parse HEAD^{tree}); '
    'b=$(ls -t "$d"/index* "$d"/next-index-* "$d"/worktrees/*/index* "$d"/worktrees/*/next-index-* 2>/dev/null | while read -r i; do h=${i%/*}; '
    '[ "$h" != "$m" ] && GIT_INDEX_FILE=$i git --git-dir="$h" diff-index --cached --quiet --ita-invisible-in-index $t 2>/dev/null && { git --git-dir="$h" rev-parse -q --verify HEAD || echo none; break; }; done); '
    '[ "$b" ] || { echo "gate.fast: the staged files changed while I was checking. Commit again." >&2; exit 1; }; '
    'if git cat-file -e $b:$f 2>/dev/null; then [ -f $f ] || { echo "gate.fast: this commit deletes $f, the check that tests every commit. Put it back: git restore --staged --worktree --source=HEAD $f" >&2; exit 1; }; '
    'git show $b:$f > "$m/test-staged.py"; f=$m/test-staged.py; '
    'elif [ ! -f $f ]; then echo "gate.fast: nothing was tested, this branch has no $f yet. Pull in the newest main to get it."; exit 0; fi; '
    'for p in sim/.venv/Scripts/python.exe sim/.venv/bin/python "$d/../sim/.venv/Scripts/python.exe" "$d/../sim/.venv/bin/python" python3 py; do "$p" -c 1 >/dev/null 2>&1 && exec "$p" "$f"; done; '
    'echo "gate.fast: no Python 3 works here, so nothing was tested. Install it from python.org, then commit again." >&2; exit 1')
pytestmark = pytest.mark.slow
GOOD, BROKEN = "def test_it():\n    assert True\n", "def test_it():\n    assert 1 == 2, 'planted break'\n"
WORKFLOW = 'env:\n  GATE: "python -m pytest -q --ignore=tests/test_slow.py"\n'
HANG = """import subprocess, sys, threading

def test_hang():
    child = "import socket, threading; line = socket.create_connection(('127.0.0.1', {port})); threading.Event().wait()"
    subprocess.Popen([sys.executable, "-c", child])
    threading.Event().wait()
"""


def clean_env(**extra):
    return {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, **extra}


def put(repo, files):
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text, encoding="utf-8", newline="\n")


def git(repo, *args, **env):
    done = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args], cwd=repo, env=clean_env(**env), capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


@pytest.fixture(scope="module")
def first_commit(tmp_path_factory):
    repo = tmp_path_factory.mktemp("first") / "repo"
    put(repo, {
        "pytest.ini": "[pytest]\n",
        ".github/workflows/agent-automerge.yml": WORKFLOW,
        "docs/plan.md": "plan\n",
        "docs/tests/test_words.py": GOOD,
        "sim/python/pytest.ini": "[pytest]\npythonpath = .\ntestpaths =\n    tests\n",
        "sim/python/fins.py": "SIZE = 1\n",
        "sim/python/lonely.py": "SIZE = 1\n",
        "sim/python/tests/test_fins.py": "import fins\n\ndef test_it():\n    assert fins.SIZE == 1, 'planted break'\n",
        "sim/python/tests/test_slow.py": "import fins\n\ndef test_it():\n    assert fins.SIZE == 1, 'slow break'\n",
        "sim/python/tests/test_other.py": BROKEN,
    })
    (repo / ".claude" / "hooks").mkdir(parents=True)
    if HOOK.exists():
        shutil.copy(HOOK, repo / ".claude" / "hooks")
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "start")
    return repo


@pytest.fixture
def repo(tmp_path, first_commit):
    return Path(shutil.copytree(first_commit, tmp_path / "repo"))


def take_snapshot(repo, name="snapshot", **env):
    snapshot = repo.parent / name
    git(repo, "worktree", "add", "-q", "--detach", str(snapshot), git(repo, "commit-tree", git(repo, "write-tree", **env), "-m", "snapshot"))
    return snapshot


def gate(repo, pythons=("python3",), index=None):
    bin_dir = repo.parent / "bin"
    for name in ("python3", "py"):
        works = f'exec "{Path(sys.executable).as_posix()}" "$@"' if name in pythons else "exit 49"
        put(bin_dir, {name: f"#!/bin/sh\n{works}\n"})
        (bin_dir / name).chmod(0o755)
    snapshot = take_snapshot(repo, **({"GIT_INDEX_FILE": str(index)} if index else {}))
    env = clean_env(PATH=os.pathsep.join([str(bin_dir), os.environ["PATH"]]), STAGED_TEST_LIMIT="60")
    return subprocess.run([shutil.which("sh") or shutil.which("bash"), "-c", GATE_FAST], cwd=snapshot, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120, check=False)


def check(repo, limit="60", index=None, name="snapshot"):
    snapshot = take_snapshot(repo, name, **({"GIT_INDEX_FILE": str(index)} if index else {}))
    return subprocess.run([sys.executable, ".claude/hooks/test-staged.py"], cwd=snapshot, env=clean_env(STAGED_TEST_LIMIT=limit), capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120, check=False)


def stage(repo, **files):
    put(repo, {name.replace("__", "/"): text for name, text in files.items()})
    git(repo, "add", "-A")


def test_a_good_commit_passes(repo):
    stage(repo, **{"sim/python/fins.py": "SIZE = 1\nCOLOR = 2\n"})
    done = check(repo)
    assert done.returncode == 0, done.stderr
    assert "tests/test_fins.py" in done.stdout and "test_other.py" not in done.stdout, "run the tests that go with the change, and only those"


def test_a_broken_staged_test_blocks_with_its_first_failing_line(repo):
    stage(repo, **{"sim/python/tests/test_new.py": BROKEN})
    done = check(repo)
    assert done.returncode == 1 and "test_new.py" in done.stderr and "planted break" in done.stderr


def test_a_changed_module_blocks_when_its_test_breaks(repo):
    stage(repo, **{"sim/python/fins.py": "SIZE = 3\n"})
    done = check(repo)
    assert done.returncode == 1 and "test_fins.py" in done.stderr and "planted break" in done.stderr


def test_a_half_saved_file_blocks_even_when_the_folder_looks_fine(repo):
    stage(repo, **{"sim/python/tests/test_new.py": BROKEN})
    put(repo, {"sim/python/tests/test_new.py": GOOD})
    done = check(repo)
    assert done.returncode == 1 and "test_new.py" in done.stderr


def test_a_docs_commit_runs_only_the_quick_docs_tests(repo):
    stage(repo, **{"docs/plan.md": "new plan\n"})
    done = check(repo)
    assert done.returncode == 0 and "sim/python" not in done.stdout
    assert "docs/tests/test_words.py" in done.stdout


def test_the_slow_tests_of_my_hooks_run_when_my_rules_change(repo):
    stage(repo, **{"docs/tests/test_lock.py": "HOOK = '.claude/hooks/lock.py'\n\ndef test_it():\n    assert HOOK\n", "docs/tests/test_a.py": GOOD})
    git(repo, "commit", "-q", "-m", "lock")
    stage(repo, **{"docs/plan.md": "new plan\n"})
    done = check(repo)
    assert done.returncode == 0 and "test_lock.py" in done.stdout.split("Left to GitHub")[1]
    git(repo, "worktree", "remove", "--force", str(repo.parent / "snapshot"))
    stage(repo, **{"CLAUDE.md": "my rules\n"})
    order = check(repo).stdout.split("Left to GitHub")[0]
    assert 0 < order.find("test_lock.py") < order.find("test_a.py"), "the slow ones start first, or they'd run past the limit"


def test_a_broken_docs_test_blocks_any_commit(repo):
    stage(repo, **{"docs/tests/test_words.py": BROKEN})
    git(repo, "commit", "-q", "-m", "red")
    stage(repo, **{"sim/python/fins.py": "SIZE = 1\nCOLOR = 2\n"})
    assert check(repo).returncode == 1


def test_slow_tests_are_left_to_github_by_name_unless_they_changed(repo):
    stage(repo, **{"sim/python/fins.py": "SIZE = 1\nCOLOR = 2\n"})
    done = check(repo)
    assert done.returncode == 0 and "Left to GitHub" in done.stdout and "test_slow.py" in done.stdout.split("Left to GitHub")[1]


def test_a_changed_slow_test_runs_here(repo):
    stage(repo, **{"sim/python/tests/test_slow.py": BROKEN})
    done = check(repo)
    assert done.returncode == 1 and "test_slow.py" in done.stderr


def test_a_changed_file_with_no_test_warns_and_passes(repo):
    stage(repo, **{"sim/python/lonely.py": "SIZE = 2\n"})
    done = check(repo)
    assert done.returncode == 0 and "No test" in done.stdout and "lonely.py" in done.stdout


def test_tests_github_never_runs_go_with_the_files_beside_them(repo):
    home_only = {"sim/eyes/pytest.ini": "[pytest]\npythonpath = . ../python\n", "sim/eyes/look.py": "import fins\n", "sim/eyes/tests/test_look.py": "import fins, look\n\ndef test_it():\n    assert fins and look\n"}
    stage(repo, **home_only)
    git(repo, "commit", "-q", "-m", "eyes")
    stage(repo, **{"sim/python/fins.py": "SIZE = 1\nCOLOR = 2\n"})
    done = check(repo)
    assert done.returncode == 0 and "test_look.py" in done.stdout.split("Not run here or on GitHub")[1]
    git(repo, "worktree", "remove", "--force", str(repo.parent / "snapshot"))
    git(repo, "commit", "-q", "-m", "fins")
    stage(repo, **{"sim/eyes/look.py": "import nothing_like_this\n"})
    done = check(repo)
    assert done.returncode == 1 and "test_look.py" in done.stderr


def test_a_hanging_test_is_stopped_at_the_limit_with_everything_it_started(repo):
    with socket.create_server(("127.0.0.1", 0)) as server:
        server.settimeout(30)
        stage(repo, **{"sim/python/tests/test_hang.py": HANG.replace("{port}", str(server.getsockname()[1]))})
        began = time.monotonic()
        done = check(repo, limit="8")
        assert done.returncode == 1 and "test_hang.py" in done.stderr and "8 seconds" in done.stderr
        assert time.monotonic() - began < 40
        child, _ = server.accept()
        child.settimeout(5)
        try:
            still_there = child.recv(1)
        except ConnectionResetError:
            still_there = b""
        assert still_there == b"", "the line to the program the test started must drop: it was left running"


def test_the_limit_can_be_made_shorter_but_never_longer(repo):
    for wish in ("9999", "nonsense", "nan", "-1"):
        done = subprocess.run([sys.executable, ".claude/hooks/test-staged.py", "--show-limit"], cwd=repo, env=clean_env(STAGED_TEST_LIMIT=wish), capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)
        assert done.stdout.strip() == "300", wish


def test_commit_a_and_commit_one_file_are_checked_too(repo):
    index = repo / ".git" / "next-index-1.lock"
    put(repo, {"sim/python/fins.py": "SIZE = 3\n"})
    git(repo, "read-tree", "HEAD", GIT_INDEX_FILE=str(index))
    git(repo, "add", "sim/python/fins.py", GIT_INDEX_FILE=str(index))
    done = check(repo, index=index)
    assert done.returncode == 1 and "test_fins.py" in done.stderr


def test_a_commit_in_a_side_folder_is_compared_with_that_folder(repo):
    side = repo.parent / "side"
    git(repo, "worktree", "add", "-q", "-b", "side", str(side))
    stage(side, **{"sim/python/fins.py": "SIZE = 3\n"})
    done = check(side)
    assert done.returncode == 1 and "test_fins.py" in done.stderr


def test_files_staged_by_someone_else_mid_check_block(repo):
    stage(repo, **{"sim/python/fins.py": "SIZE = 1\nCOLOR = 2\n"})
    snapshot = take_snapshot(repo)
    stage(repo, **{"sim/python/fins.py": "SIZE = 1\nCOLOR = 5\n"})
    done = subprocess.run([sys.executable, ".claude/hooks/test-staged.py"], cwd=snapshot, env=clean_env(), capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)
    assert done.returncode == 1 and "commit again" in done.stderr


def test_a_first_commit_with_no_parent_works(tmp_path, repo):
    fresh = tmp_path / "fresh"
    shutil.copytree(repo, fresh, ignore=shutil.ignore_patterns(".git"))
    git(fresh, "init", "-q", "-b", "main")
    put(fresh, {"sim/python/tests/test_other.py": GOOD})
    git(fresh, "add", "-A")
    done = check(fresh)
    assert done.returncode == 0 and "test_fins.py" in done.stdout, done.stderr


def test_half_saved_json_blocks_by_name(repo):
    stage(repo, **{"sim/python/rooms.json": '{"rooms": 3', "sim/python/fine.json": '{"rooms": 3}'})
    done = check(repo)
    assert done.returncode == 1 and "sim/python/rooms.json" in done.stderr and "fine.json" not in done.stderr


def test_a_half_saved_python_file_blocks_even_with_no_test_for_it(repo):
    stage(repo, **{"sim/python/lonely.py": "SIZE = (1,\n"})
    done = check(repo)
    assert done.returncode == 1 and "lonely.py" in done.stderr


def test_an_emptied_test_file_blocks_and_a_skipped_one_is_not_counted_as_passed(repo):
    stage(repo, **{"sim/python/tests/test_new.py": "import pytest\npytest.skip('needs a card', allow_module_level=True)\n"})
    done = check(repo)
    assert done.returncode == 0 and "1 test files passed" in done.stdout and "Skipped here" in done.stdout, done.stdout + done.stderr
    stage(repo, **{"sim/python/tests/test_fins.py": "", "sim/python/fins.py": "SIZE = 3\n"})
    done = check(repo, name="second")
    assert done.returncode == 1 and "test_fins.py" in done.stderr


def test_every_kind_of_untested_file_is_named_but_not_a_deleted_one(repo):
    (repo / "sim/python/lonely.py").unlink()
    stage(repo, **{"sim/python/rooms.json": '{"rooms": 3}', "robot/run.sh": "ls\n"})
    done = check(repo)
    named = done.stdout.split("No test goes with these")[1]
    assert done.returncode == 0 and "rooms.json" in named and "robot/run.sh" in named and "lonely.py" not in named


def test_a_merge_is_tested_like_any_other_commit(repo):
    git(repo, "checkout", "-q", "-b", "side")
    stage(repo, **{"sim/python/fins.py": "SIZE = 3\n"})
    git(repo, "commit", "-q", "-m", "side")
    git(repo, "checkout", "-q", "main")
    stage(repo, **{"docs/plan.md": "main moved on\n"})
    git(repo, "commit", "-q", "-m", "main")
    git(repo, "merge", "-q", "--no-commit", "--no-ff", "side")
    done = check(repo)
    assert done.returncode == 1 and "test_fins.py" in done.stderr


def test_a_commit_that_guts_the_check_is_judged_by_the_check_before_it(repo):
    stage(repo, **{"sim/python/fins.py": "SIZE = 3\n", ".claude/hooks/test-staged.py": "raise SystemExit(0)\n"})
    done = gate(repo)
    assert done.returncode == 1 and "test_fins.py" in done.stderr


def test_a_commit_that_deletes_the_check_is_blocked(repo):
    (repo / ".claude/hooks/test-staged.py").unlink()
    git(repo, "add", "-A")
    done = gate(repo)
    assert done.returncode == 1 and "deletes .claude/hooks/test-staged.py" in done.stderr


def test_the_gate_line_leaves_old_branches_alone_and_stops_a_bad_commit(repo):
    git(repo, "rm", "-q", "--cached", ".claude/hooks/test-staged.py")
    (repo / ".claude/hooks/test-staged.py").rename(repo.parent / "kept.py")
    git(repo, "commit", "-q", "-m", "old branch")
    stage(repo, **{"sim/python/fins.py": "SIZE = 3\n"})
    done = gate(repo)
    assert done.returncode == 0 and done.stdout.count("\n") == 1 and "nothing was tested" in done.stdout
    git(repo, "worktree", "remove", "--force", str(repo.parent / "snapshot"))
    shutil.copy(repo.parent / "kept.py", repo / ".claude" / "hooks" / "test-staged.py")
    git(repo, "add", "-A")
    done = gate(repo)
    assert done.returncode == 1 and "test_fins.py" in done.stderr


def test_the_gate_line_finds_the_right_commit_from_a_side_folder(repo):
    side = repo.parent / "side folder"
    git(repo, "worktree", "add", "-q", "-b", "side", str(side))
    stage(repo, **{"docs/plan.md": "someone else is busy\n"})
    stage(side, **{"sim/python/fins.py": "SIZE = 3\n", ".claude/hooks/test-staged.py": "raise SystemExit(0)\n"})
    done = gate(side)
    assert done.returncode == 1 and "test_fins.py" in done.stderr


@pytest.mark.parametrize("pythons", [["py"], []], ids=["only py", "no python"])
def test_the_gate_line_uses_the_python_that_works_and_blocks_without_one(repo, pythons):
    stage(repo, **{"docs/plan.md": "new plan\n"})
    done = gate(repo, pythons)
    assert (done.returncode, "1 test files passed" in done.stdout, "no Python 3 works" in done.stderr) == ((0, True, False) if pythons else (1, False, True))


def test_only_the_stop_hook_leaves_out_the_slow_tests(tmp_path):
    put(tmp_path, {"brand/tests/test_brand.py": GOOD, ".github/scripts/test_github.py": GOOD})
    put(tmp_path, {"docs/tests/test_x.py": GOOD + "\n\nimport pytest\n\n@pytest.mark.slow\ndef test_slow():\n    assert False\n", "site/tests/z.test.mjs": "import test from 'node:test';\ntest('z', () => {});\n"})
    done = subprocess.run([shutil.which("bash"), str(REPO / ".claude/hooks/stop-check.sh")], input="{}", capture_output=True, text=True, env=clean_env(CLAUDE_PROJECT_DIR=tmp_path.as_posix()), check=False)
    assert done.returncode == 0, done.stderr
    github = re.search(r'GATE: "(.*)"', (REPO / ".github/workflows/agent-automerge.yml").read_text(encoding="utf-8")).group(1)
    line = next(part for part in github.split("&&") if "docs/tests" in part)
    listed = subprocess.run([sys.executable, *shlex.split(line)[1:], "--collect-only"], cwd=REPO, capture_output=True, text=True, env=clean_env(), check=False).stdout
    assert "test_test_staged.py::test_a_commit_that_guts_the_check_is_judged_by_the_check_before_it" in listed, "GitHub runs the slow ones"
