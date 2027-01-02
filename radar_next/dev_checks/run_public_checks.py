"""Explicit local public-suite check; not production CI or a release gate."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]

# Modules in different groups may have the same test module basename. Run
# each group separately, not with a synthetic import-path workaround.
PYTHON_GROUPS = (
    "tests",
    "radar_next/tests",
    "radar_next/dev_checks",
    "radar_next/evals/execution_lab",
    "radar_next/evals/reader_proxy_dec30_0720",
    "radar_next/evals/semantic_manifest_contract",
    "radar_next/evals/lane_remediation_candidate",
    "radar_next/evals/advancement_gate",
    "radar_next/evals/prospective_bridge",
    "radar_next/evals/prospective_scoring",
    "radar_next/evals/prospective_numeric_anchor",
    "radar_next/evals/review_execution_receipt",
    "radar_next/evals/failure_observability",
    "radar_next/evals/export_append_gate",
    "radar_next/evals/daily_delta_receipt",
    "radar_next/evals/memory_projection_guard",
    "radar_next/evals/blood_shadow",
    "radar_next/evals/release_event_falsification",
    "radar_next/evals/source_census_status",
    "radar_next/evals/source_census_manifest_validation",
    "radar_next/evals/decision_revision",
    "radar_next/evals/applied-research-demo/blind_recovery_0707",
    "radar_next/evals/applied-research-demo/synthetic_recovery",
    "radar_next/evals/applied-research-demo/synthetic_trial",
    "radar_next/evals/typed_evidence_candidate",
    "radar_next/evals/evidence_to_test",
    "radar_next/evals/reader_equal_budget_dec31_0732",
    "radar_next/evals/semantic_review_dev_dec30_0727",
    "radar_next/preview/email_replay",
    "radar_next/preview/evidence-map",
    "radar_next/preview/packet-diagnostic",
    "radar_next/preview/recovery-diagnostic",
    "radar_next/preview/memory-regression",
    "radar_next/preview/release-falsification-aggregate",
    "radar_next/preview/semantic-recovery-aggregate",
    "radar_next/preview/matched-boundary-aggregate",
    "radar_next/preview/centered-semantic-aggregate",
    "radar_next/preview/sentence-semantic-aggregate",
    "radar_next/preview/crossdate-boundary-aggregate",
    "radar_next/preview/crossdate-semantic-aggregate",
    "radar_next/preview/captured-day-boundary-aggregate",
    "radar_next/preview/captured-day-semantic-aggregate",
    "radar_next/preview/generic-intent-aggregate",
    "radar_next/preview/workspace",
    "radar_next/preview/discovery",
    "radar_next/preview/explorer",
    "radar_next/preview/themes",
    "radar_next/preview/notebook",
)
# These exact test files require owner-private fixtures that are not in the
# public checkout. The public runner never reads or tries to recover them.
PRIVATE_FIXTURE_ONLY = {
    "radar_next/preview/explorer/test_full_corpus.js",
    "radar_next/preview/themes/test_full_graph.js",
}


def discovered_python(root: Path) -> set[str]:
    result = set()
    for area in (root / "tests", root / "radar_next"):
        for pattern in ("test_*.py", "*_test.py"):
            for p in area.rglob(pattern):
                if p.is_symlink():
                    raise ValueError("Symlink test path not accepted: " + str(p.relative_to(root)))
                if p.is_file() and "__pycache__" not in p.parts:
                    result.add(p.relative_to(root).as_posix())
    return result


def plan(root: Path) -> tuple[list[str], list[str]]:
    python_files = discovered_python(root)
    missing = sorted(p for p in python_files if not any(
        p.startswith(g + "/") for g in PYTHON_GROUPS
    ))
    if missing:
        raise ValueError("Unassigned public Python test paths: " + ", ".join(missing))
    for g in PYTHON_GROUPS:
        if not (root / g).is_dir():
            raise ValueError("Missing public Python test group: " + g)
    javascript = []
    for p in (root / "radar_next/preview").rglob("test*.js"):
        relative = p.relative_to(root).as_posix()
        if relative in PRIVATE_FIXTURE_ONLY:
            continue
        if p.is_symlink():
            raise ValueError("Symlink test path not accepted: " + relative)
        if p.is_file():
            javascript.append(relative)
    javascript.sort()
    if not javascript:
        raise ValueError("No public JavaScript checks found")
    return list(PYTHON_GROUPS), javascript


def inventory(root: Path, javascript: list[str]) -> dict:
    return {"schema_version": 1, "python": sorted(discovered_python(root)),
            "javascript": javascript, "private_excluded": sorted(PRIVATE_FIXTURE_ONLY)}


def verify_inventory(root: Path, javascript: list[str]) -> None:
    expected = json.loads((root / "radar_next/dev_checks/public_test_inventory.json").read_text())
    if expected != inventory(root, javascript):
        raise ValueError("Public test inventory changed. Review additions/deletions and explicitly update the pinned inventory.")


def run(argv: list[str], timeout: int = 180) -> int:
    # No shell, no dotenv or credential handling; the selected tests must
    # themselves remain offline. No provider configuration is changed.
    # Pass minimal process settings rather than inheriting provider/API tokens
    # and use a temporary HOME so no user config is needed by the runner.
    env = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL", "TZ", "TMPDIR") if k in os.environ}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        with tempfile.TemporaryDirectory(prefix="radar-public-check-") as home:
            env["HOME"] = home
            return subprocess.run(argv, cwd=ROOT, env=env, timeout=timeout, check=False).returncode
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"Check failed to execute: {type(exc).__name__}", file=sys.stderr)
        return 1


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--list", action="store_true", help="List explicit public test groups without running")
    args = p.parse_args()
    python, javascript = plan(ROOT)
    verify_inventory(ROOT, javascript)
    print("Local public suites only; private fixture-only tests not run:", ", ".join(sorted(PRIVATE_FIXTURE_ONLY)), flush=True)
    if args.list:
        print("\n".join([*python, *javascript]))
        return 0
    for group in python:
        print("PYTEST", group, flush=True)
        if run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", group]):
            return 1
    for path in javascript:
        print("NODE", path, flush=True)
        if run(["node", path]):
            return 1
    print(f"Local public suites passed: {len(python)} Python groups, {len(javascript)} JavaScript checks. No remote CI or publication verified.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
