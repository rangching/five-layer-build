"""紀錄本和追蹤圖的測試。寫到暫存資料夾，不碰真的紀錄。"""
import json
import tempfile
import unittest
from pathlib import Path

import logbook
import trace_view

AT = "2026-12-26T09:00:00.000+08:00"


class TestLogbook(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.old_path = logbook.LOG_PATH
        logbook.LOG_PATH = Path(self.folder.name) / "test.jsonl"

    def tearDown(self):
        logbook.LOG_PATH = self.old_path
        self.folder.cleanup()

    def test_one_event_is_one_line(self):
        logbook.log("a", "T-1")
        logbook.log("b", "T-1", report_id="R-0001")
        lines = logbook.LOG_PATH.read_text(encoding="utf-8").splitlines()
        self.assertEqual([json.loads(x)["event"] for x in lines], ["a", "b"])

    def test_every_line_has_four_fields(self):
        self.assertLessEqual({"ts", "trace_id", "event", "level"}, set(logbook.log("a", "T-1")))

    def test_personal_fields_are_masked(self):
        line = logbook.log("a", "T-1", reporter="小安", phone="0912345678")
        self.assertEqual((line["reporter"], line["phone"]), ("［已遮蔽］", "［已遮蔽］"))

    def test_phone_and_email_inside_text_are_masked(self):
        line = logbook.log("a", "T-1", note="電話 0912-345-678，信箱 an@example.com")
        self.assertEqual(line["note"], "電話 ［電話］，信箱 ［信箱］")

    def test_unknown_level_is_refused(self):
        with self.assertRaises(ValueError):
            logbook.log("a", "T-1", level="bad")


class TestTraceView(unittest.TestCase):
    def test_child_is_drawn_under_parent(self):
        items = [dict(ts=AT, trace_id="T-1", event="first", level="info", span="a"),
                 dict(ts=AT, trace_id="T-1", event="second", level="warn", parent="a", ok=False)]
        rows = trace_view.tree(items).splitlines()
        self.assertEqual(rows[1], "     0  first")
        self.assertEqual(rows[2], "     0  └─ [warn] second  ok=false")

    def test_filter_needs_every_condition(self):
        items = [dict(severity=3), dict(overdue=True)]
        self.assertTrue(trace_view.matches(items, {"severity": "3", "overdue": "true"}))
        self.assertFalse(trace_view.matches(items, {"severity": "3", "overdue": "false"}))

    def test_practice_log_has_no_personal_fields(self):
        lines = trace_view.read_log(Path(__file__).parent / "data" / "app.log.jsonl")
        self.assertFalse(logbook.BLOCKED & {key for line in lines for key in line})


if __name__ == "__main__":
    unittest.main()
