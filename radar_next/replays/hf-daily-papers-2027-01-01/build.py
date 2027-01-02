"""Offline replay of the pinned public metadata-only projection, no network."""
import json
from pathlib import Path

from radar_next.hf_daily_papers import assemble_day, parse_metadata_projection

HERE = Path(__file__).resolve().parent
PROJECTION_SHA256 = "a7d516b95102861d1b7fbf7db75b3f3b2e23aaed47ebe268c544f7211cb30dcd"
DAY = "2027-01-01"
CUTOFF = "2027-01-02T11:06:23.403279+00:00"


def build():
    raw = (HERE / "metadata_projection.json").read_bytes()
    page = parse_metadata_projection(raw, day=DAY, page=0, limit=100,
                                     expected_projection_sha256=PROJECTION_SHA256)
    result = assemble_day([page], day=DAY, limit=100, cutoff=CUTOFF)
    assert result["unique_identities"] == result["confirmed_provider_day"] == 21
    assert result["status"] == "partial"
    before = sum(all(r["hf_paper_reported_day"] and r["hf_paper_reported_day"] < DAY
                     for r in c["receipts"]) for c in result["records"])
    return {"projection_sha256": PROJECTION_SHA256, "scope": "single selected public page, not archived or exhaustive",
            "reported_paper_day_before_curated_day": before, "adapter_result": result}


if __name__ == "__main__":
    print(json.dumps(build(), indent=2, ensure_ascii=True))
