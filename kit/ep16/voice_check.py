"""檢查 voice.html 產生的回報能不能收。

用法：python3 voice_check.py data/voice_report.json
每項檢查印 PASS 或 FAIL，有 FAIL 就以錯誤碼 1 結束。
"""
import json
import sys
from pathlib import Path

import rules


def check(report):
    """回傳 [(過不過, 說明), …]。前一項看欄位，後兩項看「剛送出的回報」該有的樣子。"""
    errors = rules.validate(report)
    results = [(not errors, "欄位符合規則" if not errors else "欄位有錯：" + "；".join(errors))]
    fresh = report.get("status") == "new" and not report.get("assignee")
    results.append((fresh, "是新回報，還沒有處理人" if fresh else "剛送出的回報，狀態要是 new，處理人要空著"))
    proof = report.get("evidence") or []
    results.append((not proof, "結案證據是空的" if not proof
                    else f"已經有 {len(proof)} 筆證據：還沒修就放證據，之後沒修也能結案"))
    return results


def main(path):
    try:
        report = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        print(f"找不到 {path}")
        return 1
    except json.JSONDecodeError as error:
        print(f"讀不懂這份 JSON，看第 {error.lineno} 行")
        return 1
    if not isinstance(report, dict):
        print("一次檢查一筆，內容要用大括號 { } 包起來")
        return 1
    results = check(report)
    for ok, text in results:
        print("PASS" if ok else "FAIL", text)
    return 0 if all(ok for ok, _ in results) else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("用法：python3 voice_check.py 檔案.json")
    sys.exit(main(sys.argv[1]))
