"""Tests run on the made-up sample export, so no real conversation is needed.

  python3 -m unittest discover -s tests
"""
import datetime as dt
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "claude-recap"
sys.path.insert(0, str(SKILL / "scripts"))

import load_export  # noqa: E402
import metrics  # noqa: E402
import rules  # noqa: E402
import sample_export  # noqa: E402

YEAR = 2026
UTC = dt.timezone.utc
RECAP = str(SKILL / "scripts" / "recap.py")


def sample_view(lang="ko", hide_text=False):
    sample = sample_export.make(lang, YEAR)
    records = [r for r in (metrics.summarize(c, UTC, YEAR) for c in sample["conversations"]) if r]
    extras = {key: sample[key] for key in ("assign", "feedback", "projects", "time_spent", "cloud")}
    extras["topic_source"] = "claude"
    options = {"tz": UTC, "tz_name": "UTC", "year": YEAR, "lang": lang, "hide_text": hide_text}
    return sample, metrics.build_view(records, extras, options)


def longest_run(days):
    best = run = 0
    last = None
    for day in sorted(days):
        run = run + 1 if last and (day - last).days == 1 else 1
        best, last = max(best, run), day
    return best


class SampleExport(unittest.TestCase):
    def test_same_arguments_give_the_same_export(self):
        self.assertEqual(sample_export.make("ko", YEAR), sample_export.make("ko", YEAR))

    def stamps(self, **kwargs):
        sample = sample_export.make("en", **kwargs)
        return [m["created_at"] for c in sample["conversations"] for m in c["chat_messages"]]

    def test_nothing_is_dated_after_the_end(self):
        stamps = self.stamps(year=YEAR, end=dt.date(YEAR, 2, 10))
        self.assertTrue(stamps)
        self.assertLess(max(stamps), "%d-02-11" % YEAR)

    def test_a_full_year_stays_inside_the_year(self):
        stamps = self.stamps(year=YEAR)
        self.assertEqual({s[:4] for s in stamps}, {str(YEAR)})

    def test_an_end_before_the_year_still_gives_an_export(self):
        stamps = self.stamps(year=YEAR + 1, end=dt.date(YEAR, 6, 1))
        self.assertEqual({s[:10] for s in stamps}, {"%d-01-01" % (YEAR + 1)})

    def test_a_three_day_year(self):
        stamps = self.stamps(year=YEAR, end=dt.date(YEAR, 1, 3))
        self.assertLess(max(stamps), "%d-01-04" % YEAR)


class Totals(unittest.TestCase):
    """The page's totals against a count made straight from the export."""

    @classmethod
    def setUpClass(cls):
        cls.sample, cls.view = sample_view()
        cls.sent = [m for c in cls.sample["conversations"] for m in c["chat_messages"] if m["sender"] == "human"]

    def test_conversations_and_messages(self):
        self.assertEqual(self.view["totals"]["conversations"], len(self.sample["conversations"]))
        self.assertEqual(self.view["totals"]["messages"], len(self.sent))

    def test_active_days_and_streak(self):
        days = {dt.date.fromisoformat(m["created_at"][:10]) for m in self.sent}
        self.assertEqual(self.view["totals"]["active_days"], len(days))
        self.assertEqual(self.view["streak"]["len"], longest_run(days))
        self.assertGreaterEqual(self.view["streak"]["len"], sample_export.STREAK_DAYS)

    def test_first_question_is_the_earliest_one(self):
        self.assertEqual(self.view["first"]["text"], sample_export.PROMPTS["ko"]["first"])

    def test_tool_total_covers_the_coding_card(self):
        self.assertGreaterEqual(self.view["tools"]["tool_calls"], self.view["coding"]["tool_calls"])

    def test_hide_text_removes_every_real_sentence(self):
        _sample, hidden = sample_view(hide_text=True)
        self.assertIsNone(hidden["first"]["text"])
        self.assertIsNone(hidden["longest"]["title"])
        self.assertIsNone(hidden["latest"]["title"])


class TypeAxes(unittest.TestCase):
    def sides(self, long_share, ask, delegate, night, morning, top_two):
        hours = [0] * 24
        hours[22], hours[8] = night, morning
        role = {"ask": ask, "delegate": delegate, "ask_share": ask / (ask + delegate) if ask + delegate else 0.0}
        topics = None if top_two is None else {"top_two_share": top_two}
        return [a["side"] for a in metrics.type_view({"long_share": long_share}, role, hours, topics)["axes"]]

    def test_sample_person_is_tdnf(self):
        _sample, view = sample_view()
        self.assertEqual([a["side"] for a in view["type"]["axes"]], ["b", "a", "b", "a"])

    def test_45_to_55_is_even(self):
        self.assertEqual(self.sides(0.44, 45, 55, 55, 45, 0.44), ["a", "m", "m", "b"])
        self.assertEqual(self.sides(0.56, 56, 44, 44, 56, 0.50), ["b", "b", "a", "m"])

    def test_axes_without_data_are_even(self):
        self.assertEqual(self.sides(0.0, 0, 0, 0, 0, None)[1:], ["m", "m", "m"])


class Rules(unittest.TestCase):
    def test_role_tells_asking_from_handing_off(self):
        self.assertEqual(rules.role_of("이 문단을 절반으로 줄여줘."), (1.0, 0.0))
        self.assertEqual(rules.role_of("이 표현은 어때?")[0], 0.0)
        self.assertEqual(rules.role_of("Give me five title options."), (1.0, 0.0))
        self.assertEqual(rules.role_of("ㅇㅇ"), (0.0, 0.0))

    def test_retry(self):
        self.assertTrue(rules.is_retry("아니, 다시 써줘."))
        self.assertTrue(rules.is_retry("No, write it again."))
        self.assertFalse(rules.is_retry("고마워"))

    def test_sensitive_titles_are_never_named(self):
        self.assertIsNone(rules.fallback_topic("Finding a therapist", "en"))
        self.assertEqual(rules.fallback_topic("Capital of France", "en"), "Other")
        self.assertEqual(rules.fallback_topic("파이썬 코드 리뷰", "ko"), "코딩")


class Loading(unittest.TestCase):
    def test_parse_time_accepts_short_fractions(self):
        when = load_export.parse_time("2026-03-01T10:20:30.12345Z")
        self.assertEqual((when.hour, when.microsecond, when.utcoffset()), (10, 123450, dt.timedelta(0)))
        self.assertIsNone(load_export.parse_time("not a time"))


class CommandLine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        cls.sample = sample_export.make("en", YEAR)
        cls.zip = cls.dir / "conversations-000.zip"
        with zipfile.ZipFile(cls.zip, "w") as archive:
            archive.writestr("conversations.json", json.dumps(cls.sample["conversations"]))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_recap(self, *args):
        return subprocess.run([sys.executable, RECAP, *args], capture_output=True, text=True, cwd=str(self.dir))

    def test_titles_then_build(self):
        titles = self.run_recap("titles", "--input", str(self.zip), "--year", str(YEAR), "--tz", "UTC")
        self.assertEqual(titles.returncode, 0, titles.stderr)
        rows = json.loads((self.dir / "titles.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), len(self.sample["conversations"]))
        topics = {"Sorted": [row["id"] for row in rows[:150]], "-": [row["id"] for row in rows[150:]]}
        (self.dir / "topics.json").write_text(json.dumps(topics), encoding="utf-8")
        built = self.run_recap("build", "--input", str(self.zip), "--year", str(YEAR), "--tz", "UTC", "--lang", "en",
                               "--topics", "topics.json", "--out", "recap.html", "--json", "view.json")
        self.assertEqual(built.returncode, 0, built.stderr)
        view = json.loads((self.dir / "view.json").read_text(encoding="utf-8"))
        self.assertEqual(view["topics"]["named"], 150)
        self.assertEqual(view["topics"]["top"][0]["name"], "Sorted")
        page = (self.dir / "recap.html").read_text(encoding="utf-8")
        self.assertNotIn("/*__RECAP_DATA__*/null", page)
        payload = page.split("const D = ", 1)[1].split(";\nconst L", 1)[0]
        self.assertNotIn("<", payload)
        self.assertEqual(json.loads(payload)["totals"], view["totals"])

    def test_output_never_prints_message_text(self):
        built = self.run_recap("build", "--input", str(self.zip), "--year", str(YEAR), "--tz", "UTC", "--out", "quiet.html")
        self.assertEqual(built.returncode, 0, built.stderr)
        for text in sample_export.PROMPTS["en"]["delegate"]:
            self.assertNotIn(text, built.stdout + built.stderr)

    def test_a_year_without_conversations_exits_1(self):
        self.assertEqual(self.run_recap("build", "--input", str(self.zip), "--year", "1999").returncode, 1)

    def test_a_file_that_is_no_export_exits_2(self):
        other = self.dir / "notes.txt"
        other.write_text("hello", encoding="utf-8")
        self.assertEqual(self.run_recap("build", "--input", str(other)).returncode, 2)

    def test_demo_builds_for_any_year(self):
        for year in (YEAR, dt.date.today().year + 1):
            demo = self.run_recap("demo", "--lang", "ko", "--year", str(year), "--out", "demo.html")
            self.assertEqual(demo.returncode, 0, demo.stderr)
            self.assertIn('"sample": true', (self.dir / "demo.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
