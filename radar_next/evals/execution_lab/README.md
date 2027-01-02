# Evidence-to-Execution Lab: choosing a retrieval policy

**Question:** Does choosing a retrieval policy by the original query-suite recall survive a wording change?

Inspired by [Selection Regret, v1](https://arxiv.org/html/2612.47170v1), which compares an evaluator's chosen policy with a human-reference winner. This is a different execution experiment, not replication: our cost is missing labelled observation IDs (evidence versions) in a top-k retrieval list, not robot success points. No semantic answers, human preference, latency or monetary cost measured.

## Executed experiment (open development)

Same ten question IDs, fifteen required observation labels per suite. The descriptive and named-formatting variants were produced by a separate red-team pass, but reuse those questions and labels. They are not independent samples, and none is held out. Counts below are exact recorded results, not model-generated estimates.

| Recall@10 | BM25 | Temporal v1 | Temporal v2 | Best on this suite |
|---|---:|---:|---:|---|
| Original | 11/15 | 15/15 | 9/15 | v1 |
| Descriptive | 9/15 | 8/15 | 11/15 | v2 |
| Named-formatting | 14/15 | 12/15 | 7/15 | BM25 |

Original-only selection chooses v1. On descriptive queries it misses 3 more required evidence versions than v2 (20 percentage points); on named formatting it misses 2 more than BM25 (13.3 points). These are post-hoc comparisons against the best among three tested policies on each diagnostic, not measured damage to downstream decisions or generalization.

At k=1 original v1 leads; descriptive v2 leads and named-formatting v1 leads. BM25 and v1 **tie** on descriptive@1 and @3, and BM25 and v2 tie on original@3. At k=5 original v1 leads, descriptive v2 leads and named-formatting BM25 leads. Full counts, including ties, all-evidence question counts and out-of-cutoff/unknown hits, are in the JSON.

| Alternative decision rule at k=10 | BM25 | v1 | v2 | Choice under this rule |
|---|---:|---:|---:|---|
| Pooled labelled hits (repeated labels) | 34/45 | 35/45 | 27/45 | v1 |
| Worst suite hits (maximize) | 9/15 | 8/15 | 7/15 | BM25 |
| Worst suite relative deficit (minimize) | 4 | 3 | 7 | v1 |
| Range of suite hits (minimize) | 5 | 7 | 4 | v2 |
| Suite wins incl ties | 1 | 1 | 1 | tie |

Stability alone favors a lower-performing policy; pooled counts hide the brittle transfer. The 45 denominator is **15 repeated three times**, not 45 independent labels. A joint absolute floor and worst-deficit threshold would be a different decision rule; choosing it now would be tuning on these examples. No confidence intervals, p-values, causal or independence claims. **No policy promotion.**

## Next prospective execution

1. Freeze exact policy versions and retrieval budgets (k=10 primary; k=1,3,5 secondary), dates, cutoff and hashes before seeing the next slice; pre-register baseline, scope, test thresholds and decision tie-break/abstention rules.
2. Collect future, time-ordered distinct research questions and exact observation versions. Independent human annotators label needed evidence, hard distractors, unanswerable cases and source-date constraints while blind to rankings. Resolve disagreements before evaluation. Keep wording variants together per question and never split them across development/test.
3. Run identical corpus/cutoff, each policy, blinded output IDs, repeatable cost/time logging. Measure recall, all-required evidence per question, precision and cutoff violations, refusals for insufficient evidence. Also test downstream claim support and task/decision correctness using source-backed adjudication. Separate named, descriptive, temporal and ambiguous slices.
4. Pre-register an absolute minimum per-slice evidence coverage and allowed regret versus baseline, plus zero future-evidence leakage and critical unsafe errors, and operational budgets. Specify minimum question count and uncertainty approach (question-level paired resampling only if sample supports it). Freeze outcomes before inspecting failures. Abstain from promotion if ambiguity, underpowered reference or failed gates remain; verify on another untouched time slice before rollout.

## Reproduce

From the repo root:

```sh
python radar_next/evals/execution_lab/selection_regret.py
python -m unittest discover -s radar_next/evals/execution_lab -p 'test_*.py'
```

The compact recorded-count projection preserves per-question exact outcome counts and computed SHA-256s of original input bytes. To regenerate it directly and cross-check overlapping previous records, use `--source-dir PATH` pointing to the directory containing the original four result JSON files (see source_files_sha256). The projection is not a raw corpus, a source-span proof, or an authenticated provider receipt.
