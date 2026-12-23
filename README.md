# vstack

A portable personal work and knowledge system for Claude Code and Agent Skills.
Keep commitments in Markdown project trackers. Plan from them each morning,
capture evidence while the work is fresh, and reuse it for reviews. The same
workspace doubles as an Obsidian vault. You can search it with ordinary text tools.

## Three-step quickstart

Use Python 3.9+ with `python` on PATH, Git and an Agent Skills client. The
Python scripts use only the standard library. The board has no external assets.
Claude Code runs the slash commands and hooks. Obsidian and Dataview are optional.

1. Clone this repository and enter it with `git clone <repository-url> vstack`
   and `cd vstack`. A local path also works as the repository URL.
2. Install the 11 personal skills. Run `.\install.ps1` in Windows PowerShell
   or `sh install.sh` in Git Bash, macOS or Linux.
3. Run `python bootstrap.py "../my-work"` or `/vstack-init ../my-work`.
   Open the resulting directory in Claude Code, review the workspace settings,
   then run `/today`. Open HOME.md in Obsidian with Dataview enabled for dashboards.

Keep the distribution and private workspace separate. If your system supplies
only `python3`, make Python 3 available as `python` to Claude Code too.
Use `--git-init` to initialize a local workspace repository. Bootstrap skips
existing files, including settings. Merge the hook manually if settings already
exist. `--force` replaces matching starters, including the miscellaneous project.
Back up edits first. It leaves unrelated files alone.

### Installation choices

Installers default to `~/.claude/skills/`. For an alternate skills directory use
`.\install.ps1 -TargetDir "D:\skills"` or `sh install.sh --target "$HOME/my skills"`.
Repeat to upgrade. Use `-Uninstall` or `--uninstall` with the same target to
remove vstack-owned skill directories, including edits within them. The installer
refuses to take over unrelated skills. It bundles the starter under vstack-init.
You can also copy each directory in `skills/` yourself and keep the clone
available for bootstrap.

For [Claude Code plugin installation](https://code.claude.com/docs/en/plugins/overview)
skip the personal installer. In Claude Code run the following with the absolute
path to the clone, then reload plugins.

```text
/plugin marketplace add /absolute/path/to/vstack
/plugin install vstack@vstack-local
/reload-plugins
/vstack:vstack-init ../my-work
```

Use `/vstack:today`, `/vstack:log` and the same prefix for the other skills.
The plugin loads [hooks](https://code.claude.com/docs/en/hooks) from
`hooks/hooks.json`. Bootstrap also configures the workspace hook so copied
skills have the same guard. Scope the plugin to the project if you don't
want it active elsewhere.

## Daily loop

| When | Command | Result |
| --- | --- | --- |
| Morning | `/today` | Active tasks ranked by importance and urgency, overdue follow-ups, carry-over and a live board |
| New request | `/today update add draft release notes to Miscellaneous` | Preview tracker edit, then synchronize the daily note |
| Milestone | `/log` followed by the outcome and evidence | Dated stage, current status, updated dependencies and archive rotation |
| Close | `/today review` | Done IDs, unplanned work and tomorrow's first move. A mismatch triggers full reconciliation |
| Before a 1-1 | `/brag last 14 days` or `/brag 2026-04-01..2026-06-30` | Cited achievements, linked knowledge and unlogged ticks |

Start with `/new-project` for a named workstream, or use Miscellaneous for
small tasks. `/resume-project` returns a focused brief. `/status-project`
reports deadlines, stale trackers, source coverage and backlog across the vault.
`/today review full` explicitly requests the quadrant breakdown.

## How the files work

- **Projects.** Each project has a README with status and deadline, a live
  tracker and a searchable archive. Keep stable task IDs even when wording or
  priority changes. See [AGENTS.md](templates/AGENTS.md) for fields and
  [the today skill](skills/today/SKILL.md) for the exact daily grammar.
- **Evidence.** `/log` calls `python tools/tracker.py "projects/Example/Example_Progress.md"`
  with the real path. It moves oldest whole stages byte for byte until at
  most six remain and the file fits 450 lines, where possible. It creates
  index rows and writes the archive first. If interrupted, verify duplicates
  by stage ID before retrying. Append corrections with dates. Search by
  stage heading rather than loading an entire archive.
- **Knowledge.** Add original files manually to `raw/`. `/summarize` previews
  a source. `/ingest` compiles cited pages under `wiki/`. `/new-article`
  creates a stub. `/lint` audits links and claims, with `--fix` limited to
  safe metadata and link repairs. Publish derived artifacts under `outputs/`.
  Use `journal/1on1-manager/` for meetings and follow-up IDs.
- **Guard.** `tools/guard_raw_hook.py` rejects Edit, Write and NotebookEdit
  targeting workspace-root raw, including new files, with exit code 2.
  Other tools, shell commands and external editors are outside its scope.
  Bootstrap also installs a local Git pre-commit check with `--git-init`
  or in an existing Git workspace. It allows new sources and rejects staged
  edits and deletions under `raw/` across clients, including Codex. Rerun
  bootstrap after cloning. For custom hook paths or existing hooks, merge
  the check from `RAW_CHECK` in `bootstrap.py` into the active pre-commit hook.
  Agents must leave raw untouched. Keep independent backups of originals.

## Local board

From the bootstrapped workspace run `python tools/today_board.py --open`.
It serves `http://127.0.0.1:8765/`. Use `--port 0` to choose an available
port and Ctrl+C to stop. Run `/today` to create the first plan.

Drag notes between quadrants or into Optional. Drag an unplanned note into
a lane to include it. Use the arrow menu for keyboard moves. Save layout
updates the daily note, counts, Top 3 and change log. Tracker edits stay in
the skills. Polling runs every two seconds. If files change during a drag,
reset to reload or apply your layout to current text. Even a forced save
cannot silently drop new tasks. Left and right arrows step between recorded
plans. Press T for today. Filter by tracker or text without changing the
layout. Waiting notes marked “Not in plan” are read-only. Past dates are read-only.

## Tests

From the distribution root run the following command. Tests use temporary
directories, available installer shells and an ephemeral loopback port.

```sh
python -m unittest discover -s tools -p "test_*.py" -v
```

The [MIT license](LICENSE) applies to the distribution.
