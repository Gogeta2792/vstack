"""Claude Code PreToolUse hook. The owner imports sources outside these tools."""

import json
import ntpath
import os
from pathlib import Path
import sys


def normalized(path):
    # ntpath handles both slash styles even when tests run on POSIX.
    value = ntpath.normpath(path).casefold().removeprefix("\\\\?\\")
    return "\\".join(part.rstrip(" .") for part in value.split("\\"))


def blocked(event):
    if event.get("tool_name") not in {"Edit", "Write", "NotebookEdit"}:
        return False
    args = event.get("tool_input") or {}
    cwd = (event.get("cwd") or os.getcwd()).replace("\\", "/")
    root = os.environ.get("CLAUDE_PROJECT_DIR")
    if not root and Path(cwd).is_absolute():
        for parent in (Path(cwd), *Path(cwd).parents):
            if ((parent / "tools/guard_raw_hook.py").is_file()
                    or (parent / ".git/HEAD").is_file() or (parent / ".git").is_file()):
                root = str(parent)
                break
    root = root or cwd
    for field in ("file_path", "notebook_path", "path"):
        if not args.get(field):
            continue
        path = os.path.expanduser(args[field].replace("\\", "/"))
        candidates = [(root, ntpath.join(cwd, path)),
                      (os.path.realpath(root), os.path.realpath(os.path.join(cwd, path)))]
        for base, file in candidates:
            raw = normalized(ntpath.join(base, "raw"))
            target = normalized(file)
            if target == raw or target.startswith((raw + "\\", raw + ":")):
                return True
    return False


def main():
    try:
        event = json.load(sys.stdin.buffer)
    except ValueError:
        return 0
    if isinstance(event, dict) and blocked(event):
        print("Blocked: raw/ is immutable. Import a new source manually or edit wiki/.",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
