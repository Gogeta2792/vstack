---
name: vstack-init
description: "Scaffold or repair a portable vstack workspace from the bundled starters. Use when setting up a new machine or vault."
---

# Initialize a workspace

Use the supplied destination, or ask for a path if missing. Resolve it from
the user's original directory. Locate the first available bootstrap script:

1. `${CLAUDE_SKILL_DIR}/bundle/bootstrap.py` when the variable is set.
2. `bundle/bootstrap.py` relative to the directory containing this `SKILL.md`,
   including on Codex when `CLAUDE_SKILL_DIR` is unset.
3. `${CLAUDE_PLUGIN_ROOT}/bootstrap.py` for the plugin, or `../../bootstrap.py` from this skill in a checkout.
4. For manual skills-only copies, check the current clone or ask for the clone path.

Run `python "<script>" "<absolute destination>"` with paths quoted. Add
`--git-init` only when requested. By default skip existing files. Only pass
`--force` for an explicit request to replace starter files, including settings
and the miscellaneous tracker. Check for existing customizations first.
Verify HOME.md, AGENTS.md, the raw guard in .claude/settings.json, the
miscellaneous tracker and tools. In Git workspaces verify the raw/ pre-commit
check and report any manual hook setup needed. Report the path and suggest opening it in
Claude Code and Obsidian, enabling Dataview and running `/today`.
