# Verify then bounded recover: third-arm development fixture

An offline third arm on the original synthetic trial. The original pass-through,
reject-only verifier, gold, cases and result are unchanged by this extension.
The original verifier input used here is the ambiguity-hardened revision,
SHA-256 `3b5e2331342898cc8900117b44f86b795b3130e9f1a5fec8d9f97bf95287a75c`,
which reproduces the original saved trial result byte-for-byte. Its earlier
ambiguity holes are not claimed as current deficiencies.

## Reproduce

From this directory after placing the original `synthetic_trial` beside it:

    python recovery.py | cmp - results.json
    python -m unittest discover -s . -p 'test_*.py'

For a frozen original at another authorized location:

    python recovery.py --trial /path/to/synthetic_trial | cmp - results.json
    RADAR_SYNTHETIC_TRIAL=/path/to/synthetic_trial python -m unittest discover -s . -p 'test_*.py'

The runner hashes the original cases, gold, result and verifier source,
recomputes and checks every original result field before adding the third arm.
No write to original files. All arms use the identical cases and original
scorer; gold labels are not passed into the recovery algorithm.

## Policy

Check ambiguity even if the original proposal is accepted. Select only one
unique admissible newest revision, with exactly one full, literal requested
field line in the original declared integer grammar. Reject duplicate source
IDs, duplicate revisions (including same-valued duplicates), missing or
duplicate fields, malformed latest field and future-only evidence. Do not fall
back from a malformed latest revision to an old one; a future revision is
ineligible, so an older still-admissible revision can be used. This is a narrow
fixture rule, not a general hierarchy for real research sources.

When an accepted proposal matches the unique exact field, retain it. When
the original verifier rejects but unique evidence exists, scan the provided
documents and construct the exact field/value/offset proposal; re-run the
original verifier. Never infer from prose, use external retrieval, repair
via a model, or obtain missing evidence. Label newly recovered answers.

## Actual deterministic result

4 base clusters, 8 variants, 24 arm-episodes, the same 8 cases per arm.

| Metric | Pass-through | Reject-only | Verify then recover |
|---|---:|---:|---:|
| Strict correct /8 | 4 | 5 | 8 |
| Correct among answerable /7 | 4 | 4 | 7 |
| Wrong or unsupported exact answer /8 | 4 | 0 | 0 |
| False abstention among answerable /7 | 0 | 3 | 0 |
| Correct abstention among unanswerable /1 | 0 | 1 | 1 |
| Base clusters with any wrong/unsupported answer /4 | 4 | 0 | 0 |
| Base clusters with both variants strict /4 | 0 | 1 | 4 |

The third arm recovers the three reject-only false abstentions: A wrong
proposal value, B incorrect source offset, C future revision with older
eligible evidence. D missing source remains abstention. Relative to reject-only
the strict deltas by cluster A/B/C/D are +1/+1/+1/0. Relative to pass-through
they are +1/+1/+1/+1. No modeled “success lift” or population inference:
the fixtures, exact values and oracle were authored in development, not held
out, independent or representative. The illustrative iid-cluster zero-event
bound is 52.71%, not a guarantee.

Ten tests also exercise adversarial cases outside the eight counted variants:
equal-revision conflict, equal-value duplicate revision, duplicate field,
missing field, future-only, duplicate ID, malformed latest with old fallback,
admissible older revision and genuinely missing source. These are contract
tests, not additional scored independent clusters or user trials.

No clinical, model, prospectively held-out, authorization, semantic
entailment or retrieval claim. Future evaluation requires independently
adjudicated varied evidence, valid alternative sources and honest abstention
criteria in a sealed design.
