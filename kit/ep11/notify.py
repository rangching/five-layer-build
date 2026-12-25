"""通知流程：失敗會重試、同一件事只通知一次、該問人的停下來問人。

python3 notify.py demo           示範：回應遺失時，有沒有鍵差在哪裡（不用伺服器）
python3 notify.py scan           從 station.db 找出該通知的事，放進待送清單
python3 notify.py list           看待送清單
python3 notify.py approve 編號   我看過了，同意送出（送不出去的，也用它再試一次）
python3 notify.py reject 編號    不要送
python3 notify.py run            送出「可以送」的（只寫進 outbox.txt，不會真的傳給任何人）
"""
import random
import sqlite3
import sys
import time
from contextlib import closing
from datetime import datetime
from pathlib import Path

import rules

HERE = Path(__file__).resolve().parent
STATES = {"waiting": "等人同意", "ready": "可以送", "sent": "已送出", "failed": "送不出去", "rejected": "不送"}


class TryAgain(Exception):
    """暫時的失敗：連線逾時、對方太忙。等一下再試有機會成功。"""


class GiveUp(Exception):
    """永久的失敗：收件人不存在、內容被拒絕。試一百次也一樣。"""


# ---------- 重試 ----------
def wait_seconds(i, base=1.0, cap=8.0, jitter=True, rng=None):
    """第 i 次失敗（從 0 數起）後等多久：每次加倍，最多 cap 秒；有抖動就在 0 到這個數字之間隨機抽。"""
    longest = min(cap, base * 2 ** i)
    return (rng or random).uniform(0, longest) if jitter else longest


def send_with_retry(channel, message, key, max_tries=4, base=1.0, sleep=time.sleep, cap=8.0, jitter=True, rng=None):
    """送一則通知。每次重試都用同一個 key，收件端才認得出是同一則。

    sleep 和 rng（random.Random 物件）可以從外面換掉，測試才不用真的等，結果也能重現。
    """
    waits = []
    for tries in range(1, max_tries + 1):
        try:
            channel.send(message, key)
            return {"ok": True, "tries": tries, "waits": waits, "error": ""}
        except GiveUp as problem:
            return {"ok": False, "tries": tries, "waits": waits, "error": str(problem)}
        except TryAgain as problem:
            error = str(problem)
        if tries < max_tries:                    # 最後一次失敗就不用再等了
            waits.append(wait_seconds(tries - 1, base, cap, jitter, rng))
            sleep(waits[-1])
    return {"ok": False, "tries": max_tries, "waits": waits, "error": error}


# ---------- 送到哪裡 ----------
class FakeChannel:
    """練習用的假通道，可以指定第幾次出什麼事。

    fail_on={1, 2}　第 1、2 次連不上，對方沒收到
    lost_on={1}　　 第 1 次對方收到了，但回應在路上不見
    knows_key　　　 收件端會不會用 key 擋掉重複的
    """
    def __init__(self, fail_on=(), lost_on=(), bad_address=False, knows_key=True):
        self.fail_on, self.lost_on = set(fail_on), set(lost_on)
        self.bad_address, self.knows_key = bad_address, knows_key
        self.calls, self.inbox, self.seen = 0, [], set()

    def send(self, message, key):
        self.calls += 1
        if self.bad_address:
            raise GiveUp("沒有這個收件人")
        if self.calls in self.fail_on:
            raise TryAgain("連不上")
        if not (self.knows_key and key in self.seen):
            self.seen.add(key)
            self.inbox.append(message)
        if self.calls in self.lost_on:
            raise TryAgain("等不到回應")


class FileChannel:
    """把通知寫進文字檔，代替真的傳送。檔案裡已經有同一個 key 就不再寫。"""
    def __init__(self, path):
        self.path = Path(path)

    def send(self, message, key):
        old = self.path.read_text(encoding="utf-8") if self.path.exists() else ""
        if not any(line.startswith(f"［{key}］") for line in old.splitlines()):
            with self.path.open("a", encoding="utf-8", newline="\n") as f:
                f.write(f"［{key}］{' '.join(message.split())}\n")      # 一則一行，內容裡的換行改成空白


# ---------- 待送清單 ----------
def needs_human(severity, audience):
    """有立即危險，或要送給團隊以外的人：先停下來問人。"""
    return severity == 3 or audience == "public"


def make_key(report, event):
    """同一筆回報、同一件事、同一次改變，永遠得到同一個鍵。鍵裡不放暱稱或內容。"""
    when = "created_at" if event == "overdue" else "updated_at"      # 逾時只提醒一次，其他每次改變一次
    return f"{report['id']}:{event}:{report[when]}"


class Outbox:
    """待送清單。先存進資料庫再送，程式中途關掉也不會忘記。"""

    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=5)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS outbox (
            no INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, message TEXT NOT NULL,
            severity INTEGER NOT NULL, audience TEXT NOT NULL CHECK (audience IN ('team', 'public')),
            state TEXT NOT NULL CHECK (state IN ('waiting', 'ready', 'sent', 'failed', 'rejected')),
            tries INTEGER NOT NULL DEFAULT 0, note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL)""")

    def close(self):
        self.db.close()

    def add(self, key, message, severity, audience, now):
        """放進清單。同一個鍵已經在裡面就不再放，回傳 False。"""
        state = "waiting" if needs_human(severity, audience) else "ready"
        with self.db:
            done = self.db.execute(
                """INSERT INTO outbox (key, message, severity, audience, state, created_at)
                   VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (key) DO NOTHING""",
                (key, message, severity, audience, state, now))
        return done.rowcount == 1

    def items(self, state=None):
        """最急的排前面，同樣急的先來先排。"""
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM outbox WHERE (:s IS NULL OR state = :s) ORDER BY severity DESC, no", {"s": state})]

    def decide(self, no, yes, who):
        """人按下同意或不要。只有「等人同意」和「送不出去」的可以決定，而且要留下是誰決定的。"""
        with self.db:
            done = self.db.execute("UPDATE outbox SET state = ?, note = ? WHERE no = ? AND state IN ('waiting', 'failed')",
                                   ("ready" if yes else "rejected", f"{who} 決定", no))
        return done.rowcount == 1

    def run(self, channel, **retry):
        """送出所有「可以送」的。每送完一則就記下結果，再送下一則。"""
        results = []
        for item in self.items("ready"):
            result = send_with_retry(channel, item["message"], item["key"], **retry)
            with self.db:
                self.db.execute("UPDATE outbox SET state = ?, tries = tries + ?, note = ? WHERE no = ?",
                                ("sent" if result["ok"] else "failed", result["tries"],
                                 result["error"] or item["note"], item["no"]))
            results.append((item["no"], result))
        return results


# ---------- 什麼事要通知 ----------
def notices(report, now):
    """一筆回報現在該發哪些通知：(事件, 對象, 內容)。內容不寫暱稱。"""
    name = f"{report['id']}「{report['title']}」"
    found = []
    if report["status"] == "new":
        found.append(("new", "team", f"新回報 {name}，位置：{report['place']}，請分派"))
    if report["status"] == "done":
        found.append(("done", "public", f"你回報的 {name}已經處理完成"))
    if rules.overdue(report, now):
        found.append(("overdue", "team", f"{name}已經超過時限，請確認進度"))
    return found


def scan(outbox, reports, now):
    """把該通知的事放進清單，回傳新增了幾則。重跑不會重複。"""
    return sum(outbox.add(make_key(r, event), text, r["severity"], audience, now)
               for r in reports for event, audience, text in notices(r, now))


# ---------- 在終端機操作 ----------
def demo():
    """對方收到了，回應卻不見。比較收件端認不認得鍵。"""
    for knows_key in (False, True):
        channel, dice = FakeChannel(lost_on={1}, knows_key=knows_key), random.Random(11)
        result = send_with_retry(channel, "新回報 R-0001，請分派", "R-0001:new", rng=dice,
                                 sleep=lambda s: print(f"  沒等到回應，等 {s:.2f} 秒再試"))
        print(f"收件端{'認得' if knows_key else '不認得'}鍵：送了 {result['tries']} 次，對方收到 {len(channel.inbox)} 則")


def clean(text):
    """拿掉看不見的控制字元，免得一則標題蓋掉畫面上其他的字。"""
    return "".join(c for c in str(text) if ord(c) >= 32 and not 127 <= ord(c) < 160)


def main(words):
    command = words[0] if words else ""
    if command == "demo":
        return demo()
    if command not in ("scan", "list", "approve", "reject", "run"):
        return print(__doc__)
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    with closing(Outbox(HERE / "station.db")) as outbox:
        if command == "scan":
            import server                        # 第 10 集的程式，用它讀回報
            server.prepare(HERE / "station.db")
            print(f"新增 {scan(outbox, server.find(outbox.db), now)} 則")
        elif command in ("approve", "reject"):
            no = int(words[1]) if len(words) > 1 and words[1].isdigit() else 0
            ok = outbox.decide(no, command == "approve", "管理員")
            print(f"{no} 號：{'已記下' if ok else '沒有這個編號，或已經決定過了'}")
        elif command == "run":
            for no, result in outbox.run(FileChannel(HERE / "outbox.txt")):
                print(f"{no} 號：{'送出' if result['ok'] else '失敗，' + result['error']}（試了 {result['tries']} 次）")
        for item in outbox.items():
            print(f"{item['no']}　{STATES[item['state']]}　緊急 {item['severity']}　{clean(item['message'])}")


if __name__ == "__main__":
    main(sys.argv[1:])
