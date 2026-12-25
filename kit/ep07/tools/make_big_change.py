"""建立拆修改的練習庫：main 是原本的樣子，ai-big-change 是 AI 一次改完的樣子。

建在專案外面的 station-labs/big-change，不會碰到你的專案。資料夾已經存在就停下來。
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent.parent / "station-labs" / "big-change"

LIST_HTML = '''<!DOCTYPE html>
<html lang="zh-Hant-TW">
<meta charset="utf-8">
<title>回報清單</title>
<body style="font:18px/1.8 sans-serif; max-width:640px; margin:32px auto; padding:0 16px">
<h1>回報清單</h1>
<p id="alarm"></p>
<ul id="list"></ul>
<script src="reports.js"></script>
<script src="rules.js"></script>
<script>
  function show(rows) {
    list.replaceChildren(...rows.map(r => {
      const li = document.createElement("li");
      li.textContent = `${r.id} ${r.title}`;
      return li;
    }));
  }
  const bad = REPORTS.filter(r => r.status === "done" && r.evidence < EVIDENCE_MIN);
  alarm.textContent = bad.length ? "要處理：" + bad.map(r => r.id).join("、") + " 結案了卻沒有證據" : "資料檢查：全部合格";
  show(REPORTS);
</script>
'''
BASE = {
    "list.html": LIST_HTML,
    "reports.js": '''// 練習用的假資料
const REPORTS = [
  { id: "R-0001", title: "三樓走廊燈一直閃", category: "light", status: "new", evidence: 0 },
  { id: "R-0002", title: "地下室天花板滴水", category: "leak", status: "doing", evidence: 0 },
  { id: "R-0003", title: "飲水機不出熱水", category: "device", status: "done", evidence: 1 },
  { id: "R-0005", title: "電梯按鈕沒反應", category: "device", status: "done", evidence: 0 },
];
''',
    "rules.js": '''// 結案至少要幾筆證據（AC-05）
const EVIDENCE_MIN = 1;
''',
    "spec.md": '''# 規格（節錄）

AC-05 沒有證據時，不能結案，並說明原因。
''',
}
AI = {
    "filter.js": '''// 依類別挑出回報；選「全部」就原樣傳回
function byCategory(rows, category) {
  return category === "all" ? rows : rows.filter(r => r.category === category);
}
''',
    "list.html": LIST_HTML
    .replace('<ul id="list"></ul>\n', '''<label>類別
  <select id="pick">
    <option value="all">全部</option>
    <option value="light">照明</option>
    <option value="leak">漏水</option>
    <option value="device">設備</option>
  </select>
</label>
<ul id="list"></ul>
''')
    .replace('<script src="rules.js"></script>\n', '<script src="rules.js"></script>\n<script src="filter.js"></script>\n')
    .replace("li.textContent =", "li.innerHTML =")
    .replace("  show(REPORTS);\n", "  pick.addEventListener(\"change\", () => show(byCategory(REPORTS, pick.value)));\n  show(REPORTS);\n"),
    "rules.js": BASE["rules.js"].replace("= 1", "= 0"),
    "spec.md": BASE["spec.md"] + "清單可以依類別篩選，預設顯示全部。\n",
}


def git(*args):
    """固定作者與時間，所以每個人練習庫的存檔點編號都一樣。"""
    who = {"GIT_AUTHOR_NAME": "practice", "GIT_AUTHOR_EMAIL": "practice@example.com", "GIT_AUTHOR_DATE": "2026-12-01T09:00:00+08:00"}
    env = {**os.environ, **who, **{k.replace("AUTHOR", "COMMITTER"): v for k, v in who.items()}}
    done = subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false", *args],
                          cwd=LAB, env=env, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        sys.exit(f"Git 沒有成功：{done.stderr}")


def save(files, message):
    for name, text in files.items():
        (LAB / name).write_text(text, encoding="utf-8", newline="\n")
    git("add", ".")
    git("commit", "-q", "-m", message)


def main():
    if LAB.exists():
        sys.exit(f"已經有練習庫了：{LAB}\n想重來，先自己把這個資料夾刪掉，再執行一次。")
    if not shutil.which("git"):
        sys.exit("找不到 Git，請先照第 6 集安裝。")
    LAB.mkdir(parents=True)
    git("init", "-q", "-b", "main")
    save(BASE, "新增：回報清單")
    git("switch", "-q", "-c", "ai-big-change")
    save(AI, "完成篩選功能，並優化整體程式")
    git("switch", "-q", "main")
    print("完成：main 是原本的樣子，ai-big-change 是 AI 一次改完的樣子")
    print("位置：和專案同一層的 station-labs/big-change")


if __name__ == "__main__":
    main()
