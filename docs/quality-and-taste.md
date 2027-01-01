# Quality, taste and real-world dogfooding

**Proposed evaluation protocol.** A green pipeline does not mean a good product.
These measures are separate; missing evidence is unassessed, never 0 or 5 by default.

## 1. Quality: evidence gates before preferences

| Measure | Method | Gate |
| --- | --- | --- |
| Claim precision | Atomize material claims, open the actual primary source, record passage/table/version, classify supported/contradicted/insufficient | No known material contradiction; target ≥95% supported on held-out claims; show denominator and insufficient count |
| Context fidelity | Verify scope, units, baseline, absolute vs relative changes and material negative results | No omitted material caveat in the reviewed set |
| Selection coverage | Build same-day independent reference pool before reviewing Radar, dedupe, label must-read stories against fixed persona; measure recall | Unassessed when source pool incomplete; track independently of report word count |
| Freshness | Publication timestamp vs source publication timestamp and observed time | Never call a rediscovered old item new |
| Reliability | Exact publication/grade hashes, observed judge identity, elapsed time, collection completeness, HTTP status and stated costs | No fallback presented as model-backed; no invented judgment |
| UX | Live reader tasks, required actions, observed latency where timed, keyboard and mobile layout checks | Fail if key content/partial status hidden, links broken or tasks blocked |

For precision, unsupported/insufficient claims stay in the denominator rather than
being dropped. Report sample size and sampling method. A curated development case
is not evidence of generalization. Freeze a separate, unseen date range before
experimenting; do not repeatedly tune on it. Check multiple independent dates,
including negative cases and degraded collection.

## 2. Taste: editorial judgment and reader experience

Grade separately, using 1/3/5 anchors and actual examples, not an average:

| Dimension | 1 | 3 | 5 |
| --- | --- | --- | --- |
| Signal / novelty | Generic recap | Clear summary | Surprising, specific, material finding with tradeoff |
| Usefulness | No decision | Relevant context | Makes a research or engineering decision easier |
| Voice / concision | Hype and filler | Readable | Direct, distinct, every sentence earns space |
| Visual hierarchy | Buried lead | Scannable | Today's insight immediately visible; evidence one action away |
| Craft / accessibility | Clutter or blocked task | Functional | Intentional typography, whitespace, responsive and keyboard-readable |

Use blind comparisons of equal inputs: randomized A/B and reversed B/A; record
judge identity, exact input and output hashes, rationale, preference per dimension,
confidence and time. Prefer human reader feedback to self-rating. Draw/tie or
inconsistency means inconclusive. If a candidate fails an evidence gate, do not
promote it even if it wins taste. Aggregate preferences only across independently
reviewed cases with counts and denominators. No invented scores for inaccessible
renderings or unavailable judges.

Methods adapted from [Anthropic skill-creator blind comparator](https://github.com/anthropics/skills/blob/main/skills/skill-creator/agents/comparator.md), [frontend design](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md),
[Vercel dogfooding](https://github.com/vercel-labs/agent-browser/blob/main/skill-data/dogfood/SKILL.md),
and [OpenAI improvement loop](https://developers.openai.com/cookbook/examples/agents_sdk/agent_improvement/guides/agent_improvement_loop/readme). These are methodologies, not runtime dependencies.

## 3. First actual dogfood receipt

January 1 local reading session, live Dec 31 edition, desktop 1348×926 CSS px:
- Lead is below the large research threads feature, whose visible connections were checked Oct 24. Today's five stories require two actions. Lead repeats in full briefing.
- Searching Evidence for SkyCUA: two actions, one match / 623 observations, direct arXiv source.
- Open Dec 30 from Archive and return: three actions, correct date and digest link.
- Incomplete collection warning (lab_blogs) only visible near end of expanded briefing; evidence 623 observation count is not the number of completely collected sources.
- Mobile and full keyboard flow, timed latency, blind taste preference: not tested.

Primary-source audit of Dec 31: SkyCUA is a framework, not a new benchmark;
OSWorld model time 307.1→75.9 s and accuracy +8.00 percentage points, but WebGames
accuracy −9.09 points. OmniALE has 88 tasks and joint NJU-LINK/Qwen authorship.
The Sift evidence repository available at publication does not establish the
absence of any enterprise exemption. Later vendor confirmation cannot retroactively
ground the earlier wording.

The [open development example](../tests/fixtures/radar-quality-2026-12-31.json)
freezes five manually checked fields, original and candidate leads and task receipts.
Its grader checks exact structured fields, **not arbitrary prose**. The baseline
fails the kind and required negative result gate; the candidate's five encoded
fields pass. This is not a whole-edition quality score or an independently
blind taste win. An external model or human must atomize candidate claims and
review their sources; the candidate cannot grade its own extraction.

## 4. Daily improvement procedure
1. Read actual published briefing and primary sources. Compare against independent
   reference pool and dogfood tasks on the actual site.
2. Identify highest user-impact failure, one change at a time. Freeze baseline,
   trial and measurements before editing; log failure, not just success.
3. Run offline regression checks and compare on blinded held-out dates, including
   adverse results. Report unknowns, token costs and latency.
4. Submit tested improvements as drafts under owner review. Never self-merge,
   retroactively manipulate the benchmark, or label a deterministic run as judgment.
5. Re-run after release in the browser. Prioritize a visible current lead/story
   list and coverage state before research threads; preserve useful evidence and
   archive paths. Roll back genuine regressions.

A change wins only when objective gates hold and an independent preference or
measured task improvement is demonstrated; do not optimize to a self-awarded
numeric score.
