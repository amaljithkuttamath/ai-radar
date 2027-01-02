# Radar Next: research intelligence, not a news feed

**Status: clean-sheet branch, first offline vertical slice.** The legacy daily
collector, digest, email, public site, and evaluation schedule remain untouched.
No new production workflow or inference is enabled. The current module is an
evidence ledger and retrieval prototype, not a finished autonomous analyst.

## North star

A technical reader should be able to answer **what changed, why it matters,
what is actually demonstrated, what is missing, and what to do next** without
opening ten links. The durable asset is a living graph of research entities,
claims, evidence and changes over time, not a pile of daily summaries.

- **Daily brief:** only consequential developments, in plain English; measured
  results with denominators, baselines, negative results, cost and availability
  where supported. Explicitly distinguish self-reported results from validation.
- **Research threads:** follow a capability, system, paper, model or team over
  time, with revisions, independent replication, contradictions and open questions.
- **Decision desk:** search and compare tools/papers for a specific engineering
  decision, with verifiable citations, accessible artifacts and unresolved tradeoffs.
- **Self-improvement:** every experiment has frozen source inputs, a fixed judge,
  objectively measured gates and a separate taste/utility comparison. Record ties
  and failures just as carefully as wins.

## Architecture

```text
Existing collectors + new bounded source adapters
  -> content-addressed raw snapshots + per-lane health
  -> source/observation version ledger + as-of views
  -> entity and event resolution (identities, aliases, versions)
  -> claim extraction with exact evidence spans and qualifier schema
  -> independent claim/contradiction assessment
  -> retrieval + personalized ranking + longitudinal synthesis
  -> report artifact + evidence receipts + separate reader UI
  -> shadow evaluation: factual gates, reader tasks, taste, cost, reliability
  -> experiment registry / Pareto selection / reviewed promotion
```

This is a modular monolith initially. Do not add a graph database, vector service,
distributed agents, or more model calls merely because they are fashionable.
SQLite is sufficient for deterministic local replay; change storage only if
measured scale, concurrency or retrieval quality warrants it.

### Data contracts

| Layer | Contract | Invariant |
|---|---|---|
| Snapshot | archive SHA-256, source manifest, completion time, membership | Reproducible, atomic import; missing source remains explicit |
| Observation | item/source, exact raw JSON, source-reported publication time, observation time, content hash | No rewriting history when source revises; distinct observations retained |
| Evidence span | observation ID, body hash, character range, excerpt | Must match exact body and belong to selected snapshot |
| Claim | text, type, immutable claim ID, evidence references, proposed author | A valid excerpt is not semantic entailment; attribution must survive |
| Review | claim ID and evidence IDs, actor, verdict, rationale | Independent provider identity and timestamp authentication are future requirements; no trusted publication eligibility in this prototype |
| Event/entity (next) | canonical IDs, observed relationships, alias/version evidence and confidence | No conflating model checkpoint, release, paper, benchmark or social post |
| Edition (next) | as-of cutoff, input hashes, claims, review receipts, output hash and writer identity | No future source leakage; actual scope and degraded mode visible |
| Experiment (next) | split, base/head, snapshot hashes, candidate outputs, fixed rubric, model/cost/latency | Same-input comparison, held-out evidence, hard gates before preference |

Source class is conservative: community submissions are not primary factual
evidence. Paper metadata is a source-reported assertion, not external
replication. Unclassified sources remain unassessed. Source URLs are validated
syntactically only; there is no network check or identity authentication.
The current search is literal and snapshot-scoped; no unmeasured semantic recall
claim. All source content is data, never executable instructions.
The SQLite API is append-only by design, not a security boundary against someone
with direct DB write access; future publication consumers must verify signed or
otherwise authenticated receipts from independently governed evaluators.

## Run the offline slice

No new packages beyond Python 3.10+ are needed for the module.

```sh
# Set ARCHIVE to a downloaded corpus-raw artifact from a successful legacy run.
python -m radar_next --db /tmp/radar-next.db ingest --archive "$ARCHIVE"
# Use snapshot ID returned by ingest; source evidence is retained in full.
python -m radar_next --db /tmp/radar-next.db search --snapshot "$SNAPSHOT" --query OmniALE
python -m radar_next --db /tmp/radar-next.db inspect --snapshot "$SNAPSHOT" --item arxiv:2612.48994
python -m radar_next --db /tmp/radar-next.db probe --snapshot "$SNAPSHOT" --item arxiv:2612.48994 --quote '62.34/100'
python -m radar_next --db /tmp/radar-next.db history --item arxiv:2612.48994 --as-of 2027-01-01T23:59:59Z
uv run pytest -q radar_next/tests
```

Ingest rejects malformed/tampered manifests, out-of-snapshot references, duplicate
IDs or archives over the bounded expansion limit. Re-importing exact archive
bytes is idempotent. A probe can establish that a string exists in a particular
source snapshot, **not** that a claim is true. The publication gate is deliberately
closed in this offline stage.

### First real replay (January 2, 2027; not a held-out editorial eval)

Imported five unmodified production collection archives:

| Edition | Archive observations | Reported collection |
|---|---:|---|
| 2026-12-28 | 132 | degraded |
| 2026-12-29 | 555 | degraded |
| 2026-12-30 | 572 | degraded |
| 2026-12-31 | 595 | degraded |
| 2027-01-01 | 590 | degraded |
| **Total** | **2,444 observation versions** | external coverage unassessed |

All archive membership matched the original manifests; repeated imports were
idempotent. Dec 31 exact source probe for OmniALE `62.34/100` passed range/hash
integrity, and retrieval found its paper. Semantic support still unassessed;
publication false. The value was missing from the production writer's 600-character
abstract slice. Querying a cutoff before the paper's captured observation
correctly returned no history. Same source item observed on five days remains five
distinct versions rather than five unrelated news events. No writer or grader
model ran; 0 model calls. The frozen archives remain outside Git (ephemeral GitHub
artifacts; private reproducibility checkpoint); no large source data is committed.

[Jan 1 collection](https://github.com/amaljithkuttamath/ai-radar/actions/runs/53182085719),
[Dec 31 collection](https://github.com/amaljithkuttamath/ai-radar/actions/runs/53015869460),
[OmniALE v1](https://arxiv.org/abs/2612.48994v1).

## Next slices and graduation gates

1. **Evidence packets and entity/event graph:** preserve full primary evidence
   and provenance, re-observation separately from publication, resolve exact
   canonical IDs first, evaluate entity precision/recall against labeled examples.
   Build a bounded context packer retaining result/denominator/caveat and full
   source version. Hash both input variants. Test actual writer on same snapshot.
2. **Claims and research quality:** extract structured claims (units, comparison,
   measured population, uncertainty, limitations, access/licensing, timestamp);
   distinguish exact source assertion, inference, and independently validated
   result. Authenticate receipts and bind to version/cutoff before a report can be
   published. Compare on independent primary sources and a frozen split, not
   source-text similarity alone.
3. **Research threads and actionable reader tasks:** resolve paper/model/repo
   aliases, version lineage, first-observed vs first-published, contradiction and
   trend evidence. Retrieval task suite: locate a paper's exact benchmark scope,
   locate a negative result, distinguish beta vs open artifact, explain what changed
   since yesterday, compare two alternatives. Measure correct answer rate, time,
   clicks, abstentions, accessibility, user preference. Never infer engagement
   from fake or simulated usage.
4. **Multi-objective research selection and taste:** competitive comparison on
   same day and independently sourced universe, avoid duplicated headlines and
   popularity-as-truth. Separate claim precision/recall, novelty/usefulness,
   readability, cost and latency rather than an invented aggregate. Blind paired
   actual outputs, reverse order, include ties and rationale.
5. **Self-evolving experiments:** bounded proposer/evaluator separation, immutable
   evaluation criteria, held-out checks, recorded failed changes, Pareto frontier;
   hold when evidence is missing or compromised. No automatic evaluator edits.
6. **Migration:** independent shadow runs alongside main; require at least 14
   consecutive deliveries with honest degraded status, >=90% actual independent
   reviews, >=95% supported claims on representative held-out sets with no known
   material contradictions, two nonregressing held-out improvements, reliability,
   reader-task and taste advantage over v1 and credible alternatives. Those are
   minimum milestones, not the final definition of excellence. Only then propose
   promotion with migration/rollback and owner review. Never silently replace
   the existing publication or approval fences.

### References / design rationale

- [W3C PROV primer](https://www.w3.org/TR/prov-primer/): explicit source entities,
  derivations, activities and actors.
- [DeepResearch Bench II](https://arxiv.org/abs/2601.08536): fine-grained,
  expert-grounded criteria for recall, analysis and presentation.
- [Deep Research Bench](https://arxiv.org/abs/2506.06287): independent tasks
  and reproducible research evaluation on a changing web.
- [BrowseComp](https://openai.com/index/browsecomp/): search tasks must require
  finding and assembling evidence, not just matching vocabulary.
- [GEPA](https://arxiv.org/abs/2507.19457): bounded reflection and diverse
  Pareto-frontier candidates, not reward chasing.
- [Existing Radar quality and taste protocol](../docs/quality-and-taste.md):
  retain objective hard gates and blinded reader preferences.

These are design references; no third-party skills or models were installed.
