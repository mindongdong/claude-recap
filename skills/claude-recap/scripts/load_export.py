"""Read a claude.ai data export.

Accepts any mix of the export's zip files and folders they were extracted to. Files are
found by name, so both the split export (one zip per category) and the older single-zip
export work. Nothing is written and nothing leaves the machine.
"""
import datetime as dt
import hashlib
import json
import re
import zipfile
from collections import namedtuple
from pathlib import Path

Member = namedtuple("Member", "container name size")

SMALL_FILE_BYTES = 5_000_000  # only files under this size are probed for unknown shapes


class ExportError(Exception):
    """The given paths do not hold a usable export."""


def list_members(paths):
    """Every JSON file inside the given zips and folders."""
    members = []
    for raw in paths:
        path = Path(raw).expanduser()
        if path.is_dir():
            members.extend(
                Member(path, str(p.relative_to(path)), p.stat().st_size)
                for p in sorted(path.rglob("*.json"))
            )
        elif zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as zf:
                members.extend(
                    Member(path, info.filename, info.file_size)
                    for info in zf.infolist()
                    if not info.is_dir() and info.filename.endswith(".json")
                )
        else:
            raise ExportError("not a zip file or folder: %s" % path)
    return members


def read_json(member):
    try:
        if Path(member.container).is_dir():
            with open(Path(member.container) / member.name, encoding="utf-8") as fh:
                return json.load(fh)
        with zipfile.ZipFile(member.container) as zf:
            with zf.open(member.name) as fh:
                return json.load(fh)
    except (OSError, ValueError, zipfile.BadZipFile) as err:
        raise ExportError("cannot read %s in %s: %s" % (member.name, member.container, err))


def _basename(member):
    return member.name.replace("\\", "/").rsplit("/", 1)[-1]


def _named(members, basename):
    return [m for m in members if _basename(m) == basename]


def _wrapped_list(data, key="claude_code_cloud"):
    """Cloud files wrap their rows as {"claude_code_cloud": [...]}."""
    if isinstance(data, dict) and isinstance(data.get(key), list):
        return data[key]
    return data if isinstance(data, list) else []


def _made_up_id(conv):
    seed = "%s|%s" % (conv.get("created_at"), conv.get("name"))
    return "x" + hashlib.sha1(seed.encode("utf-8")).hexdigest()[:35]


def parse_time(value):
    """ISO time as an aware datetime, or None. Python before 3.11 rejects fractions that
    are not 3 or 6 digits long, so the fraction is padded first."""
    if not isinstance(value, str):
        return None
    fixed = re.sub(r"\.(\d+)", lambda m: "." + m.group(1)[:6].ljust(6, "0"), value.replace("Z", "+00:00"), 1)
    try:
        when = dt.datetime.fromisoformat(fixed)
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=dt.timezone.utc)


def load_conversations(members):
    """All conversations, one per uuid. Export parts can repeat a conversation."""
    files = _named(members, "conversations.json")
    if not files:
        raise ExportError("no conversations.json found in the given paths")
    by_id = {}
    for member in files:
        data = read_json(member)
        if not isinstance(data, list):
            continue
        for conv in data:
            if not isinstance(conv, dict):
                continue
            uid = conv.get("uuid") or _made_up_id(conv)
            known = by_id.get(uid)
            if known is None or len(conv.get("chat_messages") or []) > len(known.get("chat_messages") or []):
                by_id[uid] = dict(conv, uuid=str(uid))
    return list(by_id.values())


def load_project_count(members):
    """Projects the user made. The starter project every account gets is left out."""
    projects = {}
    for member in members:
        parts = member.name.replace("\\", "/").split("/")
        if _basename(member) == "projects.json":
            rows = read_json(member)
        elif "projects" in parts[:-1] and member.size < SMALL_FILE_BYTES:
            rows = [read_json(member)]
        else:
            continue
        for row in rows if isinstance(rows, list) else []:
            if isinstance(row, dict) and row.get("uuid") and not row.get("is_starter_project"):
                projects[row["uuid"]] = True
    return len(projects)


def load_feedback(members):
    """Thumbs up and down. Returns {"up": n, "down": n, "total": n}."""
    up = down = total = 0
    known = {"conversations.json", "projects.json", "users.json", "time_spent.json"}
    for member in members:
        if member.size >= SMALL_FILE_BYTES or _basename(member) in known:
            continue
        data = read_json(member)
        rows = data.get("feedback") if isinstance(data, dict) else None
        for row in rows if isinstance(rows, list) else []:
            total += 1
            kind = " ".join(str(row.get(k) or "") for k in ("type", "rating", "value")).lower() \
                if isinstance(row, dict) else ""
            if any(w in kind for w in ("up", "positive", "good", "like")) and "dis" not in kind:
                up += 1
            elif any(w in kind for w in ("down", "negative", "bad", "dislike")):
                down += 1
    return {"up": up, "down": down, "total": total}


def load_time_spent(members):
    """Seconds in the app per day, as saved by the monthly Reflect feature."""
    days = {}
    for member in _named(members, "time_spent.json"):
        data = read_json(member)
        rows = data.get("reflections") if isinstance(data, dict) else None
        for row in rows if isinstance(rows, list) else []:
            if isinstance(row, dict) and isinstance(row.get("date"), str):
                seconds = row.get("seconds")
                if isinstance(seconds, (int, float)):
                    days[row["date"]] = days.get(row["date"], 0) + seconds
    return days


def load_cloud(members):
    """Claude Code cloud sessions: transcript rows and routine runs."""
    rows, runs = [], []
    for member in _named(members, "channel_session_transcripts.json"):
        rows.extend(_wrapped_list(read_json(member)))
    for member in _named(members, "routine_runs.json"):
        runs.extend(_wrapped_list(read_json(member)))
    return {"rows": rows, "runs": runs}
