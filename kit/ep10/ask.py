"""不打開網頁，直接向伺服器要清單。用來確認：擋人的是伺服器，不是畫面。

用法：python3 ask.py <角色> [暱稱]　例如：python3 ask.py reporter 小安
角色：reporter 回報人、dispatcher 分派人、worker 處理人
"""
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

def clean(text):
    """拿掉看不見的控制字元，免得一則標題蓋掉畫面上其他的字。"""
    return "".join(c for c in str(text) if ord(c) >= 32 and not 127 <= ord(c) < 160)


role = sys.argv[1] if len(sys.argv) > 1 else ""
user = sys.argv[2] if len(sys.argv) > 2 else ""
request = Request("http://127.0.0.1:8000/api/reports", headers={"X-Role": role, "X-User": quote(user)})
try:
    with urlopen(request, timeout=10) as answer:
        reports = json.loads(answer.read())
    print(f"{answer.status}　看到 {len(reports)} 筆")
    for r in reports:
        print(f"{r['id']}　回報人 {clean(r['reporter'])}　{clean(r['title'])}")
except HTTPError as error:
    print(f"{error.code}　{json.loads(error.read())['error']}")
except URLError:
    print("連不到伺服器。先在另一個終端機視窗執行 python3 server.py")
