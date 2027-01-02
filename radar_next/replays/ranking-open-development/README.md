# Ranking experiment (five open development archives)

**Negative/diagnostic result: do not promote this ranking as better.**
Original extractive eligibility and all marker scores remain unchanged.
A profile-matching algorithm improved its own vocabulary match, as expected,
but no reader or semantic ranking judge assessed actual story usefulness.
Adding MMR did not change any top-three list in this sample.

## Methods (same candidate set)

- Fixed marker baseline: prior exact extractor, original topic diversification.
- Profile BM25: existing repo interest profile names and aliases, lexical OR
  matching, max topic score normalized by its maximum over that day's entire
  paper metadata corpus; title occurs twice; k1=1.2, b=.75.
- Profile MMR: same profile score, greedy .7 relevance minus .3 maximum
  TF-IDF lexical cosine with already chosen documents.
- Profile/evidence: .6 normalized profile score plus .4 normalized existing
  marker rank, no MMR.
- Profile/evidence MMR: .7 utility minus .3 cosine.
- Profile/evidence MMR/history: same MMR, 25% reduction of utility for papers
  whose exact body SHA equals the most recent observed body in strictly earlier
  completed archived snapshots. No semantic novelty inference.

All methods deduplicate exact source URL and select at most three. The query
terms, thresholds, weights and similarity are engineering baselines, not tuned
to curated story IDs. Profile aliases split into unigrams; high-frequency or
ambiguous terms like benchmark/attention can produce misleading relevance.
No phrase-level or synonym/semantic retrieval, canonical entity resolution,
or independent full-universe coverage assessment. No inference costs.

## Date-specific corpus

All five manifests were degraded; dates are archive completion calendar dates.
History is explicitly restricted to available earlier archives. The first day
with paper metadata had no previously archived paper metadata, so absence in
history is particularly weak evidence of novelty.

| Date | Observations | Paper metadata at cutoff | Marker candidates | Exact unchanged candidate bodies |
|---|---:|---:|---:|---:|
| Dec 28 | 132 | 0 | 0 | 0 |
| Dec 29 | 555 | 412 | 37 | 0 |
| Dec 30 | 572 | 429 | 43 | 4 |
| Dec 31 | 595 | 453 | 54 | 1 |
| Jan 1 | 590 | 455 | 48 | 2 |

Dec 28 all methods correctly abstained. Across the four nonempty dates, this
is a simple day-macro-average of lexical and marker diagnostics (not a judgment):

| Method | Mean normalized lexical BM25 | Mean pair cosine (lower overlap) | Marker rank | Distinct heuristic topics | Exact unchanged selected (12 total) |
|---|---:|---:|---:|---:|---:|
| Fixed baseline | .301460 | .029331 | 8.500 | 3.00 | 1 |
| BM25 | .790955 | .043568 | 6.167 | 2.25 | 0 |
| BM25/MMR | .790955 | .043568 | 6.167 | 2.25 | 0 |
| Profile/evidence | .773382 | .040647 | 6.583 | 2.25 | 0 |
| Profile/evidence/MMR | .773382 | .040647 | 6.583 | 2.25 | 0 |
| Profile/evidence/MMR/history | .773382 | .040647 | 6.583 | 2.25 | 0 |

The higher chosen BM25 is circular: the algorithm directly optimizes it.
The marker baseline had more topic spread, better raw marker rank, and lower
lexical repetition according to these proxies. The paired MMR ablation was
inert on all four nonempty dates; so was the exact-history penalty on top of
profile/evidence/MMR. Additional complexity did not demonstrate incremental
reader value here. Retain these methods as experimental options, not defaults.

## Dec 30 example

| Fixed markers | BM25 | Profile/evidence/MMR/history |
|---|---|---|
| HyperCLOVA X OMNI (NAVER) | Fast Active Reconstruction by Omnidirectional View | HyperCLOVA X OMNI |
| LexA: Scaling Language Model Adaptation Beyond GPU Memory | HyperCLOVA X OMNI | Fast Active Reconstruction |
| TO-CLARE for EEG foundation models | CASS: Critical-Path-Aware Scheduling for Self-Speculative Decoding | CASS |

All methods retain only exact source excerpts. CASS is plausibly relevant to
the explicit efficiency interest; view reconstruction may match broad profile
terms but is not established to be important or useful. The curated Selection
Regret and PixelWorld still fail to appear in any Dec 30 top-three, so none
is a validated replacement for editorial judgment. Candidate labels, complete
quote receipts and exact per-method selections are in the JSON report.
Dec 30: 39 marker-qualified candidates absent from available prior archives,
four unchanged, no exact body changes. The baseline chose two absent/one
unchanged, all five alternative methods chose three absent. This does not
prove fresh research or true version novelty.

The Dec 30 input archive SHA is 793b483eb9d48b904521aa14f03e0129ac6c6a9830bb1324e587aba9da1c2d1a.
The stored report canonical digest is
`925987bb7403c8321d9ff9f2768bb0469e2dfddd7bc0921acfd48e887997d557`.
Day-level summary digest:
`6332fd849395be27124ae892b00458bf5f5c06a59fbef8127d6b84100a654233`.
Source profile hash and all date-specific corpus hashes are embedded in the summaries.

Reproduce with the captured archive files from Dec 28, 29 and 30, and the
existing profile at the branch's pinned commit:

```sh
python -m radar_next.ranking --db /tmp/ranking.db --archive "$DEC30" \
  --prior "$DEC28" --prior "$DEC29" --profile config/profile.yaml \
  --out /tmp/dec30-ranking.json
```

No protected workflow, scorer, profile, renderer or baseline changes.
Tests check strict cutoff, future/same-snapshot rejection, explicit unknown
history, immutable report reproducibility and a synthetic MMR duplicate-vector
case. Next: held-out reader usefulness and candidate-level labels, not tuning
these weights to match three handpicked development stories.
