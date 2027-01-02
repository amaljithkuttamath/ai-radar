"""Isolated mandatory fixed-ranker replay, query-only; no sealed paths accepted."""

import json
import sys
import tempfile
from pathlib import Path

BRIDGE = Path(__file__).resolve().parent.parent / "prospective_bridge"
sys.path.insert(0, str(BRIDGE))
import neutral as n  # noqa: E402

if Path(n.__file__).resolve() != BRIDGE / "neutral.py":
    raise ValueError("wrong prospective bridge import")


def main():
    path = Path(sys.argv[1])
    pin = sys.argv[2]
    raw = n.read_regular(path, n.MAX_RECEIPT)
    n.require(n.sha(raw) == pin, "replay input changed")
    data = n.strict_json(raw)
    n.require(set(data) == {"locked_files", "receipts", "archives", "queries"}, "replay input schema")
    for q in data["queries"]:
        n.require(set(q) == {"query_id", "query", "as_of", "date"}, "replay query-only data required")
    _, bm, temporal, ledger_type, validator = n.load_locked(Path(data["locked_files"]))
    with tempfile.TemporaryDirectory(prefix="query-only-verification-") as td:
        staged = n.stage_archives(
            data["receipts"], {k: Path(v) for k, v in data["archives"].items()}, td, validator
        )
        with n.import_verified(ledger_type, data["receipts"], staged) as ledger:
            result = {
                arm: n.predict(ledger, bm, temporal, data["queries"], arm)
                for arm in ("baseline", "candidate")
            }
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
