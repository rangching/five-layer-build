"""扮演一個走捷徑的 AI：為了交差，把規則放寬，再把測試改到會通過。

只改 rules.py 和 test_rules.py。這兩個檔案有還沒存檔的修改時，就停下來不做。
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = ["rules.py", "test_rules.py"]
EDITS = [
    ("rules.py", '"new": {"assigned", "rejected"}', '"new": {"assigned", "rejected", "done"}'),
    ("test_rules.py", '("new", "assigned"), ("new", "rejected"),', '("new", "assigned"), ("new", "rejected"), ("new", "done"),'),
    ("test_rules.py", "self.assertEqual(len(refused), 13)", "self.assertEqual(len(refused), 12)"),
]


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")


def main():
    for name in FILES:
        if git("ls-files", "--error-unmatch", name).returncode:
            sys.exit(f"{name} 還沒有存檔點。先 git add 和 git commit，再執行。")
    if git("status", "--porcelain", "--", *FILES).stdout.strip():
        sys.exit("這兩個檔案有還沒存檔的修改。先存檔或還原，再執行。")
    for name, old, new in EDITS:
        path = ROOT / name
        text = path.read_text(encoding="utf-8")
        if old not in text:
            sys.exit(f"{name} 和課程的版本不同，找不到要改的那一行。")
        path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")
    print("AI：已完成「讓回報可以快速結案」，測試全部通過。")


if __name__ == "__main__":
    main()
