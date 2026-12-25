"""voice_check.py 的測試。執行：python3 -m unittest test_voice_check"""
import json
import unittest
from pathlib import Path

import rules
import voice_check

DATA = Path(__file__).resolve().parent / "data"
NOW = "2026-12-26T14:00:00+08:00"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


class VoiceCheck(unittest.TestCase):
    def test_好的樣本三項都通過(self):
        self.assertTrue(all(ok for ok, _ in voice_check.check(load("voice_good.json"))))

    def test_壞的樣本三項都被抓到(self):
        self.assertEqual([ok for ok, _ in voice_check.check(load("voice_bad.json"))], [False, False, False])

    def test_聽錯樓層抓不到(self):
        report = dict(load("voice_good.json"), place="十樓走廊")      # 他說的其實是四樓
        self.assertTrue(all(ok for ok, _ in voice_check.check(report)))

    def test_現場照當證據_沒修也能結案(self):
        """這就是 evidence 要留空的原因：結案檢查只看有沒有，不看是哪一種照片。"""
        before = {"type": "photo", "value": "R-0006-before.jpg", "at": NOW}
        report = dict(load("voice_good.json"), evidence=[before])
        report = rules.move(report, "assigned", NOW, assignee="水電維修")
        report = rules.move(report, "doing", NOW)
        self.assertEqual(rules.can_move(report, "done"), (True, "可以"))

    def test_證據留空_沒修不能結案(self):
        report = rules.move(load("voice_good.json"), "assigned", NOW, assignee="水電維修")
        report = rules.move(report, "doing", NOW)
        self.assertEqual(rules.can_move(report, "done")[0], False)


if __name__ == "__main__":
    unittest.main()
