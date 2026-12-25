"""把分派助理的每一步寫進紀錄本，再用第 9 集的 trace_view.py 看。

python3 log_steps.py T-1301
python3 trace_view.py data/assistant.log.jsonl T-1301

每跑一次換一個追蹤編號。只記用了哪個工具、有沒有被退回，不記標題和位置。
"""
import os
import sys

os.environ.setdefault("STATION_LOG", "data/assistant.log.jsonl")   # 另存一檔，不混進第 9 集的練習紀錄
import assistant        # noqa: E402
import logbook          # noqa: E402


def main(trace_id="T-1301"):
    report = assistant.make_report({"title": "北棟電梯有異音", "place": "北棟電梯", "category": "device", "severity": 2})
    tools = assistant.make_tools(assistant.load("history.json"), assistant.load("workers.json"))
    steps = []
    result = assistant.suggest(report, assistant.FakeModel(), tools, log=steps)
    logbook.log("assistant.start", trace_id, span="run", report_id=report["id"])
    for step in steps:
        if step.startswith("工具 "):
            logbook.log("assistant.tool", trace_id, parent="run", tool=step[3:].split("：")[0])
        else:
            logbook.log("assistant.retry", trace_id, parent="run", level="warn")
    logbook.log("assistant.done", trace_id, parent="run", confidence=result["confidence"], needs_human=result["needs_human"])
    print(f"寫好了 {len(steps) + 2} 行：{logbook.LOG_PATH}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
