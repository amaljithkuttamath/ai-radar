# Corrected offline prospective custody/scorer candidate

Portable local integration of the independently reviewed corrected scorer and synthetic E2E harness. The scorer and replay worker refer to adjacent `../prospective_bridge` files; no duplicate frozen helper, source, or ranker code. The worker path glue changes its SHA-256 and the scorer pins the exact portable worker. No
actual Jan2–4 source/gold, fresh data, network, provider, service authentication,
deployment, production approval, ranking changes, retune, or lock edits.

## Mandatory post-freeze replay, before sealed reads

Both exact predictions and their local Git commit/tree/regular blob, exact
nonzero SHA and stage-plan metadata are verified as in the original scorer.
Before opening any prospective sealed roster/gold bytes, run one isolated
query-only child process (`python -I -B replay_worker.py`), whose exact code
SHA is pinned by scorer. Input contains only exact-byte-pinned source
receipts, archive paths, locked-file path, and frozen query IDs/text/cutoffs.
No sealed roster/gold paths or bytes, original prediction output or labels
are passed. The worker independently verifies and imports the exact locked
modules, stages and checks all authorized archive bytes/health, and runs both
fixed original rankers once, with original query order, k and cutoff. Parent
compares every entire canonical ranked row, including eligible count,
failure, rank order, observation/body/record and eligible membership receipts.
Any difference or replay failure blocks; no selective rerun, replacement
or metrics from unverified predictions. A mismatch yields explicit
REJECT_HARD_FAILURE, counts and no gold access. Child failure or malformed
custody holds with explicit failure count, no metric inference.

Only then verify all six exact committed sealed roster/gold byte hashes
before parsing. Independent deterministic locked roster replay remains.
Strict source anchors, membership and eligible ranking receipts checked before
scoring. No ranker/threshold change. Both complete metric and partial
shortfall/error group denominators are emitted when available; failure and
custody counts explicit. Source coverage includes actual archive metadata/
normalized collector and source status, failed/empty/missing count, per-date
and per-stratum eligible/selected/scoreable/shortfall/new-repeat and coarse
source-kind counts; actual external recall remains unassessed. All results
are local structural/metric observations only; semantic gate unassessed
and automatic merge/publication/authorization always false.

## Supplementary gold encoding status

Same candidate shape as first draft, not a real label freeze. Independently
proposed gold conventions adopted where unambiguous and compatible:
full literal exact future-negative id and fetched anchors (not one-character
substrings); live and artifact captured link anchors; changed-signal/source
history requires at least one actually differing full literal string signal
or source field on both distinct exact observations. Unchanged metadata anchors
cannot stand in for numeric-only changes; they block rather than inventing
evidence. Other changed fields are not inferred. Optional known distractor IDs
must have reciprocal exact keys and nonempty independently predeclared
rationale map in JSON-string adjudication_notes. Omit absent distractors;
no post-ranking additions. The proposed raw-record UTF8 numeric sentinel
is deliberately NOT implemented: lexical JSON numeric-key/range binding,
offset/hash, and interpretation require an independently agreed exact encoding;
block a numeric-only unresolved label, no substitution. Proposed richer
adjudication provenance and blocked-reasons companion not yet implemented;
real schema and independent custody must be agreed and pinned before actual
label generation/freeze. No actual gold reformatted or inferred. No alternate
evidence sets without agreed encoding and predeclared evidence. Structural
checks do not prove semantic correctness or authenticate labelers.

## Fully synthetic regression

From repository root, in separate Python processes:

    PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s radar_next/evals/prospective_scoring -p 'test_*.py'
    PYTHONDONTWRITEBYTECODE=1 python radar_next/evals/prospective_scoring/run.py
    PYTHONDONTWRITEBYTECODE=1 python radar_next/evals/prospective_scoring/run.py --shortfall

Unit tests do not import the locked radar_next modules or execute rankers, so
they can be grouped with normal tests. The synthetic E2E must run as a separate
process; the bridge's isolated import guard remains intact. By default it
uses the repository root as the 11 exact lock-file inputs. If these files
later differ or the checkout is shallow, supply an authorized local exact
bundle via `--locked-files /path/to/exact-lock-bundle`; missing/mismatched
lock files fail closed. No remote retrieval or reconstructing missing pins.

Copied original synthetic harness into this directory, adapting only scorer
location and expected failure for mandatory replay mismatch. Predeclare
ENCODING.md by exact commit before manufacturing. Eight disposable synthetic
ZIPs and local Git stages only. Test seam substitutes synthetic test lock
commit/tree and historical receipt map IN MEMORY in parent; real exact locked
modules/sampler/rankers/ledger copied from existing lock as before. The child
uses actual verified original locked modules and given synthetic archive pins,
no monkeypatches or gold. `synthetic_summary.json` contains compact synthetic result counts and original/portable-run digests only; no full output, ZIP, source body, Git repo or gold fixture is packaged. No research or real prospective efficacy claim. Full 36 rows, local gates not
met; empty final day 24 rows and INCONCLUSIVE_SHORTFALL, with partial group
metrics; corrupt sealed bytes HOLD; coherently committed forbidden result
rejected on exact replay mismatch BEFORE any sealed read. Separate unit test
shows plausible eligible reorder with valid IDs still fails exact row replay.
Git/ZIP timestamps may vary per independent synthetic run; exact within-run
frozen file+row verification, not cross-run byte-identical fixture, is required.
