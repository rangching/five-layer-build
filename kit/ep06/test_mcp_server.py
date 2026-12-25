"""檢查 mcp_server.py 的窗口：只能看、不多給、寫錯會說。不需要安裝 mcp 套件。"""
import hashlib
import unittest

import mcp_server


class TestListReports(unittest.TestCase):
    def test_留空列出全部(self):
        self.assertEqual(len(mcp_server.list_reports()), 5)

    def test_可以只看一種狀態(self):
        self.assertEqual([r["id"] for r in mcp_server.list_reports("new")], ["R-0001"])

    def test_沒有的狀態要說清楚(self):
        with self.assertRaises(ValueError) as caught:
            mcp_server.list_reports("finished")
        self.assertIn("finished", str(caught.exception))

    def test_不會給出回報人(self):
        for report in mcp_server.list_reports():
            self.assertNotIn("reporter", report)

    def test_看完資料檔沒有變(self):
        before = hashlib.sha256(mcp_server.DATA.read_bytes()).hexdigest()
        mcp_server.list_reports("done")
        self.assertEqual(hashlib.sha256(mcp_server.DATA.read_bytes()).hexdigest(), before)


if __name__ == "__main__":
    unittest.main()
