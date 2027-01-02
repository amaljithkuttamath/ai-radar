# Real source-span development replay

December 30, 2026, archived corpus from the actual production collection run
[52810232074](https://github.com/amaljithkuttamath/ai-radar/actions/runs/52810232074).
Its content-addressed snapshot has 572 observations and partial source coverage.
The input date was examined during prior development (not a chronological holdout).
This replay is intentionally **non-publishable**: source identities and literal
spans are checked in the immutable ledger, but no authenticated semantic reviewer
or provider-generated editorial author has run. The assistant curated the fact
plan and templates, and the offline code extracts exact source tokens from
captured abstract spans, enforces material critical facts in both surfaces,
produces receipt hashes/ranges and builds one common reader packet. No secret
inference invocation, email send, or live production change.

## Reproduce from existing authorized raw artifact

Download the original corpus archive (GitHub artifact ID **18264138797**,
SHA-256 `793b483eb9d48b904521aa14f03e0129ac6c6a9830bb1324e587aba9da1c2d1a`).
A private replay checkpoint retained the archive before its expiration.

```sh
python -m radar_next --db /tmp/radar-replay.db ingest --archive "$CORPUS_ZIP"
python -m radar_next.reader --db /tmp/radar-replay.db \
  --plan radar_next/replays/2026-12-30-plan.json \
  --out /tmp/dec30-preview/dist/edition.json
# copy the current preview make_preview.py + packet.py and static style.css/app.js
# to /tmp/dec30-preview and its dist respectively; run from there.
```

Decision-first revision: ADOPT the evaluator instrumentation only (abstain if the human reference is absent or too uncertain), WATCH NAVER until access and policy prerequisites are met, and TEST PixelWorld's training-free framework against a fixed diffusion baseline. Proposed tests are explicitly not executed outcomes. PixelWorld's project and repository URLs and NAVER's project announcement are listed as captured (unverified) record metadata links in both reader channels. The Selection Regret abstract explicitly reports a repository for code and the human reference; that link is likewise unverified as to live access; the current reader schema only permits the pinned paper as the source evidence reference.

The committed output is in [2026-12-30](2026-12-30/): rendered website, actual
email HTML, plain text, and exact packet with 18 fact receipts. Each records the
observation ID, body and excerpt hashes, character range, source reference and
captured time. For exact ledger reconstruction use `verify_against_plan`
with the retained plan and imported original corpus. The digest detects
accidental edits, not malicious tampering by an actor who controls both
packet and plan. A card's correct source token cannot establish semantic
entailment of surrounding natural language; provider-authenticated judge/claim
checking is still needed for promotion. Source version references were manually
inspected and dated before the snapshot, not authenticated by the runner.

## Diagnostic comparison, not independent or held-out performance

Compared with the same [December 30 production digest](https://github.com/amaljithkuttamath/ai-radar/blob/fae217e82123843c22ee9d12c0f02ec3b52e2a2e/reports/2026-12-30-digest.md):

| Reader question | Original digest | Curated source-span replay |
|---|---|---|
| Which task population and input mode? | 88% on Korean sites; no denominator | 692 tasks, 24 sites, internal benchmark, vision-based mode, 88.3% |
| Does cost represent retail API price? | under half a cent; basis absent | 0.46 US cents at GPU rental price per task |
| Is policy adherence demonstrated independently? | not discussed | author's conditional 47.2%, up from 34.4%; facts stated first |
| Is the model already deployable? | asserts engineers can now deploy | source says it will be available; await confirmed access |
| What is the actual wrong-pick cost? | selection regret concept only | 12.5 success points on ArmnetBench; nonsignificant correlations and exploratory RoboArena costs |
| Does PixelWorld dominate every generation task? | generic gain | specific model, compared baselines, nine benchmarks, primary metrics only |

These are intentionally selected, manually audited diagnostic cases, not a
representative precision sample. The legacy report's community headline about
'hand-written' code is not included as a factual card because the frozen HN
title/votes/comments were insufficient evidence. Omission is not proof of full
coverage. The current replay is better on these concrete missing qualifiers,
but real automatic author output, independent factual review, cost, human time
and preference remain unmeasured. A new Jan 2 snapshot must be frozen before
inspection for a chronologically held-out same-input experiment.
