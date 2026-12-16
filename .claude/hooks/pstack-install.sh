#!/bin/bash
repo="${CLAUDE_PROJECT_DIR:-$PWD}"
backup="$repo/.claude/skills/pstack/skills/poteto-mode"
cd "$HOME" 2>/dev/null || exit 0
cache="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins/cache/cursor-plugins/pstack"
newest() { ls "$cache"/*/skills/poteto-mode/SKILL.md 2>/dev/null | sort -V | tail -n 1 | sed 's|/SKILL\.md$||'; }
limit() {
  set -m
  "$@" </dev/null >/dev/null 2>&1 &
  local job=$!
  (sleep 10; kill -TERM -- -"$job" || kill -TERM "$job"; sleep 2; kill -KILL -- -"$job" || kill -KILL "$job") >/dev/null 2>&1 &
  local dog=$!
  set +m
  wait "$job"
  local status=$?
  kill -- -"$dog" 2>/dev/null || kill "$dog" 2>/dev/null
  [ "$status" -gt 128 ] && kill -KILL -- -"$job" 2>/dev/null
  return "$status"
}
mode="$(newest)"
if [ -z "$mode" ] && command -v claude >/dev/null 2>&1; then
  limit claude plugin marketplace add cursor/plugins
  limit claude plugin install pstack@cursor-plugins --scope user &&
    echo "Installed Lauren Tan's official pstack plugin (pstack@cursor-plugins from github.com/cursor/plugins)."
  mode="$(newest)"
fi
if [ -n "$mode" ] && [ -f "$mode/SKILL.md" ]; then
  from="Lauren Tan's official pstack plugin"
else
  mode="$backup"
  from="the repo copy, because the official plugin could not be installed here"
fi
[ -f "$mode/SKILL.md" ] || exit 0
echo "/pstack:poteto-mode is on for every HeyBelfy session, so John never has to type it. It comes from $from. Before your first reply, read $mode/SKILL.md in full and follow it as if John had typed /pstack:poteto-mode. Start every helper's kickoff with: Read $mode/worker.md before anything else. The 3 guards and John's writing style in CLAUDE.md still win over it."
exit 0
