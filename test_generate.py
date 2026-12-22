import json
import unittest
from datetime import date
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

from generate import GROUPS, build, classify, normalize, week_start


def snapshot():
    return {
        "title": "27.12-2.1",
        "scraped_at": "2027-01-01T09:00:00+00:00",
        "days": [
            {"day": "שבת", "sessions": [
                {"time": "5:30", "group": "כל הקבוצות", "location": "שיעורי בית"},
            ]},
            {"day": "שני", "sessions": [
                {"time": "20:30", "group": "פנו דרך חיפה : אימון", "location": "<park>"},
                {"time": "06:00", "group": "חדש", "location": "A & B"},
            ]},
        ],
    }


class ScheduleTests(unittest.TestCase):
    def test_dates_and_sort(self):
        feed = normalize(snapshot())
        self.assertEqual(feed["week_start"], "2026-12-27")
        self.assertEqual(feed["week_end"], "2027-01-02")
        self.assertEqual([s["starts_at"] for s in feed["sessions"]], [
            "2026-12-28T06:00:00+02:00", "2026-12-28T20:30:00+02:00",
            "2027-01-02T05:30:00+02:00",
        ])
        self.assertIsNone(feed["sessions"][-1]["location"])

    def test_summer_and_cross_month(self):
        data = snapshot()
        data.update(title="לוח 9–15.8", scraped_at="2026-08-10T00:00:00+00:00")
        self.assertEqual(normalize(data)["sessions"][0]["starts_at"], "2026-08-10T06:00:00+03:00")
        self.assertEqual(week_start("26.4-2.5", date(2026, 5, 1)), date(2026, 4, 26))

    def test_group_labels(self):
        self.assertEqual(classify("טבעון/רמת ישי/ מגידו- נפח")[0], "tivon")
        self.assertEqual(classify("פנו דרך חיפה : אימון"), ("haifa", "חיפה", "אימון"))
        self.assertIsNone(classify("חדש")[0])

    def test_invalid_snapshot(self):
        for change in (dict(title="missing"), dict(days=[])):
            with self.assertRaises(ValueError):
                normalize({**snapshot(), **change})

    def test_static_pages_match_feeds(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            build(snapshot(), root)
            for group in [None, *GROUPS]:
                prefix = f"groups/{group}" if group else "schedule"
                page = f"groups/{group}/index.html" if group else "index.html"
                html = (root / page).read_text()
                feed = json.loads((root / (prefix + ".json")).read_text())
                expected = ["all"] if group else [None, "haifa", "all"]
                if group == "haifa":
                    expected.insert(0, "haifa")
                self.assertEqual([s["group_id"] for s in feed["sessions"]], expected)
                self.assertIn(f'href="/{prefix}.json"', html)
                self.assertEqual(html.count("<article"), len(expected))
                for session in feed["sessions"]:
                    self.assertIn(session["starts_at"], html)
                    self.assertIn(escape(session["original_label"]), html)
                    self.assertIn(escape(session["location"] or session["instructions"]), html)

    def test_hasadot_feed_and_group_isolation(self):
        data = snapshot()
        data["days"].extend([
            {"day": "ראשון", "sessions": [
                {"time": "05:30", "group": "פנו דרך השדות: אימון אינטרוולים",
                 "location": "קרוס פיט גבת"}]},
            {"day": "רביעי", "sessions": [
                {"time": "20:00", "group": "פנו דרך השדות: ריצת נפח של אמצע השבוע.",
                 "location": "קרוס פיט גבת"}]},
        ])
        with TemporaryDirectory() as folder:
            root = Path(folder)
            build(data, root)
            feed = json.loads((root / "groups/hasadot.json").read_text())
            self.assertEqual([s["group_id"] for s in feed["sessions"]],
                             ["hasadot", "hasadot", "all"])
            self.assertEqual([(s["starts_at"], s["location"]) for s in feed["sessions"][:2]], [
                ("2026-12-27T05:30:00+02:00", "קרוס פיט גבת"),
                ("2026-12-30T20:00:00+02:00", "קרוס פיט גבת"),
            ])
            self.assertEqual((root / "groups/hasadot/index.html").read_text().count("קרוס פיט גבת"), 2)
            self.assertIn('href="/groups/hasadot/"', (root / "index.html").read_text())
            self.assertNotIn("קרוס פיט גבת", (root / "groups/amakim.json").read_text())

    def test_upcoming_and_week_replacement(self):
        from datetime import datetime
        with TemporaryDirectory() as folder:
            root = Path(folder)
            group = root / "groups/haifa"
            def run(instant):
                build(snapshot(), root, now=datetime.fromisoformat(instant))
                return json.loads((group / "next.json").read_text())["next_session"]
            self.assertEqual(run("2026-12-28T18:29:00+00:00")["location"], "<park>")
            self.assertEqual(run("2026-12-28T18:30:00+00:00")["instructions"], "שיעורי בית")
            self.assertIsNone(run("2027-01-02T06:00:00+02:00"))
            self.assertIn("אין אימונים", (group / "next.txt").read_text())
            build(dict(snapshot(), title="3-9.1"), root)
            current = json.loads((group / "schedule.json").read_text())
            self.assertEqual(current["week_start"], "2027-01-03")
            self.assertFalse(list(root.rglob("history")))

    def test_preview_scope(self):
        from build_preview import render_preview
        with TemporaryDirectory() as folder:
            root = Path(folder)
            source = json.dumps(snapshot())
            (root / "schedule.json").write_text(source)
            render_preview(root)
            self.assertEqual((root / "schedule.json").read_text(), source)
            self.assertEqual({p.name for p in root.iterdir()}, {"preview", "schedule.json"})
            for key in GROUPS:
                group = root / "preview/groups" / key
                html = (group / "index.html").read_text()
                self.assertIn('href="/preview/?all"', html)
                self.assertIn('src="/preview/app.js"', html)
                self.assertIn('noindex', html)
                self.assertEqual((group / "schedule.json").read_bytes(),
                                 group.with_suffix(".json").read_bytes())
                self.assertIn("שיעורי בית", (group / "schedule.md").read_text())
            (root / "preview/redirect").symlink_to(root)
            with self.assertRaises(ValueError):
                render_preview(root)

    def test_hourly_changes_only(self):
        from datetime import datetime
        with TemporaryDirectory() as folder:
            root = Path(folder)
            data = snapshot()

            def publish(time):
                now = datetime.fromisoformat("2026-12-28T" + time + "+02:00")
                build(dict(data, scraped_at=now.isoformat()), root, now=now)
                return {str(p.relative_to(root)): p.read_bytes()
                        for p in root.rglob("*") if p.is_file()}

            before = publish("18:00")
            self.assertEqual(before, publish("19:00"))
            after = publish("21:00")
            self.assertEqual({p for p in before if before[p] != after[p]},
                             {"groups/haifa/next.json", "groups/haifa/next.txt"})
            self.assertIn("<park>", after["groups/haifa/next.txt"].decode())
            self.assertEqual(after, publish("22:00"))
            data["days"][1]["sessions"][0]["location"] = "new park"
            changed = publish("23:00")
            self.assertIn("new park", changed["groups/haifa/next.txt"].decode())
            self.assertNotEqual(after["schedule.json"], changed["schedule.json"])
