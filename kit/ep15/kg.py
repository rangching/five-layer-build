"""會記得時間的小圖譜：誰、什麼關係、誰，從哪天到哪天。

python3 kg.py check                                檢查圖有沒有自相矛盾
python3 kg.py ask 北棟電梯 maintained_by 2026-05-01   問某一天的事實
python3 kg.py history 北棟電梯 maintained_by         看這件事前後怎麼變
python3 kg.py change 圖書室冷氣 maintained_by 總務組 2027-01-01   事實變了：舊的收尾，加一條新的
python3 kg.py report R-0001                        一筆回報會變成哪幾條邊
python3 kg.py compare                              20 個問題，比較關鍵字搜尋和圖查詢
python3 kg.py refresh                              用圖更新舊案的負責人，分派助理有什麼不同
"""
import json
import re
import sys
from pathlib import Path

import assistant
import rules

DATA = Path(__file__).resolve().parent / "data"
NAMES = {"about": "說的是", "in": "位於", "reported_by": "回報人是", "assigned_to": "分派給",
         "handled_by": "處理的人是", "maintained_by": "負責人是"}
ONLY_ONE = {"in", "assigned_to", "maintained_by"}      # 同一天只能有一個答案的關係


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def save(graph, path):
    """一條邊寫一行，git diff 才看得出改了哪一條。"""
    row = lambda items: ",\n".join("    " + json.dumps(x, ensure_ascii=False) for x in items)
    path.write_text('{\n  "nodes": [\n' + row(graph["nodes"]) + '\n  ],\n  "edges": [\n' + row(graph["edges"]) + "\n  ]\n}\n", encoding="utf-8")


# ---------- 查詢 ----------

def is_valid(edge, at):
    """含開始那天，不含結束那天。valid_to 是 null 代表到現在還成立。"""
    return edge["valid_from"] <= at and (edge["valid_to"] is None or at < edge["valid_to"])


def query(s, p, at, graph=None):
    """at 那一天，s 的 p 是什麼？回傳清單，沒有就是空的。"""
    graph = graph or load("graph.json")
    return [e["o"] for e in graph["edges"] if e["s"] == s and e["p"] == p and is_valid(e, at)]


def who_points_to(o, p, at, graph):
    """反過來走：哪些東西的 p 是 o？"""
    return [e["s"] for e in graph["edges"] if e["o"] == o and e["p"] == p and is_valid(e, at)]


# ---------- 改變：不刪舊的 ----------

def bad_date(day):
    """日期是用文字比大小的，月和日沒補成兩位，順序就會錯。沒問題就回傳空字串。"""
    ok = isinstance(day, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", day)
    return "" if ok else f"日期「{day}」要寫成 2027-01-01 這種格式，月和日都補成兩位"


def change(graph, s, p, new, at):
    """從 at 那天起換成 new。舊的邊只補上結束日，不刪掉。回傳新的圖。"""
    if bad_date(at):
        raise ValueError(bad_date(at))
    names = {n["id"] for n in graph["nodes"]}
    if s not in names or new not in names:
        raise ValueError(f"圖上沒有「{s if s not in names else new}」，先加節點")
    if p not in ONLY_ONE:
        raise ValueError(f"「{p}」不是會換人的關係，可以改的有：" + "、".join(sorted(ONLY_ONE)))
    edges = [dict(e) for e in graph["edges"]]
    for e in edges:
        if (e["s"], e["p"]) != (s, p):
            continue
        if e["valid_from"] >= at:
            raise ValueError(f"{e['valid_from']} 已經有一條「{e['o']}」，不能插進它前面")
        if is_valid(e, at):
            if e["o"] == new:
                raise ValueError(f"本來就是「{new}」，不用改")
            e["valid_to"] = at
    edges.append({"s": s, "p": p, "o": new, "valid_from": at, "valid_to": None})
    return {"nodes": graph["nodes"], "edges": edges}


def check(graph):
    """找出圖裡自相矛盾的地方，空清單代表沒問題。"""
    names, problems = {n["id"] for n in graph["nodes"]}, []
    for i, e in enumerate(graph["edges"], 1):
        where = f"第 {i} 條 {e['s']} {NAMES.get(e['p'], e['p'])} {e['o']}"
        if e["p"] not in NAMES:
            problems.append(f"{where}：沒有「{e['p']}」這種關係")
        for end in (e["s"], e["o"]):
            if end not in names:
                problems.append(f"{where}：圖上沒有「{end}」這個節點")
        wrong = [bad_date(day) for day in (e["valid_from"], e["valid_to"]) if day is not None and bad_date(day)]
        problems += [f"{where}：{text}" for text in wrong]
        if e["valid_to"] is not None and e["valid_to"] <= e["valid_from"]:
            problems.append(f"{where}：結束日要晚於開始日")
        for other in graph["edges"][:i - 1]:
            same = (other["s"], other["p"]) == (e["s"], e["p"]) and e["p"] in ONLY_ONE
            if same and (is_valid(other, e["valid_from"]) or is_valid(e, other["valid_from"])):
                problems.append(f"{where}：和「{other['o']}」的時間重疊，同一天有兩個答案")
    return problems


def edges_from_report(report):
    """照第 3 集的詞彙，把一筆回報變成邊。不合規則的回報不准進來。"""
    problems = rules.validate(report)
    if problems:
        raise ValueError(f"{report['id']} 不能放進圖裡：{problems[0]}")
    start = report["created_at"][:10]
    edges = [(report["id"], "in", report["place"], start), (report["id"], "reported_by", report["reporter"], start)]
    if report["assignee"]:
        edges.append((report["id"], "assigned_to", report["assignee"], report["updated_at"][:10]))
    return [{"s": s, "p": p, "o": o, "valid_from": day, "valid_to": None} for s, p, o, day in edges]


# ---------- 比較：同一批事實，兩種找法 ----------

def sentences(graph):
    """把圖攤平成一句一句的文字，給關鍵字搜尋用。兩邊的資料完全一樣。"""
    lines = [f"{n['id']}：{n['title']}" for n in graph["nodes"] if n.get("title")]
    for e in graph["edges"]:
        lines.append(f"{e['s']} {NAMES[e['p']]} {e['o']}（{e['valid_from']} 到 {e['valid_to'] or '現在'}）")
    return lines


def keyword_search(question, lines, k):
    """數相同的兩字組合，重疊最多的排前面。"""
    words = assistant.pairs(question)
    return sorted(lines, key=lambda line: -len(words & assistant.pairs(line)))[:k]


ASKED = [("負責", "maintained_by"), ("在哪", "in"), ("回報", "reported_by"), ("處理", "handled_by")]


def graph_search(question, graph, today):
    """把問句翻成圖上的走法。認不得名字或關係，就老實回傳空清單。"""
    names = [(word, n) for n in graph["nodes"] for word in [n["id"]] + n.get("aliases", []) if word in question]
    if not names:
        return []
    node = max(names, key=lambda pair: len(pair[0]))[1]
    day = re.search(r"\d{4}-\d{2}-\d{2}", question)
    at, place = day.group() if day else today, node["id"]
    if "哪幾筆" in question or "同一台" in question:          # 找同一台設備的紀錄，反過來走
        device = place if node["type"] == "device" else (query(place, "about", today, graph) or [""])[0]
        return [r for r in who_points_to(device, "about", today, graph) if r != place]
    p = next((p for word, p in ASKED if word in question), None)
    if node["type"] == "report" and p == "maintained_by":     # 回報 → 設備 → 負責人，走兩步
        place = (query(place, "about", today, graph) or [""])[0]
    return query(place, p, at, graph)


def compare(graph, exam):
    lines, table, missed = sentences(graph), {}, []
    for q in exam["questions"]:
        found = keyword_search(q["ask"], lines, 3)
        hits = (all(a in found[0] for a in q["answer"]), all(any(a in line for line in found) for a in q["answer"]),
                sorted(graph_search(q["ask"], graph, exam["today"])) == sorted(q["answer"]))
        table.setdefault(q["kind"], []).append(hits)
        if not hits[2]:
            missed.append(q["ask"])
    return table, missed


# ---------- 接回分派助理 ----------

def refresh(history, graph, at):
    """舊案的內容照舊，只把「該找誰」換成那台設備現在的負責人。"""
    fresh = []
    for case in history:
        device = query(case["id"], "about", at, graph)
        now = query(device[0], "maintained_by", at, graph) if device else []
        fresh.append(dict(case, assignee=now[0]) if now else case)
    return fresh


# ---------- 指令 ----------

def show(edge):
    return f"{edge['s']} {NAMES[edge['p']]} {edge['o']}　{edge['valid_from']} 到 {edge['valid_to'] or '現在'}"


def show_compare(graph):
    table, missed = compare(graph, load("kg_questions.json"))
    print("關鍵字第 1 句  關鍵字前 3 句  圖查詢   問題種類")
    rows = list(table.items()) + [("全部", [hit for hits in table.values() for hit in hits])]
    for kind, hits in rows:
        a, b, c = (sum(h[i] for h in hits) for i in range(3))
        print(f"{a:>8}/{len(hits):<6}{b:>8}/{len(hits):<6}{c:>4}/{len(hits):<4}  {kind}")
    print("\n圖查詢答不出來的\n" + "\n".join(missed))


def show_refresh(graph):
    history, workers = assistant.load("history.json"), assistant.load("workers.json")
    fresh = refresh(history, graph, "2026-12-26")
    print(f"24 筆舊案裡，換了負責人的有 {sum(a != b for a, b in zip(history, fresh))} 筆")
    for title, place in (("電梯門一直關不起來", "南棟電梯"), ("電梯裡有異音", "北棟電梯"), ("電梯忽然停住", "南棟電梯")):
        print("\n" + title)
        report = assistant.make_report({"title": title, "place": place, "category": "device", "severity": 2})
        for name, cases in (("原本", history), ("更新後", fresh)):
            got = assistant.suggest(report, assistant.FakeModel(), assistant.make_tools(cases, workers), min_match=0.35)
            print(f"{name}　{got['assignee']}，根據 {got['confidence']}，{'交給人決定' if got['needs_human'] else '直接送出'}")


def main(words):
    graph, command, rest = load("graph.json"), words[0] if words else "", words[1:]
    try:
        if command == "check":
            problems = check(graph)
            print("\n".join(problems) or f"沒有矛盾：{len(graph['nodes'])} 個節點、{len(graph['edges'])} 條邊")
            return 1 if problems else 0
        if command == "ask" and len(rest) == 3:
            print("、".join(query(*rest, graph)) or "那一天沒有紀錄")
        elif command == "history" and len(rest) == 2:
            print("\n".join(show(e) for e in graph["edges"] if [e["s"], e["p"]] == rest) or "沒有紀錄")
        elif command == "change" and len(rest) == 4:
            graph = change(graph, *rest)
            save(graph, DATA / "graph.json")
            print("\n".join(show(e) for e in graph["edges"] if [e["s"], e["p"]] == rest[:2]))
        elif command == "report" and len(rest) == 1:
            report = next((r for r in load("reports_sample.json") if r["id"] == rest[0]), None)
            print("\n".join(map(show, edges_from_report(report))) if report else f"樣本裡沒有 {rest[0]}")
        elif command == "compare":
            show_compare(graph)
        elif command == "refresh":
            show_refresh(graph)
        else:
            print(__doc__)
    except ValueError as error:
        print("不行：" + str(error))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
