# Home

## Projects

```dataview
TABLE WITHOUT ID file.link AS Project, status, deadline, contacts, tracker
FROM "projects"
WHERE file.name = "README" AND !contains(file.path, "_template")
SORT choice(status = "active", 0, choice(status = "paused", 1, 2)) ASC, deadline ASC
```

## Recent journal

```dataview
LIST FROM "journal"
WHERE date AND !startswith(file.name, "_")
SORT date DESC
LIMIT 5
```

## Do

```dataview
TASK FROM "projects"
WHERE endswith(file.name, "_Progress") AND !contains(file.path, "_template") AND !contains(lower(file.path), "archive")
AND !completed AND meta(section).subpath = "Do"
GROUP BY file.link
```

## Waiting on

```dataview
TASK FROM "projects"
WHERE endswith(file.name, "_Progress") AND !contains(file.path, "_template") AND !contains(lower(file.path), "archive")
AND !completed AND meta(section).subpath = "Waiting on"
GROUP BY file.link
```

## Optional

```dataview
TASK FROM "projects"
WHERE endswith(file.name, "_Progress") AND !contains(file.path, "_template") AND !contains(lower(file.path), "archive")
AND !completed AND meta(section).subpath = "Optional"
GROUP BY file.link
```

## Recent plans

```dataview
LIST FROM "outputs/daily"
WHERE endswith(file.name, "_today")
SORT file.name DESC
LIMIT 5
```

## Recently modified trackers

```dataview
TABLE file.mtime AS Updated FROM "projects"
WHERE endswith(file.name, "_Progress") AND !contains(file.path, "_template") AND !contains(lower(file.path), "archive")
SORT file.mtime DESC
LIMIT 5
```

## Commands

| Intent | Command |
| --- | --- |
| Plan, change, close | `/today` · `/today update <change>` · `/today review [full]` |
| Capture evidence | `/log` · `/brag Q2` |
| Manage work | `/new-project` · `/resume-project` · `/status-project` |
| Grow the wiki | `/summarize` · `/ingest` · `/new-article` · `/lint` |
| Scaffold | `/vstack-init <path>` |
