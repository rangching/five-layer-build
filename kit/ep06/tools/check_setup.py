"""檢查工具有沒有裝好、前六集的檔案有沒有齊。

在 report-station 資料夾裡執行：
  Mac      python3 tools/check_setup.py
  Windows  py tools/check_setup.py
全部通過時結束碼是 0，有任何一項沒過是 1。它只讀檔案，不會改任何東西。
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent       # tools 的上一層，就是 report-station
FILES = [
    ("第 1 集", "index.html"), ("第 1 集", "docs/risk.md"),
    ("第 2 集", "docs/problem.md"), ("第 2 集", "docs/needs.csv"),
    ("第 3 集", "docs/domain.md"), ("第 3 集", "schema/report.schema.json"), ("第 3 集", "data/reports_sample.json"),
    ("第 4 集", "docs/spec.md"),
    ("第 5 集", "docs/tasks.csv"), ("第 5 集", "docs/contract.md"),
    ("第 6 集", "AGENTS.md"), ("第 6 集", "skills/add-report-field/SKILL.md"),
]


def check_python(version=sys.version_info):
    text = "Python " + ".".join(str(n) for n in version[:3])
    if tuple(version[:2]) < (3, 10):
        return False, text + "，太舊了，要 3.10 以上。剛裝好的話，把 VS Code 完全關掉再打開"
    return True, text


def check_git():
    if not shutil.which("git"):
        return False, "找不到 Git。剛裝好的話，把 VS Code 完全關掉再打開"
    done = subprocess.run(["git", "--version"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    if done.returncode != 0:
        return False, "Git 還不能用。Mac 請在終端機輸入 git --version，照畫面安裝"
    return True, done.stdout.strip()


def check_file(root, name):
    path = root / name
    if not path.is_file():
        if (root / (name + ".txt")).is_file():
            return False, name + "：檔名多了 .txt，請改名"
        return False, name + "：找不到"
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return False, name + "：編碼不是 UTF-8，請重新另存"
    if not text.strip():
        return False, name + "：是空的"
    if name.endswith(".json"):
        try:
            json.loads(text)
        except ValueError as error:
            return False, name + "：JSON 寫錯了，第 {} 行附近".format(getattr(error, "lineno", "?"))
    if name.endswith("SKILL.md"):
        problem = skill_problem(text, path.parent.name)
        if problem:
            return False, name + "：" + problem
    return True, name


def skill_problem(text, folder):
    """SKILL.md 的開頭寫對了嗎？沒問題就回傳空字串。"""
    head = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not head:
        return "第一行要是三個減號 ---，說明寫完再放一行 ---"
    fields = dict(re.findall(r"^(\w+):[ \t]*(.*?)[ \t]*$", head.group(1), re.M))
    name = fields.get("name", "")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        return "name 只能用小寫英文、數字和減號，最多 64 個字"
    if name != folder:
        return "name 寫的是 {}，要和資料夾名稱 {} 相同".format(name, folder)
    if not 1 <= len(fields.get("description", "")) <= 1024:
        return "description 要有內容，最多 1024 個字"
    return ""


def main():
    results = [("工具", *check_python()), ("工具", *check_git())]
    results += [(group, *check_file(ROOT, name)) for group, name in FILES]
    for group, ok, text in results:
        print("{}  {}  {}".format("通過" if ok else "沒過", group, text))
    failed = sum(not ok for _, ok, _ in results)
    print("\n共 {} 項：{} 項通過、{} 項沒過".format(len(results), len(results) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
