# Offline memory projection guard (experimental)

This is a local structural check for the synthetic review-record schema, not a memory retrieval system, learned compressor, semantic evaluator, release gate, production control, or external authorization. `validate` accepts two **decoded, stable Python lists** of exact JSON record wrappers (`record`, `record_sha256`), a source and candidate cutoff, and previously independently pinned expected SHA-256 of the ordered source wrappers plus expected cutoff. The caller must obtain and preserve those pins outside the mutable candidate/source submission. Generating a new pin from an untrusted submission is not proof of trust; this code cannot establish pin provenance or external authenticity.

`unknown` indicates an unavailable, malformed, unpinned or invalid source; `invalid` indicates a failed candidate structural check. Full source validation precedes every candidate check; when both are invalid, the source uncertainty remains `unknown`. `exact_local_structure` means the representation matches the supplied local pin and exact source fields/order. Every outcome has `decision: not_assessed` and `eligible_for_automatic_action: false`; a reader must still assess scope, applicability, time, authority and semantics. Future-dated records are preserved structurally rather than silently treated as evidence for the cutoff. No source fields or note bytes may be silently removed, rewritten or normalized. Extra fields have to be exact JSON primitives and preserved without change. This narrow guard is deliberately conservative, not proof that safe compression is impossible elsewhere.

Input bounds: at most 256 record wrappers, depth 32, 20,000 traversed JSON nodes, 65,536 UTF-8 bytes per string and canonical record, 1,048,576 aggregate canonical UTF-8 bytes, 256-bit integers. Cycles, nonfinite numbers, lone surrogates, arbitrary objects/subclasses and non-string keys fail closed before JSON encoding. Limits are prototype policy, not measured performance. The code is not a raw JSON parser (duplicate JSON keys must be rejected upstream before decoding), and assumes input is not concurrently mutated while validating. It never fetches or executes external content.

Run from repository root:

```
python -m pytest -q radar_next/evals/memory_projection_guard/test_guard.py
ruff check radar_next/evals/memory_projection_guard
```

The unit tests use fabricated small examples and resource-limit adversarial inputs. `prior_synthetic_aggregate.json` documents the pinned previous v2 synthetic result: all 15 lossy tasks structurally rejected with 47 record-note omissions; all 15 identity tasks structurally matched, no character savings (10,502 versus 10,502). Those counts are from the original frozen local experiment, not a new replay by this package. The original synthetic source, individual task IDs/pins, gold and reader outputs are intentionally not shipped; the original replay is unavailable from this portable package. This is not human/provider accuracy, production performance, or a replication of a paper.
