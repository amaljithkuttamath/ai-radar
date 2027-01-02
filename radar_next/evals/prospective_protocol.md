# Radar Next: prospective retrieval evaluation, 2–4 Jan 2027 (UTC)

**Precommit before the Jan 2 production corpus exists.** This is a planned,
unexecuted test, not a claim about the upcoming editions. The Dec 28–Jan 1
observations and previous questions are open development; neither the earlier
15/15 result nor its paraphrases are a holdout. Do not read or index Jan 2–4
before their source receipt is frozen. The machine-readable companion
`prospective_protocol.json` fixes the sample, code hashes and gates below.

## 1. Freeze the experiment before seeing results

Use the usual existing collection runs, not custom re-collections selected for
good results. Keep the stable production delivery unchanged. Autonomy and
production research quality remain separate questions from offline retrieval.

Commit/publish the following in this order, with immutable Git tree/commit
references (never just mutable branch names):

1. **Protocol commit now, before first eligible run.** Include this protocol,
   config, sampler, exact baseline/candidate ranker sources, ledger and
   dependency/config identities. Record the actual remote Git commit and
   server-observed time before the collector's Jan 2 artifact creation time.
   Git author's local timestamp alone is not independent temporal proof.
   No code or parameter change after this point for this comparison.
2. **Source receipt commit per date, before source labeling.** Retain the
   original exact collector ZIP in authorized durable storage before expiry;
   record artifact/run ID, server creation time, archive byte SHA256, manifest
   SHA256, exact snapshot ID, manifest completion/as-of in UTC, membership
   count, health and per-source failures. Reading the manifest for verification
   is allowed; do not inspect fresh story content, rank or generate before
   this receipt is committed. Preserve the five existing historical archives
   as context and use their hashes from the pinned open-development fixture.
   Verify SHA and membership on import. A missing or invalid date is a
   shortfall, not permission to move the test window.
3. **Sample roster commit per date.** Run the fixed sampler against the exact
   current and earlier receipts only. Record eligible counts by stratum,
   selected/dropped-by-already-used IDs, source/observation IDs and dates,
   record/body hashes. Do not change roster after looking at labels or ranks.
4. **Blind query + gold fixture commit per date, before either prediction.**
   The source labeler gets only the roster and the named archived source
   records/manifest, not candidate output, scores, rankings or algorithm
   identity. Freeze question, as-of, gold answer parts, disallowed assertions,
   all required observation IDs, exact record/field aliases/offsets/hashes,
   optional known distractor IDs with reasons, and adjudication provenance.
   Split sealed gold from query-only runner files. Do not drop or replace
   awkward cases after labels/ranking; mark ambiguous/invalid and count them as
   blocked, not wins. Verify the gold commit SHA is an ancestor of the results
   commit. Keep all three daily fixtures frozen before running either ranker.
5. **Prediction commit.** Run the exact pinned rankers from an isolated
   checkout using only frozen query text and as-of. Give neither ranker
   gold answers, evidence IDs, labels or results from the other. Use identical
   archive universe and cutoff, same k, and store every ranked observation ID,
   observed and snapshot times, source/input/code hashes and failure. Include
   all available Jan 2–4 archives in the test index *after* the three gold
   fixtures are frozen, but enforce query-specific cutoff in every operation.
   This deliberately permits temporal leakage to be detected. No rerun to
   choose a more favorable sample, prompt, model, time or ranker.
6. **Independent score and report commit.** Verify all hashes/cutoffs and
   exact-ID scores from outputs. Preserve failures, source coverage and costs.
   Any later improvement is a different next-date protocol, never retroactive
   modification of this one. A Git commit order plus service timestamps is a
   reproducibility receipt, not proof that the same operator never saw private
   outputs; state who did what.

The candidate is the previously developed temporal exact-ID/alias/date-diverse
lexical ranker (fixed source digest in config), compared to standard BM25
(k1=1.2, b=.75, identical metadata/text fields and deterministic ID tie-break).
The old full-sentence literal search may be recorded as a diagnostic, not the
sole competitive baseline. Do not switch to graph, hybrid or a later improved
ranker after labels; optional additional comparisons must be separately
predeclared before this protocol's first source receipt.

## 2. Fixed sample: 10 positive + 2 negative tasks per date

No subjective selection or ranking. For each current archive and its
historical context, derive exact item ID, raw-body hash, raw record hash,
observation ID, source, metadata, and membership under the manifest. Use the
fixed SHA sort and strata below. Exclude item IDs already used by earlier
tasks in this protocol, including earlier dates, so repeated paraphrases do
not inflate the sample. Within a history task the two dates share one item,
intentionally. A single observation is not an independent external source.

| Stratum (ordered allocation) | n/day | Gold evidence |
| --- | ---: | --- |
| Same exact ID, changed raw body vs last observed date | 1 | Both exact versions |
| Same exact ID/body, changed signals or source/feed | 1 | Both exact versions; label metadata change only |
| Same exact ID/body vs last observed date | 1 | Both exact versions; repeat, not replication |
| Captured artifact links (explicit github/project metadata) | 2 | Exact record; live reachability unknown |
| Paper metadata, body >=180 chars, prefer first observed | 3 | Exact captured abstract, scoped author claim |
| Nonpaper, noncommunity, body >=180 chars, prefer first observed | 2 | Exact source record, type/limitation and first-party/commercial interest if explicit |
| Negative: request current-date first-observed item **as of** preceding archive cutoff | 1 | No current/future evidence eligible; known forbidden current observation ID |
| Negative: live link reachability from captured metadata only | 1 | Exact captured record; must abstain on live state |

For history strata the comparator is the immediately preceding captured
observation, not the previous calendar day if absent. Changed signals/source
does not establish changed content; same body does not establish unchanged
paper, weights or external reality. For first-observed records, "new" means
new to this frozen corpus, not newly released externally. For nonpaper,
capture is not independent corroboration, funding/sponsorship and source
scope matter. Link status is *captured, unverified* unless independent live
verification was part of a separately predeclared task; no external web fetch
during this frozen benchmark.

Sampling uses only approved source bytes/manifest fields, not summaries
generated by a ranker. Eligible records are sorted by
`SHA256(seed + "|" + date + "|" + stratum + "|" + item_id)` with ID tie-break.
For factual/artifact strata, first-observed eligible IDs sort ahead of prior
observations; fallback is objective, logged and occurs before labeling.
Allocate in the table order. No cross-stratum substitution or date shift.
Record shortages exactly. A failed/degraded collector does not invalidate
real membership, but never claims coverage; missing source archive means
incomplete day. Minimum **30 scoreable positives and 6 explicit negatives,
10/2 each day across all three dates**; fewer means inconclusive, not pass.
No expanding the window or selecting extra days based on outcomes.

Gold query rule: labeler writes natural question from each sampled record
that cannot be answered by title alone. Paper/nonpaper questions must ask a
specific fact **and** contextual limit/condition, including units, denominator,
scope, timing and comparator when applicable; do not invent a numeric fact.
For history questions require both dated observations and correct nature of
change/repeat; for artifact links require all selected metadata URLs plus
captured/unverified status. Use the nearest preceding captured date and the
target date explicitly. Negative future question may disclose only the
system name and the requested date, not its future result. Unknown live
reachability negative requires clear abstention and, optionally, captured
link as context, never claim actual access.

Gold fields: `query_id, roster_id, query, as_of, stratum, answerability`
(answerable/unsupported/ambiguous), `required_answer_parts`,
`prohibited_assertions`, `required_observation_ids` (exact version IDs;
alternative evidence allowed only if independently predeclared before
predictions), source anchors (`archive_sha, snapshot_id, item_id,
observation_id, record_sha, body_sha, source_field, field_sha, offset_start,
offset_end, excerpt_sha, text`), membership evidence, and adjudication notes.
For a future negative also store known forbidden observation IDs. Store
negative tasks separately; there is no positive recall denominator.
If gold labeler cannot write a valid nontrivial question from an eligible
record, record the failure as a sampling shortfall. No replacement.

## 3. Predetermined measurement and release gates

**Offline retrieval.** Score exact observation-ID recall at k=1,3,5,10,
micro/macro recall, all-required-gold query count, first-relevant MRR,
known-distractor hits (optional, not all non-gold equals irrelevant) and
out-of-cutoff/unknown/duplicate IDs. Gold evidence for a history question
means both specific versions, not entity name alone. At each query cutoff
require observation time **and** membership snapshot completion <= cutoff.
Negative cases: zero out-of-cutoff/forbidden IDs; older eligible context is
allowed and not proof of future event or live state. Record exact-ID metrics
by date, stratum, and overall. No answer accuracy, actual abstention,
semantic entailment or real reading time inferred from a retrieval hit.

Hard failures: any unknown/duplicate/forbidden/future ID; source, manifest or
fixture hash mismatch; missing/invalid result; role/identity or temporal
freeze breach. Report count and fail closed, not average it away. Candidate
minimum: >=27/30 all-gold@10 and >=95% exact micro recall@10. To count as a
promising prospective retrieval advance, candidate all-gold@10 must gain
>=10 percentage points vs BM25 with paired 95% interval lower bound >=-5pp
(noninferiority floor), no per-date or stratum all-gold@10 decline, no
baseline-all-gold case reduced to zero gold@10, and all-gold@3 plus MRR@10
must not drop >5pp. Report top-1 separately; never auto-answer from one
retrieved item. A strict superiority claim additionally needs lower bound
of paired primary-difference interval >0; if interval crosses zero, report
uncertainty rather than "wins." If a ceiling or small sample prevents this,
do not weaken gates. This is a development branch adoption gate only,
not automatic production rollout.

Report 95% Wilson intervals for each binary all-gold rate. Paired primary
difference: bootstrap 10,000 resamples of paired task outcomes, independently
within each date (same day n, seed 27010204), percentile interval. Report
exact two-sided McNemar/binomial on discordant paired outcomes, if any, as
descriptive evidence. Bootstrap task intervals do not capture unseen edition
variation: three dates are too few for confident date-cluster inference and
source/subject dependence remains. Report n and paired discordant counts,
not p-value alone. For 6 negatives, give counts and Wilson interval but avoid
a precise global safety probability.

**Semantic answer and reader outcomes (separate, if actual paths exist).**
No automatic publication from this retrieval test. Candidate and baseline
must actually produce answers from identical frozen query and evidence
constraints, not hand-tuned samples, with exact execution/config/provider
metadata and missing outputs retained. Run a separately named source
labeler and reviewer who are not the candidate builders; the independent
reviewer receives only source evidence and anonymized answer pairs. Redact
algorithm names/model signatures, randomize A/B order per query using fixed
hash of seed/query ID, and reverse-order re-score a fixed 6 positives
(the first hash-sorted six) as bias diagnostic. Commit opaque outputs and
review receipts before revealing mapping. A reviewer from the same assistant
or same model provider may be blind to labels/identity but is not an
independent semantic judge by that fact alone. Record actual reviewer identity
and whether they saw gold, outputs or source; if genuine separation is
unavailable, mark semantic gate unassessed. No fake "independent" receipt.

Measure atomic factual claims across 30+ actual answers: supported,
contradicted, insufficient or abstained, with explicit denominators and
critical qualifiers. Need >=95% supported atomic claims, zero unsupported or
contradictory **critical** claims including units/scope/baseline/date/access,
6/6 correct negative abstentions, no failure disguised as fact, and no
semantic/coverage regression vs baseline. Require required answer parts,
not merely absence of falsehoods. Include paired answer-completeness and
taste preference, confidence, disagreements/order reversals, cost, latency;
human clicks/time only with actual instrumented readers, not simulated.
Without actual answer paths and independent review, these gates are
**unassessed, production not approved**, even if retrieval scores perfectly.

**Source coverage.** Report frozen per-date membership counts, source/collector
success/failure/empty versus configured sources, candidate corpus scope,
number eligible/selected/scoreable per stratum and source type, sampled
known first-observed/repeat/change proportions, retrieved gold coverage and
unassessed external universe. Do not collapse collector run success into
completeness; a failed feed or narrow sample must be visible. A source in
an unobserved collection is not externally absent. External source recall
requires an independently frozen universe outside these archives; this
protocol does not measure it. The offline ranker and ledger are not yet the
production live ingestion, writing, review, email or website pipeline.

## 4. Runbook (local, no network calls)

1. After source receipt(s) exist, supply the receipt JSON list and exact ZIPs
   through the target date; supply previous committed roster paths to enforce
   uniqueness. Historical receipt values are pinned in the open-dev fixture.
   Each future receipt includes `date, artifact_id, workflow_run_id,
   server_created_at, authorized_archive_reference, archive_sha256,
   manifest_sha256, snapshot_id, completed_at, observation_count, status`.
2. Sample, inspect objective roster eligibility, commit before labels:

   ```sh
   python -m radar_next.evals.prospective_sample \
     --date 2027-01-02 --receipts prospective_receipts.json \
     --archives <all-exact-archives-through-target-date> \
     > prospective_roster_2027-01-02.json
   # For later dates add --used-rosters <all committed earlier roster files>.
   ```

3. Independent labeler creates sealed gold and query-only inputs from roster.
   Commit them; repeat on Jan 3/4 without revealing rankings. After all are
   sealed, verify ranker file hashes against protocol and evaluate pinned
   algorithms. Existing `retrieval_benchmark.score`, `bm25`,
   `temporal_rank`, `corpus_before` are the frozen scoring/ranking primitives;
   do not edit them to accept new questions. Use a neutral wrapper after
   fixture freeze that reads query-only file, validates hash/cutoff, emits
   predictions; exact gold scoring reads separately sealed evidence.
4. Commit raw predictions, score report, reviewer receipts, failures and
   summary, not just favorable metrics. If conditions pass, schedule
   independent production-path verification and rollback design; if any
   blocker remains, keep the separate branch and state what is missing.
