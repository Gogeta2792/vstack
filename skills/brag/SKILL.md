---
name: brag
description: "Prepare a grounded 1-1 or performance review from dated stages, daily reviews and new wiki articles over a requested date range."
---

# Build an evidence brief

Resolve an inclusive local range. Default to today and the preceding 13 days.
Support `last N days`, `YYYY-MM`, `YYYY-MM-DD..YYYY-MM-DD`, `Q1` through
`Q4` with optional year (calendar quarters, current year by default).
Print bounds. Clarify reversed or ambiguous dates.

- Search `projects/` excluding _template for dated `^### Stage ` headings
  in both *_Progress.md and *_Progress_archive.md. Use grep with line
  numbers or a streaming Python filter. Select dates in range, extract each
  hit only up to the next stage and look up matching correction notes.
  Never open whole archives. Deduplicate on tracker path plus stage ID.
- In matching daily files extract `## End of day` blocks up to the next
  level-two heading, including auto-stamps attributed to the plan date.
  Collect ticks with dates and IDs. Cross-check against logged stages.
- Filter wiki articles by frontmatter created, excluding the index. Link
  each new article to its cited source or label it an unsourced stub.

Return **Highlights**, **By Project**, **Knowledge Compounded**, and
**Unlogged daily ticks**. Cite dated file links, Stage IDs and exact
metrics for each achievement. Separate output from evidenced impact,
personal work from team work and open blockers from wins. Do not infer
credit, savings or results. Show gaps and empty sections honestly.
Return in chat unless asked to save under outputs/reports/.
