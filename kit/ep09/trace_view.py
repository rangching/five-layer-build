"""把紀錄本排成看得懂的樣子。只讀，不會改到紀錄。

列出全部追蹤：   python3 trace_view.py data/app.log.jsonl
看一條追蹤：     python3 trace_view.py data/app.log.jsonl T-2001
篩選（可多個）： python3 trace_view.py data/app.log.jsonl severity=3 overdue=true
"""
import json
import sys
from datetime import datetime
from pathlib import Path

HIDDEN = {"ts", "trace_id", "event", "level", "span", "parent"}   # 樹上不重複顯示這些
WORST = {"info": 0, "warn": 1, "error": 2}


def read_log(path):
    """一行一筆讀進來。壞掉的行說出行號，跳過，不讓整份看不了。"""
    lines = []
    for number, text in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not text.strip():
            continue
        try:
            lines.append(json.loads(text))
        except json.JSONDecodeError:
            print(f"第 {number} 行不是完整的 JSON，跳過")
    return lines


def group(lines):
    """依 trace_id 分組，每組照時間排好。"""
    traces = {}
    for line in lines:
        traces.setdefault(line["trace_id"], []).append(line)
    for items in traces.values():
        items.sort(key=lambda x: x["ts"])
    return traces


def ms_between(first, later):
    gap = datetime.fromisoformat(later["ts"]) - datetime.fromisoformat(first["ts"])
    return round(gap.total_seconds() * 1000)


def as_text(value):
    """true、3 這類值用 JSON 的寫法，文字就不加引號。"""
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def matches(items, wanted):
    """這條追蹤裡，每個條件是不是都至少有一行符合。"""
    return all(any(key in x and as_text(x[key]) == value for x in items) for key, value in wanted.items())


def summary(traces):
    rows = ["trace_id  time      lines      ms  level  report  first event"]
    for trace_id, items in traces.items():
        first = items[0]
        level = max((x["level"] for x in items), key=WORST.get)
        report = next((x["report_id"] for x in items if "report_id" in x), "-")
        rows.append(f"{trace_id:<8}  {first['ts'][11:19]}  {len(items):>5}  {ms_between(first, items[-1]):>6}  "
                    f"{level:<5}  {report:<6}  {first['event']}")
    rows.append(f"共 {len(traces)} 條追蹤")
    return "\n".join(rows)


def tree(items):
    """parent 指向哪個 span，就畫在它下面。沒有 parent 的放在最外層。"""
    spans = {x["span"] for x in items if "span" in x}
    children, roots = {}, []
    for x in items:
        parent = x.get("parent")
        (children.setdefault(parent, []) if parent in spans and parent != x.get("span") else roots).append(x)
    rows = [f"{items[0]['trace_id']}　{items[0]['ts'][:19]} 開始　{len(items)} 筆　共 {ms_between(items[0], items[-1])} 毫秒"]

    def draw(x, before, joint, after):
        extra = "  ".join(f"{k}={as_text(v)}" for k, v in x.items() if k not in HIDDEN)
        mark = "" if x["level"] == "info" else f"[{x['level']}] "
        rows.append(f"{ms_between(items[0], x):>6}  {before}{joint}{mark}{x['event']}  {extra}".rstrip())
        kids = children.pop(x.get("span"), []) if "span" in x else []
        for i, kid in enumerate(kids):
            last = i == len(kids) - 1
            draw(kid, before + after, "└─ " if last else "├─ ", "   " if last else "│  ")

    for x in roots:
        draw(x, "", "", "")
    return "\n".join(rows)


def main(args):
    if not args:
        print(__doc__)
        return 1
    traces = group(read_log(args[0]))
    wanted = dict(a.split("=", 1) for a in args[1:] if "=" in a)
    ids = [a for a in args[1:] if "=" not in a]
    if ids:
        for trace_id in ids:
            print(tree(traces[trace_id]) if trace_id in traces else f"找不到 {trace_id}")
        return 0 if all(i in traces for i in ids) else 1
    print(summary({k: v for k, v in traces.items() if matches(v, wanted)}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
