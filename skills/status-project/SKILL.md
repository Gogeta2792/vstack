---
name: status-project
description: "Audit project health, overdue and stale trackers, wiki coverage and unprocessed raw sources in a read-only workspace dashboard."
---

# Workspace dashboard

Stay read-only. Walk projects recursively excluding _template and archives.
Resolve status and deadline separately from nearest README frontmatter.
For each tracker count lines and extract header Last updated and the first
open Do in ▶ Next Steps. Show a table with project link, status, deadline,
last update, top step and flags for overdue active work, age >14 days,
missing dates and >450 lines. Order active, paused, done and then by deadline.

Count files by raw, wiki and outputs branch excluding .gitkeep and the wiki
index. Parse article sources as workspace-relative paths. Report coverage as
distinct existing raw files cited / total raw files (N/A when empty). List
uncited raw paths, missing references, wiki pages absent from the index and
five most recently modified articles with dates. Distinguish a citation from
verified ingestion. End with up to three specific recommendations supported
by the counts, linking the affected files. Do not repair anything.
