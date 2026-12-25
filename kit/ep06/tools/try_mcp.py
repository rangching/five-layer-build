"""扮演 AI 那一邊，連上 mcp_server.py 問兩件事（進階，要先安裝 mcp 套件）。

它會自己啟動 mcp_server.py，問「你有哪些工具」，再請它列出一種狀態的回報。
"""
import asyncio
import json
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters, stdio_client

SERVER = Path(__file__).resolve().parent.parent / "mcp_server.py"


async def main(status):
    start = StdioServerParameters(command=sys.executable, args=[str(SERVER)])
    async with Client(stdio_client(start)) as client:
        tools = (await client.list_tools()).tools
        print("有哪些工具：", "、".join(t.name for t in tools))
        result = await client.call_tool("list_reports", {"status": status})
        print("有沒有出錯：", result.is_error)
        if result.is_error:
            print(result.content[0].text)
        else:
            print(json.dumps(result.structured_content, ensure_ascii=False, indent=2))


asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "doing"))
