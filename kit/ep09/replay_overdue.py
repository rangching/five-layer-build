"""重播實驗：只換一個條件，看逾時的結果變不變。

條件甲：用手機送來的 created_at（出事時的做法）
條件乙：用伺服器收到的時間 ts
規則、現在時間、緊急程度都相同。只讀紀錄，不改任何檔案。
"""
import sys
from datetime import datetime

from rules import overdue
from trace_view import group, read_log


def replay(items):
    """重算一條「新回報」追蹤，回傳兩種條件的結果。不是新回報就傳回 None。"""
    got = next((x for x in items if x["event"] == "report.received"), None)
    seen = next((x for x in items if x["event"] == "overdue.checked"), None)
    if not got or not seen:
        return None
    base = {"status": "new", "severity": got["severity"]}
    gap = datetime.fromisoformat(got["ts"]) - datetime.fromisoformat(got["created_at"])
    return {
        "report_id": got["report_id"], "severity": got["severity"], "client": got["client"],
        "gap": round(gap.total_seconds() / 3600),
        "phone": overdue({**base, "created_at": got["created_at"]}, seen["ts"]),
        "server": overdue({**base, "created_at": got["ts"]}, seen["ts"]),
    }


def main(path):
    results = [r for r in map(replay, group(read_log(path)).values()) if r]
    word = {True: "逾時", False: "正常"}
    print("回報    緊急  版本       差幾小時  甲：手機時間  乙：伺服器時間")
    for r in results:
        print(f"{r['report_id']}  {r['severity']}     {r['client']}  {r['gap']}         {word[r['phone']]}          {word[r['server']]}")
    late = [r for r in results if r["gap"]]
    print(f"{len(results)} 筆新回報：{len(late)} 筆的時間差了 8 小時，其中 {sum(r['phone'] != r['server'] for r in late)} 筆的逾時結果因此改變")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/app.log.jsonl")
