"""Reduce conversations to per-conversation records, then to the numbers on the cards.

A record keeps the user's typed text only long enough to count it. The view model built
from the records holds numbers and short labels; the two places where real words appear
(the first question, two conversation titles) can be switched off with hide_text.
"""
import datetime as dt
import statistics
from collections import Counter

import rules
from load_export import parse_time

SEARCH_TOOLS = {"web_search", "websearch", "web_fetch", "webfetch"}
CODE_TOOLS = {"bash_tool", "bash", "repl", "code_execution", "analysis"}
MAKE_TOOLS = {"artifacts", "artifact", "create_file", "str_replace", "present_files", "write", "edit",
              "multiedit", "senduserfile"}
MAKE_PREFIXES = ("mcp__claude-artifacts__", "mcp__claude_docs__")
MEMORY_WORDS = ("conversation_search", "recent_chats", "project_knowledge_search", "memory")
FIRST_PARTY_MCP = ("mcp__claude_ai__", "mcp__widgets__", "mcp__visualize__")
CLAUDE_CODE_TOOLS = {"Bash", "Read", "Edit", "Write", "Grep", "Glob", "MultiEdit"}
# Session plumbing: counted as tool calls, but not interesting enough to name.
PLUMBING_TOOLS = {"no_reply_needed", "this_task", "post_message", "reply", "update_status", "tasks_page",
                  "ToolSearch", "TaskUpdate", "TaskCreate", "SendUserMessage", "SendUserFile",
                  "prepare_session"}
OTHER_LABELS = {"기타", "other", "etc", "misc"}

FIRST_TEXT_CHARS = 90
TITLE_CHARS = 40
LATE_FROM_MIN = 23 * 60   # "late night" runs from 23:00 to 04:59
LONG_TALK_PROMPTS = 3     # a conversation with this many prompts counts as back-and-forth
RACE_LABELS = 6
FLOW_YEARS = 6          # a range longer than a year shows its last few years, one row each


def local_time(value, tz):
    when = parse_time(value)
    return when.astimezone(tz) if when else None


def typed_text(msg):
    """What the user typed. Injected context, documents and tool results are left out."""
    blocks = [b for b in msg.get("content") or [] if isinstance(b, dict)]
    texts = [str(b.get("text") or "") for b in blocks if b.get("type") == "text"]
    if texts:
        return "\n".join(texts).strip()
    return "" if blocks else str(msg.get("text") or "").strip()


def tool_kind(name, block):
    low = name.lower()
    if low in SEARCH_TOOLS:
        return "search"
    if low in CODE_TOOLS:
        return "code"
    if low in MAKE_TOOLS or low.startswith(MAKE_PREFIXES):
        return "make"
    if any(word in low for word in MEMORY_WORDS):
        return "memory"
    if (low.startswith("mcp__") and not low.startswith(FIRST_PARTY_MCP)) or block.get("mcp_server_url"):
        return "connector"
    return None


def pretty_tool(name):
    if name.startswith("mcp__") and name.count("__") >= 2:
        return name.split("__")[1].replace("_", " ")
    return name


def summarize(conv, tz, year):
    """One conversation's record for the chosen year, or None when it has no prompt in it."""
    prompts, tools, kinds = [], Counter(), set()
    children = {}
    replies, coding, began = 0, False, None
    for msg in conv.get("chat_messages") or []:
        when = local_time(msg.get("created_at"), tz)
        sender = msg.get("sender")
        if when is not None and sender == "human" and began is None:
            began = when
        if when is None or (year and when.year != year):
            continue
        children.setdefault(msg.get("parent_message_uuid"), []).append(sender)
        blocks = [b for b in msg.get("content") or [] if isinstance(b, dict)]
        if sender == "human":
            text = typed_text(msg)
            attach = bool(msg.get("attachments") or msg.get("files"))
            if text or attach:
                prompts.append({"at": when, "text": text, "attach": attach})
                if attach:
                    kinds.add("attach")
            continue
        replies += 1
        for block in blocks:
            if block.get("type") != "tool_use" or not isinstance(block.get("name"), str):
                continue
            name = block["name"]
            tools[name] += 1
            kind = tool_kind(name, block)
            if kind:
                kinds.add(kind)
            if block.get("integration_name") == "Claude Code" or name in CLAUDE_CODE_TOOLS:
                coding = True
    if not prompts:
        return None
    forks = [senders for parent, senders in children.items() if parent and len(senders) > 1]
    return {
        "id": str(conv.get("uuid") or ""), "title": str(conv.get("name") or "").strip(),
        "prompts": prompts, "replies": replies, "tools": tools, "kinds": kinds, "coding": coding,
        "began": began or prompts[0]["at"], "carried": bool(began and began < prompts[0]["at"]),
        "edits": sum(1 for s in forks if s.count("human") > 1),
        "regens": sum(1 for s in forks if s.count("assistant") > 1),
    }


def clip(text, limit):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def share(part, whole):
    return round(part / whole, 4) if whole else 0.0


def rhythm_view(records):
    days, hours, dow = Counter(), [0] * 24, [0] * 7
    late = None
    for rec in records:
        for p in rec["prompts"]:
            at = p["at"]
            days[at.strftime("%Y-%m-%d")] += 1
            hours[at.hour] += 1
            dow[at.weekday()] += 1
            score = (at.hour + 24 if at.hour < 5 else at.hour) * 60 + at.minute
            if late is None or score > late[0]:
                late = (score, at, rec["title"])
    ordered = sorted(days)
    best = run = 0
    best_end = prev = None
    for key in ordered:
        cur = dt.date.fromisoformat(key)
        run = run + 1 if prev and (cur - prev).days == 1 else 1
        if run > best:
            best, best_end = run, cur
        prev = cur
    busiest = max(days.items(), key=lambda kv: (kv[1], kv[0]))
    start, end = dt.date.fromisoformat(ordered[0]), dt.date.fromisoformat(ordered[-1])
    return {
        "range": {"start": ordered[0], "end": ordered[-1], "days": (end - start).days + 1},
        "days": dict(days),
        "streak": {"len": best, "end": best_end.isoformat(),
                   "start": (best_end - dt.timedelta(days=best - 1)).isoformat()},
        "busiest_day": {"date": busiest[0], "n": busiest[1]},
        "hours": hours, "dow": dow,
        "peak_hour": hours.index(max(hours)), "peak_dow": dow.index(max(dow)),
        "latest": {"date": late[1].strftime("%Y-%m-%d"), "time": late[1].strftime("%H:%M"),
                   "title": clip(late[2], TITLE_CHARS)} if late[0] >= LATE_FROM_MIN else None,
    }


def depth_view(records):
    counts = [len(r["prompts"]) for r in records]
    edges = [("1", 1, 1), ("2-4", 2, 4), ("5-9", 5, 9), ("10+", 10, 10 ** 9)]
    buckets = [{"key": key, "n": sum(1 for c in counts if lo <= c <= hi)} for key, lo, hi in edges]
    total = len(counts)
    return {
        "buckets": [dict(b, share=share(b["n"], total)) for b in buckets],
        "one_shot_share": share(buckets[0]["n"], total),
        "long_share": share(sum(1 for c in counts if c >= LONG_TALK_PROMPTS), total),
        "median": statistics.median(counts), "avg": round(statistics.mean(counts), 1),
    }


def role_view(texts):
    delegate = ask = 0.0
    for text in texts:
        d, a = rules.role_of(text)
        delegate, ask = delegate + d, ask + a
    matched = delegate + ask
    return {"delegate": round(delegate), "ask": round(ask), "other": len(texts) - round(delegate) - round(ask),
            "ask_share": share(ask, matched), "delegate_share": share(delegate, matched)}


def habits_view(records, texts):
    lengths = [len(t) for t in texts] or [0]
    used = Counter(label for text in texts for label in rules.expressions_in(text))
    prompts = sum(len(r["prompts"]) for r in records)
    attached = sum(1 for r in records for p in r["prompts"] if p["attach"])
    return {
        "avg_chars": round(statistics.mean(lengths)), "median_chars": round(statistics.median(lengths)),
        "longest_chars": max(lengths),
        "expressions": [{"name": k, "n": v} for k, v in used.most_common(5)],
        "attach_share": share(attached, prompts),
    }


def picky_view(records, feedback):
    followups = [p["text"] for r in records for p in r["prompts"][0 if r["carried"] else 1:] if p["text"]]
    retries = sum(1 for text in followups if rules.is_retry(text))
    return {
        "retry": retries, "followups": len(followups), "retry_share": share(retries, len(followups)),
        "edits": sum(r["edits"] for r in records), "regens": sum(r["regens"] for r in records),
        "up": feedback.get("up", 0), "down": feedback.get("down", 0),
    }


def tools_view(records, project_count, cloud_calls):
    """tool_calls is every run in the export, so the coding card's count is always a part of it."""
    used = Counter(kind for r in records for kind in r["kinds"])
    total = len(records)
    order = ["search", "attach", "make", "code", "connector", "memory"]
    items = [{"key": k, "n": used[k], "share": share(used[k], total)} for k in order if used[k]]
    return {"items": sorted(items, key=lambda i: -i["n"]), "projects": project_count,
            "tool_calls": sum(sum(r["tools"].values()) for r in records) + cloud_calls}


def coding_view(records, cloud, tz, year):
    """Claude Code sessions found among the conversations, plus cloud sessions if exported."""
    coding = [r for r in records if r["coding"]]
    names = Counter()
    for rec in coding:
        names.update(rec["tools"])
    cloud_sessions, cloud_calls = set(), 0
    for row in cloud.get("rows", []):
        when = local_time(row.get("created_at"), tz) if isinstance(row, dict) else None
        if when is None or (year and when.year != year):
            continue
        if row.get("session_id"):
            cloud_sessions.add(row["session_id"])
        for block in row.get("content") or []:
            if isinstance(block, dict) and block.get("type") == "tool_use" and isinstance(block.get("name"), str):
                cloud_calls += 1
                names[block["name"]] += 1
    runs = 0
    for run in cloud.get("runs", []):
        when = local_time(run.get("started_at"), tz) if isinstance(run, dict) else None
        if when is not None and (not year or when.year == year):
            runs += 1
    if not coding and not cloud_sessions:
        return None
    shown = Counter()
    for name, n in names.items():
        if name not in PLUMBING_TOOLS:
            shown[pretty_tool(name)] += n
    return {
        "sessions": len(coding), "cloud_sessions": len(cloud_sessions),
        "prompts": sum(len(r["prompts"]) for r in coding),
        "tool_calls": sum(sum(r["tools"].values()) for r in coding) + cloud_calls,
        "cloud_calls": cloud_calls,
        "top": [{"name": k, "n": v} for k, v in shown.most_common(5)],
        "routine_runs": runs,
    }


def month_keys(start, end):
    y, m = int(start[:4]), int(start[5:7])
    keys = []
    while "%04d-%02d" % (y, m) <= end[:7]:
        keys.append("%04d-%02d" % (y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return keys


def topics_view(records, assign, date_range):
    """Running monthly totals for the top topics. Unnamed conversations are only counted."""
    per_label, by_month = Counter(), {}
    unnamed = 0
    for rec in records:
        label = assign.get(rec["id"])
        if not label or label.lower() in OTHER_LABELS:
            unnamed += 1
            continue
        per_label[label] += 1
        month = rec["prompts"][0]["at"].strftime("%Y-%m")
        by_month.setdefault(month, Counter())[label] += 1
    if not per_label:
        return None
    labels = [k for k, _ in per_label.most_common(RACE_LABELS)]
    months = month_keys(date_range["start"], date_range["end"])
    running, frames = Counter(), []
    for month in months:
        running.update(by_month.get(month, {}))
        frames.append([running[label] for label in labels])
    named = sum(per_label.values())
    return {
        "labels": labels, "months": months, "frames": frames,
        "top": [{"name": k, "n": v, "share": share(v, named)} for k, v in per_label.most_common(RACE_LABELS)],
        "named": named, "unnamed": unnamed, "flow": flow_view(by_month, months),
    }


def flow_view(by_month, months):
    """The leading topic of each stretch: quarters inside one year, whole years beyond that."""
    by_year = len(months) > 12
    groups = {}
    for month in months:
        key = month[:4] if by_year else "%s-Q%d" % (month[:4], (int(month[5:7]) - 1) // 3 + 1)
        groups.setdefault(key, []).append(month)
    rows = []
    for members in list(groups.values())[-FLOW_YEARS:] if by_year else groups.values():
        tally = Counter()
        for month in members:
            tally.update(by_month.get(month, {}))
        if tally:
            name, n = tally.most_common(1)[0]
            rows.append({"start": members[0], "end": members[-1], "name": name, "n": n,
                         "share": share(n, sum(tally.values()))})
    return {"unit": "year" if by_year else "quarter", "rows": rows}


def sentence_view(active_days, peak_hour, topics):
    """The three facts the closing sentence is put together from: when, about what, how much."""
    top = topics["top"][0] if topics else None
    return {"hour": peak_hour, "days": active_days,
            "topic": top["name"] if top else None, "topic_share": top["share"] if top else None}


def time_spent_view(days, year):
    kept = {d: s for d, s in days.items() if not year or d.startswith(str(year))}
    if not kept:
        return None
    return {"hours": round(sum(kept.values()) / 3600), "days": len(kept), "start": min(kept)}


def build_view(records, extras, options):
    """Assemble the page's data. extras: assign, feedback, projects, time_spent, cloud."""
    ordered = sorted(records, key=lambda r: r["prompts"][0]["at"])
    texts = [p["text"] for r in ordered for p in r["prompts"] if p["text"]]
    rhythm = rhythm_view(ordered)
    depth, role = depth_view(ordered), role_view(texts)
    topics = topics_view(ordered, extras["assign"], rhythm["range"])
    longest = max(ordered, key=lambda r: (len(r["prompts"]), r["replies"]))
    first = ordered[0]["prompts"][0]
    hide = options["hide_text"]
    coding = coding_view(ordered, extras["cloud"], options["tz"], options["year"])
    view = {
        "lang": options["lang"], "year": options["year"], "tz": options["tz_name"],
        "generated": dt.date.today().isoformat(), "topic_source": extras["topic_source"],
        "totals": {"conversations": len(ordered), "messages": sum(len(r["prompts"]) for r in ordered),
                   "replies": sum(r["replies"] for r in ordered), "active_days": len(rhythm["days"])},
        "first": {"date": first["at"].strftime("%Y-%m-%d"),
                  "text": None if hide or not first["text"] else clip(first["text"], FIRST_TEXT_CHARS)},
        "longest": {"title": None if hide else clip(longest["title"], TITLE_CHARS),
                    "date": longest["began"].strftime("%Y-%m-%d"),
                    "prompts": len(longest["prompts"]), "messages": len(longest["prompts"]) + longest["replies"]},
        "depth": depth, "role": role, "habits": habits_view(ordered, texts),
        "picky": picky_view(ordered, extras["feedback"]),
        "tools": tools_view(ordered, extras["projects"], coding["cloud_calls"] if coding else 0),
        "coding": coding,
        "topics": topics, "sentence": sentence_view(len(rhythm["days"]), rhythm["peak_hour"], topics),
        "time_spent": time_spent_view(extras["time_spent"], options["year"]),
    }
    view.update(rhythm)
    if hide and view["latest"]:
        view["latest"] = dict(view["latest"], title=None)
    return view
