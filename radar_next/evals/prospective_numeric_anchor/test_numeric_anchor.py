import json
import tempfile
import types
import unittest
import zipfile
from pathlib import Path

from numeric_anchor import Parser, require_differing_pair, sha, verify_numeric_anchor


def anchor(text, path):
    raw = text.encode()
    t = Parser(raw).parse()[tuple(path)]
    return {
        "source_field": "$raw_record_utf8",
        "numeric_field_path": list(path),
        "field_sha": sha(raw),
        "offset_start": t.start,
        "offset_end": t.end,
        "text": t.lexical_value,
        "excerpt_sha": sha(t.lexical_value.encode()),
    }


class Tests(unittest.TestCase):
    def test_exact_archived_utf8_roundtrip_in_locked_ledger(self):
        # Use the current repository file only if its original lock SHA matches.
        # Execute pinned bytes in an isolated synthetic module, not radar_next import.
        path = Path(__file__).resolve().parents[2] / "ledger.py"
        code = path.read_bytes()
        self.assertEqual(
            sha(code),
            "432e3fc4e36935f72ed8a441228868bfb97ed1a5ec0669f551b8ee6d7ff7ee49",
        )
        mod = types.ModuleType("locked_ledger_synthetic_test")
        exec(compile(code, str(path), "exec"), mod.__dict__)  # noqa: S102 - pinned local locked code
        raw = ' { "id":"arxiv:synthetic", "title":"λ", "source":"arXiv cs.AI", "fetched":"2030-01-01T01:00:00Z", "url":"https://example.invalid", "raw_summary":"synthetic", "signals":{"stars":1.20e+1} }\n'.encode()
        manifest = {
            "version": 1,
            "item_ids": ["arxiv:synthetic"],
            "item_count": 1,
            "collectors": [],
            "status": "degraded",
            "started_at": "2030-01-01T00:00:00Z",
            "finished_at": "2030-01-01T02:00:00Z",
        }
        with tempfile.TemporaryDirectory() as td:
            zpath = Path(td) / "fixture.zip"
            with zipfile.ZipFile(zpath, "w") as z:
                z.writestr("collection.json", json.dumps(manifest))
                z.writestr("raw/research/2030-01-01/fixture.json", raw)
            with mod.Ledger(":memory:") as ledger:
                snapshot = ledger.import_archive(zpath)
                row = ledger.conn.execute(
                    "SELECT o.raw_json,o.raw_sha FROM observation o JOIN membership m ON o.id=m.observation_id WHERE m.snapshot_id=?",
                    (snapshot["snapshot_id"],),
                ).fetchone()
                self.assertEqual(row["raw_json"].encode(), raw)
                self.assertEqual(row["raw_sha"], sha(raw))
                self.assertEqual(
                    verify_numeric_anchor(
                        row["raw_json"],
                        row["raw_sha"],
                        anchor(raw.decode(), ["signals", "stars"]),
                    ).lexical_value,
                    "1.20e+1",
                )
                self.assertNotEqual(sha(mod.canonical(json.loads(raw))), row["raw_sha"])

    def test_exact_unicode_decimal_and_escaped_key(self):
        raw = ' { "title": "λ漢", "signals": {"sta\\u0072s": 1.20e+1, "nested":{"score":-0.25}} }\n'
        a = anchor(raw, ["signals", "stars"])
        t = verify_numeric_anchor(raw, sha(raw.encode()), a)
        self.assertEqual(raw[t.start : t.end], "1.20e+1")
        self.assertEqual(t.locked_json_value, 12)
        self.assertNotEqual(t.start, len(raw[: t.start].encode()))
        reserialized = json.dumps(json.loads(raw))
        with self.assertRaisesRegex(ValueError, "not reconstituted"):
            verify_numeric_anchor(reserialized, sha(raw.encode()), a)

    def test_duplicate_keys_controls_and_nonfinite(self):
        for raw in (
            '{"signals":{"x":1,"\\u0078":2}}',
            '{"signals":{"x":1},"extra":{"a":0,"a":1}}',
            '{"signals":{"x":NaN}}',
            '{"signals":{"x":1e999}}',
            '{"signals":{"x":01}}',
            '{"signals":{"x":1}} trailing',
            '\ufeff{"signals":{"x":1}}',
            '{"signals":{"x":1.}}',
        ):
            with self.subTest(raw=raw), self.assertRaises((ValueError, UnicodeError)):
                Parser(raw.encode()).parse()

    def test_reciprocal_path_and_span_exactness(self):
        raw = '{"signals":{"x":42,"same":42,"nested":{"x":42},"s":"42","b":true,"a":[42],"literal.dot":42},"outside":42}'
        a = anchor(raw, ["signals", "x"])
        for change in (
            {"offset_start": a["offset_start"] + 1},
            {"text": "4"},
            {"numeric_field_path": ["signals", "same"]},
            {"numeric_field_path": ["signals", "nested", "x"]},
            {"numeric_field_path": ["signals", "s"]},
            {"numeric_field_path": ["signals", "b"]},
            {"numeric_field_path": ["signals", "a", "0"]},
            {"numeric_field_path": ["signals", "literal.dot"]},
            {"numeric_field_path": ["outside"]},
        ):
            with self.assertRaises(ValueError):
                verify_numeric_anchor(raw, sha(raw.encode()), a | change)

    def test_pair_numeric_not_lexical_or_rounding(self):
        def t(x, key="x"):
            raw = '{"signals":{"' + key + '":' + x + "}}"
            return verify_numeric_anchor(raw, sha(raw.encode()), anchor(raw, ["signals", key]))

        self.assertTrue(require_differing_pair("obs1", "obs2", t("1"), t("2")))
        for old, new in (
            (t("1"), t("1.0")),
            (t("0"), t("-0")),
            (t("1.000000000000000000001"), t("1.000000000000000000002")),
            (t("1"), t("2", "y")),
        ):
            with self.assertRaises(ValueError):
                require_differing_pair("obs1", "obs2", old, new)
        with self.assertRaises(ValueError):
            require_differing_pair("obs1", "obs1", t("1"), t("2"))

    def test_complexity_bound(self):
        with self.assertRaises(ValueError):
            Parser(('{"signals":{"x":' + "[" * 60 + "1" + "]" * 60 + "}}").encode()).parse()
        with self.assertRaises(ValueError):
            Parser(('{"signals":{"x":' + "1" * 257 + "}}").encode()).parse()
