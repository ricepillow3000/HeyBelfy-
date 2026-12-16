#!/bin/bash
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
  kill -KILL -- -"$job" 2>/dev/null
  return "$status"
}
mode="$(newest)"
if [ -z "$mode" ] && command -v claude >/dev/null 2>&1; then
  limit claude plugin marketplace add cursor/plugins
  limit claude plugin install pstack@cursor-plugins --scope user && [ -n "$(newest)" ] &&
    echo "Installed Lauren Tan's official pstack plugin (pstack@cursor-plugins from github.com/cursor/plugins)."
  mode="$(newest)"
fi
if [ -z "$mode" ]; then
  echo "Lauren Tan's official pstack plugin isn't installed, and installing it failed here, so /pstack:poteto-mode is off. Tell John, and install it with: claude plugin install pstack@cursor-plugins --scope user"
  exit 0
fi
echo "/pstack:poteto-mode is on for every HeyBelfy session, so John never has to type it. It comes from Lauren Tan's official pstack plugin. Before your first reply, read $mode/SKILL.md in full and follow it as if John had typed /pstack:poteto-mode. Start every helper's kickoff with: Read $mode/worker.md before anything else. The 3 guards and John's writing style in CLAUDE.md still win over it. Here is the playbook and its Claude Code guide, straight from the plugin:"
cat "$mode/SKILL.md" "$mode/../../docs/harness/claude-code.md" 2>/dev/null
exit 0
