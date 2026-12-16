---
name: pstack
description: Lauren Tan's official pstack, all of it, for sessions where the pstack@cursor-plugins plugin did not load. Use before a non-trivial code change, bug fix or refactor in HeyBelfy, and before calling a task done.
---

# The official pstack copy

Everything in this folder except this file is Lauren Tan's official pstack for Claude Code, unchanged. It's the whole `harness/pstack/claude-code` folder of `cursor/plugins` at commit `ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108`, version 0.15.51, in the same layout. Her MIT license is in `LICENSE`. At the repo root, `docs/tests/pstack_upstream.sha256` holds the fingerprint of every file, and a check fails if one changes. The 5 scripts she marks executable are stored as plain files, so run them with `bash` or `bun`.

Use the official plugin first. If `/pstack:poteto-mode` works, use it. If the plugin is installed but this session didn't load it, read the plugin's own folder, `~/.claude/plugins/cache/cursor-plugins/pstack/<version>/`, not this copy. The start-up message names it. Use this copy only when the plugin can't be installed at all. It is frozen at `ddb8f8d`, and the plugin updates itself, so the plugin may be newer. With this copy:

1. Read `docs/harness/claude-code.md` once. It maps pstack's Cursor names to Claude Code. In this copy, `<pstack>` means this folder.
2. Before your first reply, read `skills/poteto-mode/SKILL.md` and follow it. Its playbooks, principle skills and other skills sit next to it under `skills/`, where its links expect them.
3. Before saying a task is done, read `skills/unslop/SKILL.md` and apply it to every word you wrote.

How the work runs. poteto-mode plans the work and checks it, and copies of pstack's own agent do the pieces in parallel. That agent is `pstack:poteto-agent`, defined in `agents/poteto-agent.md`. When the plugin isn't loaded, use a `general-purpose` agent told to read the worker.md the start-up message names first. My 3 guards in this repo's `CLAUDE.md` and my writing style override pstack's own rules, worker.md's PR format included. The guards are draft PRs, a fresh reviewer for code that saves, loads, deletes or signs in, and asking me before files that aren't mine. My writing style means commits, PR titles, PR notes and comments that are friendly, casual, non-technical, super simple and short.
