"""算算看：把檔案貼給 AI，各占多少字？

  Mac      python3 tools/context_budget.py
  Windows  py tools/context_budget.py
也可以只算指定的檔案，例如：python3 tools/context_budget.py AGENTS.md docs/spec.md
這裡數的是「字元」，中文字、英文字母、標點、空白都算一個。
AI 計量用的是 token，每個模型的切法不同，所以這裡只用來比大小，不能拿來算費用。
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT = ["AGENTS.md", "skills/add-report-field/SKILL.md", "docs/domain.md", "docs/spec.md",
           "docs/contract.md", "schema/report.schema.json", "docs/problem.md", "index.html"]


def count(names, root=ROOT):
    """回傳 [(檔名, 字元數)]，由多到少。找不到的檔案算 0。"""
    sizes = []
    for name in names:
        path = root / name
        sizes.append((name, len(path.read_text(encoding="utf-8-sig")) if path.is_file() else 0))
    return sorted(sizes, key=lambda item: -item[1])


def main(names):
    sizes = count(names or DEFAULT)
    total = sum(n for _, n in sizes)
    for name, n in sizes:
        share = n / total * 100 if total else 0
        print(f"{n:>7,} 字  {share:5.1f}%  {name}" + ("（找不到）" if n == 0 else ""))
    print(f"{total:>7,} 字  合計")


if __name__ == "__main__":
    main(sys.argv[1:])
