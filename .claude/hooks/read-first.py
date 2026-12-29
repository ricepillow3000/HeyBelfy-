import hashlib, json, os, re, sys, tempfile
from pathlib import Path

BOUNDARY = b'"subtype":"compact_boundary"'
MAX_LINES, MAX_BYTES, WINDOW = 2000, 40_000, 128_000_000
LINE = re.compile(r"(?m)^ *(\d+)[\t\u2192]")
LEARNING = Path(__file__).resolve().parents[2] / "docs" / "learning-playbook.md"
SIM_WORK = re.compile(
    r"\bsims?\b|\$\{?SLOT\b|\bdoor[-_](?:school|note|shape|spotter|practi[cs]e|body)|belfy_(?:env|reward|mood)|real_body|sim_to_real|stable_baselines3|visit_env"
    r"|(?<![a-z])(?:practi[sc]e|train|teach|score|evaluate|race|slot|real_run)(?:[-_]\w+)*\.py")
SIM_CODE = re.compile(SIM_WORK.pattern + r"|^\s*(?:from|import)\s+(?:real_home|school|practise\w*)\b", re.M)
NO_READ_TOOL = {"web-fetch", "static-analysis:semgrep-scanner"}
WAY_OUT = {"AskUserQuestion", "ToolSearch", "SubagentHandback"}
ADD, INSTALL = "claude plugin marketplace add cursor/plugins", "claude plugin install pstack@cursor-plugins --scope user"
PLAYBOOK, ADAPTER, WORKER = "skills/poteto-mode/SKILL.md", "docs/harness/claude-code.md", "skills/poteto-mode/worker.md"
MAY_PAGE = tuple(os.path.normcase(os.path.normpath(name)) for name in (PLAYBOOK, ADAPTER, WORKER, "docs/learning-playbook.md"))
SHORT = "This file is short enough to read whole. Read it again with no offset or limit."
RETRY = "Read the whole file with the Read tool, no offset or limit, then retry."
PAGES = "If a read comes back cut short, read the rest in pages with offset and limit. Pages count once they cover every line."


def norm(path):
    path = os.path.expanduser(str(path))
    if os.name == "nt":
        path = re.sub(r"^/([a-zA-Z])/", r"\1:/", path)
    return os.path.normcase(os.path.normpath(path))


def paged(args):
    return args.get("offset") is not None or args.get("limit") is not None


def short(path):
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return False
        return len(Path(path).read_bytes().splitlines()) <= MAX_LINES
    except OSError:
        return False


def newest_pstack():
    cache = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "plugins" / "cache" / "cursor-plugins" / "pstack"
    versions = [folder for folder in cache.glob("*") if (folder / PLAYBOOK).is_file()]
    return max(versions, key=lambda v: [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", v.name)], default=None)


def runs_simulator_code(args, cwd):
    command = str(args.get("command", ""))
    folders = [str(cwd or "."), *(folder.strip("\"'") for folder in re.findall(r"\bcd\s+(\"[^\"]+\"|'[^']+'|[^\s;&|]+)", command))]
    for script in re.findall(r"[^\s;&|\"'=<>()]+\.(?:py|sh)\b", command):
        for folder in folders:
            try:
                with open(os.path.join(norm(folder), norm(script)), encoding="utf-8", errors="replace") as code:
                    if SIM_CODE.search(code.read(2 * MAX_BYTES)):
                        return True
            except (OSError, ValueError):
                continue
    return False


def only_installs(args):
    return all(part.strip(" ") in (ADD, INSTALL) for part in str(args.get("command", "")).split("&&"))


def helper_log(transcript, agent):
    folder = transcript.with_suffix("") / "subagents"
    return next(folder.rglob(f"agent-{agent}.jsonl"), folder / f"agent-{agent}.jsonl")


def lines_read(data, wanted):
    uses, seen = {}, {path: set() for path in wanted}
    for line in data[data.rfind(BOUNDARY) + 1:].splitlines():
        if b'"name":"Read"' not in line and not (b'"tool_result"' in line and any(use.encode() in line for use in uses)):
            continue
        try:
            content = (json.loads(line).get("message") or {}).get("content")
        except ValueError:
            continue
        for item in content if isinstance(content, list) else []:
            if item.get("type") == "tool_use" and item.get("name") == "Read" and norm((item.get("input") or {}).get("file_path", "")) in seen:
                uses[item["id"]] = norm(item["input"]["file_path"])
            elif item.get("type") == "tool_result" and item.get("tool_use_id") in uses and not item.get("is_error"):
                shown = item.get("content") or ""
                shown = shown if isinstance(shown, str) else "\n".join(part.get("text", "") for part in shown)
                seen[uses[item["tool_use_id"]]].update(map(int, LINE.findall(shown)))
    return seen


def read_whole(path, seen):
    return set(range(1, len(path.read_bytes().splitlines()) + 1)) <= seen


def say(message, code):
    print(message, file=sys.stderr)
    return code


def main():
    hook = json.loads(sys.stdin.buffer.read())
    tool, args, agent = str(hook["tool_name"]), hook.get("tool_input") or {}, hook.get("agent_id")
    if tool == "Read":
        path = norm(args.get("file_path", ""))
        return say(SHORT, 2) if paged(args) and not path.endswith(MAY_PAGE) and short(path) else 0
    if tool.startswith("mcp__ccd_turn__") or hook.get("agent_type") in NO_READ_TOOL:
        return 0
    pstack = newest_pstack()
    gone = [str(pstack / name) for name in (PLAYBOOK, ADAPTER, WORKER) if not (pstack / name).is_file()] if pstack else []
    if gone or pstack is None:
        if tool in WAY_OUT or tool in ("Bash", "PowerShell") and only_installs(args):
            return 0
        if gone:
            return say(f"Stop. pstack {pstack.name} is installed, but these files are missing from it:\n" + "\n".join(gone) + f"\nInstall it again with these two commands, one at a time:\n{ADD}\n{INSTALL}\n"
                       "If they're still missing, pstack moved them: stop and tell John, .claude/hooks/read-first.py needs the new names.", 2)
        return say(f"Stop. Lauren Tan's official pstack plugin isn't installed here, and no work starts without it. Run these two commands, one at a time, then read the files I name next:\n{ADD}\n{INSTALL}\nIf they fail, stop and tell John.", 2)
    required = [pstack / PLAYBOOK, pstack / (WORKER if agent else ADAPTER)]
    if LEARNING.exists() and (SIM_WORK.search("\n".join(map(str, [*args.values(), hook.get("cwd")]))) or runs_simulator_code(args, hook.get("cwd"))):
        required.append(LEARNING)
    key = re.sub(r"[^\w.-]", "_", f"{hook.get('session_id', '')}-{agent or 'main'}")
    marker = Path(tempfile.gettempdir()) / f"pstack-read-first-{key}-{hashlib.sha1(str(required).encode()).hexdigest()[:10]}.ok"
    transcript = Path(hook["transcript_path"]) if hook.get("transcript_path") else None
    if transcript and agent:
        transcript = helper_log(transcript, agent)
    try:
        start = int(marker.read_text())
    except (OSError, ValueError):
        start = None
    try:
        with open(transcript or "", "rb") as log:
            end = log.seek(0, os.SEEK_END)
            unlocked = start is not None and end - WINDOW <= start <= end
            place = log.seek(start if unlocked else max(0, end - WINDOW))
            data = log.read()
    except OSError:
        if tool in WAY_OUT:
            return 0
        return say(f"Stop. There's no record of this session at {transcript}, so I can't see what was read. Read these whole, then retry:\n" + "\n".join(map(str, required))
                   + "\nIf the record never shows up, this session isn't being saved: tell John, and start one that is.", 2)
    if not unlocked or BOUNDARY in data:
        seen = lines_read(data, [norm(path) for path in required])
        missing = [str(path) for path in required if not read_whole(path, seen[norm(path)])]
    else:
        missing = []
    if missing:
        return say("Stop. Read pstack's workflow in full before any other tool, and Belfy's learning playbook before simulator work. Not read in full yet in this context:\n" + "\n".join(missing) + f"\n{RETRY}\n{PAGES}", 2)
    remember(marker, place + data.rfind(b"\n") + 1)
    return 0


def remember(marker, place):
    try:
        marker.write_text(str(place))
    except OSError:
        return


try:
    code = main()
except Exception as problem:
    code = say(f"Stop. The pstack lock couldn't check this tool ({type(problem).__name__}: {problem}), so it stays shut. Try once more. If it keeps happening, tell John: "
               ".claude/hooks/read-first.py needs a fix, and only he can turn it off, in .claude/settings.json.", 2)
sys.exit(code)
