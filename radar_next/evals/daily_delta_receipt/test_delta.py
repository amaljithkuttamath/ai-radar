import copy
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from radar_next.ledger import SCHEMA
from delta import Hold, canonical, sha, file_sha, daily_delta


def snap(n, count):
    h = sha(("archive" + str(n)).encode())
    return {
        "snapshot_id": "snapshot:" + h,
        "archive_sha256": h,
        "manifest_sha256": sha(("manifest" + str(n)).encode()),
        "completed_at": f"2030-01-0{n}T12:00:00.000000+00:00",
        "status": "degraded",
        "observation_count": count,
        "evidence_basis": "caller_verified_source_stage_projection",
        "source_receipt_sha256": sha(("source" + str(n)).encode()),
        "stage_receipt_sha256": sha(("stage" + str(n)).encode()),
    }


def row(item, n, body, source="arXiv cs.AI", kind="paper_metadata", pub=None):
    return (
        "obs:" + sha((item + str(n)).encode()),
        item,
        f"2030-01-0{n}T10:00:00.000000+00:00",
        pub,
        "https://example.invalid/",
        source,
        kind,
        "PRIVATE TITLE",
        "PRIVATE BODY",
        sha(body.encode()),
        sha(b"PRIVATE RAW"),
        "PRIVATE RAW",
    )


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "synthetic.db"
        self.lineage = [snap(1, 2), snap(2, 1), snap(3, 4)]
        r1 = row("a", 1, "hashA")
        r2 = row("b", 1, "hashB")
        r3 = row("a", 2, "hashA")
        r4 = row("a", 3, "hashA")
        r5 = row("b", 3, "changed")
        r6 = row("c", 3, "first", pub="2030-01-03T01:00:00.000000+00:00")
        r7 = row("d", 3, "registry", "GitHub Search", "unassessed", "2030-01-04T01:00:00.000000+00:00")
        with sqlite3.connect(self.path) as c:
            c.executescript(SCHEMA)
            for s, rs in zip(self.lineage, ([r1, r2], [r3], [r4, r5, r6, r7])):
                c.execute(
                    "INSERT INTO snapshot VALUES(?,?,?,?,?,?)",
                    (
                        s["snapshot_id"],
                        s["archive_sha256"],
                        "PRIVATE MANIFEST",
                        s["completed_at"],
                        s["status"],
                        s["observation_count"],
                    ),
                )
                for r in rs:
                    c.execute("INSERT INTO observation VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", r)
                    c.execute("INSERT INTO membership VALUES(?,?)", (s["snapshot_id"], r[0]))

    def tearDown(self):
        self.tmp.cleanup()

    def run_delta(self, rows=None, pin=None, prior_rows=None, prior_pin=None, missing_prior=False):
        b = canonical({"schema_version": 1, "snapshots": self.lineage if rows is None else rows})
        pb = canonical(
            {"schema_version": 1, "snapshots": self.lineage[:-1] if prior_rows is None else prior_rows}
        )
        return daily_delta(
            self.path,
            file_sha(self.path),
            b,
            pin or sha(b),
            prior_lineage_bytes=None if missing_prior else pb,
            prior_lineage_pin=None if missing_prior else prior_pin or sha(pb),
        )

    def test_partition_and_privacy(self):
        a, p = self.run_delta()
        self.assertEqual(
            a["all"]["partition"],
            {"first_captured": 2, "reobserved_changed_body": 1, "reobserved_same_body": 1},
        )
        self.assertEqual(
            a["all"]["capture_states"],
            {"first_seen_in_window": 2, "rediscovered_after_gap": 1, "reobserved_contiguous": 1},
        )
        self.assertEqual(
            a["all"]["reported_date_timing"],
            {
                "reported_date_after_current_completion": 1,
                "reported_date_between_completions": 1,
                "reported_date_unknown": 2,
            },
        )
        self.assertFalse(a["publication_eligible"])
        self.assertNotIn(b"PRIVATE", canonical(a) + canonical(p))
        self.assertNotIn(b"item_id", canonical(a))
        self.assertEqual(len(p["candidates"]), 4)

    def test_invalid_source_receipt(self):
        for change in (
            lambda r: r[-1].update(stage_receipt_sha256=None),
            lambda r: r[-1].update(archive_sha256="0" * 64),
            lambda r: r[-1].update(observation_count=5),
            lambda r: r[-1].update(status="ok"),
        ):
            x = copy.deepcopy(self.lineage)
            change(x)
            with self.assertRaises(Hold):
                self.run_delta(x)

    def test_omitted_intervening_snapshot(self):
        with self.assertRaises(Hold):
            self.run_delta([self.lineage[0], self.lineage[2]])

    def test_wrong_lineage_pin(self):
        with self.assertRaises(Hold):
            self.run_delta(pin="a" * 64)

    def test_future_observation(self):
        with sqlite3.connect(self.path) as c:
            c.execute(
                "UPDATE observation SET observed_at='2031-01-01T00:00:00.000000+00:00' WHERE item_id='d'"
            )
        with self.assertRaises(Hold):
            self.run_delta()

    def test_degraded_empty(self):
        with sqlite3.connect(self.path) as c:
            c.execute("DELETE FROM membership WHERE snapshot_id=?", (self.lineage[-1]["snapshot_id"],))
            c.execute(
                "UPDATE snapshot SET observation_count=0 WHERE id=?", (self.lineage[-1]["snapshot_id"],)
            )
        self.lineage[-1]["observation_count"] = 0
        a, p = self.run_delta()
        self.assertEqual(a["all"]["count"], 0)
        self.assertEqual(p["candidates"], [])

    def test_predeclared_window_adversarial(self):
        cases = json.loads(Path(__file__).with_name("window_adversarial_fixture.json").read_bytes())["cases"]
        # Each subcase has a distinct fresh DB/lineage.
        for case in cases:
            name = case["name"]
            with self.subTest(name=name):
                self.tearDown()
                self.setUp()
                rows = copy.deepcopy(self.lineage)
                prior_rows = copy.deepcopy(rows[:-1])
                kwargs = {}

                def change_time(index, value):
                    with sqlite3.connect(self.path) as c:
                        c.execute(
                            "UPDATE snapshot SET completed_at=? WHERE id=?",
                            (value, rows[index]["snapshot_id"]),
                        )
                    rows[index]["completed_at"] = value
                    if index < len(prior_rows):
                        prior_rows[index]["completed_at"] = value

                def add_snapshot(value, tag):
                    sid = "snapshot:" + sha(tag.encode())
                    with sqlite3.connect(self.path) as c:
                        c.execute(
                            "INSERT INTO snapshot VALUES(?,?,?,?,?,?)",
                            (sid, sha(tag.encode()), "SYNTHETIC", value, "degraded", 0),
                        )

                if name == "intervening_microsecond_after_z_start":
                    change_time(0, "2030-01-01T12:00:00Z")
                    add_snapshot("2030-01-01T12:00:00.000001Z", "microsecond")
                elif name == "equal_cutoff_different_spelling":
                    change_time(0, "2030-01-01T12:00:00Z")
                    add_snapshot("2030-01-01T12:00:00.000000+00:00", "equivalent")
                elif name == "valid_mixed_utc_timestamp_spelling":
                    change_time(0, "2030-01-01T12:00:00Z")
                    change_time(1, "2030-01-02T12:00:00.000001Z")
                    change_time(2, "2030-01-03T12:00:00+00:00")
                elif name == "missing_prior_lineage":
                    kwargs["missing_prior"] = True
                elif name == "wrong_prior_pin":
                    kwargs["prior_pin"] = "a" * 64
                elif name == "dropped_first_admitted_snapshot":
                    rows = rows[1:]
                elif name == "changed_prior_snapshot_metadata":
                    rows[0]["source_receipt_sha256"] = "b" * 64
                elif name == "single_snapshot_prior_prefix":
                    # An explicitly independently pinned later-window start is
                    # permitted; it is reported as chosen scope, not global first.
                    rows = rows[1:]
                    prior_rows = rows[:-1]
                elif name == "valid_outside_window_snapshots":
                    add_snapshot("2029-12-31T23:59:59.999999Z", "before")
                    add_snapshot("2030-01-03T12:00:00.000001Z", "after")
                elif name == "unparseable_snapshot_cutoff":
                    add_snapshot("not-a-date", "bad")
                else:
                    raise AssertionError(name)
                if case["expected"] == "HOLD":
                    with self.assertRaises(Hold):
                        self.run_delta(rows=rows, prior_rows=prior_rows, **kwargs)
                else:
                    a, p = self.run_delta(rows=rows, prior_rows=prior_rows, **kwargs)
                    self.assertEqual(a["chosen_window_start_utc"], prior_rows[0]["completed_at"])
                    self.assertEqual(a["chosen_window_end_utc"], rows[-1]["completed_at"])
                    self.assertFalse(a["publication_eligible"])


if __name__ == "__main__":
    unittest.main()
