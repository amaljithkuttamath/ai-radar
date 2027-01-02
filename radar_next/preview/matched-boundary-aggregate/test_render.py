import unittest
from render import read, render, ROOT


class Tests(unittest.TestCase):
    def test_exact(self):
        s = render(read())
        self.assertEqual(s, (ROOT / "section.html").read_text())
        for v in ("3/18", "16/18", "15/18", "1/6", "5/6", "15,756", "15,456", "15,561"):
            self.assertIn(v, s)

    def test_no_private_fields_or_external_links(self):
        s = render(read()) + (ROOT / "aggregate.json").read_text()
        for v in ("arxiv:", "https://", "/tmp/", "/workspace/", "target_family_id", "query_id", "<script"):
            self.assertNotIn(v, s)


if __name__ == "__main__":
    unittest.main()
