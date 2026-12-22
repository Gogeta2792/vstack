---
name: new-project
description: "Set up a project or nested workstream from the workspace template with goal, contacts, deadline, work path and first stage."
---

# Start a project

Read AGENTS.md and projects/_template/. Use the supplied name and parent
path. Derive a globally unique lowercase hyphenated slug, a Title_Case stem
and a short alias. Search nested READMEs, tracker stems and wiki names for
collisions. Reuse an existing match only when explicitly requested, otherwise
disambiguate with the parent or a numeric suffix. Never overwrite a project.

Gather goal, deadline, contacts and work path from the request and context.
Ask once for only missing values. Accept "none" or "unknown" as null or [].
Copy the three starter files into projects/<slug>/ or the named parent.
Rename TRACKER to the stem. Fill TITLE, TRACKER, YYYY-MM-DD, GOAL, PEOPLE,
WORK_PATH, DEADLINE and CONTACTS. Quote YAML strings safely and use a list
for contacts. Check no braces remain. Set active status and valid tracker link.

Add a concrete first Do with stable ID when supported. Set Current Status and
Last updated to Stage A.1. Append `### Stage A.1 — YYYY-MM-DD — Project started`
under Progress log with goal, setup evidence and Next. Link relevant existing
wiki articles in README. Add the project's README, goal and tracker links to
the AGENTS.md table, escaping pipes. Verify all three files and report the
first move and unresolved metadata.
