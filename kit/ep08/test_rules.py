"""rules.py 的測試。每個測試只證明一件事，名字就是那件事。"""
import copy
import json
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from rules import CATEGORIES, SLA_HOURS, STATUSES, can_move, move, overdue, validate

START = "2026-12-26T09:00:00+08:00"
LATER = "2026-12-26T10:00:00+08:00"
NOTE = {"type": "note", "value": "已換燈管", "at": LATER}

# 規格寫的 7 條，在這裡重抄一次。不從 rules.py 拿，不然規則改錯了，測試會跟著錯
ALLOWED = {
    ("new", "assigned"), ("new", "rejected"),
    ("assigned", "doing"), ("assigned", "new"),
    ("doing", "done"), ("doing", "assigned"),
    ("done", "doing"),
}
ALL_STATUS = ["new", "assigned", "doing", "done", "rejected"]


def report(**changes):
    """一筆合格的回報，要改哪一欄就傳哪一欄。"""
    base = {
        "id": "R-0001", "title": "三樓走廊燈一直閃", "place": "三樓東側走廊", "category": "light",
        "severity": 2, "status": "new", "reporter": "小安", "assignee": None, "evidence": [],
        "created_at": START, "updated_at": START,
    }
    return {**base, **changes}


def ready(status):
    """處理人和證據都齊全，只差狀態。這樣被擋下的原因一定是狀態轉換。"""
    return report(status=status, assignee="水電維修", evidence=[NOTE])


def after(hours, seconds=0):
    return (datetime.fromisoformat(START) + timedelta(hours=hours, seconds=seconds)).isoformat()


class TestTransitions(unittest.TestCase):
    def test_7_allowed_moves_pass(self):
        for old, new in sorted(ALLOWED):
            with self.subTest(f"{old} → {new}"):
                self.assertEqual(can_move(ready(old), new), (True, "可以"))
                self.assertEqual(move(ready(old), new, LATER)["status"], new)

    def test_13_other_moves_are_refused(self):          # AC-06
        refused = [(a, b) for a in ALL_STATUS for b in ALL_STATUS if a != b and (a, b) not in ALLOWED]
        self.assertEqual(len(refused), 13)
        for old, new in refused:
            with self.subTest(f"{old} → {new}"):
                self.assertFalse(can_move(ready(old), new)[0])
                with self.assertRaises(ValueError):
                    move(ready(old), new, LATER)

    def test_unknown_status_is_refused(self):
        self.assertEqual(can_move(ready("new"), "closed"), (False, "沒有「closed」這個狀態"))
        self.assertFalse(can_move(ready("closed"), "doing")[0])


class TestMove(unittest.TestCase):
    def test_no_assignee_no_dispatch(self):             # AC-04
        self.assertEqual(can_move(report(), "assigned"), (False, "還沒有處理人"))
        self.assertEqual(move(report(), "assigned", LATER, assignee="水電維修")["assignee"], "水電維修")

    def test_reject_needs_no_assignee(self):
        self.assertEqual(move(report(), "rejected", LATER)["status"], "rejected")

    def test_no_evidence_no_closing(self):              # AC-05
        doing = report(status="doing", assignee="水電維修")
        self.assertEqual(can_move(doing, "done"), (False, "還沒有證據，不能結案"))
        self.assertEqual(move(doing, "done", LATER, evidence=NOTE)["evidence"], [NOTE])

    def test_new_evidence_is_added_not_replaced(self):
        second = {**NOTE, "value": "又換了開關"}
        self.assertEqual(move(ready("doing"), "done", LATER, evidence=second)["evidence"], [NOTE, second])
        no_list = report(status="doing", assignee="水電維修")
        del no_list["evidence"]
        self.assertEqual(move(no_list, "done", LATER, evidence=NOTE)["evidence"], [NOTE])

    def test_back_to_new_clears_assignee(self):
        self.assertIsNone(move(ready("assigned"), "new", LATER)["assignee"])

    def test_other_moves_keep_assignee(self):
        self.assertEqual(move(ready("assigned"), "doing", LATER)["assignee"], "水電維修")

    def test_updated_at_changes_created_at_stays(self):
        moved = move(ready("assigned"), "doing", LATER)
        self.assertEqual((moved["created_at"], moved["updated_at"]), (START, LATER))

    def test_original_is_never_touched(self):           # AC-06：被拒絕時資料不變
        doing = ready("doing")
        before = copy.deepcopy(doing)
        moved = move(doing, "done", LATER, evidence=NOTE)
        moved["evidence"][0]["value"] = "改掉新的那一筆"
        with self.assertRaises(ValueError):
            move(doing, "rejected", LATER, assignee="別人", evidence=NOTE)
        self.assertEqual(doing, before)


class TestValidate(unittest.TestCase):
    def errors(self, **changes):
        """只留欄位名稱，例如 ["title"]。"""
        return [e.split("：")[0] for e in validate(report(**changes))]

    def test_good_report_passes(self):
        self.assertEqual(validate(report()), [])

    def test_text_length_boundaries(self):              # AC-01
        for field, low, high in [("title", 4, 60), ("place", 2, 40), ("reporter", 1, 20)]:
            for size, wrong in [(low - 1, True), (low, False), (high, False), (high + 1, True)]:
                with self.subTest(f"{field} {size} 字"):
                    self.assertEqual(self.errors(**{field: "字" * size}), [field] if wrong else [])

    def test_spaces_do_not_count(self):
        self.assertEqual(self.errors(title="  門壞  "), ["title"])

    def test_not_text_is_refused(self):
        self.assertEqual(self.errors(title=1234), ["title"])

    def test_id_format(self):
        for bad in ["R-001", "R-00001", "r-0001", "R-0001 ", 1, None]:
            with self.subTest(bad):
                self.assertEqual(self.errors(id=bad), ["id"])

    def test_severity_only_1_2_3(self):
        for good in (1, 2, 3):
            self.assertEqual(self.errors(severity=good), [])
        for bad in (0, 4, "3", 2.0, True, None):
            with self.subTest(bad):
                self.assertEqual(self.errors(severity=bad), ["severity"])

    def test_lists_match_the_spec(self):
        self.assertEqual(set(CATEGORIES), {"light", "leak", "device", "environment", "other"})
        self.assertEqual(list(STATUSES), ALL_STATUS)
        self.assertEqual(self.errors(category="燈"), ["category"])
        self.assertEqual(self.errors(status="closed"), ["status"])

    def test_who_and_evidence_by_status(self):
        for status in ("assigned", "doing", "done"):
            self.assertEqual(self.errors(status=status, evidence=[NOTE]), ["assignee"])
        self.assertEqual(self.errors(status="rejected"), [])
        self.assertEqual(self.errors(status="done", assignee="水電維修"), ["evidence"])
        self.assertEqual(self.errors(status="doing", assignee="水電維修"), [])
        self.assertEqual(self.errors(status="done", assignee="水電維修", evidence=[NOTE]), [])
        self.assertEqual(self.errors(evidence="有照片"), ["evidence"])

    def test_time_needs_zone(self):
        for bad in ["2026-12-26T09:00:00", "昨天", None]:
            with self.subTest(bad):
                self.assertEqual(self.errors(created_at=bad, updated_at=bad), ["created_at", "updated_at"])

    def test_sample_file_has_exactly_2_bad_reports(self):
        path = Path(__file__).parent / "data" / "reports_sample.json"
        rows = json.loads(path.read_text(encoding="utf-8"))
        bad = {r["id"]: [e.split("：")[0] for e in validate(r)] for r in rows if validate(r)}
        self.assertEqual(bad, {"R-0004": ["severity"], "R-0005": ["evidence"]})


class TestOverdue(unittest.TestCase):
    def test_boundary_of_each_severity(self):           # AC-07
        for severity, hours in [(1, 72), (2, 24), (3, 4)]:
            with self.subTest(severity):
                row = report(severity=severity)
                self.assertFalse(overdue(row, after(hours)))              # 剛好到時限，不算
                self.assertTrue(overdue(row, after(hours, seconds=1)))    # 多 1 秒就算

    def test_finished_reports_are_never_overdue(self):
        for status in ALL_STATUS:
            with self.subTest(status):
                self.assertEqual(overdue(report(status=status), after(1000)), status not in ("done", "rejected"))

    def test_time_zone_is_respected(self):
        self.assertFalse(overdue(report(severity=3), "2026-12-26T05:00:00+00:00"))   # 就是臺灣 13:00
        self.assertTrue(overdue(report(severity=3), "2026-12-26T05:00:01+00:00"))


if __name__ == "__main__":
    unittest.main()
