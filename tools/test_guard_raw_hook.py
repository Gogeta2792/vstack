import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import guard_raw_hook as guard


@patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": ""})
class GuardTests(unittest.TestCase):
    def event(self, path, tool="Write", cwd="/work/vault"):
        key = "notebook_path" if tool == "NotebookEdit" else "file_path"
        return dict(cwd=cwd, tool_name=tool, tool_input={key: path})

    def test_root_and_descendants(self):
        for tool in ("Edit", "Write", "NotebookEdit"):
            for file in ("raw", "RAW/", "raw/a.md", "./raw/a", "x/../raw/é",
                         r"raw\notes\a", "/work/Vault/rAw/notes/file"):
                with self.subTest(tool=tool, file=file):
                    self.assertTrue(guard.blocked(self.event(file, tool)))

    def test_windows_absolute(self):
        for file in (r"C:\VAULT\RAW\source", r"c:/Vault/raw", r".\raw\file",
                     r"\\?\C:\vault\raw\file", r"C:\vault\raw.\file"):
            self.assertTrue(guard.blocked(self.event(file, cwd="C:/vault")), file)
        self.assertFalse(guard.blocked(self.event("D:/vault/raw", cwd="C:/vault")))

    def test_unrelated_paths_and_tools(self):
        for file in ("", "raw_notes/", "projects/x/raw/a", "../raw/a",
                     "raw/../wiki/doc", "/work/vault2/raw/a", ".raw"):
            self.assertFalse(guard.blocked(self.event(file)), file)
        self.assertFalse(guard.blocked(self.event("raw/x", "Read")))
        self.assertFalse(guard.blocked({}))

    def test_project_root_when_in_subdirectory(self):
        with patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": "/work/vault"}):
            self.assertTrue(guard.blocked(self.event("../../raw/x", cwd="/work/vault/projects/x")))
            self.assertFalse(guard.blocked(self.event("raw/x", cwd="/work/vault/projects/x")))

    def test_link_into_raw(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "raw").mkdir()
            try:
                (root / "alias").symlink_to(root / "raw", target_is_directory=True)
            except OSError:
                # Windows often requires developer mode for symlinks.
                with patch("guard_raw_hook.os.path.realpath", side_effect=[d, str(root/"raw/x")]):
                    self.assertTrue(guard.blocked(self.event("alias/x", cwd=d)))
            else:
                self.assertTrue(guard.blocked(self.event("alias/x", cwd=d)))

    def test_cli(self):
        for payload, expected in [(b"invalid", 0), (b"{}", 0),
                                  (json.dumps(self.event("raw/x")).encode(), 2)]:
            proc = subprocess.run([sys.executable, guard.__file__], input=payload, capture_output=True)
            self.assertEqual(proc.returncode, expected)
            self.assertEqual(bool(proc.stderr), bool(expected))
