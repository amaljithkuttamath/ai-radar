# December 29 agent-author edition: Test outcomes, not the proxy

This is a third real **open-development** reader edition. An in-session agent
ran the existing deterministic extractor on the Dec 29 archive, inspected its
eligible shortlist and complete captured abstracts, chose three decisions and
authored the templates by hand in the session. Literal span extraction,
packet validation and rendering use the existing deterministic reader and
renderer. **Not an unattended synthesis run, independent semantic assessment,
held-out result or publication.** No external model-provider calls, no paid
calls, no live source version authentication.

## Input and receipts

- Original raw corpus artifact 18171701916; archive SHA-256
  `e00a70106cdcba7d9249d48f3dea501f62c415100cfaaf561ffe0ac0856a13ba`.
- 555 observations, 412 paper metadata, degraded collection (Import AI failed),
  external coverage unassessed.
- The existing automatic marker heuristic admitted 37 items. Its top three
  were NeRF pretraining, LexA and C2A (proposal canonical digest
  `18de3997d171ed74f72df5c134a60ab6f69953175cdefc3de1575225d08dc3fe`).
  This author deliberately selected from the shortlist rather than treating
  its original order as editorial truth.
- All 25 critical exact-value slots and captured source URLs were checked
  in actual rendered `email.html`, `email.txt` and `index.html`; packet
  independently rebuilt from the retained plan. Source-reported publication
  times predate the cutoff. No arXiv version suffix guessed: the exact
  archive/body/span hashes pin the captured evidence, not today's web page.
- Packet canonical SHA-256:
  `2e393f44863288fa0eb00c54a7b35a8877266875ad21028db1f0cd8510fc0faa`.
- Actual HTML visible whitespace-word count 315 (excluding hidden preheader
  and head), plain-text email 311 words including URLs and status. No actual
  email send, native email-client or browser layout testing in this worker.

## Reader decisions

| Study | Scoped author-reported evidence | Decision to test, not an adoption claim |
|---|---|---|
| [PACA](https://arxiv.org/abs/2612.45380) | Audit 15 checkpoints (270M–8B), three English benchmarks/300 questions. Gemma 2 2B on GSM8K: +9.11 percentage points joint success (accepted and marked correct), −10.89 points parser-scored extracted-answer accuracy on same questions. Five checkpoints on two benchmarks with longer generation limits reverse the pooled accuracy gain. | Pair outcomes and independently verify with blinded human or executable checks. |
| [C2A-Kernel-Bench](https://arxiv.org/abs/2612.44332) | 115 real-world tasks, CUDA/Triton-to-Ascend 910B3 NPU migration under fixed wall-clock budget. Ten models; four highest-scoring agents first passed in median 10–23% of time, then 2.41×–4.05× geometric-mean speedups over initial implementations on tasks ultimately passing. Final speed varies despite 91–97% pass rates. | Retain the verified best, roll back regressions, blind-verify final candidates; compare failures and absolute latency. |
| [SkillMonitor](https://arxiv.org/abs/2612.44826) | 0.6B cross-encoder monitor with LLM judgment, tested Qwen3.5-9B and DeepSeek-V4-Flash on four suites. Separate matched-cost comparison specifically Qwen (cost-tested subset unassessed in the frozen abstract): 22–35% fewer tokens, 48–59% less execution time than a strong dynamic experience-injection baseline, +4.70 percentage points task completion. | Compare bare/no-skill and retrieval, measuring full online/offline overhead. |

Each claim is scoped to its selected source assertion; results are not
externally replicated here. The captured abstracts do not confirm artifact
access; absence from the abstracts is not a claim that source code does not
exist. Publication eligibility stays false, reviewer identity and semantic
support unassessed, and actions are TEST rather than ADOPT.

## Later challenge and audit

The product red-team challenged the first author draft. This revised historical
plan retains the original 25 exact receipts while sharpening parser-scored
accuracy, verified rollback, and cost-scope uncertainty. A separate
[January 2 full-text audit](post-replay-audit-2027-01-02.md) records later
source observations; none of its new quantitative findings were inserted
into the frozen December 29 ledger or historical packet.

## Comparison against the dated legacy issue

[Original Dec 29 digest](https://github.com/amaljithkuttamath/ai-radar/blob/d390d809d2a581a7d03f8e51c5184f69c282a5f0/reports/2026-12-29-digest.md)

The original transparently labeled its HTTP 404 model-synthesis failure and
published five ranked source excerpts plus three watch-list pointers rather
than pretend a model had written a finished briefing. This is a useful
operational safeguard. Its Marlin comparison came from a Hacker News headline
and popularity count; the captured observation does not establish model quality
or speed. None of the three new cards duplicates the five legacy lead items;
the C2A card overlaps the existing automatic shortlist. All new cards include
a source-specific actionable test and scoped quantitative evidence rather than
generic importance or popularity. The costs are narrower breadth and manual
session editorial effort. This is a development authoring comparison, not a
paired independent evaluation, coverage recall estimate, measured reader time
or proved taste win.

## Reproduce

```sh
python -m radar_next.proposer --archive "$DEC29" \
  --db /tmp/radar-dec29-ledger.db --out /tmp/radar-dec29-proposer
python -m radar_next.reader --db /tmp/radar-dec29-ledger.db \
  --plan radar_next/replays/2026-12-29-plan.json --out /tmp/edition.json
# Render using an isolated working directory with dist/edition.json,
# existing style.css and app.js; do not overwrite the shared preview.
```

The full Radar Next suite at the branch base passed 119/119. The worker
created only this replay directory and its sibling plan; no shared code,
production email, public website or branch changes.
