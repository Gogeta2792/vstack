---
name: lint
description: "Audit wiki metadata, links, contradictions, source health and index drift. Use --fix for bounded safe repairs."
---

# Audit the wiki

Default read-only. Inventory wiki Markdown excluding index from article
counts. Resolve [[target#heading|label]] by path, unique stem or alias.
Ignore code and examples. Report ambiguous targets separately.

- Validate YAML delimiters and title, tags list, created date and sources
  list. Flag malformed syntax for review. Check filenames, atomic size,
  ## Related and duplicate titles.
- Build inbound and outbound edges. List orphans (no inbound article links),
  missing reciprocal links, broken targets and headings. Compare every page
  with categorized wiki/index.md links in both directions.
- Resolve quoted source paths against raw/. Flag missing or potentially
  stale references (source newer than article) and uncited assertions.
  Compare overlapping claims and flag contradictions with both citations.
  Distinguish explicit Conflict blocks from unacknowledged discrepancies.

Group findings by severity with paths, lines, counts and proposed actions.
With `--fix` only insert absent `sources: []` into otherwise valid frontmatter,
add unindexed articles to unambiguous index categories and add missing
unambiguous reciprocal links under existing Related footers. Preserve other
text and line endings. Never rewrite claims, infer sources, remove links,
rename files or edit raw/. Recheck and report changes and residual issues.
