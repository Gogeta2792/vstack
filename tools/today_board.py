"""Serve the workspace's Markdown plans on loopback. No database or dependencies."""

import argparse
from datetime import date, datetime
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import tempfile
import threading
from urllib.parse import parse_qs, urlsplit
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
HEADINGS = {
    "Q1": "Q1 Do first", "Q2": "Q2 Schedule", "Q3": "Q3 Delegate / batch",
    "Q4": "Q4 Drop / defer", "Optional": "Optional",
    "Blockers": "Blockers to follow up", "Waiting": "Waiting, no action yet",
}
MOVABLE = tuple(HEADINGS)[:5]
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
TASK = re.compile(r"^- \[([ xX])\] (.+)")
FIELD = re.compile(r"\[([\w-]+)::\s*([^\]]*)\]")
LINK = re.compile(r" \(\[\[([^\]]+)\]\] · ([^)]+)\)")
LOCK = threading.Lock()


class Conflict(ValueError):
    pass


def files(root):
    folder = (root / "outputs/daily").resolve()
    if not folder.is_relative_to(root):
        raise ValueError("Daily path outside workspace")
    result = {}
    for path in folder.glob("*_today.md"):
        day = path.name[:-9]
        if DAY.fullmatch(day) and path.is_file() and not path.is_symlink():
            try:
                date.fromisoformat(day)
            except ValueError:
                continue
            result[day] = path
    return dict(sorted(result.items()))


def metadata(path, projects):
    fields = {}
    while path != projects.parent:
        readme = path / "README.md"
        if readme.is_file() and not readme.is_symlink():
            lines = readme.read_text(encoding="utf-8-sig").splitlines()
            if lines and lines[0] == "---":
                for line in lines[1:]:
                    if line == "---":
                        break
                    key, _, value = line.partition(":")
                    if key in ("status", "deadline") and value.strip():
                        fields.setdefault(key, value.split("#")[0].strip(" \"'"))
        path = path.parent
    return fields


def groups(lines):
    """Yield line ranges. Only unindented checkboxes start a task."""
    section = ""
    i = 0
    while i < len(lines):
        line = lines[i]
        if re.match(r"^#{1,6} ", line):
            section = line[4:].strip() if line.startswith("### ") else ""
        match = TASK.match(line)
        if not match:
            i += 1
            continue
        start = i
        i += 1
        while i < len(lines) and lines[i].startswith((" ", "\t")):
            i += 1
        body = match[2].strip()
        fields = {k: v.strip() for k, v in FIELD.findall(body)}
        name = LINK.search(body)
        yield section, start, i, {
            "id": fields.get("id"), "done": match[1] != " ",
            "text": LINK.sub("", FIELD.sub("", body)).strip(),
            "tracker": name[1] if name else "", "fields": fields,
            "notes": "".join(lines[start+1:i]).strip(),
        }


def trackers(root):
    projects = root / "projects"
    if projects.is_symlink():
        return
    for path in sorted(projects.rglob("*_Progress.md")):
        rel = path.relative_to(projects)
        if ("_template" in rel.parts or "archive" in str(rel).lower()
                or path.resolve() != path or not path.is_file()):
            continue
        info = metadata(path.parent, projects)
        if info.get("status", "active").lower() != "active":
            continue
        lines = path.read_text(encoding="utf-8-sig").splitlines(True)
        stage = next((s.split()[2] for s in reversed(lines) if s.startswith("### Stage ")
                      and len(s.split()) > 2), "current")
        for section, start, end, card in groups(lines):
            if section not in ("Do", "Optional", "Deferred", "Waiting on") or not card["id"]:
                continue
            card.update(tracker=path.stem, section=section, deadline=info.get("deadline"))
            original = lines[start].rstrip("\r\n")
            pos = FIELD.search(original).start()
            line = (original[:pos].rstrip() + f" ([[{path.stem}]] · {stage}) "
                    + original[pos:])
            if "reason" not in card["fields"]:
                line += " [reason:: added from Unplanned]"
            yield card, [line, *lines[start+1:end]]


class Plan:
    def __init__(self, path, root):
        self.path = path
        self.raw = path.read_bytes()
        self.bom = b"\xef\xbb\xbf" if self.raw.startswith(b"\xef\xbb\xbf") else b""
        self.nl = "\r\n" if b"\r\n" in self.raw else "\n"
        self.lines = self.raw.decode("utf-8-sig").splitlines(True)
        self.frontmatter = []
        if self.lines and self.lines[0].rstrip() == "---":
            for i, line in enumerate(self.lines[1:], 1):
                if line.rstrip() in ("---", "..."):
                    self.frontmatter = self.lines[:i+1]
                    self.lines = self.lines[i+1:]
                    break
        self.columns = {key: [] for key in (*HEADINGS, "Unplanned")}
        self.cards, self.blocks, self.spans = {}, {}, {}
        self.seen = set()
        sections = {v: k for k, v in HEADINGS.items()}
        for title, start, end, card in groups(self.lines):
            uid = card["id"]
            if uid:
                self.seen.add(uid)
            if title not in sections:
                continue
            if not uid or uid in self.cards:
                raise ValueError(f"Missing or repeated task id on line {len(self.frontmatter)+start+1}")
            key = sections[title]
            self.columns[key].append(uid)
            self.cards[uid] = card
            if key in MOVABLE:
                self.blocks[uid] = self.lines[start:end]
                self.spans[start] = end

        checked = set()
        self.completed = []
        digest = hashlib.sha256(self.raw)
        for card, block in trackers(root):
            uid = card["id"]
            digest.update(json.dumps([card, block], sort_keys=True).encode())
            if uid in checked:
                raise ValueError(f"Duplicate tracker id: {uid}")
            checked.add(uid)
            if card["done"]:
                self.completed.append(uid)
            if uid in self.cards:
                self.cards[uid]["trackerDone"] = card["done"]
            elif uid in self.seen or card["done"]:
                continue
            elif card["section"] == "Waiting on":
                card["notInPlan"] = True
                self.columns["Waiting"].append(uid)
                self.cards[uid] = card
            elif card["section"] in ("Do", "Optional"):
                self.columns["Unplanned"].append(uid)
                self.blocks[uid] = block
                self.cards[uid] = card
        self.version = digest.hexdigest()

    def render(self, layout):
        if not isinstance(layout, dict) or set(layout) != set(MOVABLE):
            raise ValueError("Supply Q1 through Q4 and Optional")
        used = set()
        for ids in layout.values():
            if not isinstance(ids, list):
                raise ValueError("Expected a list of task IDs")
            for uid in ids:
                if not isinstance(uid, str) or uid in used or uid not in self.blocks:
                    raise ValueError("Invalid, removed or repeated task. Reload the board.")
                used.add(uid)
        previous = {uid: k for k in MOVABLE for uid in self.columns[k]}
        if previous.keys() - used:
            raise Conflict("Plan has additional tasks. Reload to include them.")
        moves = []
        changed = False
        for key in MOVABLE:
            changed |= layout[key] != self.columns[key]
            for uid in layout[key]:
                source = previous.get(uid, "Unplanned")
                if source != key:
                    moves.append(f"{uid} ({source} → {key})")
        if not changed:
            return self.raw
        if not moves:
            moves.append("Reordered tasks within the board")

        # Replace only owned blocks. Keep comments, empty lanes and other headings.
        headings = {}
        for i, line in enumerate(self.lines):
            for key in MOVABLE:
                if line.rstrip() == "### " + HEADINGS[key]:
                    if key in headings:
                        raise ValueError(f"Repeated {key} section")
                    headings[key] = i
        if not set(MOVABLE[:4]).issubset(headings):
            raise ValueError("Missing a quadrant heading")
        add_optional = "Optional" not in headings and bool(layout["Optional"])
        if add_optional:
            blockers = next((i for i, line in enumerate(self.lines)
                             if line.rstrip() == "### " + HEADINGS["Blockers"]), None)
            if blockers is None:
                raise ValueError("Missing Blockers heading for Optional insertion")
            headings["Optional"] = blockers - 1
        inserts = {}
        for key, index in headings.items():
            pos = index + 1
            while pos < len(self.lines) and not self.lines[pos].strip():
                pos += 1
            if not self.columns[key]:
                pos = index + 1
            inserts.setdefault(pos, [])
            if key == "Optional" and add_optional:
                inserts[pos].append("### Optional" + self.nl)
            for rank, uid in enumerate(layout[key]):
                first, *children = self.blocks[uid]
                if key == "Q2" or previous.get(uid) == "Q2":
                    first = schedule_reason(first, key, rank)
                inserts[pos].extend(s.rstrip("\r\n") + self.nl for s in [first, *children])
            if key == "Optional" and add_optional:
                inserts[pos].append(self.nl)
        out = []
        i = 0
        while i <= len(self.lines):
            out.extend(inserts.get(i, []))
            if i == len(self.lines):
                break
            if i in self.spans:
                i = self.spans[i]
                continue
            out.append(self.lines[i])
            i += 1

        counts = {k: len(v) for k, v in layout.items()}
        top = [self.cards[uid]["text"] for k in MOVABLE[:4] for uid in layout[k]
               if not self.cards[uid]["done"] and not self.cards[uid].get("trackerDone")]
        summary(out, counts, top[:3])
        log = [f"- {datetime.now():%H:%M} — {move}{self.nl}" for move in moves]
        for i, line in enumerate(out):
            if line.rstrip() == "## Changes during the day":
                pos = next((p for p in range(i+1, len(out)) if out[p].startswith("## ")), len(out))
                break
        else:
            out.append(self.nl + "## Changes during the day" + self.nl)
            pos = len(out)
        if pos and not out[pos-1].endswith("\n"):
            out[pos-1] += self.nl
        out[pos:pos] = log
        return self.bom + "".join(self.frontmatter + out).encode()


def schedule_reason(line, key, rank):
    """Keep the flat Schedule lane's priority label consistent with note order."""
    reason = re.search(r"\[reason::\s*([^\]]*)\]", line)
    prefix = ("this week: " if rank < 10 else "backlog: ") if key == "Q2" else ""
    if not reason:
        return line.rstrip("\r\n") + f" [reason:: {prefix}board move]" if prefix else line
    detail = re.sub(r"^(?:this week|backlog):\s*", "", reason[1])
    return line[:reason.start(1)] + prefix + detail + line[reason.end(1):]


def summary(lines, counts, top):
    """Update vertical, horizontal and 2×2 quadrant counts."""
    horizontal = {}
    for i, line in enumerate(lines):
        if line.startswith("### "):
            break
        if line.startswith("**Top 3:**"):
            lines[i] = "**Top 3:** " + (" · ".join(top) or "—") + line[len(line.rstrip("\r\n")):]
        elif line.startswith("**Optional:**"):
            lines[i] = re.sub(r"^(\*\*Optional:\*\*\s*)\d+",
                              lambda m: m[1] + str(counts["Optional"]), line)
        elif line.startswith("|"):
            cells = line.split("|")
            found = {j: m[1] for j, cell in enumerate(cells)
                     if (m := re.search(r"\b(Q[1-4])\b", cell))}
            if len(found) > 1:
                horizontal = found
                for j, key in found.items():
                    cells[j] = re.sub(r"(:\s*)\d+(?=\s*$)",
                                      lambda m: m[1] + str(counts[key]), cells[j])
            elif found:
                k = next(iter(found.values()))
                for j, cell in enumerate(cells):
                    if cell.strip().isdigit():
                        cells[j] = cell.replace(cell.strip(), str(counts[k]))
                        break
            elif horizontal:
                for j, k in horizontal.items():
                    if j < len(cells) and cells[j].strip().isdigit():
                        cells[j] = cells[j].replace(cells[j].strip(), str(counts[k]))
            lines[i] = "|".join(cells)


def state(root, day=None, save=None):
    with LOCK:
        days = files(root)
        today = date.today().isoformat()
        day = day or (today if today in days else max(days, default=None))
        if not day or day not in days:
            raise ValueError("No daily plan found. Run /today first.")
        path = days[day]
        if save is not None and day < today:
            raise PermissionError("Past plans are read-only")
        plan = Plan(path, root)
        if save is not None:
            if save.get("version") != plan.version and save.get("force") is not True:
                raise Conflict("Plan or trackers changed on disk")
            data = plan.render(save.get("layout"))
            if data != plan.raw:
                with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
                    temp = Path(tmp.name)
                    tmp.write(data)
                try:
                    if path.read_bytes() != plan.raw:
                        raise Conflict("Plan changed while saving")
                    os.replace(temp, path)
                finally:
                    temp.unlink(missing_ok=True)
                plan = Plan(path, root)
        return dict(date=day, dates=list(days), today=today, readonly=day < today,
                    columns=plan.columns, cards=plan.cards, version=plan.version,
                    completed=plan.completed)


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, payload, html=False):
        body = payload if html else json.dumps(payload).encode()
        self.send_response(status)
        mime = "text/html" if html else "application/json"
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; "
                         "style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def handle_request(self):
        host = f"127.0.0.1:{self.server.server_port}"
        if (self.headers.get_all("Host") != [host] or
                self.headers.get_all("Origin", []) not in ([], ["http://" + host])):
            return self.reply(403, {"error": "Loopback only"})
        try:
            url = urlsplit(self.path)
            if self.command == "GET" and url.path == "/":
                return self.reply(200, Path(__file__).with_suffix(".html").read_bytes(), True)
            if self.command == "GET" and url.path == "/api/board":
                day = parse_qs(url.query).get("date", [None])[0]
                result = state(self.server.root, day)
            elif self.command == "POST" and url.path == "/api/save":
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 1_000_000 or self.headers.get_content_type() != "application/json":
                    raise ValueError("Expected a JSON layout up to 1 MB")
                body = json.loads(self.rfile.read(size))
                if not isinstance(body, dict) or not isinstance(body.get("date"), str) or not body["date"]:
                    raise ValueError("Expected a date")
                result = state(self.server.root, body["date"], body)
            else:
                return self.reply(404, {"error": "Unknown route"})
            self.reply(200, result)
        except Conflict as exc:
            self.reply(409, {"error": str(exc)})
        except PermissionError as exc:
            self.reply(403, {"error": str(exc)})
        except (ValueError, OSError) as exc:
            self.reply(400, {"error": str(exc)})

    do_GET = do_POST = handle_request


def server(root=ROOT, port=8765):
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    httpd.root = Path(root).resolve()
    return httpd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765, help="Use 0 for an available port")
    parser.add_argument("--open", action="store_true", help="Open in the default browser")
    args = parser.parse_args()
    with server(port=args.port) as httpd:
        url = f"http://127.0.0.1:{httpd.server_port}/"
        print(url, flush=True)
        if args.open:
            webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
