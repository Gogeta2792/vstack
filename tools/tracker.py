"""Move whole, dated stage blocks into the sibling archive without transcoding."""

import argparse
import os
from pathlib import Path
import re
import tempfile

LOG = re.compile(rb"(?m)^## Progress log[ \t]*\r?\n")
STAGE = re.compile(r"^### Stage ([A-Z]+\.\d+)\s+[—-]\s+(\d{4}-\d\d-\d\d)\s+[—-]\s+(.+)$")


def replace(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp = Path(tmp.name)
        tmp.write(data)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def rotate(path):
    path = Path(path)
    if not path.name.endswith("_Progress.md"):
        raise ValueError("Expected a live *_Progress.md tracker")
    archive = path.with_name(path.stem + "_archive.md")
    live = path.read_bytes()
    logs = list(LOG.finditer(live))
    if len(logs) != 1:
        raise ValueError("Expected one final Progress log")
    lines = live[logs[0].end():].splitlines(keepends=True)
    blocks = []
    offset = logs[0].end()
    fence = None
    for line in lines:
        text = line.decode().rstrip()
        if fence:
            if re.fullmatch(r" *" + fence[0] + "{" + str(len(fence)) + ",}", text):
                fence = None
        elif marker := re.match(r" *(`{3,}|~{3,})", text):
            fence = marker[1]
        elif re.match(r"^#{1,3} ", text):
            match = STAGE.fullmatch(text)
            if not match:
                raise ValueError(f"Unexpected heading in Progress log: {text}")
            blocks.append((offset, match))
        offset += len(line)
    if fence or len({m[1] for _, m in blocks}) != len(blocks):
        raise ValueError("Unclosed code fence or duplicate stage")
    if not blocks:
        return []
    prefix = live[:blocks[0][0]]
    n = max(0, len(blocks) - 6)
    while n < len(blocks) and len((prefix + live[blocks[n][0]:]).splitlines()) > 450:
        n += 1
    if not n:
        return []

    old = archive.read_bytes()
    index = re.search(rb"(?m)^## Archive Index\r?\n(?:[ \t]*\r?\n)*(\|[^\n]+\n){2,}", old)
    if not index or not LOG.search(old, index.end()):
        raise ValueError("Missing Archive Index table or Progress log")
    nl = b"\r\n" if b"\r\n" in old else b"\n"
    rows, ids = b"", []
    for _, match in blocks[:n]:
        stage, day, title = match.groups()
        if re.search(rb"(?m)^### Stage " + re.escape(stage.encode()) + rb"\s", old):
            raise ValueError(f"Already archived {stage}. Verify copies before continuing.")
        ids.append(stage)
        keywords = ", ".join(dict.fromkeys(re.findall(r"\w{4,}", title.lower())))[:80]
        summary = title.replace("|", "&#124;")
        anchor = match[0].removeprefix("### ").replace("|", "&#124;")
        rows += f"| {stage} | {keywords or day} | {day} {summary} | [[#{anchor}]] |".encode() + nl

    cut = blocks[n][0] if n < len(blocks) else len(live)
    updated = old[:index.end()] + rows + old[index.end():] + nl + live[len(prefix):cut]
    if path.read_bytes() != live or archive.read_bytes() != old:
        raise ValueError("Files changed while rotating. Retry.")
    # Archive first. An interruption can leave a duplicate but cannot lose a stage.
    replace(archive, updated)
    if path.read_bytes() != live:
        raise ValueError("Tracker changed. Verify archived copies.")
    replace(path, prefix + live[cut:])
    return ids


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tracker", type=Path)
    args = parser.parse_args()
    print("Archived", ", ".join(rotate(args.tracker)) or "nothing")
    if len(args.tracker.read_bytes().splitlines()) > 450:
        print("Review non-stage sections. Tracker still exceeds 450 lines.")
