"""The public comparison baseline must be portable and byte-pinned."""
import json
from pathlib import Path
import runpy
import shutil
from tempfile import TemporaryDirectory
import unittest

REPLAY = Path(__file__).resolve().parents[1] / "replays/editorial-2027-01-02"


class EditorialReplay(unittest.TestCase):
    def test_replay_works_without_current_homepage(self):
        with TemporaryDirectory() as d:
            isolated = Path(d)
            for filename in ("build.py", "prior_public_preview_v34.json"):
                shutil.copyfile(REPLAY / filename, isolated / filename)
            module = runpy.run_path(str(isolated / "build.py"))
            actual = module["build"]()
            expected = json.loads((REPLAY / "result.json").read_text())
            self.assertEqual(actual, expected)
            self.assertEqual([x["event_id"] for x in actual["candidate"]["major"]], ["codex-privacy-remediation"])
            self.assertEqual(actual["prior"]["research_notes"], ["confrac", "tots"])

    def test_changed_baseline_fails_closed(self):
        module = runpy.run_path(str(REPLAY / "build.py"))
        with TemporaryDirectory() as d:
            changed = Path(d) / "changed.json"
            changed.write_bytes((REPLAY / "prior_public_preview_v34.json").read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "pinned exact bytes"):
                module["load_prior_preview"](changed)
