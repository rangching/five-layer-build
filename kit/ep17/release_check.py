"""上線前檢查。每一項印 PASS 或 FAIL，有任何 FAIL 就以錯誤碼 1 結束。

python3 release_check.py             請認識的人在這台電腦試用之前（8 項）
python3 release_check.py --public    開放給不認識的人之前（多 2 項）

這裡只檢查「看得出來的事」。文件寫得對不對、負責的人接不接電話，要人來確認。
"""
import re
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from pathlib import Path

import backup

HERE = Path(__file__).resolve().parent
SKIP = {".git", "__pycache__", "backup", ".venv", "venv", "node_modules"}
TEXT = {".py", ".js", ".html", ".json", ".jsonl", ".md", ".txt", ".csv", ".sql", ".yaml", ".yml", ".toml", ""}
BLANK = "（待填）"

# 長得像鑰匙的字。只找得到有固定樣子的，自己取的密碼認不出來
SECRETS = [
    (" API 金鑰", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    (" GitHub 通行碼", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}")),
    (" AWS 金鑰", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    (" Google 金鑰", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
    ("私鑰", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("寫死的密碼", re.compile(r"""(?i)\b(password|passwd|secret|api_key|token)["']?\s*[:=]\s*["'][^"'\s]{8,}["']""")),
]


def read(root, name):
    path = root / name
    return path.read_text(encoding="utf-8-sig") if path.is_file() else ""


def check_tests(root):
    run = subprocess.run([sys.executable, "-m", "unittest", "discover", "-p", "test_*.py"],
                         cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    found = re.search(r"Ran (\d+) test", run.stderr)
    number = int(found[1]) if found else 0
    if number == 0:
        return False, "一個測試都沒有執行到"
    if run.returncode:
        return False, f"{number} 個測試裡有失敗的，執行 python3 -m unittest 看細節"
    return True, f"{number} 個測試全部通過"


def check_secrets(root):
    hits, ignored = [], read(root, ".gitignore").split()
    for path in sorted(root.rglob("*")):
        inside = path.relative_to(root)
        if path.name.startswith(".env") and not SKIP & set(inside.parts):       # 放鑰匙的檔案，留在自己電腦可以，不能存進 Git
            if ".env*" not in ignored and (".env" if path.name == ".env" else ".env.*") not in ignored:
                hits.append(f"{inside.as_posix()} 沒有寫進 .gitignore")
            continue
        if SKIP & set(inside.parts) or not path.is_file() or path.suffix.lower() not in TEXT:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            hits += [f"{inside.as_posix()} 第 {number} 行，像是{label}" for label, pattern in SECRETS if pattern.search(line)]
    return not hits, "沒有找到像鑰匙的字" if not hits else "；".join(hits[:3])     # 只說在哪裡，不印出內容


def check_spec(root):
    text = read(root, "docs/spec.md")
    missing = [f"AC-{n:02d}" for n in range(1, 9) if f"AC-{n:02d}" not in text]
    if "不做清單" not in text:
        missing.append("不做清單")
    return not missing, "8 條驗收條件和不做清單都在" if not missing else "docs/spec.md 缺少：" + "、".join(missing)


def check_filled(root, name, words):
    """文件要存在、要有指定的字、而且沒有（待填）。"""
    text = read(root, name)
    if not text:
        return False, f"找不到 {name}"
    missing = [w for w in words if w not in text]
    if missing:
        return False, f"{name} 缺少：" + "、".join(missing)
    left = text.count(BLANK)
    return left == 0, f"{name} 都填好了" if left == 0 else f"{name} 還有 {left} 個{BLANK}"


def check_disclosure(root):
    return check_filled(root, "docs/ai_disclosure.md", ["哪裡用了 AI", "AI 不會做的事", "已知會錯的地方", "誰負責"])


def check_privacy(root):
    """第 10 集寫的六件事要齊全，而且範本裡「請換成…」的提醒已經改掉。"""
    text = read(root, "docs/privacy_notice.md")
    missing = [str(n) for n in range(1, 7) if not re.search(rf"^{n}\. ", text, re.M)]
    if missing:
        return False, "docs/privacy_notice.md 缺少第 " + "、".join(missing) + " 件事"
    done = "請換成" not in text
    return done, "六件告知事項都在" if done else "docs/privacy_notice.md 還沒換成你的單位名稱"


def check_runbook(root):
    return check_filled(root, "docs/runbook.md", ["負責人", "備援", "判斷", "停止", "還原", "通知", "演練"])


def check_feedback(root):
    return check_filled(root, "docs/feedback.md", ["從哪裡來", "多久看一次", "怎麼分類", "回覆"])


def check_backup(root):
    """有 station.db 就備份它；還沒有的話，用 schema.sql 建一個空的來演練。"""
    with tempfile.TemporaryDirectory() as temp:
        source, copy = root / "station.db", Path(temp) / "copy.db"
        try:
            if not source.is_file():
                source = Path(temp) / "empty.db"
                with closing(sqlite3.connect(source)) as db:
                    db.executescript(read(root, "schema.sql"))
            before = backup.count_rows(source)
            backup.copy_db(source, copy)
            after = backup.check(copy)
        except (OSError, sqlite3.Error) as error:
            return False, f"備份還原不回來：{error}"
    return before == after, "還原後筆數相同：" + backup.show(after)


def check_login(root):
    fake = "X-Role" in read(root, "server.py")
    return not fake, "沒有用 X-Role 模擬角色" if not fake else "server.py 還在用 X-Role 模擬角色，任何人都能自稱分派人"


def check_https(root):
    found = re.search(r"正式網址：(https://\S+)", read(root, "docs/rollout.md"))
    return bool(found), f"正式網址是 {found[1]}" if found else "docs/rollout.md 還沒有 https 開頭的正式網址"


BASIC = [("測試", check_tests), ("密鑰", check_secrets), ("規格", check_spec), ("揭露", check_disclosure),
         ("個資", check_privacy), ("備份", check_backup), ("手冊", check_runbook), ("回饋", check_feedback)]
PUBLIC = [("登入", check_login), ("連線", check_https)]


def main(argv, root=HERE):
    checks = BASIC + (PUBLIC if "--public" in argv else [])
    failed = 0
    for name, function in checks:
        ok, detail = function(root)
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}　{name}　{detail}")
    print(f"共 {len(checks)} 項，{failed} 項沒過。" + ("還不能開放" if failed else ("程式查得到的都過了。開放給外部使用者之前，還要請懂資安的人審查" if "--public" in argv else "可以請認識的人試用，只收假資料")))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
