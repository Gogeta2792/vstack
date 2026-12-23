---
name: today
description: "Build today's Eisenhower plan and live sticky board, update a task, or review the day. Use for planning, adding work to today and wrapping up."
---

# Today

Read workspace AGENTS.md. Use the local clock, Mon–Fri working days and
`outputs/daily/YYYY-MM-DD_today.md`. Default to plan. Parse `update <change>`,
`review` and `review full` first. In plugin mode use `/vstack:log` etc.
Do not ask for planning preferences. Produce a useful plan even with zero tasks.

## Plan

1. Discover `projects/**/*_Progress.md` excluding `_template` and any archive path.
   For each field walk from the tracker directory toward projects to the nearest
   README.md defining status or deadline. Default active. Skip done. Count paused
   projects under Parked with names. Read active tracker headers, Current Status
   and ▶ Next Steps only. Use section-bounded reads. Extract the current stage
   from the header or status, falling back to "current".
2. Index by stable ID across projects. Keep each top-level task and all indented
   children together. For a missing ID assign a unique project-slug plus 2–3
   short words (insert `-w-` for a new waiting item), record the proposed tracker
   repair. Resolve duplicates before linking tasks. Preserve IDs through edits.
3. Find the latest plan strictly before today. If it lacks an End of day heading,
   append `## End of day (auto-stamped YYYY-MM-DD)` using today's date. Include
   only recorded done ticks and still-open IDs. Never infer a completion. Compare
   open IDs for carry-over. Scan earlier plan headings and checkbox IDs back to
   first absence, closure or quadrant change. Flag Q1 open for 2+ days and Q2
   open for >10 consecutive plans for triage, counting today's plan once.
   Use bullet references under Carry-over, never duplicate task checkboxes.
4. Run the Deferred scan below. Show other proposed tracker diffs together
   after saving and confirm before applying those edits.
5. For each open Do determine two independent flags. Explicit inline fields
   win. `[imp:: high]` means important and `[imp:: low]` means low. Otherwise
   goal-moving work and manager asks are important. `[urgent:: yes]` means
   urgent. Also treat as urgent when due by the end of the next two working
   days, overdue, someone needs the result, or on the critical path to a project
   deadline <10 calendar days away. Record a short reason. Put both in Q1,
   important only in Q2, urgent only in Q3, neither in Q4. Rank by blocking
   impact, due date and age. Keep Optional separate even if urgent.
6. For Waiting on, use `waiting` and `since`. Put >2 elapsed working days or
   blockers of Q1/Q2 under Blockers to follow up with a specific next nudge.
   Put the rest under Waiting, no action yet. Flag unknown dates, never guess.
7. Write immediately. On repeat, reconcile by ID in place retaining manual order
   and moves when inputs are unchanged, ticks, notes, change log and reviews.
   Preserve unmatched open work as flagged carry-over pending reconciliation.
   Report Top 3, follow-ups, triage flags and the board link. Start
   `python tools/today_board.py --open` in a background terminal from the
   workspace if it is not already running for this vault. Use `--port 0` on
   collision and return the printed local URL.

## Deferred scan

Build closed IDs from checked tasks, today's updates and explicit dated
evidence. Across active trackers, immediately move each open item from
`### Deferred` to `### Do` without confirmation when any `[after:: <id>]` has
explicit closure evidence or any `[with:: <id>]` is open in `### Do`. Remove
only satisfied trigger tags. Preserve IDs, children and other fields. Add
new Do IDs to the open set and repeat until no more items move. Never infer
closure from absence. Report moves in chat as "Auto-promoted from Deferred: ..."
with task IDs and firing dependencies.

During `/today plan`, preview remaining Deferred tasks with `[due:: YYYY-MM-DD]`
in the daily file only. Put overdue tasks and those due through the end of
the next two working days in Q1, including today. Otherwise put tasks due
3–7 calendar days away in Q2. Include `due MM-DD, promoted from Deferred`
in the reason. Keep later tasks deferred. Leave each tracker line in
`### Deferred` until the user confirms moving it to `### Do`. A daily preview
cannot satisfy a `[with:: <id>]` trigger. Rescan after confirmation.

## Update

Locate by ID, then text and project. If ambiguous ask one targeted question.
Preview before/after for the requested tracker edit and confirm before writing.
Apply tracker first, date checked tasks with `[done:: YYYY-MM-DD]`, then scan
dependencies across active trackers as above. Mirror to today's file in
place (plan if absent). Keep existing `[x]` unless explicitly reopened.
Move blocked work to the right waiting lane. Refresh counts and Top 3,
append a timed ID and change under Changes during the day before any review.
Show other pending cross-project edits for confirmation if outside scope.

## Review

Compare tick states by ID across today's tasks and active trackers, including
today's done tasks absent from the daily file. Any mismatch or missing
counterpart for a tick switches to full automatically.

- Quick review takes about 60 seconds. Use existing evidence. Ask once for
  any unplanned work or missing blocker if needed. Append
  `## End of day - HH:MM` with **Done today** (IDs and evidence),
  **Unplanned work to /log**, **Top blocker / first move tomorrow**.
  Record "none recorded" where appropriate. Don't claim an unstated outcome.
- Full review also builds a quadrant table of total, done and remaining,
  reconciles every open, moved, blocked, added, missing and ticked ID in
  both directions and lists discrepancies. Preview tracker changes and
  confirm before applying. Run the autonomous dependency scan after edits.
  Honor dated evidence and explicit reopens, and flag unclear cases. Refresh the daily note and route unlogged milestones
  to `/log`. Keep review history and avoid double-counting on repeats.

## Daily format

Use the exact headings below even for empty lanes. Replace example content,
date and counts. Count all checkbox parents per lane including ticks. Top 3
is the first three unfinished matrix tasks in reading order. Keep tracker
fields including due, imp, urgent, waiting, since and done when present.
Each reason is a single line without a closing bracket in its value.
Keep Q2 flat, with no dividers or subheadings. Prefix reasons for the first
8–10 items with `this week:` and the rest with `backlog:`.

```md
---
title: "Today YYYY-MM-DD"
tags: [daily, eisenhower]
created: YYYY-MM-DD
sources: []
---

## Today — 2030-04-01 (Monday)

**Top 3:** Ship brief

| Quadrant | Count |
| --- | --- |
| Q1 Do first | 1 |
| Q2 Schedule | 0 |
| Q3 Delegate/batch | 0 |
| Q4 Drop/defer | 0 |

**Optional:** 0 (outside the matrix)

### Q1 Do first
- [ ] Ship brief ([[Launch_Progress]] · A.2) [id:: launch-ship-brief] [due:: 2030-04-01] [imp:: high] [urgent:: yes] [reason:: blocks signoff]
  Include the approved totals.

### Q2 Schedule

### Q3 Delegate / batch

### Q4 Drop / defer

### Optional

### Blockers to follow up

### Waiting, no action yet

### Parked

### Carry-over

## Changes during the day
```
