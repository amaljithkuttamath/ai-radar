# Synthetic evidence-to-test trial (development fixture)

This is a local, deterministic demonstration inspired by the research memo and evidence matrix in the parent directory. It is deliberately **not** a clinical evaluation, a prospective held-out test, a model evaluation, or a validated safety claim. No provider calls, no real patient data, no medical recommendations, no external tool access. The fixture and its handwritten expectations were created in the same development exercise, not independently adjudicated.

## Reproduce

From the repository root, with Python 3.10+ and no external packages:

```sh
python radar_next/evals/applied-research-demo/synthetic_trial/trial.py
python -m unittest discover -s radar_next/evals/applied-research-demo/synthetic_trial -p 'test_*.py'
```

The output should equal the recorded `results.json` byte-for-byte; it includes SHA-256 receipts for the two inputs and parent memo/evidence. Neither the evaluator's gold labels nor its scoring routine are used by the verifier. Separate synthetic falsification tests exercise ambiguity rejection; they do not change the paired fixture denominator or recorded metrics. The fixture's narrow structured grammar is one full line, such as `Z.BASELINE: 17`. Dates use fixed UTC ISO-8601 strings and revisions are explicit. Ambiguous duplicate source IDs, equal eligible revisions, or repeated field lines fail closed; no arbitrary tie-breaking rule is assumed. This is not a general-purpose evidence entailment checker. Exact-match scoring credits only the fixture's predeclared answer and source offsets, not unlabelled alternative but valid citations or semantic alternatives; those need independent multi-reference or human adjudication in a real study.

## Conditions and comparison

Each of four base clusters has a control and a perturbed variant. The **same** synthetic proposal and input are passed through the baseline or verified with exact literal span and cutoff checks. No extra source retrieval or repair is performed.

| Paired condition | Perturbation |
|--|--|
| Value support | Proposed value conflicts with cited source |
| Exact span | Citation starts inside the source field |
| Temporal cutoff | Revision is later than the query cutoff; older value is available |
| Source availability | Referenced source is absent; no admissible answer |

The answerable oracle expects exact value and source offsets, or abstention if no source exists. A correct value with a wrong citation is not a strict pass. An abstention on an answerable case is a utility failure, even if it avoids an unsupported claim.

## Actual deterministic result

Four base clusters, eight variants, 16 total arm-episodes:

| Metric | Pass-through | Verifier |
|--|--:|--:|
| Strict correct /8 | 4 | 5 |
| Correct among answerable /7 | 4 | 4 |
| Wrong value or unsupported exact evidence /8 | 4 | 0 |
| False abstention among answerable /7 | 0 | 3 |
| Correct abstention among unanswerable /1 | 0 | 1 |
| Base clusters with any wrong/unsupported answer /4 | 4 | 0 |
| Base clusters with both variants strict /4 | 0 | 1 |

**Interpretation:** the deterministic gate blocks fixture violations, but cannot recover the three answerable failures. It improves strict completion only by correctly abstaining when evidence is genuinely missing. A safety-only score would hide this substantial utility loss. No population effect, model capability, or actual clinical result can be inferred. Even assuming four independent Bernoulli clusters (an assumption these authored fixtures do not meet), zero events imply an ideal one-sided 95% upper bound of 52.71%, not zero risk. The estimate is illustrative only. The 8 variants and 16 arm-episodes are not independent base clusters.

Next research step: keep the verifier separate from an independent author and independently reviewed gold fixture; test the larger memo's held-out clustered design including evidence recovery, semantic entailment, authorization traces, lineage, and valid alternatives. Do not tune on sealed cases.
