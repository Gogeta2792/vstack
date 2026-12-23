---
name: log
description: "Record dated project progress, rotate older stages verbatim, and sync next steps to today's plan. Use when asked to log work or capture a milestone."
---

# Log a stage

1. Resolve the project or sub-project by supplied path, slug, README title,
   aliases and current work path. Prefer the deepest matching tracker. Exclude
   templates and archives. Ask only if still ambiguous. Use Miscellaneous for
   clearly unassigned work. Read AGENTS.md and target just the tracker header,
   Current Status, ▶ Next Steps and last stage heading.
2. Establish today's local date and supported outcome. Use supplied facts,
   changed paths, tests, decisions and metrics. Separate pending verification.
   Never paste an agent prompt. Increment the numeric suffix of the latest
   `Stage X.nn` preserving padding. Start A.1 if new. If rotation emptied the
   log, use the status or last Archive Index row. Start a new letter only for
   a stated phase change.
3. Append under the final `## Progress log` in chronological order. Keep this
   exact heading shape for search and rotation. Use deeper headings for details.

```md
### Stage A.2 — 2030-04-01 — Validated import

Outcome — Imported the sample dataset.
Evidence — 18 records matched the signed manifest in reports/import.md.
Next — Compare the full dataset. [id:: demo-compare-records]
```

4. Update **Last updated:** with date, stage and one-line summary. Keep only
   the immediately preceding summary as **Previously:**. Refresh Current Status
   with stage, outcome and blockers. In ▶ Next Steps retain today's ticks with
   `[done:: YYYY-MM-DD]`. Before pruning earlier dated ticks, evaluate triggers
   across active projects. Keep undated ticks pending reconciliation. Assign
   stable IDs per AGENTS.md, keep children and preserve IDs on all moves.
5. Across active trackers, immediately move each open item from
   `### Deferred` to `### Do` without confirmation when any `[after:: <id>]` has
   explicit closure evidence or any `[with:: <id>]` is open in `### Do`. Remove
   only satisfied trigger tags. Preserve IDs, children and other fields. Add
   new Do IDs to the open set and repeat until no more items move. Never infer
   closure from absence. Report moves in chat as "Auto-promoted from Deferred: ..."
   with task IDs and firing dependencies. Leave date-only previews to `/today plan`.
6. Run `python tools/tracker.py "projects/<slug>/<Title_Case>_Progress.md"`.
   It rotates oldest whole stages verbatim when over six or 450 lines and
   adds Archive Index rows. Check reported stages, counts and targeted anchors.
   On failure leave evidence intact, report the cause and verify before retry.
   Never rewrite archived history. Append dated `> **Correction (YYYY-MM-DD):**`
   notes linked to the original ID. Never load archives wholesale.
7. If today's daily exists, mirror ticks, additions, promotions and blocks by
   ID using the today skill's grammar and classifications. Keep existing
   ticks, reasons where valid and other projects' ordering. Update counts and
   Top 3 and append a timed change before any End of day. Return stage,
   evidence, next move and archived IDs.
