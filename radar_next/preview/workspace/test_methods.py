import importlib.util
import json
from pathlib import Path
from urllib.parse import urlsplit
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("workspace_methods", HERE/"methods.py")
methods = importlib.util.module_from_spec(spec)
spec.loader.exec_module(methods)

class TestMethodGuide(unittest.TestCase):
    def test_scope_and_source(self):
        data = methods.catalog()
        self.assertEqual(len(data["entries"]), 6)
        self.assertEqual(len({r["capture"]["item_id"] for r in data["entries"]}), 6)
        self.assertFalse(data["independent_replication"])
        self.assertFalse(data["proposals_executed"])
        for row in data["entries"]:
            c = row["capture"]
            self.assertEqual(urlsplit(c["url"]).hostname,"arxiv.org")
            self.assertTrue(c["observation_id"].startswith("obs:"))
            self.assertTrue(c["span_sha256s"])
            for digest in [c["body_sha256"],*c["span_sha256s"]]:
                self.assertEqual(len(digest),64)
                self.assertEqual(len(bytes.fromhex(digest)),32)
            for key in ("baseline","finding","limit","experiment","action"):
                self.assertTrue(row[key])
        by_id = {r["capture"]["item_id"]:r for r in data["entries"]}
        self.assertIsNone(by_id["arxiv:2612.46239"]["post_capture"])
        self.assertIn("not full-paper",by_id["arxiv:2612.49111"]["post_capture"]["status"])
        self.assertEqual(by_id["arxiv:2612.49111"]["capture"]["span_sha256s"],["3f0c6c6a06e617c6bc7e99dd24265f35ae7097deb86250fa48fe7bc3322f531b"])
        self.assertIn("−5.2",by_id["arxiv:2612.43880"]["limit"])
        self.assertIn("21/29",by_id["arxiv:2612.46686"]["finding"])

    def test_static_no_fetch_and_exact_render(self):
        data=methods.catalog()
        self.assertEqual(data,json.loads((HERE/"methods.json").read_text()))
        page=(HERE/"index.html").read_text()
        section=page.split(methods.START,1)[1].split(methods.END,1)[0]
        self.assertEqual(section.strip(),methods.render(data))
        self.assertEqual(section.count('class="method-card"'),6)
        self.assertNotIn("<script",section)
        self.assertNotIn("<iframe",section)
        self.assertNotIn("<img",section)
        self.assertEqual(section.count("Next test (proposed)"),6)
        self.assertEqual(section.count("Captured paper"),6)
        self.assertEqual(section.count("Later source reading ·"),5)

    def test_bad_input_digest_fails_before_render(self):
        original=methods.SOURCES["wide"]
        try:
            methods.SOURCES["wide"]=(original[0],"0"*64)
            with self.assertRaisesRegex(ValueError,"Source changed"):
                methods.catalog()
        finally:
            methods.SOURCES["wide"]=original

if __name__=="__main__":
    unittest.main()
