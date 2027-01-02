import argparse
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import observability as w

SECRET = "PRIVATE PATH and source text never emitted"
PIN = "a" * 64


def args(path):
    names = ("runner", "protocol", "config", "reference", "corpus", "primary")
    return argparse.Namespace(
        **{name: str(Path(path) / name) for name in names},
        **{
            name + "_sha256": w.RUNNER_SHA if name == "runner" else PIN
            for name in (*names, "source", "roster")
        },
        output=str(Path(path) / "out"),
    )


class FakeStdout:
    def __init__(self):
        self.buffer = io.BytesIO()


class Tests(unittest.TestCase):
    def assert_redacted(self, d, stage, cls):
        self.assertEqual(d, {"stage": stage, "exception_class": cls})
        self.assertNotIn(SECRET, json.dumps(d))

    def test_child_stage_failures(self):
        with tempfile.TemporaryDirectory() as d:
            a = args(d)
            for stage, exc, data in (
                ("child_start", ValueError(SECRET), None),
                ("runner_read", PermissionError(SECRET), None),
                ("runner_load", SyntaxError(SECRET), b"not valid python !!!"),
                ("protocol_read", MemoryError(SECRET), b""),
                (
                    "rank_execute",
                    RuntimeError(SECRET),
                    b"def execute(**kw): raise RuntimeError(" + repr(SECRET).encode() + b")",
                ),
                ("result_serialization", TypeError(SECRET), b"def execute(**kw): return object()"),
            ):
                fake = FakeStdout()
                with (
                    patch.object(w.sys, "stdout", fake),
                    patch.object(
                        w.resource,
                        "getrlimit",
                        return_value=(0, 0) if stage == "child_start" else (w.MAX_MEMORY, w.MAX_MEMORY),
                    ),
                ):
                    if stage in ("child_start", "runner_read"):
                        reader = patch.object(w, "read_regular", side_effect=exc)
                    elif stage == "protocol_read":
                        reader = patch.object(w, "read_regular", side_effect=[data, exc])
                    else:
                        reader = patch.object(w, "read_regular", side_effect=[data] + [b""] * 5)
                    with reader:
                        self.assertEqual(w.child(a), 1)
                blob = fake.buffer.getvalue()
                self.assertNotIn(SECRET.encode(), blob)
                frame = json.loads(blob)
                payload, diag = w.validate_frame(a, frame, 1)
                self.assertIsNone(payload)
                cls = "UnknownException" if stage == "runner_load" else type(exc).__name__
                self.assert_redacted(diag, stage, cls)

    def test_frame_pin_and_disposition(self):
        with tempfile.TemporaryDirectory() as d:
            a = args(d)
            f = w.child_message(a, diagnostic=w.failure("rank_execute", "Hold"))
            self.assertEqual(
                w.validate_frame(a, f, 1), (None, {"stage": "rank_execute", "exception_class": "Hold"})
            )
            for edit in ("pins", "partial", "unknown", "text"):
                frame = json.loads(json.dumps(f))
                if edit == "pins":
                    frame["input_pins"]["source"] = "b" * 64
                if edit == "partial":
                    frame["result"] = {"partial": SECRET}
                if edit == "unknown":
                    frame["diagnostic"]["stage"] = SECRET
                if edit == "text":
                    frame["diagnostic"]["message"] = SECRET
                with self.assertRaises(ValueError):
                    w.validate_frame(a, frame, 1)

    def test_parent_stage_forgery_and_strict_json(self):
        with tempfile.TemporaryDirectory() as d:
            a = args(d)
            for stage in w.PARENT_STAGES:
                f = w.child_message(a, diagnostic=w.failure(stage, "Hold"))
                with self.assertRaises(ValueError):
                    w.validate_frame(a, f, 1)
        for raw in (
            b'{"diagnostic":null,"diagnostic":null}',
            b'{"result":{"nested":1,"nested":2}}',
            b'{"result":NaN}',
            b'{"result":Infinity}',
            b'{"result":-Infinity}',
            b'{"result":1e999}',
            b'{"result":-1e999}',
        ):
            with self.assertRaises(ValueError):
                w.decode_frame(raw)
        self.assertEqual(w.decode_frame(b'{"finite":1e2}'), {"finite": 100.0})

    def test_parent_launch_preflight_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            a = args(d)
            with patch.object(w.subprocess, "Popen", side_effect=OSError(SECRET)):
                self.assertEqual(w.run(a, []), 1)
            before = Path(a.output).read_bytes()
            e = json.loads(before)
            self.assertIsNone(e["result"])
            self.assert_redacted(e["receipt"]["diagnostic"], "child_launch", "OSError")
            self.assertEqual(w.run(a, []), 1)
            self.assertEqual(Path(a.output).read_bytes(), before)
            Path(a.output).unlink()
            a.primary_sha256 = SECRET
            self.assertEqual(w.run(a, []), 1)
            raw = Path(a.output).read_bytes()
            self.assertNotIn(SECRET.encode(), raw)
            e = json.loads(raw)
            self.assert_redacted(e["receipt"]["diagnostic"], "parent_preflight", "ValueError")

    def test_parent_timeout_and_invalid_output(self):
        class FakeProc:
            def __init__(self, timeout=False):
                self.returncode = None
                self.timeout = timeout

            def wait(self, timeout=None):
                if self.timeout and timeout is not None:
                    raise subprocess.TimeoutExpired(SECRET, timeout)
                self.returncode = -9 if self.timeout else 1
                return self.returncode

            def kill(self):
                pass

            def poll(self):
                return self.returncode

        with tempfile.TemporaryDirectory() as d:
            a = args(d)
            with patch.object(w.subprocess, "Popen", return_value=FakeProc(True)):
                self.assertEqual(w.run(a, []), 1)
            e = json.loads(Path(a.output).read_bytes())
            self.assertIsNone(e["result"])
            self.assert_redacted(e["receipt"]["diagnostic"], "child_timeout", "TimeoutExpired")
            Path(a.output).unlink()

            def malformed(*args, **kwargs):
                kwargs["stdout"].write(SECRET.encode())
                return FakeProc()

            with patch.object(w.subprocess, "Popen", side_effect=malformed):
                self.assertEqual(w.run(a, []), 1)
            raw = Path(a.output).read_bytes()
            self.assertNotIn(SECRET.encode(), raw)
            e = json.loads(raw)
            self.assert_redacted(e["receipt"]["diagnostic"], "parent_result_validation", "JSONDecodeError")


if __name__ == "__main__":
    unittest.main()
