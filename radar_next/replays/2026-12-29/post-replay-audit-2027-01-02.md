# Later full-text audit — observed 2027-01-02 06:13 UTC

**Separate from the December 29 frozen corpus.** This is a source-reading
supplement produced after the open-development edition was authored and
independently challenged. These versioned full texts were checked on
January 2; their new quantitative statements are not fields or receipts in
the historical packet. No new independently authenticated model review,
code execution, artifact replication or publication approval.

## PACA — the extractor does not establish reasoning quality

[arXiv v1 full text, §3, §4/Table 1, Appendix M.3 and O](https://arxiv.org/pdf/2612.45380v1)

- The scored correctness instrument compares an extracted answer against a
  reference, falls back to the full answer when formatting fails, and can
  inherit extractor/reference defects. It does not assess the reasoning itself.
- Appendix M.3 discloses that the LogiQA fallback treated the English article
  “a” as option A: 383/8,855 responses scored correct (4.3%) depend on that
  reading, 382 before SFT. An exploratory relabeling raises the pooled accuracy
  gain from +7.84 to +8.78 pp; this is not evidence that the GSM8K result itself
  came from this LogiQA bug.
- Table 1 and the experimental design identify 100 GSM8K questions × nine
  configurations for the single Gemma comparison (900 pairs); the 40,500
  primary pairs reuse only 300 distinct questions. The training uses seed 42,
  with no training-seed replication.
- Proposed test: retain paired responses; review extracted correctness
  separately from blinded human or independent executable outcomes. Do not
  describe parser-scored regressions as demonstrated reasoning regressions.

## C2A — optimize with a verified rollback, not just more turns

[arXiv v1, §3.3–3.4, §4 and §5.2, Table 4](https://arxiv.org/html/2612.44332v1)

- The procedure retains a verified best-so-far workspace, permits rollback,
  and selects between final and best candidates after a hidden-test check.
  Section 5.2 reports the retained checkpoint beat the final workspace in
  10.5–22.2% of the four leading models' passing submissions (Helium 11/105,
  Neon 17/112, Sol 18/107, Astra 24/108).
- The reported normalized speed score uses the fastest observed verified
  candidate as task baseline, with failures assigned zero; it is not an
  absolute optimality measure. Each model-task pair has one trajectory, and
  model families use different coding harnesses, so a model-only ranking
  interpretation is confounded.
- Proposed test: compare absolute hardware latency, failure rate and budgets;
  retain verified checkpoints, roll back regressions, and perform blind final
  validation. Report speed on eventually passing tasks separately from coverage.

## SkillMonitor — separate accuracy evidence from cost evidence

[arXiv v1, Table 2, §5.1 and §5.4/Figure 3](https://arxiv.org/html/2612.44826v1)

- Accuracy covers four benchmark groups. The Qwen3.5-9B cost analysis covers
  GAIA, BFCL-V3 and τ²-bench only; AppWorld was not instrumented. Thus the
  dynamic-baseline cost advantage does not establish savings across all four
  suites or both actors.
- Against the bare agent, GAIA consumes 7.3% more tokens and 338 vs 296 s;
  τ²-bench consumes 15.4% more tokens and 468 vs 298 s. BFCL-V3 alone beats the
  bare agent on accuracy and all measured runtime costs.
- The online judge uses the actor's model; the monitor is trained on
  applicability pairs with benchmark-dependent training schedules. Figure 3
  reports per-task runtime figures. Offline failure-trajectory collection,
  skill mining and monitor training are therefore not accounted for in that
  comparison (inference from its scope, not a claimed zero offline cost).
- Proposed test: include bare/no-skill and retrieval baselines; measure
  completion and all online/offline overhead on novel tasks, including
  judge/monitor/revision costs.
