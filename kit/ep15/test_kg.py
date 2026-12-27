"""圖譜的測試：查得到當時的事實、改變不刪舊的、矛盾抓得到。"""
import copy
import json
import unittest

import kg

LIFT = ("北棟電梯", "maintained_by")


class QueryTest(unittest.TestCase):
    def setUp(self):
        self.graph = kg.load("graph.json")

    def test_answer_depends_on_the_day(self):
        self.assertEqual(kg.query(*LIFT, "2026-05-01", self.graph), ["老張電機"])
        self.assertEqual(kg.query(*LIFT, "2026-12-26", self.graph), ["電梯廠商"])

    def test_change_day_belongs_to_the_new_one(self):
        self.assertEqual(kg.query(*LIFT, "2026-09-30", self.graph), ["老張電機"])
        self.assertEqual(kg.query(*LIFT, "2026-10-01", self.graph), ["電梯廠商"])

    def test_unknown_gives_empty_list(self):
        self.assertEqual(kg.query(*LIFT, "2020-01-01", self.graph), [])
        self.assertEqual(kg.query("沒有這個", "in", "2026-12-26", self.graph), [])


class ChangeTest(unittest.TestCase):
    def setUp(self):
        self.graph = kg.load("graph.json")

    def test_old_fact_is_closed_not_deleted(self):
        after = kg.change(self.graph, *LIFT, "總務組", "2027-01-01")
        self.assertEqual(len(after["edges"]), len(self.graph["edges"]) + 1)
        self.assertEqual(kg.query(*LIFT, "2026-12-31", after), ["電梯廠商"])
        self.assertEqual(kg.query(*LIFT, "2027-01-01", after), ["總務組"])
        self.assertEqual(kg.check(after), [])

    def test_input_graph_is_not_touched(self):
        before = copy.deepcopy(self.graph)
        kg.change(self.graph, *LIFT, "總務組", "2027-01-01")
        self.assertEqual(self.graph, before)

    def test_bad_changes_are_refused(self):
        for new, day in (("沒登記的人", "2027-01-01"), ("總務組", "2026-10-01"), ("電梯廠商", "2027-01-01"), ("總務組", "2027-1-1")):
            with self.assertRaises(ValueError):
                kg.change(self.graph, *LIFT, new, day)

    def test_finished_events_cannot_change(self):
        with self.assertRaises(ValueError):
            kg.change(self.graph, "H-006", "handled_by", "總務組", "2027-01-01")


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.graph = kg.load("graph.json")

    def add(self, s, p, o, start="2026-12-01", end=None):
        self.graph["edges"].append({"s": s, "p": p, "o": o, "valid_from": start, "valid_to": end})
        return "".join(kg.check(self.graph))

    def test_shipped_graph_is_clean(self):
        self.assertEqual(kg.check(self.graph), [])

    def test_two_answers_on_one_day(self):
        self.assertIn("同一天有兩個答案", self.add(*LIFT, "總務組"))

    def test_unknown_node_and_relation(self):
        self.assertIn("沒有「路人」這個節點", self.add("北棟電梯", "maintained_by", "路人", "2024-01-01", "2024-02-01"))
        self.assertIn("沒有「喜歡」這種關係", self.add("總務組", "喜歡", "園藝組"))
        self.assertIn("日期「2024-3-1」", self.add("南棟電梯", "maintained_by", "總務組", "2024-01-01", "2024-3-1"))


class ConnectTest(unittest.TestCase):
    def test_report_follows_the_vocabulary(self):
        reports = {r["id"]: r for r in kg.load("reports_sample.json")}
        self.assertEqual([e["p"] for e in kg.edges_from_report(reports["R-0002"])], ["in", "reported_by", "assigned_to"])
        with self.assertRaises(ValueError):
            kg.edges_from_report(reports["R-0004"])

    def test_refresh_replaces_people_who_left(self):
        old = kg.assistant.load("history.json")
        new = kg.refresh(old, kg.load("graph.json"), "2026-12-26")
        self.assertNotIn("老張電機", [c["assignee"] for c in new])
        self.assertEqual(json.dumps(old, ensure_ascii=False).count("老張電機"), 2)


if __name__ == "__main__":
    unittest.main()
