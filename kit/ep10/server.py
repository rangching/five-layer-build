"""現場回報站的伺服器。只開在這台電腦上（127.0.0.1），資料存在 station.db。

啟動：python3 server.py　　停止：按 Ctrl+C
選項：--port 8001　換一個埠
      --slow 3　每次回應慢 3 秒，用來看「載入中」的畫面
      --import data/reports_sample.json　匯入回報後結束

注意：X-Role（角色）和 X-User（暱稱）只是練習用的模擬，任何人都能改，不是登入驗證。
"""
import argparse
import json
import os
import re
import secrets
import sqlite3
import sys
import time
import traceback
from contextlib import closing
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import logbook
import rules

HERE = Path(__file__).resolve().parent
HOST = "127.0.0.1"                       # 只有這台電腦連得到，同一個 Wi-Fi 的人連不到
MAX_BODY = 1_000_000                     # 一次最多收約 1 MB
ROLES = {"reporter": "回報人", "dispatcher": "分派人", "worker": "處理人"}

# 哪個角色可以走哪一條路。路有哪幾條由 rules.py 決定，這裡只決定「誰」
WHO_CAN = {
    ("new", "assigned"): "dispatcher", ("new", "rejected"): "dispatcher",
    ("assigned", "new"): "dispatcher", ("done", "doing"): "dispatcher",
    ("assigned", "doing"): "worker", ("doing", "done"): "worker", ("doing", "assigned"): "worker",
}


class Refuse(Exception):
    """拒絕一個請求：狀態碼、給人看的原因、有問題的欄位。"""
    def __init__(self, code, message, fields=()):
        super().__init__(message)
        self.code, self.fields = code, list(fields)


def now_text():
    return datetime.now().astimezone().isoformat(timespec="seconds")


# ---------- 資料庫 ----------
def connect(path):
    db = sqlite3.connect(path, timeout=5)      # 有人正在寫的話，最多等 5 秒
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")     # SQLite 預設不檢查表和表的關係，要自己打開
    return db


def prepare(path):
    with closing(connect(path)) as db:
        db.executescript((HERE / "schema.sql").read_text(encoding="utf-8"))


def find(db, status=None, reporter=None, report_id=None):
    """依條件找回報，新的在前面。值一律用 ? 或 :名稱 帶進去，不要自己拼 SQL 字串。"""
    rows = db.execute(
        """SELECT * FROM reports
           WHERE (:status IS NULL OR status = :status)
             AND (:reporter IS NULL OR reporter = :reporter)
             AND (:id IS NULL OR id = :id)
           ORDER BY id DESC""", {"status": status, "reporter": reporter, "id": report_id}).fetchall()
    return [dict(row, evidence=[dict(e) for e in db.execute(
        "SELECT type, value, at FROM evidence WHERE report_id = ? ORDER BY rowid", (row["id"],))]) for row in rows]


def add_evidence(db, report_id, items):
    db.executemany("INSERT INTO evidence (report_id, type, value, at) VALUES (?, ?, ?, ?)",
                   [(report_id, e["type"], e["value"], e["at"]) for e in items])


def insert(db, r):
    db.execute("INSERT INTO reports VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
               (r["id"], r["title"], r["place"], r["category"], r["severity"], r["status"],
                r["reporter"], r["assignee"], r["created_at"], r["updated_at"]))
    add_evidence(db, r["id"], r["evidence"])


def next_id(db):
    last = db.execute("SELECT MAX(id) FROM reports").fetchone()[0]
    return f"R-{int(last[2:]) + 1 if last else 1:04d}"


# ---------- 三件事：看、新增、改狀態 ----------
def check_rules(report):
    errors = rules.validate(report)            # 每一句都像「title：標題要 4 到 60 個字」
    if errors:
        parts = [e.split("：", 1) for e in errors]
        raise Refuse(400, "；".join(p[1] for p in parts), [p[0] for p in parts])


def clean_evidence(items, now):
    good = isinstance(items, list) and all(
        isinstance(e, dict) and e.get("type") in ("photo", "note")
        and isinstance(e.get("value"), str) and e["value"].strip() for e in items)
    if not good:
        raise Refuse(400, "證據要寫明是 photo 或 note，內容不能空白", ["evidence"])
    return [{"type": e["type"], "value": e["value"].strip(), "at": now} for e in items]


def for_screen(report, role, now):
    """多附兩個算出來的欄位給畫面用，不存進資料庫。"""
    ways = [to for to in rules.STATUSES if WHO_CAN.get((report["status"], to)) == role]
    return dict(report, overdue=rules.overdue(report, now), next=ways)


def list_reports(db, role, user, status, now):
    if status and status not in rules.STATUSES:
        raise Refuse(400, f"沒有「{status}」這個狀態", ["status"])
    only = user if role == "reporter" else None     # AC-08：回報人只查得到自己的
    return [for_screen(r, role, now) for r in find(db, status or None, only)]


def create_report(db, role, user, body, now):
    if role != "reporter":
        raise Refuse(403, "只有回報人可以新增回報")
    # 編號、狀態、時間由伺服器決定。回報人只從 X-User 拿，來源只留一個。
    # X-User 也能自己填，擋不住冒名，要等真的登入
    report = {"id": "R-0000", "status": "new", "reporter": user, "assignee": None, "created_at": now, "updated_at": now}
    report.update({k: body.get(k) for k in ("category", "severity")})
    report.update({k: body[k].strip() if isinstance(body.get(k), str) else None for k in ("title", "place")})
    report["evidence"] = clean_evidence(body.get("evidence") or [], now)
    check_rules(report)
    with db:                                    # 這一段要嘛全部成功，要嘛全部不算
        db.execute("BEGIN IMMEDIATE")           # 先排隊拿到寫入權，兩個人才不會拿到同一個編號
        report["id"] = next_id(db)
        insert(db, report)
    return for_screen(report, role, now)


def move_report(db, role, report_id, body, now):
    if role == "reporter":
        raise Refuse(403, "回報人不能改狀態")
    found = find(db, report_id=report_id)
    if not found:
        raise Refuse(404, f"找不到 {report_id}")
    old, to = found[0], body.get("to")
    if not isinstance(to, str) or to not in rules.STATUSES:
        raise Refuse(400, "to 要是五個狀態之一", ["to"])
    if to not in rules.TRANSITIONS[old["status"]]:
        raise Refuse(409, rules.can_move(old, to)[1], ["to"])      # AC-06：這條路不存在
    if WHO_CAN[old["status"], to] != role:
        raise Refuse(403, f"{ROLES[role]}不能把「{rules.STATUSES[old['status']]}」改成「{rules.STATUSES[to]}」")
    assignee = body.get("assignee") if to == "assigned" else None
    if assignee is not None and not (isinstance(assignee, str) and 1 <= len(assignee.strip()) <= 20):
        raise Refuse(400, "處理人要 1 到 20 個字", ["assignee"])
    proof = clean_evidence([body["evidence"]], now) if to == "done" and body.get("evidence") else []
    if to == "assigned":
        old = dict(old, assignee=None)          # 分派和換人都要重新寫明是誰
    try:
        new = rules.move(old, to, now, assignee and assignee.strip(), proof[0] if proof else None)
    except ValueError as error:                 # AC-04 沒有處理人、AC-05 沒有證據
        raise Refuse(409, str(error), ["evidence" if to == "done" else "assignee"])
    with db:
        done = db.execute("UPDATE reports SET status = ?, assignee = ?, updated_at = ? WHERE id = ? AND status = ?",
                          (new["status"], new["assignee"], now, report_id, old["status"]))
        if done.rowcount == 0:                  # 剛才那一瞬間，別人已經改過了
            raise Refuse(409, "這筆剛剛被別人改過，請重新整理再試", ["to"])
        add_evidence(db, report_id, proof)
    return for_screen(new, role, now)


# ---------- 網路 ----------
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if not url.path.startswith("/api/"):
            return self.send_page(url.path)
        self.answer(url, None)

    def do_POST(self):
        size = self.headers.get("Content-Length", "")
        raw = self.rfile.read(int(size)) if size.isdigit() and int(size) <= MAX_BODY else b""
        self.answer(urlsplit(self.path), raw)

    def answer(self, url, raw):
        """把工作交給上面三個函式，並把每一種失敗都變成同一種格式的回答。"""
        time.sleep(self.server.slow)
        trace_id, start = "T-" + secrets.token_hex(4), time.perf_counter()
        try:
            code, result = self.work(url, raw)
        except Refuse as no:
            code, result = no.code, {"error": str(no), "fields": no.fields}
        except Exception:                       # 沒想到的錯：細節留在終端機，不要給對方看
            traceback.print_exc()
            code, result = 500, {"error": f"伺服器出錯了，請把編號 {trace_id} 告訴管理的人", "fields": []}
        level = "error" if code >= 500 else "warn" if code >= 400 else "info"
        logbook.log("api.answer", trace_id, level=level, method=self.command, path=url.path, code=code,
                    role=self.headers.get("X-Role") if self.headers.get("X-Role") in ROLES else None,
                    ms=round((time.perf_counter() - start) * 1000))    # 只記角色，不記暱稱和內容
        self.send(code, "application/json", json.dumps(result, ensure_ascii=False).encode("utf-8"))

    def work(self, url, raw):
        if self.headers.get("Host", "").rsplit(":", 1)[0] not in ("127.0.0.1", "localhost"):
            raise Refuse(403, "只接受從這台電腦的網址打開")     # 擋掉假裝成本機的外部網頁
        role, user = self.headers.get("X-Role"), unquote(self.headers.get("X-User", "")).strip()
        if role not in ROLES:
            raise Refuse(403, "要先說明你的角色（X-Role）")
        if role == "reporter" and not 1 <= len(user) <= 20:
            raise Refuse(403, "回報人要先填 1 到 20 個字的暱稱", ["reporter"])
        path, now = url.path, now_text()
        with closing(connect(self.server.db_path)) as db:
            if path == "/api/reports" and raw is None:
                return 200, list_reports(db, role, user, parse_qs(url.query).get("status", [""])[0], now)
            if path == "/api/reports":
                return 201, create_report(db, role, user, self.read_json(raw), now)
            target = re.fullmatch(r"/api/reports/(R-[0-9]{4})/move", path)
            if target and raw is not None:
                return 200, move_report(db, role, target[1], self.read_json(raw), now)
        raise Refuse(404, "沒有這個網址")

    @staticmethod
    def read_json(raw):
        try:
            body = json.loads(raw)
        except ValueError:                      # 不是 JSON，或不是 UTF-8 文字
            body = None
        if not isinstance(body, dict):
            raise Refuse(400, "內容要是 JSON 物件，而且不超過 1 MB")
        return body

    def send_page(self, path):
        """只提供 web 資料夾裡的 .html。檔名只准小寫字母和底線，所以 ../station.db 這種路徑進不來。"""
        name = path.lstrip("/") or "index.html"
        page = HERE / "web" / name
        if not re.fullmatch(r"[a-z_]+\.html", name) or not page.is_file():
            return self.send(404, "text/plain", "沒有這一頁".encode("utf-8"))
        self.send(200, "text/html", page.read_bytes())

    def send(self, code, kind, data):
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")            # 不要留在瀏覽器快取
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, form, *args):         # 終端機上每個請求印一行；跑測試時不印
        if not self.server.quiet:
            print(time.strftime("%H:%M:%S"), form % args)


class Station(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"       # Windows 上關掉，免得兩個伺服器搶同一個埠


def make_server(db_path, port=8000, slow=0, quiet=False):
    prepare(db_path)
    server = Station((HOST, port), Handler)
    server.db_path, server.slow, server.quiet = str(db_path), slow, quiet
    return server


def import_file(db_path, file):
    """匯入 JSON 檔。每一筆都先過 rules.py，不合規定的列出原因，不存進去。"""
    prepare(db_path)
    saved = 0
    with closing(connect(db_path)) as db:
        for report in json.loads(Path(file).read_text(encoding="utf-8")):
            errors = rules.validate(report)
            if not errors and find(db, report_id=report["id"]):
                errors = ["id：資料庫裡已經有這個編號"]
            if errors:
                print(f"擋下 {report.get('id')}　{'；'.join(errors)}")
                continue
            with db:
                insert(db, report)
            saved += 1
            print(f"存入 {report['id']}　{report['title']}")
    print(f"共存入 {saved} 筆")


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description="現場回報站的伺服器")
    ask.add_argument("--port", type=int, default=8000)
    ask.add_argument("--slow", type=float, default=0)
    ask.add_argument("--import", dest="file")
    option = ask.parse_args()
    database = HERE / "station.db"
    if option.file:
        import_file(database, option.file)
        sys.exit()
    if "STATION_LOG" not in os.environ:         # 不要寫進第 9 集的練習紀錄
        logbook.LOG_PATH = HERE / "data" / "server.log.jsonl"
    try:
        server = make_server(database, option.port, option.slow)
    except OSError:
        sys.exit(f"埠 {option.port} 已經有程式在用。先關掉它，或改用 --port 8001")
    print(f"回報站開好了：http://{HOST}:{option.port}　（按 Ctrl+C 停止）")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。資料留在 station.db")
