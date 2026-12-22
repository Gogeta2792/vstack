---
name: new-article
description: "Create and index an atomic wiki stub for a named concept, person or topic after checking for existing or conflicting pages."
---

# Add an article

Read AGENTS.md and wiki/index.md. Normalize the supplied title to a nonempty
lowercase-with-hyphens.md filename. Search paths, titles, aliases and
wikilinks for matches. Return the canonical link if present. Clarify genuine
ambiguity. Check overlapping claims for conflicts before writing.

Choose wiki/people/ for individuals, wiki/concepts/ for discrete ideas or
methods and wiki/topics/ for broader subjects. Use the local date, a quoted
title, meaningful tags and quoted raw source paths only when supplied.
Start from this shape, replacing example values.

```md
---
title: "Example concept"
tags: [concept]
created: 2030-04-01
sources: []
---

# Example concept

## Overview

Awaiting a source.

## Related

[[wiki/index]]
```

Use sourced facts only. Preserve competing claims with dated citations in
`> **Conflict:**` blocks. Link relevant existing pages reciprocally.
Add a single [[wikilink]] and description under the matching index heading.
Verify resolution and return the new path and any gaps. Never write raw/.
