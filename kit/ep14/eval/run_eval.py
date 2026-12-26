"""分派助理的考試：跑題庫、算通過率、列出失敗的題目。

python3 eval/run_eval.py --try 那個東西又壞了 other          自己出一題試試
python3 eval/run_eval.py                                  練習組 35 題
python3 eval/run_eval.py --extra eval/history_extra.json  補上舊案再跑一次，列出哪幾題變了
python3 eval/run_eval.py --split test                     保留組 15 題，最後才跑
加上 --min-match 0.35：舊案要夠像才算根據。
加上 --min 0.8：通過率沒到就以失敗結束，給自動檢查用。
"""
import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))      # 讓這支程式找得到上一層的 assistant.py
import assistant                          # noqa: E402


def wilson(good, total, z=1.96):
    """95% Wilson 區間：真正的通過率大概落在哪裡。"""
    if total == 0:
        return 0.0, 1.0
    p = good / total
    middle = (p + z * z / (2 * total)) / (1 + z * z / total)
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return max(0.0, middle - half), min(1.0, middle + half)


RISKY = ("派錯人", "該問人卻自己決定")      # 送出前沒有人看過的錯，比多問一次嚴重


def judge(result, expected):
    """用程式直接對答案。回傳空字串代表通過，否則是失敗的種類。"""
    if expected["needs_human"]:
        if not result["needs_human"]:
            return "該問人卻自己決定"
        if expected["assignee"] and result["assignee"] != expected["assignee"]:
            return "有問人，但建議錯"
        return ""
    if result["needs_human"]:
        return "多問了人"
    return "" if result["assignee"] == expected["assignee"] else "派錯人"


def read_cases(split):
    lines = (HERE / "cases.jsonl").read_text(encoding="utf-8").splitlines()
    return [case for case in map(json.loads, lines) if split in case["tags"]]


def run(cases, history, seed=1, min_match=assistant.MIN_MATCH):
    """跑一輪，回傳 [(題目, 助理的回答, 失敗種類)]。"""
    model = assistant.FakeModel(seed)
    tools = assistant.make_tools(history, assistant.load("workers.json"))
    rows = []
    for case in cases:
        report = assistant.make_report(case["input"], int(case["id"][2:]))
        result = assistant.suggest(report, model, tools, min_match=min_match)
        rows.append((case, result, judge(result, case["expected"])))
    return rows


def line(name, rows):
    good = sum(not fail for _, _, fail in rows)
    low, high = wilson(good, len(rows))
    return f"{good:>3}/{len(rows):<3} {good / len(rows):>5.0%}   {low:.0%}～{high:.0%}   {name}"


def report(rows):
    print("通過  通過率  95% 區間   分組")
    print(line("全部", rows))
    for tag in dict.fromkeys(case["tags"][0] for case, _, _ in rows):
        print(line(tag, [row for row in rows if row[0]["tags"][0] == tag]))
    risky = sum(fail in RISKY for _, _, fail in rows)
    print(f"\n沒問人就做錯：{risky} 題；只是多問了人：{sum(fail == '多問了人' for _, _, fail in rows)} 題")
    print("\n失敗的題目")
    for case, result, fail in rows:
        if fail:
            want = case["expected"]["assignee"] or "交給人"
            print(f"{case['id']} {fail}｜{case['input']['title']}｜建議 {result['assignee']}（{result['confidence']}），標準答案 {want}")


def flips(before, after):
    """同一題前後比較，比只看總分清楚。"""
    fixed = [a[0]["id"] for a, b in zip(after, before) if b[2] and not a[2]]
    broken = [a[0]["id"] for a, b in zip(after, before) if a[2] and not b[2]]
    print(f"\n和改之前比：修好 {len(fixed)} 題 {' '.join(fixed)}；弄壞 {len(broken)} 題 {' '.join(broken)}")


def try_one(title, category, min_match):
    report, log = assistant.make_report({"title": title, "place": "一樓", "category": category, "severity": 2}), []
    tools = assistant.make_tools(assistant.load("history.json"), assistant.load("workers.json"))
    result = assistant.suggest(report, assistant.FakeModel(), tools, min_match=min_match, log=log)
    for step in log:
        print(assistant.shorten(step))
    print(f"建議 {result['assignee']}，根據 {result['confidence']}，{'交給人決定' if result['needs_human'] else '直接送出'}\n理由：{result['reason']}")


def main(words=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["dev", "test"], default="dev")
    parser.add_argument("--extra", help="要補進去的舊案檔")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--min-match", type=float, default=assistant.MIN_MATCH, help="舊案至少要多像才算根據，0 到 1")
    parser.add_argument("--min", type=float, default=0.0)
    parser.add_argument("--try", nargs=2, dest="one", metavar=("標題", "類別"))
    args = parser.parse_args(words)
    if args.one:
        return try_one(*args.one, args.min_match)
    cases, history = read_cases(args.split), assistant.load("history.json")
    before = run(cases, history, args.seed)
    if args.extra:
        history += json.loads(Path(args.extra).read_text(encoding="utf-8"))
    rows = run(cases, history, args.seed, args.min_match)
    report(rows)
    if args.extra or args.min_match != assistant.MIN_MATCH:
        flips(before, rows)
    rate = sum(not fail for _, _, fail in rows) / len(rows)
    if rate < args.min:
        print(f"\n沒過門檻：{rate:.0%} 低於 {args.min:.0%}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
