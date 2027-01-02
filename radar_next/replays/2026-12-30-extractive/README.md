# 2026-12-30 automatic extractive baseline (open development)

This is a deterministic **diagnostic**, not an AI-produced final newsletter.
No model calls, no independent semantic review, no production publication.
The input was the existing raw production corpus artifact 18264138797,
SHA-256 `793b483eb9d48b904521aa14f03e0129ac6c6a9830bb1324e587aba9da1c2d1a`.
All eleven selected full-sentence excerpts passed exact observation body SHA,
range and literal-match validation. Quoted claims remain attributed to their
captured paper sources. Qualifier markers are heuristic, not verified material
limitations; nonmatching qualifiers can be omitted. Availability claims remain
source-reported, not verified live access. The source reference retains its
captured versionless URL: the archive, not today's web, pins the exact body.

| Observation flow | Count |
|---|---:|
| Total archived observations | 572 |
| Non-paper metadata excluded | 143 |
| Paper metadata | 429 |
| No quantified scope marker | 346 |
| No quantified result marker | 26 |
| No qualifier/access marker | 14 |
| Heuristic-qualified candidates | 43 |
| Selected cards | 3 |

The proposer automatically selected HyperCLOVA X OMNI, LexA and TO-CLARE.
It shares one item with the [old production main list](../../../reports/2026-12-30-digest.md)
(1/5) and one with the manually curated Radar Next replay (1/3).
The curated Selection Regret and PixelWorld papers both matched the filter,
but ranked 32nd and 18th respectively; this is a concrete ranking-quality gap,
not evidence that the automatically selected stories are objectively inferior.
No independent candidate universe or gold eligibility judgment was performed.

NAVER's old top line omitted the 692-task denominator, 24-site scope,
GPU-rental pricing basis, conditional 47.2% versus 34.4% policy adherence
and future availability. The automatic baseline captured these together in
four complete exact-source sentences. This is a narrow, open-development
success, not a representative precision estimate. It neither assesses
industrial validity nor invents an action beyond checking/reproducing the source.

The text preview is 505 whitespace-delimited words, including marker labels
and repeated generic testing advice. It is longer and less crafted than the
260-visible-word curated email. It is a safe no-inference selection baseline,
not the desired final product. A useful next model-backed candidate should
beat it on compactness, importance/utility, and preservation of source scope;
evaluator and reader-task data must adjudicate those tradeoffs.

Reproduce:

```sh
python -m radar_next.proposer --archive /path/to/original.zip \
  --db /tmp/radar-proposer.db --out /tmp/radar-proposer-preview
```

Proposal canonical digest:
`16e60bf0a9c0f1ac9ae0755336598c5302e0aa949c21e5e6caa4f9e58261ad39`.
This result is not an independently assessed holdout. Reserve fresh snapshot
dates, selection rubrics and labels before tuning the next candidate.
