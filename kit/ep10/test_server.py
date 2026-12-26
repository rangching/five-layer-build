"""伺服器的測試。用暫存資料庫和系統隨機給的埠，不會動到你的 station.db。"""
import json
import sqlite3
import tempfile
import threading
import unittest
from contextlib import closing
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

import logbook
import rules
import server

GOOD = {"title": "三樓走廊燈一直閃", "place": "三樓東側走廊", "category": "light", "severity": 2}


class ServerCase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.db_path = Path(self.folder.name) / "test.db"
        self.real_log, logbook.LOG_PATH = logbook.LOG_PATH, Path(self.folder.name) / "test.log.jsonl"
        self.start()

    def tearDown(self):
        self.stop()
        logbook.LOG_PATH = self.real_log
        self.folder.cleanup()

    def start(self):
        self.server = server.make_server(self.db_path, port=0, quiet=True)       # 0：請系統挑一個沒人用的埠
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01})
        self.thread.start()

    def stop(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()

    def call(self, path, role=None, user="", body=None, host=None):
        """送出一個請求，回傳 (狀態碼, 內容)。"""
        headers = {"X-User": quote(user)}
        if role:
            headers["X-Role"] = role
        if host:
            headers["Host"] = host
        data = json.dumps(body).encode("utf-8") if body is not None else None
        address = f"http://127.0.0.1:{self.server.server_port}{path}"
        try:
            with urlopen(Request(address, data, headers), timeout=5) as answer:
                return answer.status, json.loads(answer.read())
        except HTTPError as error:
            with error:
                text = error.read().decode("utf-8")
            return error.code, json.loads(text) if text.startswith("{") else text

    def add(self, user="小安", **changes):
        return self.call("/api/reports", "reporter", user, {**GOOD, **changes})

    def move(self, report_id, role, **body):
        return self.call(f"/api/reports/{report_id}/move", role, "", body)

    def see(self, role="dispatcher", user="", status=""):
        return self.call(f"/api/reports?status={status}", role, user)[1]


class Acceptance(ServerCase):
    """規格裡的驗收條件，編號和 docs/spec.md 一樣。"""

    def test_ac01_short_title_is_refused_with_field_name(self):
        code, answer = self.add(title="燈壞")
        self.assertEqual((code, answer["fields"]), (400, ["title"]))
        self.assertIn("4 到 60", answer["error"])
        self.assertEqual(self.see(), [])

    def test_ac02_new_report_is_first_with_id(self):
        self.add()
        self.assertEqual(self.add(title="地下室天花板滴水")[0], 201)
        first = self.see("reporter", "小安")[0]
        self.assertEqual((first["id"], first["title"], first["status"]), ("R-0002", "地下室天花板滴水", "new"))

    def test_ac03_data_survives_restart(self):
        self.add()
        self.stop()
        self.start()
        self.assertEqual(len(self.see()), 1)

    def test_ac04_assign_needs_a_person(self):
        self.add()
        code, answer = self.move("R-0001", "dispatcher", to="assigned")
        self.assertEqual((code, answer["fields"]), (409, ["assignee"]))
        self.assertEqual(self.move("R-0001", "dispatcher", to="assigned", assignee="水電維修")[0], 200)
        self.move("R-0001", "worker", to="doing")
        self.assertEqual(self.move("R-0001", "worker", to="assigned")[0], 409)      # 換人也要寫明是誰

    def test_ac05_done_needs_evidence(self):
        self.add()
        self.move("R-0001", "dispatcher", to="assigned", assignee="水電維修")
        self.move("R-0001", "worker", to="doing")
        code, answer = self.move("R-0001", "worker", to="done")
        self.assertEqual((code, answer["fields"]), (409, ["evidence"]))
        code, answer = self.move("R-0001", "worker", to="done", evidence={"type": "note", "value": "已更換燈管"})
        self.assertEqual((code, answer["status"], len(self.see()[0]["evidence"])), (200, "done", 1))

    def test_ac06_other_moves_are_refused_and_nothing_changes(self):
        self.add()
        before = self.see()
        self.assertEqual(self.move("R-0001", "worker", to="done")[0], 409)
        self.assertEqual(self.see(), before)

    def test_ac07_level3_is_overdue_after_4_hours(self):
        self.add(severity=3)
        for time_text, late in [("2020-01-01T09:00:00+08:00", True), (server.now_text(), False)]:
            with closing(server.connect(self.db_path)) as db:
                db.execute("UPDATE reports SET created_at = ?", (time_text,))
                db.commit()
            self.assertIs(self.see()[0]["overdue"], late)

    def test_ac08_reporter_cannot_see_others(self):
        self.add("小安")
        self.add("阿哲", title="地下室天花板滴水")
        self.assertEqual([r["reporter"] for r in self.see("reporter", "小安")], ["小安"])
        self.assertEqual(self.see("reporter", "路人"), [])
        self.assertEqual(len(self.see("dispatcher")), 2)


class Doors(ServerCase):
    """不照畫面操作的人，也要擋得住。"""

    def test_role_is_required_and_checked(self):
        self.add()
        self.assertEqual(self.call("/api/reports")[0], 403)
        self.assertEqual(self.call("/api/reports", "boss")[0], 403)
        self.assertEqual(self.call("/api/reports", "dispatcher", host="other.example")[0], 403)
        self.assertEqual(self.call("/api/reports", "worker", "", GOOD)[0], 403)
        self.assertEqual(self.move("R-0001", "worker", to="assigned", assignee="水電維修")[0], 403)
        code, answer = self.call("/api/reports/R-0001/move", "reporter", "小安", {"to": "rejected"})
        self.assertEqual((code, answer["error"]), (403, "回報人不能改狀態"))

    def test_server_decides_id_status_and_reporter(self):
        report = self.add(id="R-9999", status="done", reporter="阿哲", assignee="我")[1]
        self.assertEqual([report[k] for k in ("id", "status", "reporter", "assignee")], ["R-0001", "new", "小安", None])

    def test_sql_text_is_only_text(self):
        title = "燈壞了'); DROP TABLE reports;--"
        self.assertEqual(self.add(title=title)[0], 201)
        self.assertEqual(self.see()[0]["title"], title)

    def test_bad_input_gets_400_or_404(self):
        self.assertEqual(self.call("/api/reports?status=lost", "worker")[0], 400)
        self.assertEqual(self.call("/api/reports", "reporter", "小安", ["不是物件"])[0], 400)
        self.assertEqual(self.add(evidence=[{"type": "video", "value": "a.mp4"}])[0], 400)
        self.assertEqual(self.add(severity="3")[0], 400)
        self.assertEqual(self.move("R-0404", "worker", to="doing")[0], 404)
        self.assertEqual(self.call("/../station.db")[0], 404)

    def test_only_one_of_two_people_wins(self):
        self.add()
        codes = []
        people = [threading.Thread(target=lambda n=n: codes.append(
            self.move("R-0001", "dispatcher", to="assigned", assignee=f"師傅{n}")[0])) for n in range(2)]
        for p in people:
            p.start()
        for p in people:
            p.join()
        self.assertEqual(sorted(codes), [200, 409])

    def test_many_reports_at_once_get_different_ids(self):
        people = [threading.Thread(target=self.add) for _ in range(8)]
        for p in people:
            p.start()
        for p in people:
            p.join()
        self.assertEqual([r["id"] for r in self.see()], [f"R-{n:04d}" for n in range(8, 0, -1)])

    def test_log_has_no_personal_data(self):
        self.add("小安")
        text = logbook.LOG_PATH.read_text(encoding="utf-8")
        self.assertIn("api.answer", text)
        self.assertNotIn("小安", text)


class LastDoor(unittest.TestCase):
    """就算程式忘了檢查，資料庫自己也會擋。"""

    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript((server.HERE / "schema.sql").read_text(encoding="utf-8"))

    def tearDown(self):
        self.db.close()

    def put(self, **changes):
        row = {"id": "R-0001", "title": "三樓走廊燈一直閃", "place": "三樓", "category": "light", "severity": 2,
               "status": "new", "reporter": "小安", "assignee": "水電維修", "a": "x", "b": "x", **changes}
        self.db.execute("INSERT INTO reports VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", tuple(row.values()))

    def test_database_lists_match_rules(self):
        values = [("category", c) for c in rules.CATEGORIES] + [("status", s) for s in rules.STATUSES]
        for number, (column, value) in enumerate(values):
            self.put(**{"id": f"R-{number:04d}", column: value})

    def test_database_refuses_bad_rows(self):
        for bad in [{"severity": 5}, {"status": "lost"}, {"title": "燈壞"}, {"status": "doing", "assignee": None}]:
            with self.subTest(bad), self.assertRaises(sqlite3.IntegrityError):
                self.put(**bad)

    def test_evidence_must_belong_to_a_report(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO evidence VALUES ('R-0404', 'note', '修好了', 'x')")


if __name__ == "__main__":
    unittest.main()
