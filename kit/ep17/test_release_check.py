"""上線檢查、備份、錯誤預算的測試。全部在暫存資料夾進行，不碰真的 station.db。

執行：python3 -m unittest test_release_check
"""
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import backup
import budget
import release_check as rc


class Temp(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def make_db(self, name="station.db", rows=2):
        with closing(sqlite3.connect(self.root / name)) as db, db:
            db.execute("CREATE TABLE reports (id TEXT)")
            db.execute("CREATE TABLE evidence (id INTEGER)")
            db.executemany("INSERT INTO reports VALUES (?)", [(f"R-{n:04d}",) for n in range(rows)])
        return self.root / name


class Checks(Temp):
    def test_文件不存在_沒填完_填完(self):
        self.assertFalse(rc.check_runbook(self.root)[0])
        words = "負責人 備援 判斷 停止 還原 通知 演練"
        self.write("docs/runbook.md", words + "：（待填）")
        self.assertEqual(rc.check_runbook(self.root), (False, "docs/runbook.md 還有 1 個（待填）"))
        self.write("docs/runbook.md", words)
        self.assertTrue(rc.check_runbook(self.root)[0])

    def test_抓到金鑰_但不把內容印出來(self):
        fake = "sk-" + "a1B2" * 8                       # 拆開寫，這個測試檔自己才不會被抓
        self.write("web/app.js", f"const k = '{fake}';")
        ok, detail = rc.check_secrets(self.root)
        self.assertFalse(ok)
        self.assertIn("web/app.js 第 1 行，像是 API 金鑰", detail)
        self.assertNotIn(fake, detail)
        self.write("web/app.js", "")
        self.write(".env", "A=1")                       # 放鑰匙的檔案：寫進 .gitignore 才算過
        self.assertEqual(rc.check_secrets(self.root), (False, ".env 沒有寫進 .gitignore"))
        self.write(".gitignore", ".env\n")
        self.assertTrue(rc.check_secrets(self.root)[0])

    def test_沒有固定樣子的密碼抓不到(self):
        self.write("note.md", "資料庫的密碼是我家貓的生日")
        self.assertTrue(rc.check_secrets(self.root)[0])

    def test_規格少一條就不過(self):
        self.write("docs/spec.md", "不做清單 " + " ".join(f"AC-{n:02d}" for n in range(1, 8)))
        self.assertEqual(rc.check_spec(self.root), (False, "docs/spec.md 缺少：AC-08"))

    def test_一個測試都沒有也算沒過(self):
        self.assertFalse(rc.check_tests(self.root)[0])

    def test_測試失敗就沒過(self):
        self.write("test_bad.py", "import unittest\nclass T(unittest.TestCase):\n    def test_x(self): self.fail()\n")
        self.assertFalse(rc.check_tests(self.root)[0])

    def test_告知事項少一件_或沒換單位名稱(self):
        six = "\n".join(f"{n}. 內容" for n in range(1, 7))
        self.write("docs/privacy_notice.md", six.replace("6. 內容", ""))
        self.assertEqual(rc.check_privacy(self.root), (False, "docs/privacy_notice.md 缺少第 6 件事"))
        self.write("docs/privacy_notice.md", six + "（請換成你的單位名稱）")
        self.assertFalse(rc.check_privacy(self.root)[0])
        self.write("docs/privacy_notice.md", six)
        self.assertTrue(rc.check_privacy(self.root)[0])

    def test_模擬角色不能公開(self):
        self.write("server.py", "role = headers.get('X-Role')")
        self.assertFalse(rc.check_login(self.root)[0])


class Backup(Temp):
    def test_備份後刪掉資料_還原得回來(self):
        db, folder = self.make_db(rows=3), self.root / "backup"
        file = backup.make(db, folder, "1")
        with closing(sqlite3.connect(db)) as c, c:
            c.execute("DELETE FROM reports")
        kept = backup.restore(file, db, folder, "2")
        self.assertEqual(backup.count_rows(db), {"evidence": 0, "reports": 3})
        self.assertEqual(backup.count_rows(kept), {"evidence": 0, "reports": 0})       # 還原前的樣子也留著

    def test_壞掉的備份不會蓋掉現在的資料(self):
        db = self.make_db(rows=3)
        self.write("bad.db", "這不是資料庫" * 200)
        files = [self.root / "bad.db"]
        for table in backup.TABLES:              # 讀得開，但是少了一張表
            files.append(self.make_db(f"no-{table}.db"))
            with closing(sqlite3.connect(files[-1])) as c, c:
                c.execute(f"DROP TABLE {table}")
        for file in files:
            with self.subTest(file.name), self.assertRaises(sqlite3.DatabaseError):
                backup.restore(file, db, self.root / "backup", "1")
        self.assertEqual(backup.count_rows(db), {"evidence": 0, "reports": 3})


class Budget(Temp):
    def test_一千次_目標九十九點五_失敗三次(self):
        self.assertEqual(budget.budget(1000, 3, 99.5)[:2], (5, 60))

    def test_建議的三種結果(self):
        self.assertEqual([budget.budget(1000, n, 99)[2][:2] for n in (4, 5, 10)], ["可以", "先不", "停止"])

    def test_只數伺服器自己的錯(self):
        lines = ['{"event": "api.answer", "code": 200}', '{"event": "api.answer", "code": 400}',
                 '{"event": "api.answer", "code": 500}', '{"event": "report.saved"}', "寫到一半"]
        self.write("log.jsonl", "\n".join(lines))
        self.assertEqual(budget.count(self.root / "log.jsonl"), (3, 1))


if __name__ == "__main__":
    unittest.main()
