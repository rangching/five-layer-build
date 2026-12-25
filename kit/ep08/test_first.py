"""第一個測試：沒有證據，就不能結案（AC-05）。"""
import unittest

from rules import can_move


class TestFirst(unittest.TestCase):
    def test_no_evidence_no_closing(self):
        report = {"status": "doing", "assignee": "水電維修", "evidence": []}   # 準備：處理中，沒有證據
        ok, reason = can_move(report, "done")                                  # 動手：想改成已結案
        self.assertFalse(ok)                                                   # 檢查：應該被擋下
        self.assertEqual(reason, "還沒有證據，不能結案")                       # 檢查：原因要說清楚


if __name__ == "__main__":
    unittest.main()
