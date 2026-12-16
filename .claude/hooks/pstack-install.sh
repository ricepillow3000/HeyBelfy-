#!/bin/bash
cd "$HOME" 2>/dev/null || exit 0
command -v claude >/dev/null 2>&1 || exit 0
claude plugin list 2>/dev/null | grep -q 'pstack@cursor-plugins' && exit 0
claude plugin marketplace add cursor/plugins >/dev/null 2>&1
if claude plugin install pstack@cursor-plugins --scope user >/dev/null 2>&1; then
  echo "Installed Lauren Tan's official pstack plugin (pstack@cursor-plugins from github.com/cursor/plugins). It loads from the next session; until then use .claude/skills/pstack/, the frozen copy, which may be older."
fi
exit 0
