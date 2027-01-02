# Source-bound free-text semantic review: proposed study

**Status: protocol candidate only.** No data or labels generated, no model or
provider calls, no implementation, no live source capture, no user outcomes,
and no current corpus access. This is separate from the Jan 2–4 prospective
retrieval protocol. `protocol.json` is the explicit proposed study contract,
not an executed evaluation, locked gold set or production approval.

## Why this is a separate layer

The existing literal parser can verify exact structured values, version
eligibility, offsets and hashes. Those checks are valuable, but cannot decide
whether natural-language paraphrases, compound claims or qualified statements
follow from a source. A citation can exist and still not support the claim.
A primary-source report can support “the authors report X” without establishing
independent validation or that X generalizes.

| Method (peer-reviewed, through 2025) | Design implication |
|---|---|
| [FEVER (2018)](https://aclanthology.org/N18-1074/) | Joint verdict plus evidence, not label accuracy alone. |
| [SciFact (2020)](https://aclanthology.org/2020.emnlp-main.609/) | Domain-expert scientific claim and evidence rationale annotation. |
| [SciFact-Open (2022)](https://aclanthology.org/2022.findings-emnlp.347/) | Check narrowly scoped evidence; special-case support is not broad entailment. |
| [MultiVerS (2022)](https://aclanthology.org/2022.findings-naacl.6/) | Use surrounding document context alongside exact rationale spans. |
| [FActScore (2023)](https://aclanthology.org/2023.emnlp-main.741/) | Decompose material atomic claims and evaluate factual precision. |
| [D-FActScore (2024)](https://aclanthology.org/2024.findings-acl.160/) | Individually true atoms can compose a false passage; preserve identity and cross-claim relations. |
| [AIS (2023)](https://aclanthology.org/2023.cl-4.2/) | Evaluate attribution to a separately identified source rather than presumed truth. |
| [ALCE (2023)](https://aclanthology.org/2023.emnlp-main.398/) | Distinguish correctness, citation precision and completeness. |
| [FEVER2 (2019)](https://aclanthology.org/D19-6601/) | Adversarially mutate claims and evidence; adjudicate actual labels. |
| [Selective QA (2020)](https://aclanthology.org/2020.acl-main.503/) | Calibrate abstention and assess risk versus coverage under shift. |

These are design precedents, not borrowed performance estimates or guarantees.

## Architecture

    Freeze versioned source and cutoff
      -> independent decomposition + original passage
      -> bounded retrieval (evidence, methods, caveats, counterevidence)
      -> deterministic integrity gate
      -> independent semantic review of atoms AND whole-passage relations
      -> calibrated accept/reject-support/hold policy
      -> independently adjudicated evaluation and reader outcome study

Keep original claim ranges, source/version IDs, publication-as-of cutoff
separate from actual capture-at receipt, exact Unicode code-point spans, UTF-8
hashes and context receipts. A retrospective capture after cutoff is eligible
only with evidence that the exact version existed by cutoff; it is not a
contemporaneous observation. Missing, incomplete or unassessable captures
are operational failures, held and reported, not silently dropped.

Two frozen independent semantic reviewer identities/models, versions, prompts
and settings receive shuffled evidence plus claims separately, without author
rationale, gold, mutation category, arm identity or each other's votes. Both
must agree on verdict, sufficient proof, material qualifiers and whole-passage
relations for support acceptance. Different model providers do not guarantee
statistical independence. Attribution (author-reported vs independently
evidenced) is a separate axis: a different document or citation is not
replication; inspect experiment/data/team provenance, unknown if unclear.
Deterministic checks cannot establish free-text entailment; separate domain-
expert human adjudication defines gold.

**Two gold targets, never conflate:** the common frozen full admissible target
source set defines end-to-end gold for all arms. The actual supplied packet
defines local support gold for each arm separately. A globally entailed claim
with missing/wrong evidence may be locally insufficient; that is a retrieval
failure for the end-to-end task, not a correct global classification. Score
local verdict/proof and target verdict/complete sufficient citation separately.
Unresolved same-scope explicit support and contradiction takes precedence
as conflicting; otherwise material explicit contradiction, otherwise full
support, otherwise insufficiency. Scope differences alone do not establish
conflict. Insufficient is a semantic judgment, not generic confidence abstention.

## Fixed candidate dataset design

48 source-family clusters with pre-2026 versioned public primary sources,
eight correlated variants per cluster (384 planned records). Exact allocation:

| Split | Family units | Variants | Target E / C / I / conflict |
|---|---:|---:|---:|
| Development | 12 | 96 | 24 / 24 / 36 / 12 |
| Calibration | 12 | 96 | 24 / 24 / 36 / 12 |
| Sealed test | 24 | 192 | 48 / 48 / 72 / 24 |

Each family includes an authentic unmutated claim (attribution retained), a
faithful paraphrase, minimal contradiction, unsupported extrapolation,
wrong/irrelevant or invalid citation, unavailable/missing packet, future/stale
packet, and comparable-scope conflict or composition challenge. Each split
requires at least three distinct clusters per challenge packet subtype
(wrong/irrelevant, invalid hash/span, missing/unavailable, future,
stale/superseded). Quotas are common target labels, not packet labels;
adjudicate real labels and allocate quotas across families, never force a
conflict in each family. If genuine cases cannot meet quotas, stop before
lock and amend the protocol, not gold labels. Target-unassessable capture
failures are separately logged/held outside semantic quotas; no replacement
after test lock. Families, versions, derivatives and shared evidence never
straddle splits; merge families or exclude them if isolation fails.

Two blinded competent domain humans independently label common target
evidence, sufficient sets, qualifiers, relations, independence and high
impact before arm outputs. A third independent domain expert adjudicates.
These annotators cannot be model operators, system authors, candidate
reviewers or reader-task scorers. Separate packet annotators see claim +
packet without arm identity, target labels or predicted verdicts; alternate
proof is reviewed under the locked rubric with reviewer blinded to arm.
A data custodian maintains sealed manifests, splits and gold independently.
Report raw initial agreement and all high-impact labels.

Pre-register source/label protocol, IDs, split, reviewer/model versions,
prompt and retrieval budgets, metrics, confidence-score definition and scale,
and gates. Keep sealed gold inaccessible until all code and calibration are
locked. No further tuning on opened test cases. Every resumed attempt after
researcher access to held-out errors needs a newly sealed set.

Compare six arms: literal-only, ordinary direct evidence-conditioned LLM
(equal-budget practical comparator), claim-only leakage diagnostic, shuffled
evidence diagnostic, oracle-evidence independent review and retrieval plus
review. Oracle isolates semantics; end-to-end reveals retrieval losses.
Claim-only/shuffled controls are never publication-eligible. Candidate and
ordinary LLM share the same source pool, providers/model identities, retrieval
availability and gate checks; max three calls/claim, 12,000 input and 2,000
output tokens/call, total 36,000 input and 6,000 output tokens, 90 seconds wall
time including failures, no extra retries. Ordinary LLM uses up to three
direct passes fixed in development; candidate uses decomposition and two
reviewers. Equal ceilings are not equal observed cost: record actual calls,
token counts (cached/uncached input and output), provider tariff/date,
currency, reported charges, wall time and human minutes/cost separately.
Unknown cost remains unknown.

Use min of both frozen reviewer support scores on a declared [0,1] scale.
On calibration only, maximize accepted-support recall subject to zero
**incorrect accepted proof**: common target and local packet entailed,
sufficient admissible citation, all qualifiers/relations/attribution correct
and valid integrity. This proof rubric is identical across arms; candidate
dual reviewer agreement and other process conditions are additionally required
for its acceptance, but never scored as a comparator proof error. Correct
detection of deliberately invalid packets is expected. Threshold grid locked
in JSON; ties choose higher. If no nonzero acceptance qualifies or scores
are unavailable, retain human-only review. A numeric model score is not itself
calibrated.

## Outcomes and gates

The JSON lists exact numerator/denominator definitions: common-target
end-to-end joint proof accuracy **separate from** local packet joint accuracy;
retrieval gap among target entailed; atom precision/recall, hallucinated
material components, qualifier retention, relation false positives/missed
violations, citation precision/coverage; false support among target nonentailed
cases; incorrect accepted proof risk and acceptance coverage; false holds among
target supported claims; local selective risk/coverage; capture failures;
and paired family deltas. No local insufficiency success is credited as global
target success when retrieval misses required evidence.
Undefined ratios (e.g., no accepted claims) remain undefined. Evaluate actual
answerable cases and actual unsupported decisions to avoid rewarding universal
abstention. Treat variants in the same family as dependent.

Stop on future leakage, acceptance of seeded invalid/ineligible evidence,
unexpected source integrity mismatch, any incorrect accepted proof, candidate
process-gate violation, post-lock tuning, or lack of viable calibration
threshold. Correct detection and holding of deliberately invalid/future/stale/
missing packets is a successful gate outcome, not a stop event. Progression
to a larger independent study requires strictly higher target-joint correct
count with no increase in incorrect accepted proof or target false holds
relative to literal-only AND ordinary equal-budget LLM; oracle is diagnostic. This is a
diagnostic screen, not proof of superiority. Even zero failures on 24 independent
families gives an ideal one-sided 95% upper binomial bound of about 11.7%; real
families may not be independent. At least 59 genuinely independent zero-event
clusters would be needed for the ideal bound to fall below 5%. Broader coverage,
shift and representative independent review still matter. No production or
automatic publication approval follows from the pilot.

## Real researcher outcomes, not proxy reader scores

After semantic gates, recruit at least 12 consented technical readers for
a counterbalanced matched-task pilot: four task pairs each, minimum 48 randomized scheduled pairs/96 scheduled
tasks, correlated by both reader and question family. Actual attempted/opened,
completed, missing/drop and timeout counts are distinct from scheduled. Compare
current manual evidence workflow (same frozen corpus, links, search tools
and time allowance) with reviewed decision receipt as sole difference.
Seeded blocked AB/BA order balance across reader/family and counterbalanced
X/Y forms and arm assignment within pairs; distinct matched source/question
instances for each reader. Lock rubric, acceptable answers and comparator
resources before tasks; blind independent adjudicator to arm.

Test identifying qualified finding/source, comparing competing claims, choosing
justified action, and justified revisit. Primary outcomes correctness with
exact-source rationale, time to correct justified decision, and joint correct-
and-within-target rate over randomized scheduled tasks. Targets 90 s initial
and 45 s revisit; timeout ceilings 180 s and 90 s. Count missing, dropout,
abandonment and timeouts as failures where consent allows, report censoring
and reasons; where withdrawal prohibits retaining data report withdrawal
counts and sensitivity bounds. Never invent elapsed time for tasks not attempted; report time among actual
attempts with censoring and separate scheduled failure denominators. Record
unsupported actions both over actual attempts and scheduled tasks with missing
reported separately, false/missed revisit, preference/ties; report actual
per-reader/topical-family differences
and clustered descriptive outcomes, never 96 independent trials.
No measured researcher benefit until run.

### Separate editorial taste study (proposed)

Six fixed prompts cover architecture change, cost/latency benchmark,
reliability challenge, low-value announcements, a bounded experiment and
monitoring triggers. With frozen source/prior-knowledge packet and equal
resources, compare blind randomized A/B, tie/neither/abstain. Record
pass/concern/fail with specific decisive passages for usefulness, substantiated
novelty, opportunity cost, calibration and readable action. Material unsupported
claim/action blocks a recommendation regardless of taste. An agent preference
is editorial proxy, human taste subjective; neither replaces actual researcher
task outcomes. No scores claimed.

## Next concrete milestones (not authorized execution)

1. Research owner and independent annotator agree on the protocol and capacity.
2. Freeze source-family split, annotation manual, exact capture receipts,
   primary endpoints, high-impact rubric and all control budgets.
3. Run development and calibration independently; lock reviewer and policy.
4. Open sealed diagnostic test once; record outcomes, uncertainty, failures and
   comparison deltas. Stop or expand to larger representative family study.
5. Only with sufficient evidence and consent, conduct actual researcher task
   pilot and subsequently consider a separate shadow-publication study.

No current-corpus observations, sealed test records, researcher data or claims
were generated in writing this proposal.
