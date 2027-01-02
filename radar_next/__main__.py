"""Offline entry point. Never runs a model, network fetch, or publication."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from .ledger import Ledger
from .evidence import Claim, evaluate, find_span


def main() -> int:
    p = argparse.ArgumentParser(prog="python -m radar_next")
    p.add_argument("--db", type=Path, required=True)
    sub = p.add_subparsers(dest="command", required=True)
    ingest = sub.add_parser("ingest")
    ingest.add_argument("--archive", type=Path, required=True)
    inspect = sub.add_parser("inspect")
    inspect.add_argument("--snapshot", required=True)
    inspect.add_argument("--item", required=True)
    search = sub.add_parser("search")
    search.add_argument("--snapshot", required=True)
    search.add_argument("--query", required=True)
    search.add_argument("--limit", type=int, default=20)
    history = sub.add_parser("history")
    history.add_argument("--item", required=True)
    history.add_argument("--as-of", required=True)
    probe = sub.add_parser("probe")
    probe.add_argument("--snapshot", required=True)
    probe.add_argument("--item", required=True)
    probe.add_argument("--quote", required=True)
    args = p.parse_args()
    with Ledger(args.db) as ledger:
        if args.command == "ingest":
            out = ledger.import_archive(args.archive)
        elif args.command == "search":
            out = ledger.search(args.snapshot, args.query, args.limit)
        elif args.command == "history":
            out = ledger.history(args.item, args.as_of)
        else:
            rows = ledger.observations(args.snapshot, args.item)
            if len(rows) != 1:
                p.error("expected exactly one matching observation in snapshot")
            if args.command == "inspect":
                out = {k: v for k, v in rows[0].items() if k != "raw_json"}
            else:
                span = find_span(rows[0], args.quote)
                out = evaluate(ledger, args.snapshot, Claim(args.quote, (span,), "offline-probe", "observation"))
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
