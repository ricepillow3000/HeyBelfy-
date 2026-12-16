#!/bin/bash
cd "$HOME" 2>/dev/null || exit 0
command -v claude >/dev/null 2>&1 || exit 0
if ! claude plugin list 2>/dev/null | grep -q 'pstack@cursor-plugins'; then
  claude plugin marketplace add cursor/plugins >/dev/null 2>&1
  claude plugin install pstack@cursor-plugins --scope user >/dev/null 2>&1 || exit 0
  echo "Installed Lauren Tan's official pstack plugin (pstack@cursor-plugins from github.com/cursor/plugins)."
fi
plugin="$(python3 -c 'import json,os; print(json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")))["plugins"]["pstack@cursor-plugins"][0]["installPath"])' 2>/dev/null)" || exit 0
echo "Lauren Tan's official pstack plugin is installed at $plugin. If /pstack:poteto-mode is not in this session's skills (the plugin was installed after the session started), read the official plugin itself at $plugin/skills/poteto-mode/SKILL.md and start helpers with $plugin/skills/poteto-mode/worker.md, not the repo copy in .claude/skills/pstack/, which may be older."
exit 0
