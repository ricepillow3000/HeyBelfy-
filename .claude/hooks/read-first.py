import hashlib, json, os, re, sys, tempfile
from pathlib import Path

BOUNDARY = b'"subtype":"compact_boundary"'
MAX_LINES, MAX_BYTES = 2000, 80_000
LEARNING = Path(__file__).resolve().parents[2] / "docs" / "learning-playbook.md"
SIM_WORK = re.compile(r"\bsim\b|door_school|practise\.py|slot\.py")
NO_READ_TOOL = {"web-fetch", "static-analysis:semgrep-scanner"}
SHORT = "This file is short enough to read whole. Read it again with no offset or limit."
RETRY = "Read the whole file with the Read tool, no offset or limit, then retry."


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
    versions = [skill.parents[2] for skill in cache.glob("*/skills/poteto-mode/SKILL.md")]
    return max(versions, key=lambda v: [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", v.name)], default=None)


def whole_reads(data):
    uses, done = {}, set()
    for line in data[data.rfind(BOUNDARY) + 1:].splitlines():
        if b'"name":"Read"' not in line and not (b'"tool_result"' in line and any(use.encode() in line for use in uses)):
            continue
        content = (json.loads(line).get("message") or {}).get("content")
        for item in content if isinstance(content, list) else []:
            if item.get("type") == "tool_use" and item.get("name") == "Read" and not paged(item.get("input") or {}):
                uses[item.get("id")] = norm(item["input"].get("file_path", ""))
            elif item.get("type") == "tool_result" and item.get("tool_use_id") in uses and not item.get("is_error"):
                done.add(uses[item["tool_use_id"]])
    return done


def say(message, code):
    print(message, file=sys.stderr)
    return code


def main():
    try:
        hook = json.loads(sys.stdin.buffer.read())
        tool, args, transcript = str(hook["tool_name"]), hook.get("tool_input") or {}, Path(hook["transcript_path"])
    except (ValueError, KeyError, TypeError, AttributeError):
        return say("read-first: I couldn't read the hook input, so I let this tool through.", 0)
    if tool == "Read":
        return say(SHORT, 2) if paged(args) and short(norm(args.get("file_path", ""))) else 0
    if tool.startswith("mcp__ccd_turn__") or hook.get("agent_type") in NO_READ_TOOL:
        return 0
    pstack = newest_pstack()
    if pstack is None:
        return say("read-first: pstack isn't installed, so I can't check that its workflow was read.", 0)
    agent = hook.get("agent_id")
    if agent:
        transcript = transcript.with_suffix("") / "subagents" / f"agent-{agent}.jsonl"
        required = [pstack / "skills" / "poteto-mode" / "worker.md"]
    else:
        required = [pstack / "skills" / "poteto-mode" / "SKILL.md", pstack / "docs" / "harness" / "claude-code.md"]
    if LEARNING.exists() and SIM_WORK.search(json.dumps([args, hook.get("cwd")])):
        required.append(LEARNING)
    key = re.sub(r"[^\w.-]", "_", f"{hook.get('session_id', '')}-{agent or 'main'}")
    marker = Path(tempfile.gettempdir()) / f"pstack-read-first-{key}-{hashlib.sha1(str(required).encode()).hexdigest()[:10]}.ok"
    try:
        start = int(marker.read_text())
    except (OSError, ValueError):
        start = None
    try:
        with open(transcript, "rb") as log:
            if start is not None:
                log.seek(start)
                new = log.read()
                if BOUNDARY not in new:
                    marker.write_text(str(start + new.rfind(b"\n") + 1))
                    return 0
                log.seek(0)
            data = log.read()
    except OSError:
        return say(f"read-first: there's no transcript at {transcript}, so I let this tool through.", 0)
    seen = whole_reads(data)
    missing = [str(path) for path in required if norm(path) not in seen]
    if missing:
        return say("Stop. Read pstack's workflow in full before any other tool, and Belfy's learning playbook before simulator work. Not read in full yet in this context:\n" + "\n".join(missing) + "\n" + RETRY, 2)
    marker.write_text(str(data.rfind(b"\n") + 1))
    return 0


sys.exit(main())
