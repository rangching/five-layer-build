"""現場回報站的規則。所有程式都從這裡拿規則，不要在別的檔案重寫一份。

只用 Python 標準函式庫。時間一律由外面傳進來，這樣測試才能重現。
"""
import copy
import re
from datetime import datetime, timedelta

CATEGORIES = {"light": "照明", "leak": "漏水", "device": "設備", "environment": "環境", "other": "其他"}
STATUSES = {"new": "新回報", "assigned": "已分派", "doing": "處理中", "done": "已結案", "rejected": "不受理"}

# 只有這 7 條路可以走，其他一律拒絕
TRANSITIONS = {
    "new": {"assigned", "rejected"},
    "assigned": {"doing", "new"},
    "doing": {"done", "assigned"},
    "done": {"doing"},
    "rejected": set(),
}

SLA_HOURS = {1: 72, 2: 24, 3: 4}          # 緊急程度 → 幾小時內要結案
NEEDS_ASSIGNEE = {"assigned", "doing", "done"}


def _text_error(report, field, label, low, high):
    value = report.get(field)
    if not isinstance(value, str) or not low <= len(value.strip()) <= high:
        return [f"{field}：{label}要 {low} 到 {high} 個字"]
    return []


def _is_time(value):
    try:
        return datetime.fromisoformat(value).tzinfo is not None
    except (TypeError, ValueError):
        return False


def validate(report):
    """檢查一筆回報，回傳錯誤清單。空清單代表通過。"""
    errors = []
    if not isinstance(report.get("id"), str) or not re.fullmatch(r"R-[0-9]{4}", report["id"]):
        errors.append("id：編號要像 R-0001")
    errors += _text_error(report, "title", "標題", 4, 60)
    errors += _text_error(report, "place", "位置", 2, 40)
    if report.get("category") not in CATEGORIES:
        errors.append("category：類別不在清單裡")
    severity = report.get("severity")
    if type(severity) is not int or severity not in SLA_HOURS:
        errors.append("severity：緊急程度只能是 1、2、3")
    if report.get("status") not in STATUSES:
        errors.append("status：狀態不在清單裡")
    errors += _text_error(report, "reporter", "回報人暱稱", 1, 20)
    if report.get("status") in NEEDS_ASSIGNEE and not report.get("assignee"):
        errors.append("assignee：這個狀態一定要有處理人")
    evidence = report.get("evidence")
    if not isinstance(evidence, list):
        errors.append("evidence：證據要是一份清單")
    elif report.get("status") == "done" and len(evidence) == 0:
        errors.append("evidence：結案至少要有 1 筆證據")
    for field in ("created_at", "updated_at"):
        if not _is_time(report.get(field)):
            errors.append(f"{field}：時間要含時區，例如 2026-12-26T09:00:00+08:00")
    return errors


def can_move(report, to):
    """能不能改成 to 狀態。回傳 (可不可以, 原因)。"""
    now_status = report.get("status")
    if to not in STATUSES:
        return False, f"沒有「{to}」這個狀態"
    if to not in TRANSITIONS.get(now_status, set()):
        return False, f"「{STATUSES.get(now_status, now_status)}」不能直接變成「{STATUSES[to]}」"
    if to in NEEDS_ASSIGNEE and not report.get("assignee"):
        return False, "還沒有處理人"
    if to == "done" and not report.get("evidence"):
        return False, "還沒有證據，不能結案"
    return True, "可以"


def move(report, to, now, assignee=None, evidence=None):
    """改狀態，回傳新的一筆，原本那筆不動。不合規定就丟出 ValueError。"""
    changed = copy.deepcopy(report)
    if assignee:
        changed["assignee"] = assignee
    if evidence:
        changed["evidence"] = changed.get("evidence", []) + [evidence]
    ok, reason = can_move(changed, to)
    if not ok:
        raise ValueError(reason)
    if to == "new":                       # 退回：清掉處理人，重新分派
        changed["assignee"] = None
    changed["status"] = to
    changed["updated_at"] = now
    return changed


def overdue(report, now):
    """超過時限還沒結案就算逾時。剛好等於時限不算。"""
    if report["status"] in ("done", "rejected"):
        return False
    start = datetime.fromisoformat(report["created_at"])
    limit = timedelta(hours=SLA_HOURS[report["severity"]])
    return datetime.fromisoformat(now) - start > limit
