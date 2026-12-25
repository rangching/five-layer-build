"""把回報資料開一個「只能看」的窗口給 AI（進階，選用）。

直接試，不用安裝任何東西：
  Mac      python3 mcp_server.py --try new
  Windows  py mcp_server.py --try new
當成 MCP 伺服器執行，要先安裝 mcp 套件，做法見第 6 集的進階步驟。
"""
import json
import sys
from pathlib import Path
from typing import Literal, get_args

DATA = Path(__file__).resolve().parent / "data" / "reports_sample.json"
Status = Literal["", "new", "assigned", "doing", "done", "rejected"]     # 寫成清單，AI 連上時就看得到能填什麼
SHOWN = ("id", "title", "place", "category", "severity", "status", "assignee")   # 不給回報人的暱稱，AI 用不到


def list_reports(status: Status = "") -> list[dict]:
    """列出現場回報站的回報，只能看，不能改。

    status 可以是 new（新回報）、assigned（已分派）、doing（處理中）、done（已結案）、rejected（不受理）。
    留空就列出全部。
    """
    allowed = get_args(Status)
    if status not in allowed:
        raise ValueError(f"沒有「{status}」這個狀態，只能是 {'、'.join(allowed[1:])}，或留空")
    reports = json.loads(DATA.read_text(encoding="utf-8"))
    return [{key: r[key] for key in SHOWN} for r in reports if not status or r["status"] == status]


def serve():
    try:
        from mcp.server import MCPServer
    except ImportError:
        # 不可以用一般的 print：標準輸出是留給 MCP 傳訊息用的
        print("還沒有安裝 mcp 套件，或版本太舊。請看第 6 集的進階步驟。", file=sys.stderr)
        return 1
    server = MCPServer("report-station")
    server.tool()(list_reports)
    server.run(transport="stdio")
    return 0


def main(args):
    if args[:1] == ["--try"]:
        try:
            print(json.dumps(list_reports(args[1] if len(args) > 1 else ""), ensure_ascii=False, indent=2))
            return 0
        except ValueError as error:
            print(error)
            return 1
    return serve()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
