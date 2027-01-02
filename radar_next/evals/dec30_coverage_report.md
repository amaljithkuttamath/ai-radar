# Dec 30 breadth audit: evidence-rich is not coverage-rich

A separate source-reading agent inspected a **predeclared 64-record stratified
sample** across every observed feed in the frozen 572-record Dec 30 archive.
The exact source IDs/rubric were fixed before sampled titles/body inspection.
Prior exposure to some records from earlier development work is disclosed.
This is open development, one reader's source-grounded eligibility judgment,
not independent human semantic review, global importance labels, or external
coverage. Exact archive, draw, labels and source spans are reproducible.

## Census and selection membership

429 research observations plus 143 release observations. Five Meta AI Blog
bodies are empty; **zero research abstracts empty**, all 429 at least 150
characters. Import AI failed; external coverage remains unassessed.

| Edition | Distinct exact item IDs in Dec 30 corpus |
|---|---:|
| Original main + watch + still-developing | 10 |
| Curated decision cards | 3 |
| Curated cards + 4 discovery pointers | 7 |

The old issue also has one carryover not in the current exact corpus
(LLaDA3.0-Live), and a separate cooled item (excluded from above).
Only four IDs overlap the old 10 and new 7. These counts are inclusion
membership, not selection-recall accuracy or evidence that all 572
observations should appear in an email.

## Stratified source sample (manual source eligibility, not truth)

| Sample | Quantified reported outcome | Qualitative reported outcome | Other/metadata/empty | Decision candidates | Bounded pointers | Insufficient |
|---|---:|---:|---:|---:|---:|---:|
| Research (34) | 26 | 7 | 1 | 30 | 4 | 0 |
| Release (30) | 3 | 1 | 26 | 0 | 19 | 11 |
| Total (64) | 29 | 8 | 27 | 30 | 23 | 11 |

The research sample includes explicit negative/conditional outcomes,
methodological surveys and one theoretical proof; the proof is not an
empirical outcome, not “useless research”. Quantified results can include
comparison win counts, not quality verification. Release bodies frequently
are tags/short descriptions; they are good places to discover leads, but
do not certify model capability, license, live availability, repository
authenticity or adoption economics.

Of 53 sample records eligible as either bounded discovery pointers or
decision-candidate evidence, old main/watch/still omits 51, three-card
preview omits 52 and expanded seven-item preview omits 51. Within the 34
paper sample, old and curated omit 33; expanded omits 32. Among 30 paper
decision candidates the old/curated omit 29, expanded omits 28. In all
64 items the expanded edition omits 28 **core AI builder** eligible
records. Because the sample deliberately spans source strata, these are
descriptive inspected counts; there is no broad universe importance
denominator. Sample counts don't distinguish whether each record should
rank higher than a selected item. They do show that narrow editorial
choices do not make the rest of the corpus valueless.

### Filtering costs

| Research filter (lexical proxy, not truth) | Full corpus retained /429 | Sample retained /34 | Sample decision candidates omitted /30 |
|---|---:|---:|---:|
| Nonempty abstract | 429 | 34 | 0 |
| Literal percent string | 197 | 17 | 13 |
| Possible result-language cue | 364 | 30 | 3 |
| HTTP(S) string in body | 43 | 6 | 24 |
| Structured GitHub/project link | 12 | 2 | 28 |

Literal percent excludes LaTeX escaped percent and other useful outcome
forms; result cues can match methodology or claims that do not constitute
results. Body/metadata URLs do not validate access or source quality.
Absence of these features cannot be interpreted as “no result”. Sample
labels are the only manually checked result-type counts. A strict numeric or
artifact gate would suppress substantial source-grounded discovery.

## Examples in the already frozen sample, not extra cherry-picked records

- **Agentic IoT benchmark review:** comparison of 19 benchmarks identifies
  weak coverage of network, disconnection, privacy and security. Useful
  evaluation taxonomy even without a new model win.
- **CASS:** 2.64–6.48x reported speedup over full-depth autoregressive
  decoding across five looped checkpoints on RTX 4090. Scope is specific;
  not a universal serving speedup.
- **TransLoopMPC:** slight accuracy improvement on evaluated samples but
  no clear advantage over simpler controls; internal probability gains
  do not transfer to external evaluation. Valuable negative evidence.
- **OpenGradeBench:** 1,302 answered targets; rubric proposal/application
  account for 603/798 attributed disagreements (75.6%). Relevant to
  rubric-first LLM evaluation, not general human grading quality.
- **False Witnesses:** 20.1%→41.3% following an incorrect suggestion in
  a controlled synthetic experiment with 16 two-layer transformers.
  Strong RAG/agent eval idea, not proof that all RAG systems fail.
- **Evolutionary discoveries:** 79.4% vs 51.4% frontier problem solving with
  compute-matched sampling; trained model's held-out direct pass@1 only
  1.09%. Retain both positive and limiting result.

Other eligible omissions include medical detector uncertainty/negative
tradeoffs, visual reasoning, robotics, compression, embeddings, source
links and useful tool/dataset leads. Separate author-reported research from
vendor/sponsored claims and community traction. The old fab article itself
explicitly identifies Spotfire sponsorship; the old HN “hand-written”
code item had only headline/points evidence in the capture.

## Requirements for a broad intelligence product

1. **Three levels, one ledger.** Compact decision cards with exact claims,
   broader topic/source discovery lanes with bounded factual pointers, and
   searchable whole-corpus inventory/version history (including unassessed
   entries and exclusions). A short email may select a few leads; its web
   destination must let the reader explore much more than the email.
2. **Selection has a denominator.** For each lane/source: collected,
   eligible by evidence tier, shown, deferred, insufficient, failed and
   not externally observed. Include reasons for deferred/unassessed records
   and source-commercial-interest flags. Make new vs repeated observation
   explicit; do not use traction, source feed order, percent strings or
   artifact link availability as truth/relevance.
3. **Coverage-aware ranking.** After evidence integrity gates, rank by
   reader-specific relevance, factual specificity, consequence/uncertainty,
   novelty relative to previous observations and marginal topic diversity.
   Preserve meaningful negative results and qualitative/theoretical work.
   Evidence required for decision *claims* is stronger than discovery
   inclusion. Surface same-day breadth rather than duplicate top-card prose.
4. **Practical navigation.** Direct captured/unverified code/data/model links
   on appropriate items; verify provenance and live access separately.
   Use editorial decision vs author-reported claim vs community/metadata
   signals as explicit types. Let the reader filter/subscribe to multiple
   threads and search the whole observed snapshot.
5. **Measure the right thing.** Freeze independent stratified source/claim
   sample and criteria before candidate ranking/output; record eligible
   omissions, lane coverage, duplication and reader tasks. Run separate
   blinded source-label/adjudication for relevance, claim support and
   negative results. Do not equate sample eligibility with importance or
   claim external coverage without an independently enumerated universe.

Reproduce exact draw/anchor/filter counts offline:

```sh
python -m radar_next.evals.verify_dec30_coverage \
  --archive <original-18264138797.zip> \
  --discovery <exact-dec30-discovery.json>
```
