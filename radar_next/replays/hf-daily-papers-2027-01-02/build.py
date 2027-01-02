"""Recreate selected Jan 2 public metadata receipt; no network or live refresh."""
import json
from pathlib import Path

from radar_next.hf_daily_papers import assemble_day, parse_metadata_projection

HERE = Path(__file__).resolve().parent
PROJECTION_SHA = "a2c2ee41fd043c31963766f5fa1fa1a7ae11f5919716b0654eddd6a67e76b7c2"
PRIOR_SHA = "a7d516b95102861d1b7fbf7db75b3f3b2e23aaed47ebe268c544f7211cb30dcd"
DAY = "2027-01-02"
CUTOFF = "2027-01-02T11:13:00.035026+00:00"


def build():
    p = parse_metadata_projection((HERE / "metadata_projection.json").read_bytes(), day=DAY, page=0, limit=100,
                                  expected_projection_sha256=PROJECTION_SHA)
    prior_path = HERE.parent / "hf-daily-papers-2027-01-01/metadata_projection.json"
    prior = parse_metadata_projection(prior_path.read_bytes(), day="2027-01-01", page=0, limit=100,
                                      expected_projection_sha256=PRIOR_SHA)
    result = assemble_day([p], day=DAY, limit=100, cutoff=CUTOFF,
                          prior_ids=[r.canonical_id for r in prior.rows])
    return {"projection_sha256": PROJECTION_SHA, "prior_projection_sha256": PRIOR_SHA,
            "scope": "one public page, not ordinary archive or global publication coverage; prior set is one previous curated-day page only",
            "adapter_result": result}


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
