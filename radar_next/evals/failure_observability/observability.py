"""Future-study failure observability prototype. Not an authorization to retry."""
import argparse
import hashlib
import json
import math
import os
import resource
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RUNNER_SHA = "5b9eb719d40dd2c28fca971d325b7c12a5fc0d96d75dc08ffd61535a74c4f868"
MAX_MEMORY = 2 * 1024**3
MAX_WALL = 1800
MAX_INPUT = 128 * 1024**2
MAX_OUTPUT = 64 * 1024**2
CHILD_STAGES = frozenset({
    "child_start", "runner_read", "runner_load", "protocol_read", "config_read",
    "reference_read", "corpus_read", "primary_read", "rank_execute",
    "result_serialization", "result_output",
})
PARENT_STAGES = frozenset({
    "parent_preflight", "child_launch", "child_exit", "child_timeout",
    "resource_cap", "parent_result_read", "parent_result_validation", "publication",
})
STAGES = CHILD_STAGES | PARENT_STAGES
CLASSES = frozenset({
    "ValueError", "TypeError", "KeyError", "OSError", "FileNotFoundError",
    "PermissionError", "FileExistsError", "MemoryError", "TimeoutExpired",
    "UnicodeError", "UnicodeDecodeError", "UnicodeEncodeError", "JSONDecodeError",
    "OverflowError", "ArithmeticError", "RuntimeError", "Hold", "SystemExit",
    "KeyboardInterrupt", "ChildProcessError", "SignalExit", "UnknownException",
    "MissingDiagnostic", "InvalidDiagnostic", "ResourceLimit", "Timeout",
})


def exception_class(exc):
    # Class only, no stringification or arbitrary custom class names.
    name = type(exc).__name__
    return name if name in CLASSES else "UnknownException"


def failure(stage, cls):
    if stage not in STAGES or cls not in CLASSES:
        return {"stage": "parent_result_validation", "exception_class": "InvalidDiagnostic"}
    return {"stage": stage, "exception_class": cls}


def valid_pin(pin):
    return isinstance(pin, str) and len(pin) == 64 and all(c in "0123456789abcdef" for c in pin) and pin != "0"*64


def identity(args):
    return {
        key: value if valid_pin(value) else None
        for key in ("runner", "protocol", "config", "reference", "corpus", "primary", "source", "roster")
        for value in (getattr(args, key + "_sha256"),)
    }


def child_message(args, *, result=None, diagnostic=None):
    return {"schema_version": 1, "phase": "primary", "decision": "HOLD",
            "input_pins": identity(args), "result": result, "diagnostic": diagnostic}



def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_regular(path, cap, pin=None):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > cap:
            raise ValueError("Invalid input file type or size")
        with os.fdopen(fd, "rb", closefd=False) as f:
            data = f.read(cap + 1)
        if len(data) != info.st_size or len(data) > cap or (pin is not None and sha(data) != pin):
            raise ValueError("Input size or pin mismatch")
        return data
    finally:
        os.close(fd)


class RedactedParser(argparse.ArgumentParser):
    def error(self, message):
        print(json.dumps(failure("parent_preflight", "ValueError")), file=sys.stderr)
        raise SystemExit(2)


def parser():
    p = RedactedParser(description=__doc__, allow_abbrev=False)
    for name in ("runner", "protocol", "config", "reference", "corpus", "primary"):
        p.add_argument("--" + name, required=True)
        p.add_argument("--" + name + "-sha256", required=True)
    p.add_argument("--source-sha256", required=True)
    p.add_argument("--roster-sha256", required=True)
    p.add_argument("--output", required=True, help="New private result file, never overwritten")
    return p


def child(args):
    stage = "child_start"
    try:
        limit = resource.getrlimit(resource.RLIMIT_AS)
        if limit[0] != MAX_MEMORY or limit[1] != MAX_MEMORY:
            raise ValueError("Missing child hard memory limit")
        stage = "runner_read"
        raw = read_regular(args.runner, MAX_INPUT, args.runner_sha256)
        if args.runner_sha256 != RUNNER_SHA:
            raise ValueError("Unapproved frozen runner")
        stage = "runner_load"
        ns = {"__name__": "frozen_primary_runner"}
        exec(compile(raw, "<pinned-runner>", "exec"), ns)
        inputs = {}
        for src, target in (("protocol", "protocol_bytes"), ("config", "config_bytes"),
                            ("reference", "reference_bytes"), ("corpus", "corpus_bytes"), ("primary", "query_bytes")):
            stage = src + "_read"
            inputs[target] = read_regular(getattr(args, src), MAX_INPUT, getattr(args, src + "_sha256"))
        stage = "rank_execute"
        result = ns["execute"](**inputs, corpus_pin=args.corpus_sha256, source_pin=args.source_sha256,
                               roster_pin=args.roster_sha256, query_pin=args.primary_sha256, phase="primary")
        stage = "result_serialization"
        payload = json.dumps(child_message(args, result=result), sort_keys=True, ensure_ascii=False,
                             separators=(",", ":"), allow_nan=False).encode()
        if len(payload) > MAX_OUTPUT:
            raise ValueError("Output exceeds cap")
        stage = "result_output"
        sys.stdout.buffer.write(payload)
        sys.stdout.buffer.flush()
        return 0
    except BaseException as exc:
        # Diagnostic is a single bounded frame, never exception text/traceback.
        # If partial stdout exists or memory/output is exhausted, parent rejects
        # malformed frame and emits its own generic failure instead.
        try:
            message = child_message(args, diagnostic=failure(stage, exception_class(exc)))
            data = json.dumps(message, sort_keys=True, separators=(",", ":")).encode()
            if len(data) <= 4096:
                sys.stdout.buffer.write(data)
                sys.stdout.buffer.flush()
        except BaseException:
            pass
        return 1


def limits():
    resource.setrlimit(resource.RLIMIT_AS, (MAX_MEMORY, MAX_MEMORY))
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_OUTPUT, MAX_OUTPUT))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    os.umask(0o077)


def expected(args, result):
    # Any partial/malformed/wrong-phase result is discarded before publication.
    checks = {"phase": "primary", "decision": "HOLD", "source_authentication": False,
              "raw_sha_rechecked_from_flattened_projection": False, "membership_count": 455, "query_count": 12,
              "protocol_sha256": args.protocol_sha256, "reference_sha256": args.reference_sha256,
              "config_sha256": args.config_sha256, "corpus_sha256": args.corpus_sha256,
              "source_sha256": args.source_sha256, "roster_sha256": args.roster_sha256,
              "query_sha256": args.primary_sha256}
    if any(result.get(k) != v for k, v in checks.items()):
        raise ValueError("Result receipt mismatch")
    rows = result.get("results")
    arms = {"baseline", "H1_title_body_RRF", "H2_RM3_style"}
    if not isinstance(rows, list) or len(rows) != 36:
        raise ValueError("Incomplete arm results")
    groups = {}
    for row in rows:
        key, arm = row["intent_id"], row["arm"]
        if arm not in arms or arm in groups.setdefault(key, set()):
            raise ValueError("Unexpected or duplicate results")
        groups[key].add(arm)
        if len(row["full_rank"]) != 455 or not 1 <= row["passes"] <= 2 or len(row["selected"]) + row["unfilled_slots"] != 5:
            raise ValueError("Incomplete ranks or invalid budget")
    if len(groups) != 12 or any(v != arms for v in groups.values()):
        raise ValueError("Incomplete intent results")


def atomic_new(path, data):
    # Same filesystem temp + hardlink: atomic publication without overwrite.
    path = Path(path)
    fd, temp = tempfile.mkstemp(prefix=".rank-private-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.link(temp, path, follow_symlinks=False)
    finally:
        os.unlink(temp)


def decode_frame(data):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result

    def nonfinite(_):
        raise ValueError("Nonfinite JSON constant")

    def float_value(value):
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError("Nonfinite JSON float")
        return parsed

    return json.loads(data, object_pairs_hook=pairs, parse_constant=nonfinite,
                      parse_float=float_value)


def validate_frame(args, frame, exit_code):
    if type(frame) is not dict or set(frame) != {
        "schema_version", "phase", "decision", "input_pins", "result", "diagnostic"
    }:
        raise ValueError("Malformed child frame")
    if (frame["schema_version"] != 1 or frame["phase"] != "primary"
            or frame["decision"] != "HOLD" or frame["input_pins"] != identity(args)):
        raise ValueError("Child frame identity mismatch")
    if exit_code == 0 and frame["diagnostic"] is None:
        expected(args, frame["result"])
        return frame["result"], None
    if exit_code != 0 and frame["result"] is None:
        d = frame["diagnostic"]
        if type(d) is dict and set(d) == {"stage", "exception_class"}:
            if d["stage"] in CHILD_STAGES and d["exception_class"] in CLASSES:
                return None, failure(d["stage"], d["exception_class"])
    raise ValueError("Invalid child disposition")


def run(args, argv):
    output = Path(args.output)
    # If output already exists, no overwrite (no side receipt either).
    try:
        if output.exists() or output.is_symlink():
            print(json.dumps(failure("publication", "FileExistsError")), file=sys.stderr)
            return 1
    except BaseException as exc:
        print(json.dumps(failure("publication", exception_class(exc))), file=sys.stderr)
        return 1
    start = time.monotonic()
    outcome, payload, diagnostic, proc = "HOLD_integrity", None, None, None
    stage = "parent_preflight"
    try:
        for key, pin in identity(args).items():
            if not valid_pin(pin):
                raise ValueError("Malformed pin")
        for name in ("runner", "protocol", "config", "reference", "corpus", "primary", "output"):
            if not Path(getattr(args, name)).is_absolute():
                raise ValueError("All paths must be absolute")
        if args.runner_sha256 != RUNNER_SHA:
            raise ValueError("Unapproved frozen runner")
        with tempfile.TemporaryDirectory(prefix="radar-future-private-") as tmp:
            with tempfile.TemporaryFile(dir=tmp) as stdout:
                command = [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "_child", *argv]
                stage = "child_launch"
                proc = subprocess.Popen(command, cwd=tmp, env={"LC_ALL": "C.UTF-8"},
                                        stdin=subprocess.DEVNULL, stdout=stdout, stderr=subprocess.DEVNULL,
                                        preexec_fn=limits, start_new_session=True)
                stage = "child_exit"
                try:
                    proc.wait(timeout=max(0, MAX_WALL - (time.monotonic() - start)))
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    outcome = "HOLD_timeout"
                    diagnostic = failure("child_timeout", "TimeoutExpired")
                if diagnostic is None:
                    stage = "parent_result_read"
                    stdout.seek(0)
                    data = stdout.read(MAX_OUTPUT + 1)
                    if len(data) > MAX_OUTPUT:
                        raise ValueError("Output exceeded cap")
                    if not data and proc.returncode != 0:
                        diagnostic = failure("child_exit", "SignalExit" if proc.returncode < 0 else "MissingDiagnostic")
                        outcome = "HOLD_child_failure"
                    else:
                        stage = "parent_result_validation"
                        payload, diagnostic = validate_frame(args, decode_frame(data), proc.returncode)
                        outcome = "HOLD_complete_primary" if diagnostic is None else "HOLD_child_failure"
    except BaseException as exc:
        outcome, payload = "HOLD_integrity", None
        diagnostic = failure(stage, exception_class(exc))
        if proc is not None and proc.poll() is None:
            try:
                proc.kill()
                proc.wait()
            except BaseException:
                pass
    child_rss_mib = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
    elapsed = time.monotonic() - start
    if elapsed > MAX_WALL or child_rss_mib > 2048:
        payload = None
        outcome = "HOLD_resource_cap"
        if diagnostic is None:
            diagnostic = failure("resource_cap", "ResourceLimit")
    receipt = {"decision": outcome, "phase": "primary", "wall_seconds": elapsed,
               "child_peak_rss_mib": child_rss_mib, "hard_address_space_bytes": MAX_MEMORY,
               "hard_wall_seconds": MAX_WALL, "child_exit_code": proc.returncode if proc is not None else None,
               "runner_sha256": identity(args)["runner"], "source_authentication": False,
               "raw_sha_rechecked_from_flattened_projection": False,
               "input_pins": identity(args), "diagnostic": diagnostic}
    envelope = {"receipt": receipt, "result": payload}
    try:
        atomic_new(output, json.dumps(envelope, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode())
    except BaseException as exc:
        # Output cannot safely be created: emit only bounded diagnostic on stderr.
        # No alternate file, no overwrite, no path or error details.
        print(json.dumps(failure("publication", exception_class(exc))), file=sys.stderr)
        return 1
    return 0 if payload is not None else 1


def main(argv):
    child_mode = bool(argv and argv[0] == "_child")
    args = parser().parse_args(argv[1:] if child_mode else argv)
    if child_mode:
        return child(args)
    return run(args, argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
