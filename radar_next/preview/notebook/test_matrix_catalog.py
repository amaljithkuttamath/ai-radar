"""No private corpus required: verify deterministic catalog and provenance."""
import json
from pathlib import Path

from radar_next.ledger import canonical, sha
from radar_next.preview.notebook.build_matrix import build


def test_rebuild_and_scope():
    result = build()
    data = Path(__file__).with_name("matrix_catalog.js").read_text()
    assert json.loads(data.removeprefix("const RadarMatrixCatalog = ").removesuffix(";\n")) == result
    assert result["matrix_sha256"] == sha(canonical({k: v for k, v in result.items() if k != "matrix_sha256"}))
    assert len(result["items"]) == 6
    assert result["publication_eligible"] is False
    for item in result["items"].values():
        for facts in item["fields"].values():
            for f in facts:
                if f["basis"] == "captured":
                    assert all(ref in item["receipts"] for ref in f["refs"])
                else:
                    assert f["observed_date"] == "2027-01-02" and f["location"] and f["url"].startswith("https://")
    # No body fields or raw source record serialized.
    assert '"raw_json"' not in data and '"body"' not in data
