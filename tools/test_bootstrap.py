from datetime import date
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from install_skills import ROOT
from bootstrap import TOOLS


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "work space"

    def init(self, *args, script=ROOT/"bootstrap.py"):
        subprocess.run([sys.executable, script, self.root, *args],
                       cwd=self.base, capture_output=True, check=True)

    def test_fresh_layout(self):
        self.init()
        for branch, folders in {"raw": "articles papers repos images notes projects",
                                "wiki": "concepts people topics",
                                "outputs": "daily slides reports visualizations"}.items():
            for name in folders.split():
                self.assertTrue((self.root/branch/name/".gitkeep").is_file())
        for name in (".gitignore", "HOME.md", "AGENTS.md", "CLAUDE.md", "wiki/index.md",
                     "journal/1on1-manager/README.md", "journal/1on1-manager/_template.md",
                     "projects/miscellaneous/README.md",
                     "projects/miscellaneous/Miscellaneous_Progress_archive.md",
                     "projects/miscellaneous/Miscellaneous_Progress.md"):
            self.assertTrue((self.root/name).is_file(), name)
        for tool in TOOLS:
            self.assertEqual((self.root/"tools"/tool).read_bytes(), (ROOT/"tools"/tool).read_bytes())

    def test_dates(self):
        self.init()
        for path in self.root.rglob("*.md"):
            if "_template" in path.parts:
                self.assertEqual(path.read_bytes(), (ROOT/"templates"/path.relative_to(self.root)).read_bytes())
            else:
                self.assertNotIn("{{", path.read_text(encoding="utf8"))
        self.assertIn("{{YYYY-MM-DD}}", (self.root/"projects/_template/README.md").read_text(encoding="utf8"))
        self.assertIn(str(date.today()), (self.root/"wiki/index.md").read_text(encoding="utf8"))

    def test_repeat_force_and_repair(self):
        self.init()
        home = self.root/"HOME.md"
        orig = home.read_bytes()
        home.write_bytes(b"personal")
        (self.root/"AGENTS.md").unlink()
        source = self.root/"raw/papers/user.md"
        source.write_bytes(b"important")
        self.init()
        self.assertTrue((self.root/"AGENTS.md").is_file())
        self.assertEqual(home.read_bytes(), b"personal")
        self.init("--force")
        self.assertEqual(home.read_bytes(), orig)
        self.assertEqual(source.read_bytes(), b"important")

    def test_git(self):
        if shutil.which("git"):
            self.init("--git-init")
            self.assertTrue((self.root/".git").is_dir())

    @unittest.skipUnless(shutil.which("git"), "requires Git")
    def test_raw_check(self):
        self.init("--git-init")

        def git(*args, check=True):
            return subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                                   "-c", "commit.gpgsign=false", *args], cwd=self.root,
                                  capture_output=True, check=check)

        source = self.root/"raw/articles/source.md"
        source.write_bytes(b"original")
        git("add", "raw")
        git("commit", "-m", "Add original")
        source.write_bytes(b"changed")
        for action in ("edit", "delete"):
            if action == "delete":
                source.unlink()
            git("add", "-A", "raw")
            result = git("commit", "-m", action, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"tracked raw/", result.stderr)

    def test_installed_hook(self):
        self.init()
        config = json.loads((self.root/".claude/settings.json").read_bytes())
        self.assertIn("Bash(python tools/tracker.py*)", config["permissions"]["allow"])
        self.assertIn("guard_raw_hook.py", config["hooks"]["PreToolUse"][0]["hooks"][0]["command"])
        for name, code in (("raw/articles/new.md", 2), ("wiki/topics/new.md", 0)):
            event = {"tool_name": "Edit", "cwd": str(self.root), "tool_input": {"file_path": name}}
            proc = subprocess.run([sys.executable, "tools/guard_raw_hook.py"], cwd=self.root,
                                  env=dict(os.environ, CLAUDE_PROJECT_DIR=str(self.root)),
                                  input=json.dumps(event).encode(), capture_output=True)
            self.assertEqual(proc.returncode, code, proc.stderr)

    def test_manifests_and_skills(self):
        catalog = json.loads((ROOT/".claude-plugin/marketplace.json").read_bytes())
        plugin = json.loads((ROOT/".claude-plugin/plugin.json").read_bytes())
        self.assertEqual(catalog["plugins"][0]["name"], plugin["name"])
        self.assertEqual(plugin["name"], "vstack")
        self.assertIn("PreToolUse", json.loads((ROOT/"hooks/hooks.json").read_bytes())["hooks"])
        skills = list((ROOT/"skills").glob("*/SKILL.md"))
        self.assertEqual(len(skills), 11)
        for skill in skills:
            name = skill.parent.name
            text = skill.read_text(encoding="utf8")
            self.assertTrue(text.startswith(f"---\nname: {name}\ndescription: "))
            self.assertTrue(json.loads(text.splitlines()[2].split(": ", 1)[1]))

    def check_installer(self, command, flag, uninstall):
        target = self.base / "custom skills"
        other = target / "other"
        other.mkdir(parents=True)
        cmd = [*command, flag, str(target)]
        for _ in range(2):
            result = subprocess.run(cmd, cwd=self.base, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        self.assertEqual(len(list(target.glob("*/SKILL.md"))), 11)
        self.init(script=target/"vstack-init/bundle/bootstrap.py")
        self.assertTrue((self.root/"tools/today_board.py").is_file())
        subprocess.run([*cmd, uninstall], cwd=self.base, capture_output=True, check=True)
        self.assertEqual(list(target.iterdir()), [other])

    def test_install_sh(self):
        bash = Path("C:/Program Files/Git/bin/bash.exe") if os.name == "nt" else shutil.which("sh")
        if bash and Path(bash).is_file():
            self.check_installer([bash, (ROOT/"install.sh").as_posix()], "--target", "--uninstall")

    def test_install_powershell(self):
        shell = shutil.which("powershell") or shutil.which("pwsh")
        if shell:
            self.check_installer([shell, "-NoProfile", "-File", ROOT/"install.ps1"],
                                 "-TargetDir", "-Uninstall")

    def test_unowned_collision(self):
        (self.base/"today").mkdir()
        cmd = [sys.executable, ROOT/"tools/install_skills.py", "--target", self.base]
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        self.assertFalse((self.base/"log").exists())
        subprocess.run([*cmd, "--uninstall"], check=True, capture_output=True)
        self.assertTrue((self.base/"today").is_dir())
