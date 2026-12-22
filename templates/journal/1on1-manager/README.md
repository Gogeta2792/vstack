# Manager 1-1s

Copy the template to YYYY-MM-DD.md and fill in the meeting details.

```dataview
TABLE date, headline, status, next-meeting, projects, action-ids
FROM "journal/1on1-manager"
WHERE file.name != "README" AND !startswith(file.name, "_")
SORT date DESC
```
