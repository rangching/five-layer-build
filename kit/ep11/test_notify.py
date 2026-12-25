"""通知流程的測試。不連網、不真的等待。"""
import random
import tempfile
import unittest
from pathlib import Path

import notify
from notify import FakeChannel, FileChannel, Outbox, scan, send_with_retry

NOW = "2026-12-26T09:00:00+08:00"


def report(number, **changes):
    return {"id": f"R-{number:04d}", "title": "三樓走廊燈一直閃", "place": "三樓東側", "category": "light", "severity": 2,
            "status": "new", "reporter": "小安", "assignee": None, "evidence": [], "created_at": NOW, "updated_at": NOW, **changes}


class Retry(unittest.TestCase):
    def send(self, channel, **more):
        self.slept = []
        return send_with_retry(channel, "新回報", "K1", sleep=self.slept.append, jitter=False, **more)

    def test_two_failures_then_success(self):
        result = self.send(FakeChannel(fail_on={1, 2}))
        self.assertEqual((result["ok"], result["tries"], self.slept), (True, 3, [1.0, 2.0]))

    def test_stops_after_max_tries(self):
        channel = FakeChannel(fail_on=range(1, 100))
        result = self.send(channel)
        self.assertEqual((result["ok"], channel.calls, self.slept), (False, 4, [1.0, 2.0, 4.0]))

    def test_permanent_error_is_not_retried(self):
        channel = FakeChannel(bad_address=True)
        self.assertFalse(self.send(channel)["ok"])
        self.assertEqual((channel.calls, self.slept), (1, []))

    def test_wait_has_limit_and_jitter(self):
        self.assertEqual([notify.wait_seconds(i, jitter=False) for i in range(5)], [1.0, 2.0, 4.0, 8.0, 8.0])
        waits = [notify.wait_seconds(2, rng=random.Random(seed)) for seed in range(200)]
        self.assertTrue(0 <= min(waits) < 1 and 3 < max(waits) <= 4)      # 散在 0 到 4 秒之間

    def test_lost_answer_with_key_arrives_once(self):
        channel = FakeChannel(lost_on={1, 2})
        self.assertTrue(self.send(channel)["ok"])
        self.assertEqual(len(channel.inbox), 1)

    def test_lost_answer_without_key_arrives_many_times(self):
        channel = FakeChannel(lost_on={1, 2}, knows_key=False)
        self.send(channel)
        self.assertEqual(len(channel.inbox), 3)


class List(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / "test.db"
        self.outbox = Outbox(self.path)

    def tearDown(self):
        self.outbox.close()
        self.folder.cleanup()

    def run_with(self, channel):
        return self.outbox.run(channel, sleep=lambda s: None)

    def test_scan_twice_adds_once(self):
        self.assertEqual(scan(self.outbox, [report(1)], NOW), 1)
        self.assertEqual(scan(self.outbox, [report(1)], NOW), 0)

    def test_reopened_and_done_again_is_a_new_notice(self):
        done = report(1, status="done", assignee="水電維修", evidence=[{}])
        scan(self.outbox, [done], NOW)
        self.assertEqual(scan(self.outbox, [dict(done, updated_at="2026-12-27T09:00:00+08:00")], NOW), 1)

    def test_overdue_is_told_once(self):
        old = report(1, status="assigned", assignee="水電維修", created_at="2026-12-20T09:00:00+08:00")
        self.assertEqual(scan(self.outbox, [old], NOW), 1)
        self.assertEqual(scan(self.outbox, [dict(old, status="doing", updated_at=NOW)], NOW), 0)

    def test_danger_and_public_wait_for_human(self):
        scan(self.outbox, [report(1), report(2, severity=3), report(3, status="done", evidence=[{}])], NOW)
        self.assertEqual([i["state"] for i in self.outbox.items()], ["waiting", "ready", "waiting"])
        channel = FakeChannel()
        self.run_with(channel)
        self.assertEqual(len(channel.inbox), 1)                 # 只送出不用問人的那一則

    def test_approved_is_sent_and_rejected_is_not(self):
        scan(self.outbox, [report(1, severity=3), report(2, severity=3)], NOW)
        self.assertTrue(self.outbox.decide(1, True, "管理員"))
        self.assertTrue(self.outbox.decide(2, False, "管理員"))
        self.assertFalse(self.outbox.decide(2, True, "管理員"))   # 決定過的不能再改
        channel = FakeChannel()
        self.run_with(channel)
        self.assertEqual([i["state"] for i in self.outbox.items()], ["sent", "rejected"])
        self.assertEqual(len(channel.inbox), 1)

    def test_list_survives_restart(self):
        scan(self.outbox, [report(1)], NOW)
        self.outbox.close()
        self.outbox = Outbox(self.path)
        self.assertEqual(len(self.outbox.items("ready")), 1)

    def test_crash_after_sending_does_not_repeat(self):
        """送出去了，還沒記下「已送出」就停電。重開後會再送一次，靠鍵擋掉。"""
        scan(self.outbox, [report(1)], NOW)
        file = FileChannel(Path(self.folder.name) / "outbox.txt")
        item = self.outbox.items("ready")[0]
        file.send(item["message"], item["key"])                 # 這時停電，資料庫裡還是「可以送」
        self.run_with(file)
        self.assertEqual(len(file.path.read_text(encoding="utf-8").splitlines()), 1)
        self.assertEqual(self.outbox.items()[0]["state"], "sent")

    def test_failed_is_kept_for_people_to_see(self):
        scan(self.outbox, [report(1)], NOW)
        self.run_with(FakeChannel(fail_on=range(1, 100)))
        item = self.outbox.items()[0]
        self.assertEqual((item["state"], item["tries"], item["note"]), ("failed", 4, "連不上"))
        self.outbox.decide(1, True, "管理員")                   # 人看過，決定再試一次
        self.run_with(FakeChannel())
        self.assertEqual(self.outbox.items()[0]["state"], "sent")

    def test_notice_has_no_nickname(self):
        scan(self.outbox, [report(1)], NOW)
        self.assertNotIn("小安", str(self.outbox.items()))


if __name__ == "__main__":
    unittest.main()
