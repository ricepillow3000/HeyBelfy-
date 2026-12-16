---
name: pstack
description: Backup copy of Lauren Tan's official pstack (poteto-mode and unslop) for sessions where the pstack@cursor-plugins plugin did not load. Use before a non-trivial code change, bug fix or refactor in HeyBelfy, and before calling a task done.
---

# pstack backup

This folder is a word-for-word copy of Lauren Tan's pstack from the official repo `cursor/plugins` (`harness/pstack/claude-code`, version 0.15.51, commit `ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108`), MIT licensed (see `LICENSE`). Only her text is here, never a fork.

Use the plugin first. If `/pstack:poteto-mode` works, use it and ignore this folder. If it does not (a cloud sandbox blocked the plugin download), use this copy:

1. Read `docs/harness/claude-code.md` once. It maps pstack's Cursor names to Claude Code. poteto-mode's link to it (`../../docs/harness/claude-code.md`) points one folder too high in this copy, so open it here.
2. Before a non-trivial code change, bug fix or refactor, read `poteto-mode/SKILL.md` and follow it, with its playbooks in `poteto-mode/playbooks/`.
3. Before saying a task is done, read `unslop/SKILL.md` and apply it to every word you wrote.

What this copy leaves out: poteto-mode's `scripts/` (a Bun PR watcher) and `references/bugbot-triage.md` (Cursor's Bugbot), and the principle skills it names (`principle-*`, `architect`, `swarm` and others). Those come with the plugin. Without them, say which principle you used and that its skill was not loaded.

How the work runs: poteto-mode plans and holds the bar, and copies of pstack's own agent (`pstack:poteto-agent`, or a `general-purpose` agent told to read `poteto-mode/worker.md` first when the plugin isn't loaded) do the pieces in parallel. My 3 guards in this repo's `CLAUDE.md` (draft PRs, a fresh reviewer for code that saves, loads, deletes or signs in, asking me before files that aren't mine) override pstack's own rules.
