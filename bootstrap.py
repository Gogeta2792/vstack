"""Create a vstack workspace from the distribution next to this script."""

import argparse
from datetime import date
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
TOOLS = ("today_board.py", "today_board.html", "guard_raw_hook.py", "tracker.py")


RAW_CHECK = """#!/bin/sh
if ! git diff --cached --quiet --no-renames --diff-filter=MDT -- raw/; then
    echo "vstack: tracked raw/ sources cannot be modified or deleted." >&2
    exit 1
fi
"""


def install_raw_check(target):
    hooks = target / ".git/hooks"
    hook = hooks / "pre-commit"
    custom = subprocess.run(["git", "config", "--get", "core.hooksPath"],
                            cwd=target, capture_output=True)
    if custom.returncode != 1 or hooks.resolve() != hooks:
        print("Custom Git hooks directory. Add the raw/ check manually.")
        return
    hooks.mkdir(exist_ok=True)
    try:
        with hook.open("xb") as stream:
            stream.write(RAW_CHECK.encode())
    except FileExistsError:
        if hook.is_symlink() or hook.read_bytes() != RAW_CHECK.encode():
            print("Existing pre-commit hook preserved. Add the raw/ check manually.")
            return
    hook.chmod(0o755)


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
    if git_init or (target / ".git").is_dir():
        install_raw_check(target)
    print(f"{target} | {written} files written")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target")
    parser.add_argument("--force", action="store_true", help="Replace existing starter files")
    parser.add_argument("--git-init", action="store_true")
    bootstrap(**vars(parser.parse_args()))
