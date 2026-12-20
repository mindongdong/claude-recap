#!/usr/bin/env python3
"""Year recap from a claude.ai data export.

  recap.py titles --input conversations-000.zip --out titles.json
  recap.py build  --input conversations-000.zip [--input projects-000.zip ...] --topics topics.json
  recap.py demo   [--lang en]

`titles` lists conversation titles so they can be sorted into topics. `build` counts
everything and writes one self-contained HTML page of story cards. Conversation text is
read to be counted and is never printed. `demo` writes the same page from a made-up
export, for a look before your own export arrives.

Standard library only. Python 3.9+.
"""
import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import load_export  # noqa: E402
import metrics  # noqa: E402
import rules  # noqa: E402
import sample_export  # noqa: E402

DATA_SLOT = "/*__RECAP_DATA__*/null"
MIN_ID_CHARS = 8
SKIP_TOPIC = "-"


def local_zone():
    """This machine's zone as (tzinfo, name). A named zone keeps past dates right across DST."""
    try:
        from zoneinfo import ZoneInfo
        target = os.path.realpath("/etc/localtime")
        if "zoneinfo/" in target:
            name = target.split("zoneinfo/", 1)[1]
            return ZoneInfo(name), name
    except Exception:  # no zone database, or not a Unix layout: fall back to the current offset
        pass
    tz = dt.datetime.now().astimezone().tzinfo
    return tz, str(tz)


def pick_zone(name):
    if not name:
        return local_zone()
    from zoneinfo import ZoneInfo
    return ZoneInfo(name), name


def default_year(today):
    """In January the year worth looking back on is the one that just ended."""
    return today.year if today.month >= 2 else today.year - 1


def short_ids(uuids):
    """Shortest id prefix, at least MIN_ID_CHARS long, that tells every conversation apart.

    Taken over the whole export, not one year, so `titles` and `build` agree on the ids
    whatever --year each was given.
    """
    size = MIN_ID_CHARS
    while len({u[:size] for u in uuids}) < len(set(uuids)) and size < 36:
        size += 4
    return {u: u[:size] for u in uuids}


def load_records(args):
    tz, tz_name = pick_zone(args.tz)
    year = None if args.all else (args.year or default_year(dt.date.today()))
    members = load_export.list_members(args.input)
    conversations = load_export.load_conversations(members)
    records = [r for r in (metrics.summarize(c, tz, year) for c in conversations) if r]
    ids = short_ids([str(c.get("uuid")) for c in conversations])
    return members, records, {"tz": tz, "tz_name": tz_name, "year": year, "ids": ids}


def cmd_titles(args):
    _members, records, ctx = load_records(args)
    rows = [{"id": ctx["ids"][r["id"]], "title": r["title"]} for r in records if r["title"]]
    Path(args.out).write_text(json.dumps(rows, ensure_ascii=False, indent=0), encoding="utf-8")
    print("titles written: %s" % os.path.abspath(args.out))
    print("year %s | conversations %d | with a title %d" % (ctx["year"] or "all", len(records), len(rows)))
    return 0


def read_topics(path, records, ids):
    """Topic file {"label": ["id", ...], "-": [...]} -> {conversation uuid: label or None}."""
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise load_export.ExportError("topics file must be an object of label -> list of ids")
    by_short = {}
    for raw_label, members in data.items():
        label = str(raw_label).strip()
        for short in members if isinstance(members, list) else []:
            by_short[str(short).strip()] = None if label == SKIP_TOPIC else label
    return {r["id"]: by_short[ids[r["id"]]] for r in records if ids[r["id"]] in by_short}


def fallback_topics(records, lang):
    return {r["id"]: rules.fallback_topic(r["title"], lang) for r in records if r["title"]}


def render(view, out):
    template = Path(__file__).resolve().parent.parent / "assets" / "template.html"
    html = template.read_text(encoding="utf-8")
    if DATA_SLOT not in html:
        raise load_export.ExportError("template has no data slot: %s" % template)
    payload = json.dumps(view, ensure_ascii=False).replace("<", "\\u003c")
    Path(out).write_text(html.replace(DATA_SLOT, payload, 1), encoding="utf-8")


def cmd_build(args):
    members, records, ctx = load_records(args)
    if not records:
        print("no conversations found for %s. Try --year N or --all." % (ctx["year"] or "any year"))
        return 1
    if args.topics:
        assign, source = read_topics(args.topics, records, ctx["ids"]), "claude"
    else:
        assign, source = fallback_topics(records, args.lang), "keywords"
    extras = {
        "assign": assign, "topic_source": source,
        "feedback": load_export.load_feedback(members),
        "projects": load_export.load_project_count(members),
        "time_spent": load_export.load_time_spent(members),
        "cloud": load_export.load_cloud(members),
    }
    options = {"tz": ctx["tz"], "tz_name": ctx["tz_name"], "year": ctx["year"],
               "lang": args.lang, "hide_text": args.hide_text}
    view = metrics.build_view(records, extras, options)
    if args.json:
        Path(args.json).write_text(json.dumps(view, ensure_ascii=False, indent=1), encoding="utf-8")
    out = args.out or "recap-%s.html" % (ctx["year"] or "all")
    render(view, out)

    t, topics = view["totals"], view["topics"]
    print("recap written: %s" % os.path.abspath(out))
    print("range: %s to %s | time zone %s" % (view["range"]["start"], view["range"]["end"], ctx["tz_name"]))
    print("conversations %d | messages %d | active days %d | longest streak %d" % (
        t["conversations"], t["messages"], t["active_days"], view["streak"]["len"]))
    print("topics: %s%s" % (source, "" if topics else " (none named, topic card left out)"))
    missing = [name for name, found in (
        ("projects", extras["projects"]), ("feedback", extras["feedback"]["total"]),
        ("time spent", extras["time_spent"]), ("cloud sessions", extras["cloud"]["rows"])) if not found]
    if missing:
        print("not in the given files: %s" % ", ".join(missing))
    return 0


def cmd_demo(args):
    year = args.year or default_year(dt.date.today())
    # The whole sample year, whatever today is: the same command always gives the same page.
    sample = sample_export.make(args.lang, year)
    tz = dt.timezone.utc
    records = [r for r in (metrics.summarize(c, tz, year) for c in sample["conversations"]) if r]
    extras = {key: sample[key] for key in ("assign", "feedback", "projects", "time_spent", "cloud")}
    extras["topic_source"] = "claude"
    options = {"tz": tz, "tz_name": "UTC", "year": year, "lang": args.lang, "hide_text": False}
    view = dict(metrics.build_view(records, extras, options), sample=True)
    out = args.out or "recap-demo.html"
    render(view, out)
    print("demo written: %s (made-up data)" % os.path.abspath(out))
    return 0


def main():
    ap = argparse.ArgumentParser(description="Year recap from a claude.ai data export.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--input", action="append", required=True,
                        help="export zip or extracted folder (repeatable)")
    common.add_argument("--year", type=int, help="calendar year; default is the current one")
    common.add_argument("--all", action="store_true", help="use every conversation regardless of year")
    common.add_argument("--tz", help="IANA time zone for days and hours; default is this machine's zone")

    titles = sub.add_parser("titles", parents=[common], help="write conversation titles for topic sorting")
    titles.add_argument("--out", default="titles.json")
    titles.set_defaults(run=cmd_titles)

    build = sub.add_parser("build", parents=[common], help="write the recap page")
    build.add_argument("--topics", help="topic file made from the titles")
    build.add_argument("--lang", choices=["ko", "en"], default="ko")
    build.add_argument("--out", help="output HTML path")
    build.add_argument("--json", help="also write the page's data to this file")
    build.add_argument("--hide-text", action="store_true",
                       help="leave out the first question and conversation titles")
    build.set_defaults(run=cmd_build)

    demo = sub.add_parser("demo", help="write the recap page from a made-up export")
    demo.add_argument("--lang", choices=["ko", "en"], default="ko")
    demo.add_argument("--year", type=int, help="calendar year; default is the current one")
    demo.add_argument("--out", help="output HTML path")
    demo.set_defaults(run=cmd_demo)

    args = ap.parse_args()
    try:
        return args.run(args)
    except load_export.ExportError as err:
        print("error: %s" % err, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
