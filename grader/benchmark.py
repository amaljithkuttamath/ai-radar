"""Small, explicit evidence and preference gates for frozen improvement cases.

Claims are manually atomized by a reviewer; this is not a free-text fact checker.
Unknown claims and omitted required context do not silently count as passes.
"""

from __future__ import annotations


def claim_gate(claims: dict[str, str], evidence: dict, required_context: list[str]) -> dict:
    verdicts = {}
    for key, value in claims.items():
        item = evidence.get(key)
        if not item or not item.get("source") or not item.get("locator"):
            verdicts[key] = "insufficient"
        else:
            verdicts[key] = "supported" if value == item["value"] else "contradicted"
    missing = [key for key in required_context if verdicts.get(key) != "supported"]
    supported = sum(value == "supported" for value in verdicts.values())
    total = len(verdicts)
    return {
        "verdicts": verdicts,
        "supported": supported,
        "checked": total,
        "missing_required_context": missing,
        "passes": bool(total) and supported == total and not missing,
    }


def taste_preference(forward: str, reverse: str, *, baseline_passes: bool, candidate_passes: bool) -> str:
    """Map blinded positional A/B judgments back to candidate/baseline.

    The reviewer sees baseline then candidate, or the reverse, without their
    identities. Disagreement is inconclusive; a factual veto outranks taste.
    Each input is A/B/tie/abstain, with evidence and rationale recorded by caller.
    """
    valid = {"A", "B", "tie", "abstain"}
    if forward not in valid or reverse not in valid:
        raise ValueError("preference must be A, B, tie or abstain")
    if not candidate_passes:
        return "candidate_vetoed"
    if not baseline_passes:
        return "baseline_vetoed"
    if forward == reverse == "tie":
        return "tie"
    if (forward, reverse) == ("B", "A"):
        return "candidate"
    if (forward, reverse) == ("A", "B"):
        return "baseline"
    return "inconclusive"
