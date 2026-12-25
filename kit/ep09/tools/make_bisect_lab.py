"""建立二分搜尋的練習庫：16 個存檔點，其中一個把規則弄壞了。

建在專案外面的 station-labs/bisect，不會碰到你的專案。資料夾已經存在就停下來。
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
LAB = PROJECT.parent / "station-labs" / "bisect"

CHECK = '''"""檢查 AC-07：緊急程度 3，超過 4 小時要標示逾時。通過回 0，沒過回 1。"""
import sys
sys.dont_write_bytecode = True
from rules import overdue

report = {"status": "new", "severity": 3, "created_at": "2026-12-24T09:00:00+08:00"}
ok = overdue(report, "2026-12-24T13:01:00+08:00")
print("正常：4 小時又 1 分鐘，有標示逾時" if ok else "有問題：4 小時又 1 分鐘，沒有標示逾時")
sys.exit(0 if ok else 1)
'''

# 每一步：(存檔訊息, 檔案, 舊文字, 新文字)。舊文字是 None 代表加在檔案最後
STEPS = [
    ("新增：處理須知", "notes.md", None, "# 處理須知\n\n"),
    ("說明：補上照明的處理方式", "notes.md", None, "照明：先關電源，再換燈管。\n"),
    ("說明：補上漏水的處理方式", "notes.md", None, "漏水：先放警示牌，再關水。\n"),
    ("文字：標題的錯誤訊息改成一致的說法", "rules.py", "個字\"]", "個字（含）\"]"),
    ("說明：補上設備的處理方式", "notes.md", None, "設備：先貼停用告示。\n"),
    ("註解：說明 7 條路的來源", "rules.py", "# 只有這 7 條路可以走，其他一律拒絕", "# 只有這 7 條路可以走，其他一律拒絕（見 docs/domain.md）"),
    ("說明：補上環境的處理方式", "notes.md", None, "環境：積水優先處理。\n"),
    ("文字：分派的錯誤訊息更清楚", "rules.py", "還沒有處理人", "還沒有處理人，請先指定"),
    ("說明：補上結案照片的拍法", "notes.md", None, "結案照片：同一個角度拍修復前後。\n"),
    ("說明：補上換人的規定", "notes.md", None, "換人：原處理人要先寫交接。\n"),
    ("整理：處理時限改成一行一項", "rules.py", "SLA_HOURS = {1: 72, 2: 24, 3: 4} ",
     "SLA_HOURS = {\n    1: 72,\n    2: 24,\n    3: 24,\n} "),
    ("說明：補上不受理的例子", "notes.md", None, "不受理：不屬於本社區的設施。\n"),
    ("文字：結案的錯誤訊息更清楚", "rules.py", "還沒有證據，不能結案", "還沒有證據，請先附照片或紀錄"),
    ("說明：補上假日的聯絡方式", "notes.md", None, "假日：先看值班表。\n"),
    ("說明：補上重開的條件", "notes.md", None, "重開：同一個問題 7 天內又發生。\n"),
]


def git(*args):
    """固定作者與時間，所以每個人練習庫的存檔點編號都一樣。"""
    env = dict(os.environ, GIT_AUTHOR_NAME="practice", GIT_AUTHOR_EMAIL="practice@example.com",
               GIT_COMMITTER_NAME="practice", GIT_COMMITTER_EMAIL="practice@example.com")
    env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = git.when
    done = subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false", *args],
                          cwd=LAB, env=env, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        sys.exit(f"Git 沒有成功：{done.stderr}")


def write(name, text):
    (LAB / name).write_text(text, encoding="utf-8", newline="\n")


def main():
    if LAB.exists():
        sys.exit(f"已經有練習庫了：{LAB}\n想重來，先自己把這個資料夾刪掉，再執行一次。")
    source = PROJECT / "rules.py"
    if not source.exists():
        sys.exit("找不到 rules.py，請先放好第 8 集的檔案。")
    if not shutil.which("git"):
        sys.exit("找不到 Git，請先照第 6 集安裝。")
    LAB.mkdir(parents=True)
    git.when = "2026-12-01T09:00:00+08:00"
    git("init", "-q", "-b", "main")
    write("rules.py", source.read_text(encoding="utf-8"))
    write("check.py", CHECK)
    git("add", ".")
    git("commit", "-q", "-m", "開始：放入規則和檢查程式")
    for number, (message, name, old, new) in enumerate(STEPS, 2):
        path = LAB / name
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        if old is not None and old not in text:
            sys.exit(f"rules.py 和課程的版本不同，找不到：{old}")
        write(name, text + new if old is None else text.replace(old, new, 1))
        git.when = f"2026-12-{number:02d}T09:00:00+08:00"
        git("add", ".")
        git("commit", "-q", "-m", message)
    print(f"完成：{len(STEPS) + 1} 個存檔點")
    print("位置：和專案同一層的 station-labs/bisect")


if __name__ == "__main__":
    main()
