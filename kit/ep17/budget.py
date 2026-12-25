"""錯誤預算：這段時間可以失敗幾次、已經用掉多少、還能不能開放給更多人。

python3 budget.py                                   從 data/server.log.jsonl 算
python3 budget.py --total 1000 --failed 3           自己給數字
加上 --slo 99.5 可以改目標（預設 99）
"""
import argparse
import json
import sys
from pathlib import Path

LOG = Path(__file__).resolve().parent / "data" / "server.log.jsonl"


def count(path):
    """數伺服器回答了幾次、其中幾次是自己出錯（代碼 500 以上）。填錯欄位的 400 不算。"""
    total = failed = 0
    if not Path(path).is_file():
        return 0, 0
    for text in Path(path).read_text(encoding="utf-8").splitlines():
        try:
            line = json.loads(text)
        except ValueError:                     # 寫到一半就斷掉的行，跳過
            continue
        if isinstance(line, dict) and line.get("event") == "api.answer":
            total += 1
            failed += line.get("code", 0) >= 500
    return total, failed


def budget(total, failed, slo):
    """回傳 (可以失敗幾次, 已用百分比, 建議)。"""
    allowed = round(total * (100 - slo) / 100, 6)
    if failed == 0:
        used = 0.0
    elif allowed == 0:
        used = float("inf")
    else:
        used = failed / allowed * 100
    if used >= 100:
        advice = "停止開放，先修問題"
    elif used >= 50:
        advice = "先不要增加人數，查清楚原因"
    else:
        advice = "可以照計畫開放下一批"
    return allowed, used, advice


def main(argv=None):
    ask = argparse.ArgumentParser(description="算錯誤預算")
    ask.add_argument("--total", type=int)
    ask.add_argument("--failed", type=int, default=0)
    ask.add_argument("--slo", type=float, default=99)
    option = ask.parse_args(argv)
    if not 0 < option.slo < 100:
        print("目標要大於 0、小於 100。100％ 代表一次都不准失敗，沒有預算可算")
        return 1
    total, failed = (option.total, option.failed) if option.total is not None else count(LOG)
    if option.total is None and not LOG.is_file():
        print("找不到 data/server.log.jsonl。先啟動 server.py，在網頁上操作幾次，伺服器就會留下紀錄")
        return 1
    if total <= 0:
        print("還沒有任何請求，先用一陣子再來算")
        return 1
    allowed, used, advice = budget(total, failed, option.slo)
    print(f"請求 {total} 次，失敗 {failed} 次，目標 {option.slo:g}％")
    print(f"可以失敗 {allowed:g} 次，已經用掉 " + ("超過 100％" if used == float("inf") else f"{used:.0f}％"))
    if allowed < 1:
        print("請求太少，失敗 1 次就會超過預算，先逐一看失敗的原因")
        advice = advice if failed else "再用一陣子，累積夠多請求才算得準"
    print("建議：" + advice)
    return 0


if __name__ == "__main__":
    sys.exit(main())
