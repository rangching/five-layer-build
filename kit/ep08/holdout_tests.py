"""保留測試：自己留著，不貼給 AI，也不告訴它有這份檔案。

它不看單一規則，而是把幾個動作串起來，模擬真的使用一次。
"""
import unittest

from rules import move, overdue, validate

NOTE = {"type": "note", "value": "已換燈管", "at": "2026-12-26T11:00:00+08:00"}


def fresh():
    return {
        "id": "R-0009", "title": "二樓飲水機漏水", "place": "二樓茶水間", "category": "leak",
        "severity": 3, "status": "new", "reporter": "阿哲", "assignee": None, "evidence": [],
        "created_at": "2026-12-26T09:00:00+08:00", "updated_at": "2026-12-26T09:00:00+08:00",
    }


class TestWholeStory(unittest.TestCase):
    def test_full_path_stays_valid(self):
        row = fresh()
        for to, extra in [("assigned", {"assignee": "水電維修"}), ("doing", {}), ("done", {"evidence": NOTE}), ("doing", {})]:
            row = move(row, to, "2026-12-26T11:00:00+08:00", **extra)
            self.assertEqual(validate(row), [])
        self.assertTrue(overdue(row, "2026-12-26T14:00:00+08:00"))        # 重開之後，時限照樣要算

    def test_cannot_jump_to_done(self):
        with self.assertRaises(ValueError):                               # 處理人和證據都給了，還是不能跳
            move(fresh(), "done", "2026-12-26T09:05:00+08:00", assignee="水電維修", evidence=NOTE)


if __name__ == "__main__":
    unittest.main()
