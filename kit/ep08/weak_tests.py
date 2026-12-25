"""看起來很完整的測試：每個函式都呼叫了，規則的每一行也都跑過。

它是練習用的反例，所以檔名不叫 test_ 開頭，平常不會被一起執行。
"""
import unittest

from rules import can_move, move, overdue, validate

GOOD = {
    "id": "R-0001", "title": "三樓走廊燈一直閃", "place": "三樓東側走廊", "category": "light",
    "severity": 3, "status": "new", "reporter": "小安", "assignee": None, "evidence": [],
    "created_at": "2026-12-26T09:00:00+08:00", "updated_at": "2026-12-26T09:00:00+08:00",
}
NOTE = {"type": "note", "value": "已換燈管", "at": "2026-12-26T10:00:00+08:00"}


class TestLooksComplete(unittest.TestCase):
    def test_validate(self):
        self.assertIsInstance(validate(GOOD), list)
        self.assertIsInstance(validate({}), list)
        self.assertIsInstance(validate({**GOOD, "status": "done"}), list)

    def test_can_move(self):
        self.assertIsNotNone(can_move(GOOD, "unknown"))
        self.assertIsNotNone(can_move(GOOD, "done"))
        self.assertIsNotNone(can_move(GOOD, "assigned"))
        self.assertIsNotNone(can_move({**GOOD, "status": "doing", "assignee": "水電維修"}, "done"))

    def test_move(self):
        now = "2026-12-26T10:00:00+08:00"
        assigned = move(GOOD, "assigned", now, assignee="水電維修")
        move(assigned, "new", now)
        doing = move(assigned, "doing", now)
        self.assertEqual(move(doing, "done", now, evidence=NOTE)["status"], "done")
        with self.assertRaises(ValueError):
            move(GOOD, "done", now)

    def test_overdue(self):
        self.assertIsNotNone(overdue(GOOD, "2026-12-26T10:00:00+08:00"))
        self.assertIsNotNone(overdue({**GOOD, "status": "done"}, "2026-12-26T10:00:00+08:00"))


if __name__ == "__main__":
    unittest.main()
