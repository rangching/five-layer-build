"""紀錄本：發生一件事，就在檔案最後加一行 JSON。

用法：log("report.saved", "T-1001", report_id="R-0012", ms=35)
每行一定有 ts（時間）、trace_id（追蹤編號）、event（事件）、level（等級），其餘欄位自己加。
"""
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

# 預設寫到這個檔案；設定環境變數 STATION_LOG 可以改寫到別處。第 10 集的伺服器會另外寫到 data/server.log.jsonl
LOG_PATH = Path(os.environ.get("STATION_LOG", Path(__file__).parent / "data" / "app.log.jsonl"))
LEVELS = ("info", "warn", "error")
TAIPEI = timezone(timedelta(hours=8))

# 這些欄位不可以進紀錄本：可能認得出人，或是鑰匙
BLOCKED = {"reporter", "name", "phone", "email", "address", "password", "token", "title", "place"}
PATTERNS = [(re.compile(r"09\d{2}[- ]?\d{3}[- ]?\d{3}"), "［電話］"),
            (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "［信箱］")]


def clean(key, value):
    """把不該留下的內容換掉，其他原樣傳回。"""
    if key in BLOCKED:
        return "［已遮蔽］"
    if isinstance(value, str):
        for pattern, label in PATTERNS:
            value = pattern.sub(label, value)
    elif isinstance(value, dict):
        return {k: clean(k, v) for k, v in value.items()}
    elif isinstance(value, (list, tuple)):
        return [clean("", v) for v in value]
    return value


def make_line(event, trace_id, **fields):
    """組出一筆紀錄，不寫檔。測試和示範都用它。"""
    ts = fields.pop("ts", None) or datetime.now(TAIPEI).isoformat(timespec="milliseconds")
    level = fields.pop("level", "info")
    if level not in LEVELS:
        raise ValueError(f"level 只能是 {'、'.join(LEVELS)}")
    line = {"ts": ts, "trace_id": trace_id, "event": event, "level": level}
    line.update({k: clean(k, v) for k, v in fields.items()})
    return line


def log(event, trace_id, **fields):
    """在紀錄本最後加一行，並傳回那一筆。只加，不改舊的。"""
    line = make_line(event, trace_id, **fields)
    path = Path(LOG_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")
    return line


if __name__ == "__main__":      # 直接執行時只示範，不寫檔
    demo = [
        ("report.received", dict(report_id="R-0101", severity=2)),
        ("report.received", dict(report_id="R-0102", reporter="小安", note="請打 0912-345-678")),
        ("report.received", dict(report_id="R-0103", note="請找三樓的小安")),
    ]
    for event, fields in demo:
        print(json.dumps(make_line(event, "T-0001", ts="2026-12-26T09:00:00.000+08:00", **fields), ensure_ascii=False))
