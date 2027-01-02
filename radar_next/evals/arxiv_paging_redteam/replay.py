"""Replay synthetic pages; output metadata not source text."""
import json
import re
from datetime import datetime
from hashlib import sha256
from pathlib import Path

from radar_next import arxiv_paging as candidate

HERE = Path(__file__).resolve().parent


class Clock:
    now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, duration):
        self.now += duration


def atom(offset, page, lane):
    entries = []
    for identifier, published in page["entries"]:
        version = identifier.split("v", 1)
        paper = f"2601.{int(version[0]):05d}v{version[1] if len(version) > 1 else '1'}"
        entries.append(
            f"<entry><id>https://arxiv.org/abs/{paper}</id><title>Synthetic</title><summary>Fixture</summary>"
            f"<published>{published}</published><updated>{published}</updated>"
            f'<arxiv:primary_category term="{lane}"/><category term="{lane}"/></entry>'
        )
    return (
        f'<feed xmlns="http://www.w3.org/2005/Atom" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/"'
        f' xmlns:arxiv="http://arxiv.org/schemas/atom">'
        f'<opensearch:totalResults>{page["total"]}</opensearch:totalResults>'
        f'<opensearch:startIndex>{page.get("start", offset)}</opensearch:startIndex>'
        f'<opensearch:itemsPerPage>{len(entries)}</opensearch:itemsPerPage>{"".join(entries)}</feed>'
    ).encode()


def run_case(module, fixture, case):
    clock, calls, raw_pages = Clock(), [], []

    def fetch(req):
        if req.lane != "cs.LG":
            return atom(req.offset, {"total": 0, "entries": []}, req.lane)
        page = case["pages"][len(calls)]
        calls.append(req.offset)
        if page.get("error"):
            raise OSError("fixture")
        raw = atom(req.offset, page, req.lane)
        raw_pages.append(raw)
        return raw

    start, end = map(datetime.fromisoformat, fixture["window"])
    lane = module.collect(
        start, end, fetch=fetch, pacer=module.Pacer(clock, clock.sleep), observed_at=lambda: end,
        page_size=fixture["page_size"], max_pages=fixture["max_pages"],
    )[0]
    assert all(p.response_sha256 == sha256(p.raw_atom).hexdigest() for p in lane.pages)
    assert all(p.raw_atom in raw_pages for p in lane.pages)
    memberships = [(p.offset, o.entry_index, o.canonical_id, o.version_id, o.response_sha256)
                   for p in lane.pages for o in p.observations]
    assert all(re.fullmatch(r"[a-f0-9]{64}", m[-1]) for m in memberships)
    assert len(memberships) == lane.fresh_observations + lane.outside_window == lane.next_offset
    return {
        "status": lane.status,
        "reason": lane.reason,
        "requested_offsets": calls,
        "accepted_pages": len(lane.pages),
        "accepted_observation_count": len(memberships),
        "distinct_canonical_ids": len({m[2] for m in memberships}),
        "duplicate_canonical_observations": len(memberships) - len({m[2] for m in memberships}),
        "membership_sha256": sha256(json.dumps(memberships, separators=(",", ":")).encode()).hexdigest(),
        "raw_page_sha256": [p.response_sha256 for p in lane.pages],
    }


def report():
    """Recompute synthetic semantic rows, with frozen historical baseline data only."""
    fixture_raw = (HERE / "fixture.json").read_bytes()
    fixture = json.loads(fixture_raw)
    frozen = json.loads((HERE / "frozen-candidate-receipt.json").read_bytes())
    baseline_rows = json.loads((HERE / "baseline-receipt.json").read_bytes())["rows"]
    rows = [
        {
            "id": case["id"],
            "gold": case["gold"],
            "baseline": prior["baseline"],
            "candidate": run_case(candidate, fixture, case),
        }
        for case, prior in zip(fixture["cases"], baseline_rows, strict=True)
    ]
    return {
        "scope": fixture["scope"],
        "fixture_sha256": sha256(fixture_raw).hexdigest(),
        "baseline_sha256": frozen["baseline_sha256"],
        "candidate_sha256": sha256(Path(candidate.__file__).read_bytes()).hexdigest(),
        "case_count": len(rows),
        "baseline_matches": sum(r["baseline"]["status"] == r["gold"] for r in rows),
        "candidate_matches": sum(r["candidate"]["status"] == r["gold"] for r in rows),
        "baseline_false_complete": sum(r["baseline"]["status"] == "complete" != r["gold"] for r in rows),
        "candidate_false_complete": sum(r["candidate"]["status"] == "complete" != r["gold"] for r in rows),
        "rows": rows,
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
