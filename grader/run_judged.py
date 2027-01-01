"""Independent, free-only judge runner for the exact committed publication.

Unlike tier zero, this runner fails visibly when the model adjudication is unavailable.
All source data is public. No keys, paid models, or guessed provenance in artifacts.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path

from grader import author, cli

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--legacy-author", default="")
    parser.add_argument("--legacy-sha", default="")
    args = parser.parse_args()
    try:
        synth_model = author.author_for_publication(
            ROOT, legacy_model=args.legacy_author, legacy_sha=args.legacy_sha
        )
    except author.UnknownAuthor as exc:
        print(f"[judged] blocked: {exc}")
        return 1
    if os.environ.get("RADAR_LLM_BASE_URL", "").rstrip("/") != "https://openrouter.ai/api/v1":
        print("[judged] blocked: runner requires the existing OpenRouter endpoint")
        return 1
    if not os.environ.get("RADAR_LLM_API_KEY"):
        print("[judged] blocked: existing provider secret not configured")
        return 1

    # Configure from the actual, verified edition, not the current synthesis variable.
    # Strict free-only selection; no pinned grader that could be a metered model.
    os.environ.update({
        "RADAR_MODEL_BACKEND": "openai" if synth_model else "template",
        "RADAR_SYNTHESIS_MODEL": synth_model or "",
        "RADAR_GRADER_MODEL": "",
        "RADAR_ALLOW_METERED": "0",
        "RADAR_STRICT_FREE": "1",
        "RADAR_REQUIRE_REPORTED_MODEL": "1",
    })
    digest = (ROOT / "reports/latest.md").read_bytes()
    digest_sha = hashlib.sha256(digest).hexdigest()
    print(f"[judged] edition SHA-256={digest_sha}; synthesis author={synth_model or 'deterministic'}")
    argv = ["--dry-run"] if args.dry_run else []
    output = io.StringIO()
    # The CLI emits one JSON object in dry-run and writes no artifacts.
    with contextlib.redirect_stdout(output):
        rc = cli.run(argv)
    raw = output.getvalue()
    print(raw, end="")
    if rc:
        return rc
    try:
        if args.dry_run:
            start = next(i for i, line in enumerate(raw.splitlines()) if line.startswith("{"))
            ev = json.loads("\n".join(raw.splitlines()[start:]))
        else:
            ev = json.loads((ROOT / "evals/latest.json").read_text())
    except (OSError, StopIteration, ValueError, TypeError) as exc:
        print(f"[judged] blocked: no new eval result: {exc}")
        return 1
    if ev.get("mode") != "partial" or not ev.get("grader_model"):
        print("[judged] model review not produced; deterministic checks are NOT a quality eval")
        return 1
    # Publication must not have moved underneath the review. CLI's date is
    # independently parsed from its H1, not guessed from today's date.
    if hashlib.sha256((ROOT / "reports/latest.md").read_bytes()).hexdigest() != digest_sha:
        print("[judged] publication changed during review")
        return 1
    if ev.get("date") != Path(json.loads((ROOT / "data/publication.json").read_text())["report"]).name[:10]:
        print("[judged] eval artifact is not for the publication reviewed")
        return 1
    review = ev.get("partial_judgment", {})
    if review.get("digest_sha256") != digest_sha or review.get("grader_identity", {}).get("basis") != "provider_response":
        print("[judged] missing exact input or provider-reported model receipt")
        return 1
    print(f"[judged] actual model review returned: {ev['grader_model']} ({ev['mode']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
