#!/bin/bash
repo="${CLAUDE_PROJECT_DIR:-$PWD}"
backup="$repo/.claude/skills/pstack/skills/poteto-mode"
cd "$HOME" 2>/dev/null || exit 0
limit=""
command -v timeout >/dev/null 2>&1 && limit="timeout -k 2 12"
find_plugin() {
  REPO="$repo" python3 -c 'import json,os
found = json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")))["plugins"]["pstack@cursor-plugins"]
here = os.path.realpath(os.environ["REPO"])
mine = [e for e in found if e.get("scope") == "user"] + [e for e in found if e.get("projectPath") and os.path.realpath(e["projectPath"]) == here]
print(mine[0]["installPath"])' 2>/dev/null
}
plugin="$(find_plugin)"
if [ -z "$plugin" ] && command -v claude >/dev/null 2>&1; then
  $limit claude plugin marketplace add cursor/plugins >/dev/null 2>&1
  $limit claude plugin install pstack@cursor-plugins --scope user >/dev/null 2>&1 &&
    echo "Installed Lauren Tan's official pstack plugin (pstack@cursor-plugins from github.com/cursor/plugins)."
  plugin="$(find_plugin)"
fi
if [ -n "$plugin" ] && [ -f "$plugin/skills/poteto-mode/SKILL.md" ]; then
  mode="$plugin/skills/poteto-mode"
  from="Lauren Tan's official pstack plugin"
else
  mode="$backup"
  from="the repo copy, because the official plugin could not be installed here"
fi
[ -f "$mode/SKILL.md" ] || exit 0
echo "/pstack:poteto-mode is on for every HeyBelfy session, so John never has to type it. It comes from $from. Before your first reply, read $mode/SKILL.md in full and follow it as if John had typed /pstack:poteto-mode. Start every helper's kickoff with: Read $mode/worker.md before anything else. The 3 guards and John's writing style in CLAUDE.md still win over it."
exit 0
