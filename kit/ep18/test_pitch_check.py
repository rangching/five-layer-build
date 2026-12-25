"""pitch_check.py 的測試。執行：python3 -m unittest test_pitch_check"""
import tempfile
import unittest
from pathlib import Path

import pitch_check as pc


class Script(unittest.TestCase):
    def test_字數算法(self):
        self.assertEqual(pc.words("對了 11 題，用 AI。"), 8)      # 對了 2、11 是 2、題 1、用 1、AI 算 2

    def test_剛好四點五字可以_多一個字不行(self):
        self.assertEqual(pc.check_script("[0:00-0:10] " + "字" * 45)[0], [])
        self.assertEqual(len(pc.check_script("[0:00-0:10] " + "字" * 46)[0]), 1)

    def test_時間有空隙(self):
        self.assertIn("沒有接上", pc.check_script("[0:00-0:10] 好\n[0:12-0:20] 好")[0][0])

    def test_剛好三分鐘可以_超過一秒不行(self):
        self.assertEqual(pc.check_script("[0:00-3:00] 好")[0], [])
        self.assertIn("超過", pc.check_script("[0:00-3:01] 好")[0][0])


class Files(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "docs").mkdir()
        self.write("evidence.md", "## E-01 問題\n結果：45％\n限制：虛構\n")

    def write(self, name, text):
        (self.root / "docs" / name).write_text(text, encoding="utf-8")

    def test_有比例沒編號會被抓到(self):
        self.write("proposal.md", "效率提升 80％\n有 45％ 寫不清楚（E-01）\n先訪談 5 位使用者")
        self.assertEqual(pc.check_numbers(self.root), ["第 1 行有數字，沒有證據編號"])

    def test_編號查不到會被抓到(self):
        self.write("proposal.md", "通過率 90％（E-09）")
        self.assertEqual(pc.check_numbers(self.root), ["第 1 行的 E-09 不在 evidence.md"])

    def test_權重抄錯(self):
        self.write("scorecard.csv", "comp,stage,criterion,weight,self,evidence,gap\nx,初賽,甲,60,5,E-01,\nx,初賽,乙,30,5,無,\n")
        self.assertEqual(pc.check_card(self.root), ["x 初賽的權重加起來是 90"])

    def test_替身的成績不能交件(self):
        self.write("evidence.md", "## E-04 建議\n怎麼重現：python3 eval/run_eval.py\n模型：FakeModel\n結果：11／15\n")
        self.assertEqual(pc.check_real(self.root), ["E-04 是替身跑出來的，接上真的模型要重考"])

    def test_只刪掉替身兩個字_還是不能交件(self):
        self.write("evidence.md", "## E-04 建議\n怎麼重現：python3 eval/run_eval.py\n結果：11／15\n")
        self.assertEqual(pc.check_real(self.root), ["E-04 沒寫是哪個模型回答的"])

    def test_證據拿掉了_腳本還在講替身的成績(self):
        self.write("evidence.md", "## E-02 測試\n結果：78 個\n")
        self.write("video_script.md", "[0:00-0:10] 替身對了十一題")
        self.assertEqual(pc.check_real(self.root), ["docs/video_script.md 還提到替身，改成重考後的成績或拿掉那段"])

    def test_真的模型重考過_就可以(self):
        self.write("evidence.md", "## E-04 建議\n怎麼重現：python3 eval/run_eval.py\n模型：某某模型 8B，2027-01-10 重考\n結果：12／15\n")
        self.assertEqual(pc.check_real(self.root), [])

    def test_虛構的證據(self):
        self.assertEqual(pc.check_real(self.root), ["E-01 是虛構的練習資料，要換成真的"])


if __name__ == "__main__":
    unittest.main()
