---
name: resume-project
description: "Resume work on a project or sub-project with a brief from the latest status, next steps, open questions and newer journal notes."
---

# Resume

Match the argument case-insensitively against nested project slugs, README
titles, aliases, work paths and tracker stems. Normalize spaces, underscores
and hyphens. Prefer exact path and deepest contextual match. On a tie show
short paths for selection. Skip templates and archives.

Read the chosen README and only the tracker header, Current Status, ▶ Next
Steps and Open Questions. Use heading-bounded reads. Never read an archive
wholesale. Compare Last updated to journal dates, searching for project links,
aliases or action IDs. Extract only relevant newer notes. Flag contradictions.

Return a short brief with project and work path, goal and deadline, latest
stage and date, changes since, one executable next action with ID, blockers
and open decisions. Link source notes. Leave all files unchanged.
