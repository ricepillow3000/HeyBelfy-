import configparser, ctypes, functools, json, os, queue, re, signal, struct, subprocess, sys, tempfile, threading, time
from pathlib import Path, PurePosixPath

ROOT = Path.cwd().resolve()
LIMIT, AT_ONCE = 300, 4
SIM = "sim/python"
NEEDS_BLENDER = "sim/blender/"
RULES = (".claude/", "CLAUDE.md")
TESTS_MY_HOOKS = re.compile(r"\.claude\W{1,5}hooks")
QUICK = {"brand/": "brand/tests/", ".github/": ".github/scripts/"}
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
FIRST_RED = re.compile(r"^(?:FAILED|ERROR) .*|^\s*not ok .*", re.M)


def limit():
    wish = os.environ.get("STAGED_TEST_LIMIT", "")
    return min(LIMIT, int(wish)) if wish.isdecimal() and int(wish) else LIMIT


def stop(message):
    print(f"test-staged: {message}", file=sys.stderr, flush=True)
    return 1


def git(*args, folder=None, index=None):
    where = [f"--git-dir={folder}"] if folder else []
    env = {**os.environ, **({"GIT_INDEX_FILE": str(index)} if index else {})}
    done = subprocess.run(["git", *where, *args], cwd=ROOT, env=env, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace", check=False)
    return done.stdout.rstrip("\n") if done.returncode == 0 else None


def names(*args):
    listed = git(*args)
    if listed is None:
        raise SystemExit(stop(f"git {args[0]} failed, so I can't tell what changed. Run git status, fix what it says, then commit again."))
    return {name for name in listed.split("\0") if name}


def newest_first(folder):
    found = []
    for home in (folder, *folder.glob("worktrees/*")):
        for index in (home / "index", home / "index.lock", *home.glob("next-index-*.lock")):
            try:
                found.append((index.stat().st_mtime, home, index))
            except OSError:
                continue
    return [(home, index) for _, home, index in sorted(found, key=lambda row: row[0], reverse=True)]


def staged_files():
    tree, own, folder = git("rev-parse", "HEAD^{tree}", "--path-format=absolute", "--git-dir", "--git-common-dir").splitlines()
    matched = None
    for home, index in newest_first(Path(folder)):
        if home == Path(own) or git("diff-index", "--cached", "--quiet", "--ita-invisible-in-index", tree, folder=home, index=index) is None:
            continue
        before = git("rev-parse", "-q", "--verify", "HEAD", folder=home) or EMPTY_TREE
        matched = names("diff", "--no-ext-diff", "--no-renames", "--name-only", "-z", before, "HEAD")
        if matched:
            break
    return matched


def half_saved(changed):
    for name in sorted(changed):
        kind = PurePosixPath(name).suffix.lower()
        if kind in (".json", ".py") and (ROOT / name).is_file():
            try:
                saved = (ROOT / name).read_bytes()
                json.loads(saved) if kind == ".json" else compile(saved, name, "exec")
            except (ValueError, SyntaxError) as problem:
                return f"{name} isn't whole ({problem}). Save it again, git add it, then commit."
    return None


def github_tests():
    settings = configparser.ConfigParser()
    settings.read(ROOT / SIM / "pytest.ini", encoding="utf-8")
    listed = settings.get("pytest", "testpaths", fallback="tests").split()
    folders = [os.path.normpath(f"{SIM}/{path}").replace(os.sep, "/") for path in listed]
    workflow = ROOT / ".github" / "workflows" / "agent-automerge.yml"
    slow = re.findall(r"--ignore=(\S+\.py)", workflow.read_text(encoding="utf-8")) if workflow.is_file() else []
    return tuple(folders), {f"{SIM}/{name}" for name in slow}


def goes_with(changed, code):
    path = PurePosixPath(changed)
    if path.stem not in code:
        return False
    if re.search(rf"(?<![\w.-]){re.escape(path.name)}\b", code):
        return True
    stem = re.escape(path.stem)
    return path.suffix == ".py" and bool(re.search(rf"^\s*(?:from|import)\b.*\b{stem}\b|[\"']{stem}[\"']", code, re.M))


def pick(changed):
    tests = {name for name in names("ls-files", "-z") if re.fullmatch(r"(?:.*/)?test_[^/]*\.py", name)}
    sim, slow = github_tests()
    on_github = {name for name in tests if name.startswith((*sim, *QUICK.values(), "docs/tests/"))}
    code = {name: (ROOT / name).read_text(encoding="utf-8", errors="replace") for name in tests}
    picked = {name for name in tests if name.startswith("docs/tests/")}
    left = set() if any(name.startswith(RULES) for name in changed) else {name for name in picked if TESTS_MY_HOOKS.search(code[name])}
    picked, skipped, bare = picked - left, set(), []
    for name in changed:
        mine = {test for test, text in code.items() if goes_with(name, text)}
        for start, folder in QUICK.items():
            if name.startswith(start):
                mine |= {test for test in tests if test.startswith(folder)}
        folder = str(PurePosixPath(name).parent)
        beside = {test for test in mine if str(PurePosixPath(test).parent) in (folder, f"{folder}/tests") and not test.startswith(NEEDS_BLENDER)}
        run_here = (mine & on_github - slow) | (beside - slow)
        if not mine and not name.startswith("site/") and name not in tests and (ROOT / name).is_file():
            bare.append(name)
        picked |= run_here
        left |= mine & slow
        skipped |= mine - run_here - slow
    picked |= changed & tests
    return sorted(picked - changed, key=lambda test: (not TESTS_MY_HOOKS.search(code[test]), test)), sorted(picked & changed), {
        "Left to GitHub, too slow for here": sorted(left - picked),
        "Not run here or on GitHub, so run them yourself": sorted(skipped - picked),
        "No test goes with these, so write one if they can break": sorted(bare)}


def command(test):
    sim, _ = github_tests()
    if test.startswith(sim):
        home = ROOT / SIM
    else:
        home = next(folder for folder in (ROOT / test).parents if folder == ROOT or (folder / "pytest.ini").is_file())
        if home == ROOT and test.startswith(("sim/", "hardware/")):
            home = (ROOT / test).parent
    return home, [python(), "-m", "pytest", "-q", "-x", "--tb=short", "-p", "no:cacheprovider", os.path.relpath(ROOT / test, home)]


@functools.cache
def python():
    main = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")).parent
    for home in (ROOT, main):
        for name in ("Scripts/python.exe", "bin/python"):
            if (home / "sim" / ".venv" / name).is_file():
                return str((home / "sim" / ".venv").resolve() / name)
    return sys.executable


def end_children_with_me():
    if os.name != "nt":
        return
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = kernel.GetCurrentProcess.restype = ctypes.c_void_p
    job, rules = ctypes.c_void_p(kernel.CreateJobObjectW(None, None)), struct.pack("=qqI", 0, 0, 0x2000).ljust(144, b"\0")
    if not (kernel.SetInformationJobObject(job, 9, rules, len(rules)) and kernel.AssignProcessToJobObject(job, ctypes.c_void_p(kernel.GetCurrentProcess()))):
        raise ctypes.WinError(ctypes.get_last_error())


def end(worker):
    if os.name == "nt":
        worker.kill()
        return
    try:
        os.killpg(worker.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        return


def words(log):
    log.seek(0)
    return log.read().decode("utf-8", "replace")


def first_red(text):
    red = FIRST_RED.search(text)
    why = re.search(r"^E  .*", text, re.M)
    lines = [line for line in text.splitlines() if line.strip()] or ["it printed nothing"]
    return "\n".join([red.group(0).strip() if red else lines[-1], *([why.group(0)] if why else [])])


def run(jobs, began):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    waiting, running, finished, skipped = list(jobs), {}, queue.Queue(), []
    slowest = (0, "none of them had finished")
    try:
        while waiting or running:
            while waiting and len(running) < AT_ONCE:
                name, home, args = waiting.pop(0)
                log = tempfile.TemporaryFile()
                worker = subprocess.Popen(args, cwd=home, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=os.name != "nt")
                running[name] = (worker, log, time.monotonic())
                threading.Thread(target=lambda w=worker, n=name: finished.put((n, w.wait())), daemon=True).start()
            try:
                name, status = finished.get(timeout=max(0, began + limit() - time.monotonic()))
            except queue.Empty:
                seconds, name = max([slowest, *((time.monotonic() - started, name) for name, (_, _, started) in running.items())])
                return stop(f"the tests ran past {limit()} seconds, so I stopped them and this commit. Slowest: {name}, {seconds:.0f} seconds. Make it faster or commit smaller pieces.")
            worker, log, started = running.pop(name)
            end(worker)
            slowest = max(slowest, (time.monotonic() - started, name))
            if status == 5 and re.search(r"\d+ skipped", words(log)):
                skipped.append(name)
            elif status == 5:
                return stop(f"{name} has no tests in it, so it can't pass. Put its tests back or delete the file, then commit again.")
            elif status:
                return stop(f"{name} failed on the exact files you staged, so this commit stops here. First red line:\n{first_red(words(log))}")
    finally:
        for worker, _, _ in running.values():
            end(worker)
    print(f"{len(jobs) - len(skipped)} test files passed in {time.monotonic() - began:.0f} seconds.")
    if skipped:
        print("Skipped here, so not tested: " + ", ".join(sorted(skipped)))
    return 0


def main():
    if sys.argv[1:] == ["--show-limit"]:
        print(limit())
        return 0
    began = time.monotonic()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    changed = staged_files()
    if changed is None:
        return stop("the staged files changed while I was checking them. Is a helper still working in this folder? Wait for it, then commit again.")
    broken = half_saved(changed)
    if broken:
        return stop(broken)
    rest, mine, notes = pick(changed)
    end_children_with_me()
    jobs = [(test, *command(test)) for test in [*mine, *rest]]
    if any(name.startswith("site/") for name in changed):
        pages = sorted(str(page.relative_to(ROOT / "site")) for page in (ROOT / "site" / "tests").glob("*.test.mjs"))
        jobs.insert(0, ("site/tests", ROOT / "site", ["node", "--test", *pages]))
    print("Testing the staged files with: " + ", ".join(name for name, _, _ in jobs))
    for note, files in notes.items():
        if files:
            print(f"{note}: " + ", ".join(files))
    sys.stdout.flush()
    return run(jobs, began)


sys.exit(main())
