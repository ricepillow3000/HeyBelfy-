import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path


def norm(path):
    return os.path.normcase(os.path.realpath(path))


def version(folder):
    return tuple(int(n) for n in re.findall(r"\d+", folder.name))


def claude_folder():
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def required():
    project = Path(os.environ.get("CLAUDE_PROJECT_DIR", "."))
    files = [project / "CLAUDE.md", project / ".claude" / "workflow.md"]
    plugins = [p for p in (claude_folder() / "plugins" / "cache" / "cursor-plugins" / "pstack").glob("*") if (p / "skills" / "poteto-mode" / "SKILL.md").is_file()]
    if plugins:
        newest = max(plugins, key=version)
        files += [newest / "skills" / "poteto-mode" / "SKILL.md", newest / "docs" / "harness" / "claude-code.md"]
    return [f.resolve() for f in files if f.is_file()]


def marks(session):
    return claude_folder() / "read-first" / re.sub(r"[^A-Za-z0-9_-]", "_", session)


def mark(path):
    return hashlib.sha256(norm(path).encode("utf-8")).hexdigest()


def whole(path, tool_input):
    offset, limit = tool_input.get("offset"), tool_input.get("limit")
    if offset not in (None, 0, 1):
        return False
    return limit is None or limit >= len(path.read_text(encoding="utf-8", errors="replace").splitlines())


def order(files):
    return "Before anything else, read the whole pstack workflow and how John works, start to finish. Use the Read tool on each file below with no offset or limit:\n" + "\n".join(f"- {f}" for f in files) + "\nEvery other tool stays locked until all of them are read in full."


def main(event):
    session = str(event.get("session_id", "none"))
    name = event.get("hook_event_name")
    if event.get("agent_id"):
        return 0
    files = required()
    folder = marks(session)
    if name == "SessionStart":
        shutil.rmtree(folder, ignore_errors=True)
        print(order(files))
        return 0
    tool_input = event.get("tool_input") or {}
    if name == "PostToolUse":
        match = [f for f in files if norm(f) == norm(tool_input.get("file_path", ""))]
        if match and whole(match[0], tool_input):
            folder.mkdir(parents=True, exist_ok=True)
            (folder / mark(match[0])).touch()
        return 0
    unread = [f for f in files if not (folder / mark(f)).exists()]
    if not unread or (name == "Stop" and event.get("stop_hook_active")):
        return 0
    if name == "PreToolUse" and event.get("tool_name") == "Read" and norm(tool_input.get("file_path", "")) in {norm(f) for f in unread}:
        return 0
    print(order(unread), file=sys.stderr)
    return 2


event = {}
try:
    event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    sys.exit(main(event))
except (OSError, ValueError, TypeError, AttributeError) as error:
    if event.get("hook_event_name") == "PreToolUse" and event.get("tool_name") == "Read":
        sys.exit(0)
    sys.stderr.buffer.write(f"The read-first lock broke ({error!r}), so everything but Read stays locked. Read the files it names, and tell John.".encode())
    sys.exit(2)
