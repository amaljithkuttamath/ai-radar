# Offline candidate advancement gate and journal

Standalone candidate in temporary isolated folder, based on historical
existing artifacts visible at integration checkout 5bc3026. No live inference,
new prospective/current corpus, remote clone, git write/merge or workflow
activation. This validator makes **no publication or authorization decision**.

## Gate

- Require distinct exact 40-hex baseline/candidate commit IDs, same-input
  artifact byte hashes, preregistration binding, ordered timestamps
  (preregistered before run, run before frozen score, review after score),
  and exact ordered paired IDs and integer-only denominators. Duplicate JSON
  keys and numeric/Boolean aliases are rejected. Outputs bind commit, input
  hashes, per-arm execution times, exact per-case answer bytes/digests and
  preregistered per-case evidence references into shared inputs. Score receipt
  binds both exact output artifact digests, answer digests, evidence refs and
  exact scored rows. These are local receipt bindings, not authenticity.
  Commit IDs and timestamp assertions are not authenticated repository history.
- Fixed boolean paired metrics: strict success/coverage higher, severe error
  lower, denominator all preregistered paired cases. Coverage means only the
  declared paired task coverage, not corpus recall. Record every paired metric
  delta, not just totals. Fail on any newly severe
  case, loss of previously covered case, lower strict-success count, or actual
  recorded cost/runtime regression; no compensating averaged score. Optional
  malformed cost/time evidence cannot erase independently bound severe harm
  or coverage loss. Require
  strict improvement for the local metric disposition. Missing cost/runtime
  stays unknown, and holds when preregistered as required; hash and check
  actual declared cost/time receipt against arm/commit, execution identity,
  input and output artifact digests and per-arm execution times; stale same-
  commit receipts cannot pass a new run.
- Record exact evaluation/review digest/timestamp/actor/family provenance and
  optional separately supplied review artifact bytes. Same-family or absent
  provenance remains unknown. Claimed independent family, caller-set
  authentication or owner-approval flags and content hashes cannot prove
  independence or actual consent.
- Outcomes: `REJECT_ON_HARM` for a well-formed local harm observation;
  `HOLD_ON_MISSING_OR_UNAUTH` when missing, noncomparable, untrusted or
  insufficient; `ADVANCE_TO_HUMAN_REVIEW` is only the **local metric
  disposition** of a structurally valid improvement. Actual advancement is
  hard-held because authentic independent review and external authorization
  are not implemented. Never interpret synthetic improvement as approval.
- Pure hash-linked journal records prereg/evaluation digests and decision;
  validates exact parent/head and refuses unsafe publication/merge/auth flags.
  No storage executor, signing, release or auto-merge. External custody/
  identity, true input collection, adjudication and timestamp authentication
  must be implemented separately.

23 synthetic unit tests cover valid local shape but no actual auth, wrong
candidate with coherently rehashed output, chronology, denominator and
substituted pair, input drift, metric direction, missing artifact, severe
error and coverage veto, caller false approval, review artifact and time,
missing required cost, measured cost regression and journal tampering. No
actual independent evaluation generated. Additional coherent-rehash probes
reject altered output order, changed answer with stale score receipt, duplicate
JSON keys, float/bool denominator/score aliases, evidence drift or null
unknown reference and stale resource receipt. Malformed resource receipt with
independently bound severe harm still rejects.

## Historical Dec31 replay

    python -B historical.py /path/to/radar_next/evals | cmp - results.json
    PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s . -p 'test_*.py'

Uses only existing frozen Dec31 reader comparison artifact bytes and two
grammar-description READMEs. No raw source packet reopened; retains the exact
declared historical source digest, verifies question/gold/origin/output/score
artifact hashes and recomputes per-pair grade/preference counts. Baseline R =
ordinary concise; S = decision-first. Strict full **4/6 → 5/6**; preferences
R=2, S=3, tie=1; reported material unsupported claims 0/0; actual words
402/431 within 450 each. These are six targeted historical prompts and one
same-family author pair plus same-family grader. No real cost/runtime,
corpus coverage, user outcomes or exact commit-bound candidate trial.
Result HOLD, small exploratory observation only.

Original integer grammar fixture vs broader typed decimal/unit candidate
is HOLD/noncomparable: different admissible grammars and separate development
cases, not same-input sealed evaluation. No sealed/scored challenge data
opened or numerical comparison inferred.
