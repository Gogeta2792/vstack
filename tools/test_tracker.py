from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import tracker


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"Work_Progress.md"
        self.old = self.path.with_name("Work_Progress_archive.md")
        self.index = (Path(__file__).resolve().parents[1] /
                      "templates/projects/_template/TRACKER_Progress_archive.md").read_bytes()
        self.old.write_bytes(self.index)
        self.prefix = b"# Progress\r\n## Progress log\r\n"
        self.blocks = [f"### Stage A.{i} — 2030-03-01 — Check café {i}\r\n\r\n  Proof  \r\nNext\r\n".encode()
                       for i in range(1, 10)]

    def test_rotate_and_repeat(self):
        self.path.write_bytes(self.prefix + b"".join(self.blocks))
        self.assertEqual(tracker.rotate(self.path), ["A.1", "A.2", "A.3"])
        self.assertEqual(self.path.read_bytes(), self.prefix + b"".join(self.blocks[3:]))
        old = self.old.read_bytes()
        self.assertTrue(old.endswith(b"".join(self.blocks[:3])))
        self.assertIn(b"| A.2 |", old)
        self.assertIn(b"[[#Stage A.1 ", old)
        self.assertEqual(tracker.rotate(self.path), [])
        self.assertEqual(old, self.old.read_bytes())

    def test_line_limit(self):
        first = self.blocks[0] + b"proof\n"*445
        self.path.write_bytes(self.prefix + first + self.blocks[1])
        subprocess.run([sys.executable, tracker.__file__, self.path], check=True, capture_output=True)
        self.assertTrue(self.old.read_bytes().endswith(first))
        self.assertEqual(self.path.read_bytes(), self.prefix + self.blocks[1])

    def test_at_limit(self):
        self.path.write_bytes(self.prefix + b"".join(self.blocks[:6]) + b"x\n"*424)
        self.assertEqual(len(self.path.read_bytes().splitlines()), 450)
        self.assertEqual(tracker.rotate(self.path), [])

    def test_fenced_example_is_not_a_stage(self):
        self.path.write_bytes(self.prefix + b"~~~md\n" + b"".join(self.blocks) + b"~~~\n")
        self.assertEqual(tracker.rotate(self.path), [])

    def test_fail_without_loss(self):
        for extra in (b"## Unexpected section\n", self.blocks[0], b"~~~\n"):
            data = self.prefix + b"".join(self.blocks) + extra
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                tracker.rotate(self.path)
            self.assertEqual(self.path.read_bytes(), data)
            self.assertEqual(self.old.read_bytes(), self.index)

    def test_existing_archive_or_damaged_index(self):
        for data in (b"broken", self.index + self.blocks[0]):
            self.old.write_bytes(data)
            self.path.write_bytes(self.prefix + b"".join(self.blocks))
            with self.assertRaises(ValueError):
                tracker.rotate(self.path)
            self.assertEqual(self.old.read_bytes(), data)
