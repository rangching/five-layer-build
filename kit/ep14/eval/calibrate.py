"""校準評審：拿人工標註，檢查評審抓不抓得到不合格的理由。

python3 eval/calibrate.py --judge always     永遠說合格的評審（對照用）
python3 eval/calibrate.py --judge v1         看到「因為」「舊案」「負責」任何一個就放行
python3 eval/calibrate.py --judge v2         回頭查編號和名冊
加上 --split test：換成保留組，最後才跑。
加上 --seen 0.7：評審說 70% 合格時，推回真正的合格比例。

陽性＝不合格（有錯）。TPR 看抓到多少錯，TNR 看放行多少好的。
"""
import argparse
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import assistant                          # noqa: E402
from run_eval import wilson               # noqa: E402

CASES = {c["id"]: c for c in assistant.load("history.json")}
SCOPES = {w["name"]: w["scope"] for w in assistant.load("workers.json")}


# ---------- 評審：看一筆理由，回答 pass 或 fail。它們都是規則寫的替身，不是 AI ----------

def judge_always(row):
    return "pass"


def judge_v1(row):
    return "pass" if re.search("因為|舊案|負責", row["reason"]) else "fail"


def judge_v2(row):
    found = re.search(r"H-\d{3}", row["reason"])
    if found:                             # 有寫編號：查那一筆真的是交給這個人嗎
        case = CASES.get(found.group())
        return "pass" if case and case["assignee"] == row["assignee"] else "fail"
    if "名冊" in row["reason"]:           # 引用名冊：查負責範圍裡真的有這件事嗎
        return "pass" if assistant.pairs(row["reason"]) & assistant.pairs(SCOPES[row["assignee"]]) else "fail"
    return "fail"


JUDGES = {"always": judge_always, "v1": judge_v1, "v2": judge_v2}


# ---------- 計分 ----------

def count(rows, judge):
    """四格：人說不合格時評審抓到、漏掉；人說合格時評審放行、誤擋。"""
    n = {"抓到": 0, "漏掉": 0, "放行": 0, "誤擋": 0}
    for row in rows:
        said = judge(row)
        if row["human"] == "fail":
            n["抓到" if said == "fail" else "漏掉"] += 1
        else:
            n["放行" if said == "pass" else "誤擋"] += 1
    return n


def rates(n):
    total = sum(n.values())
    return {"一致率": (n["抓到"] + n["放行"], total),
            "TPR": (n["抓到"], n["抓到"] + n["漏掉"]),
            "TNR": (n["放行"], n["放行"] + n["誤擋"])}


def corrected_pass_rate(seen_pass, tpr, tnr):
    """評審說的合格比例，扣掉它漏掉和誤擋的，推回真正的合格比例。算不出來就回傳 None。"""
    skill = tpr + tnr - 1                 # 0 代表和亂猜一樣
    if skill <= 0:
        return None
    return min(1.0, max(0.0, (seen_pass - (1 - tpr)) / skill))


def read_labels(split):
    with open(HERE / "judge_labels.csv", encoding="utf-8-sig", newline="") as f:
        return [row for row in csv.DictReader(f) if row["split"] == split]


def show_corrected(seen, n):
    share = {name: good / total for name, (good, total) in rates(n).items()}
    real = corrected_pass_rate(seen, share["TPR"], share["TNR"])
    if real is None:
        print(f"\n評審說 {seen:.0%} 合格，但它和亂猜差不多，推不回真正的比例")
    else:
        print(f"\n評審說 {seen:.0%} 合格，校正後大約是 {real:.0%}")


def main(words=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--judge", choices=JUDGES, default="v1")
    parser.add_argument("--split", choices=["dev", "test"], default="dev")
    parser.add_argument("--seen", type=float, help="評審在新資料上說合格的比例，0 到 1")
    args = parser.parse_args(words)
    rows, judge = read_labels(args.split), JUDGES[args.judge]
    n = count(rows, judge)
    print(f"評審 {args.judge}，{args.split} 組 {len(rows)} 筆")
    print(f"人說不合格 {n['抓到'] + n['漏掉']:>2} 筆：抓到 {n['抓到']}、漏掉 {n['漏掉']}")
    print(f"人說合格   {n['放行'] + n['誤擋']:>2} 筆：放行 {n['放行']}、誤擋 {n['誤擋']}\n")
    for name, (good, total) in rates(n).items():
        low, high = wilson(good, total)
        print(f"{name:<4} {good}/{total} ＝ {good / total:.0%}   95% 區間 {low:.0%}～{high:.0%}")
    if args.seen is not None:
        show_corrected(args.seen, n)
        return 0
    print("\n評審和人不同的地方")
    for row in rows:
        said = judge(row)
        if said != row["human"]:
            print(f"{row['id']} {'漏掉' if said == 'pass' else '誤擋'}｜{row['title']} → {row['assignee']}｜{row['reason']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
