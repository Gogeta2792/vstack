from datetime import date, timedelta
from http.client import HTTPConnection
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

import today_board as board

TODAY = str(date.today())
PAST = str(date.today() - timedelta(days=3))
DAILY = """## Today — {day} (Monday)

**Top 3:** Prepare release notes

| Quadrant | Count |
| --- | --- |
| Q1 Do first | 1 |
| Q2 Schedule | 1 |
| Q3 Delegate/batch | 1 |
| Q4 Drop/defer | 1 |

**Optional:** 1 (outside the matrix)

### Q1 Do first
- [ ] Prepare release notes ([[Orbit_Progress]] · A.1) [id:: orbit-write-notes] [reason:: customer launch]
  Include the changelog.
  - [ ] Check dates

### Q2 Schedule
- [ ] Map onboarding flow ([[Studio_Progress]] · B.4) [id:: studio-map-flow] [reason:: this week: user research]

### Q3 Delegate / batch
- [x] Share the test report ([[Orbit_Progress]] · A.1) [id:: orbit-send-report]

### Q4 Drop / defer
- [ ] Sort old mockups ([[Studio_Progress]] · B.4) [id:: studio-sort-mockups]

### Optional
- [ ] Try the new palette ([[Studio_Progress]] · B.4) [id:: studio-test-colors]

### Blockers to follow up
- [ ] Confirm scope ([[Orbit_Progress]] · A.1) [id:: orbit-w-confirm-scope] [waiting:: Sam]

### Waiting, no action yet
- [ ] Collect feedback ([[Studio_Progress]] · B.4) [id:: studio-w-get-comments] [waiting:: Ana]

### Parked
- Research

### Carry-over
- Check priorities

## Changes during the day
- Earlier entry

## End of day - 17:30
Review unchanged.
"""
TRACKER = """## ▶ Next Steps
### Do
- [x] Share report [id:: orbit-send-report]
- [ ] Prepare notes [id:: orbit-write-notes]
- [ ] Check analytics [id:: orbit-check-stats] [imp:: high]
  Keep this line.
### Optional
- [ ] Explore icons [id:: orbit-try-icons]
### Waiting on
- [ ] Ask Sam [id:: orbit-w-confirm-scope]
### Deferred
- [ ] Hold [id:: orbit-hold-off]
## Progress log
### Stage A.1 — 2026-01-01 — Kickoff
"""


def fixture(root):
    folder = root / "outputs/daily"
    folder.mkdir(parents=True)
    for day in (TODAY, PAST):
        (folder/f"{day}_today.md").write_bytes(DAILY.format(day=day).encode())
    project = root/"projects/orbit"
    (project/"app").mkdir(parents=True)
    (project/"README.md").write_bytes(b"---\nstatus: active\ndeadline: 2030-12-31\n---\n")
    tracker = project/"app/Orbit_Progress.md"
    tracker.write_bytes(TRACKER.encode())
    return folder/f"{TODAY}_today.md", tracker


def moves(state):
    return {k: list(state["columns"][k]) for k in board.MOVABLE}


class BoardTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.daily, self.tracker = fixture(self.root)
        self.data = board.state(self.root)
        self.layout = moves(self.data)

    def save(self, **options):
        return board.state(self.root, TODAY, dict(version=self.data["version"],
                                                  layout=self.layout, **options))

    def test_model(self):
        self.assertEqual(self.data["dates"], [PAST, TODAY])
        self.assertFalse(self.data["readonly"])
        self.assertEqual(self.data["columns"]["Unplanned"], ["orbit-check-stats", "orbit-try-icons"])
        self.assertEqual(self.data["columns"]["Blockers"], ["orbit-w-confirm-scope"])
        self.assertEqual(self.data["columns"]["Waiting"], ["studio-w-get-comments"])
        self.assertTrue(self.data["cards"]["orbit-send-report"]["trackerDone"])
        self.assertEqual(self.data["cards"]["orbit-check-stats"]["deadline"], "2030-12-31")
        self.assertEqual(self.data["cards"]["orbit-write-notes"]["text"], "Prepare release notes")
        self.assertEqual(self.data["cards"]["studio-map-flow"]["fields"]["reason"], "this week: user research")

    def test_active_only(self):
        projects = self.root/"projects"
        for folder in ("_template", "archives", "paused", "done"):
            loc = projects/folder
            loc.mkdir()
            (loc/"README.md").write_bytes(f"---\nstatus: {folder if folder in ('paused','done') else 'active'}\n---\n".encode())
            (loc/"Test_Progress.md").write_bytes(TRACKER.encode())
        self.assertEqual(board.state(self.root), self.data)
        (self.tracker.parent/"README.md").write_bytes(b"---\r\nstatus: 'paused'\r\n---\r\n")
        self.assertFalse(board.state(self.root)["columns"]["Unplanned"])

    def test_poll_detects_tracker_and_daily_edits(self):
        self.tracker.write_bytes(TRACKER.replace("[ ] Prepare", "[x] Prepare").encode())
        current = board.state(self.root)
        self.assertNotEqual(current["version"], self.data["version"])
        self.assertTrue(current["cards"]["orbit-write-notes"]["trackerDone"])
        self.daily.write_bytes(self.daily.read_bytes() + b"new line")
        self.assertNotEqual(current["version"], board.state(self.root)["version"])

    def test_round_trip_both_newlines(self):
        for nl in ("\n", "\r\n"):
            with self.subTest(nl=nl):
                original = DAILY.format(day=TODAY).replace("\n", nl)
                self.daily.write_bytes(original.encode("utf-8-sig"))
                self.data = board.state(self.root)
                self.layout = moves(self.data)
                self.layout["Optional"].append(self.layout["Q1"].pop())
                result = self.save()
                data = self.daily.read_bytes()
                self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
                text = data.decode("utf-8-sig")
                self.assertNotIn("\n" if nl == "\r\n" else "\r", text.replace(nl, ""))
                self.assertIn("**Top 3:** Map onboarding flow · Sort old mockups", text)
                self.assertIn("**Optional:** 2 (outside the matrix)", text)
                self.assertIn("| Q1 Do first | 0 |", text)
                self.assertIn("orbit-write-notes (Q1 → Optional)", text)
                self.assertIn("Include the changelog."+nl+"  - [ ] Check dates", text)
                self.assertIn(original[original.index("### Blockers"):original.index("## End")], text)
                self.assertTrue(text.endswith(original[original.index("## End"):]))
                self.assertEqual(self.layout, moves(result))
                self.assertEqual(self.tracker.read_bytes(), TRACKER.encode())

    def test_frontmatter_bytes_survive_save(self):
        header = f"""---
title: "Today {TODAY}"
tags: [daily, eisenhower]
created: {TODAY}
sources: []
---
"""
        for nl in ("\n", "\r\n"):
            for encoding in ("utf-8", "utf-8-sig"):
                with self.subTest(nl=nl, encoding=encoding):
                    prefix = header.replace("\n", nl).encode(encoding)
                    body = DAILY.format(day=TODAY).replace("\n", nl).encode()
                    self.daily.write_bytes(prefix + body)
                    self.data = board.state(self.root)
                    self.layout = moves(self.data)
                    self.layout["Q1"].extend(self.layout["Q4"])
                    self.layout["Q4"].clear()
                    self.assertEqual(moves(self.save()), self.layout)
                    self.assertTrue(self.daily.read_bytes().startswith(prefix + b"## Today"))

    def test_missing_optional(self):
        text = DAILY.format(day=TODAY)
        text = text[:text.index("### Optional")] + text[text.index("### Blockers"):]
        self.daily.write_bytes(text.encode())
        self.data = board.state(self.root)
        self.layout = moves(self.data)
        self.layout["Optional"].append(self.layout["Q4"].pop())
        self.assertEqual(moves(self.save()), self.layout)
        saved = self.daily.read_text(encoding="utf8")
        self.assertIn("### Optional\n- [ ] Sort old mockups", saved)
        self.assertIn("[id:: studio-sort-mockups]\n\n### Blockers to follow up", saved)

    def test_unplanned_waiting_is_read_only(self):
        extra = "- [ ] Ask Lee [id:: ask-lee]\n- [x] Ask Pat [id:: ask-pat]\n"
        self.tracker.write_bytes(TRACKER.replace("### Deferred", extra + "### Deferred").encode())
        self.data = board.state(self.root)
        self.assertEqual(self.data["columns"]["Waiting"], ["studio-w-get-comments", "ask-lee"])
        self.assertTrue(self.data["cards"]["ask-lee"]["notInPlan"])
        self.layout["Q1"].append("ask-lee")
        with self.assertRaises(ValueError):
            self.save()
        self.layout["Q1"].pop()
        self.layout["Q1"].append(self.layout["Q4"].pop())
        self.save()
        self.assertNotIn(b"ask-lee", self.daily.read_bytes())

    def test_classic_table(self):
        lines = ["| Q1 Do first: 11 | Q2 Schedule: 22 |\r\n",
                 "| Q3 Delegate: 33 | Q4 Drop: 44 |\r\n"]
        board.summary(lines, dict(Q1=0, Q2=2, Q3=10, Q4=4), [])
        self.assertEqual(lines, ["| Q1 Do first: 0 | Q2 Schedule: 2 |\r\n",
                                 "| Q3 Delegate: 10 | Q4 Drop: 4 |\r\n"])

    def test_promote_and_reorder(self):
        self.layout["Q1"].insert(0, "orbit-check-stats")
        result = self.save()
        text = self.daily.read_text(encoding="utf8")
        self.assertIn("Check analytics ([[Orbit_Progress]] · A.1) [id:: orbit-check-stats] [imp:: high]", text)
        self.assertIn("  Keep this line.", text)
        self.assertEqual(result["columns"]["Unplanned"], ["orbit-try-icons"])
        self.data = result
        self.layout["Q1"].reverse()
        self.assertEqual(moves(self.save()), self.layout)
        self.assertIn("Reordered", self.daily.read_text(encoding="utf8"))

    def test_noop_exact(self):
        original = self.daily.read_bytes()
        self.save()
        self.assertEqual(original, self.daily.read_bytes())

    def test_schedule_labels_and_children(self):
        self.layout["Q2"].insert(0, self.layout["Q1"].pop())
        result = self.save()
        self.assertEqual(result["cards"]["orbit-write-notes"]["fields"]["reason"],
                         "this week: customer launch")
        self.assertIn("Include the changelog.", result["cards"]["orbit-write-notes"]["notes"])
        self.assertEqual(board.schedule_reason("[reason:: this week: prepare]", "Q2", 10),
                         "[reason:: backlog: prepare]")
        self.assertEqual(board.schedule_reason("[reason:: backlog: prepare]", "Q1", 0),
                         "[reason:: prepare]")

    def test_disappearing_unplanned_task_needs_explicit_completion(self):
        self.assertNotIn("orbit-check-stats", self.data["completed"])
        self.tracker.write_bytes(TRACKER.replace("[ ] Check", "[x] Check").encode())
        result = board.state(self.root)
        self.assertNotIn("orbit-check-stats", result["cards"])
        self.assertIn("orbit-check-stats", result["completed"])
        self.tracker.write_bytes(b"### Do\n")
        result = board.state(self.root)
        self.assertNotIn("orbit-check-stats", result["cards"])
        self.assertNotIn("orbit-check-stats", result["completed"])

    def test_stale_and_force_preserves_new_words(self):
        self.daily.write_bytes(self.daily.read_bytes().replace(b"Map onboarding", b"Review signup"))
        self.layout["Q1"].extend(self.layout.pop("Q2"))
        self.layout["Q2"] = []
        with self.assertRaises(board.Conflict):
            self.save()
        self.save(force=True)
        self.assertIn(b"Review signup flow", self.daily.read_bytes())

    def test_force_cannot_drop_external_addition(self):
        original = self.daily.read_bytes().replace(b"### Q1 Do first", b"### Q1 Do first\n- [ ] New [id:: new-add-task]")
        self.daily.write_bytes(original)
        with self.assertRaises(board.Conflict):
            self.save(force=True)
        self.assertEqual(self.daily.read_bytes(), original)

    def test_duplicate_unknown_missing_and_nonmovable(self):
        original = self.daily.read_bytes()
        for ids in ([], ["orbit-write-notes"]*2, ["unknown"], ["orbit-w-confirm-scope"], [{}]):
            self.layout["Q1"] = ids
            with self.assertRaises(ValueError):
                self.save()
        self.assertEqual(original, self.daily.read_bytes())

    def test_malformed_plan(self):
        for replacement in (b"", b"[id:: orbit-send-report]"):
            self.daily.write_bytes(DAILY.format(day=TODAY).encode().replace(b"[id:: orbit-write-notes]", replacement))
            with self.assertRaises(ValueError):
                board.state(self.root)

    def test_horizontal_table(self):
        lines = ["| Q1 Do first | Q2 Schedule | Q3 Delegate/batch | Q4 Drop/defer |\r\n",
                 "| --- | --- | --- | --- |\r\n", "| 9 | 9 | 9 | 9 |\r\n"]
        board.summary(lines, dict(Q1=1, Q2=2, Q3=3, Q4=4), [])
        self.assertEqual(lines[-1], "| 1 | 2 | 3 | 4 |\r\n")

    def test_ignore_bad_dates_and_traversal(self):
        for day in ("2025-02-30", "abc"):
            (self.daily.parent/f"{day}_today.md").touch()
        self.assertEqual(board.state(self.root)["dates"], [PAST, TODAY])
        with self.assertRaises(ValueError):
            board.state(self.root, "../../private")


class HTTPTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.daily, self.tracker = fixture(self.root)
        self.server = board.server(self.root, 0)
        self.addCleanup(self.server.server_close)
        quiet = patch.object(board.Handler, "log_message")
        quiet.start()
        self.addCleanup(quiet.stop)
        worker = threading.Thread(target=self.server.serve_forever, args=(0.02,))
        worker.start()
        self.addCleanup(worker.join)
        self.addCleanup(self.server.shutdown)

    def request(self, path="/api/board", payload=None, **headers):
        conn = HTTPConnection(*self.server.server_address, timeout=4)
        try:
            if payload is None:
                conn.request("GET", path, headers=headers)
            else:
                headers.setdefault("Content-Type", "application/json")
                conn.request("POST", path, json.dumps(payload), headers)
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def test_host_origin(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        self.assertEqual(self.request(Host="attacker.test")[0], 403)
        self.assertEqual(self.request(Origin="null")[0], 403)
        self.assertEqual(self.request(Origin="https://example.com")[0], 403)
        self.assertEqual(self.request(Origin=f"http://127.0.0.1:{self.server.server_port}")[0], 200)
        self.assertEqual(self.request("/api/save", {}, Origin="https://example.com")[0], 403)

    def test_get(self):
        self.assertIn(b"Save layout", self.request("/")[1])
        self.assertEqual(self.request("/tools/today_board.py")[0], 404)
        self.assertEqual(self.request("/api/board?date=unknown")[0], 400)
        self.assertTrue(json.loads(self.request("/api/board?date="+PAST)[1])["readonly"])

    def test_save_replay_and_past(self):
        data = json.loads(self.request()[1])
        layout = moves(data)
        layout["Q2"].append(layout["Q4"].pop())
        post = dict(date=TODAY, version=data["version"], layout=layout)
        self.assertEqual(self.request("/api/save", post)[0], 200)
        self.assertEqual(self.request("/api/save", post)[0], 409)
        post.update(date=PAST, force=True)
        self.assertEqual(self.request("/api/save", post)[0], 403)

    def test_bad_request(self):
        self.assertEqual(self.request("/api/save", [1])[0], 400)
        self.assertEqual(self.request("/api/save", {}, **{"Content-Type": "text/plain"})[0], 400)
