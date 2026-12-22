"""Create a vstack workspace from the distribution next to this script."""

import argparse
from datetime import date
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
TOOLS = ("today_board.py", "today_board.html", "guard_raw_hook.py", "tracker.py")


def resources():
    base = ROOT / "templates"
    for path in sorted(base.rglob("*")):
        if path.is_file():
            yield path, path.relative_to(base)
    for name in TOOLS:
        yield ROOT / "tools" / name, Path("tools") / name


def bootstrap(target, force=False, git_init=False):
    target = Path(target).expanduser().resolve()
    if target == ROOT or (ROOT / "templates") in (target, *target.parents):
        raise ValueError("Choose a workspace separate from the distribution and templates")
    target.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat().encode()
    written = 0
    for src, rel in resources():
        dest = target / rel
        if dest.resolve() != dest or dest.is_symlink():
            raise ValueError(f"Refusing a linked destination: {dest}")
        if dest.exists() and not force:
            continue
        data = src.read_bytes()
        if rel.parts[0] != "tools" and "_template" not in rel.parts:
            data = data.replace(b"{{YYYY-MM-DD}}", today)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        written += 1
    if git_init:
        subprocess.run(["git", "init", str(target)], check=True)
    print(f"{target} | {written} files written")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target")
    parser.add_argument("--force", action="store_true", help="Replace existing starter files")
    parser.add_argument("--git-init", action="store_true")
    bootstrap(**vars(parser.parse_args()))
