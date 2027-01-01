"""Verify the publication receipt before selecting an independent model family."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import llm


class UnknownAuthor(ValueError):
    """No trustworthy model family can be established for this exact digest."""


def author_for_publication(root: Path, *, legacy_model: str = "", legacy_sha: str = "") -> str | None:
    """None identifies a deterministic publication; never guess a model from current config.

    Legacy model claims require an operator's exact dated receipt hash and independently
    observed request provenance. Neither today's configuration nor digest prose is evidence.
    """
    try:
        receipt = json.loads((root / "data/publication.json").read_text())
        report = root / receipt["report"]
        if not report.resolve().is_relative_to((root / "reports").resolve()) or report.name == "latest.md":
            raise ValueError("receipt must identify the dated report")
        exact = report.read_bytes()
        digest = (root / "reports/latest.md").read_bytes()
        if digest != exact or hashlib.sha256(exact).hexdigest() != receipt["sha256"]:
            raise ValueError("receipt SHA does not bind the latest digest")
    except (OSError, ValueError, KeyError, TypeError) as ex:
        raise UnknownAuthor(f"cannot verify publication receipt: {ex}") from ex

    if receipt.get("synthesis_kind") == "deterministic":
        if receipt.get("synthesis_model"):
            raise UnknownAuthor("deterministic receipt unexpectedly names a model")
        return None
    model = receipt.get("synthesis_model")
    if not model and "synthesis_kind" not in receipt and legacy_model and legacy_sha == receipt["sha256"]:
        # For the one pre-provenance edition explicitly identified by an operator.
        model = legacy_model
    if not isinstance(model, str) or not llm.family(model):
        raise UnknownAuthor("actual author not recorded or unrecognized; wait for a bound author receipt")
    return model
