"""分派助理的測試。模型用假的，所以每次結果都一樣，也不用網路。"""
import json
import unittest

import assistant as a


class Script:
    """照稿演出的模型：依序回覆準備好的句子，用完就重複最後一句。"""
    def __init__(self, *lines):
        self.lines, self.calls, self.prompts = list(lines), 0, []

    def ask(self, prompt):
        self.prompts.append(prompt)
        self.calls += 1
        return self.lines[min(self.calls, len(self.lines)) - 1]


def answer(name):
    return json.dumps({"assignee": name, "reason": "測試", "confidence": 0.99}, ensure_ascii=False)


CASES, ROSTER = '{"tool": "similar_cases"}', '{"tool": "list_workers"}'


class AssistantTest(unittest.TestCase):
    def setUp(self):
        self.tools = a.make_tools(a.load("history.json"), a.load("workers.json"))
        self.lamp = a.make_report({"title": "三樓走廊燈一直閃", "place": "三樓走廊", "category": "light", "severity": 2})

    def test_clear_case_goes_through(self):
        got = a.suggest(self.lamp, Script(CASES, ROSTER, answer("水電維修")), self.tools)
        self.assertEqual(set(got), {"assignee", "reason", "confidence", "needs_human"})
        self.assertEqual((got["assignee"], got["needs_human"]), ("水電維修", False))

    def test_bad_format_is_sent_back(self):
        model = Script("好的！我來幫忙", CASES, ROSTER, answer("水電維修"))
        self.assertFalse(a.suggest(self.lamp, model, self.tools)["needs_human"])
        self.assertIn("退回：回覆不是 JSON", model.prompts[1])

    def test_name_not_on_roster_is_never_returned(self):
        got = a.suggest(self.lamp, Script(CASES, ROSTER, answer("林師傅")), self.tools)
        self.assertEqual((got["assignee"], got["needs_human"]), (None, True))

    def test_must_look_up_before_answering(self):
        got = a.suggest(self.lamp, Script(answer("水電維修")), self.tools)
        self.assertTrue(got["needs_human"])

    def test_stops_at_step_limit(self):
        model = Script(CASES)
        self.assertTrue(a.suggest(self.lamp, model, self.tools, max_steps=5)["needs_human"])
        self.assertEqual(model.calls, 5)

    def test_unknown_tool_is_not_run(self):
        got = a.suggest(self.lamp, Script('{"tool": "delete_all"}'), self.tools)
        self.assertTrue(got["needs_human"])

    def test_model_confidence_is_ignored(self):
        got = a.suggest(self.lamp, Script(CASES, ROSTER, answer("園藝組")), self.tools)
        self.assertEqual((got["confidence"], got["needs_human"]), (0.0, True))

    def test_danger_always_asks_human(self):
        got = a.suggest(dict(self.lamp, severity=3), Script(CASES, ROSTER, answer("水電維修")), self.tools)
        self.assertEqual((got["assignee"], got["needs_human"]), ("水電維修", True))

    def test_invalid_report_never_reaches_model(self):
        model = Script(answer("水電維修"))
        self.assertTrue(a.suggest(dict(self.lamp, severity=5), model, self.tools)["needs_human"])
        self.assertEqual(model.calls, 0)

    def test_report_is_not_changed(self):
        before = json.dumps(self.lamp, ensure_ascii=False)
        a.suggest(self.lamp, a.FakeModel(), self.tools)
        self.assertEqual(json.dumps(self.lamp, ensure_ascii=False), before)

    def test_fake_model_repeats_itself(self):
        self.assertEqual(*[a.suggest(self.lamp, a.FakeModel(), self.tools) for _ in range(2)])

    def test_cloud_model_is_refused(self):
        with self.assertRaises(a.ModelUnavailable):
            a.OllamaModel("some-model:cloud")


if __name__ == "__main__":
    unittest.main()
