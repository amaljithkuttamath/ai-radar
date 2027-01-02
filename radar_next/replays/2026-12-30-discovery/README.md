# Worth a glance: frozen Dec 30 discovery strip

A **manually curated** research/engineering pointer strip. The four source
records were selected from the original archived 572-observation corpus,
not from live web content, headlines alone, popularity or a model judge.
The executable contract extracts the exact recorded sentences and validates
body SHA-256, original offsets, source identity and cutoff. It does not
prove semantic support, source authenticity, novelty, funding, access,
or completeness of all material claims. No model calls. Not publishable.

The input archive SHA is
`793b483eb9d48b904521aa14f03e0129ac6c6a9830bb1324e587aba9da1c2d1a`.
The discovery canonical digest is
`d0b592adb5c74373da69beefa0eb73efc86d752f85c01a1847501f19702eb84a`.
The actual curated packet and automatic proposal are independently rebuilt
against the same ledger before computing their union of five unique lead
identities. None of the four pointers duplicates these five identities or
canonical arXiv versionless URLs. No semantic alias deduplication is claimed.

| Pointer | Why it broadens the technical reading | Text words |
|---|---|---:|
| RealCodeBench | Multi-turn coding-agent evaluation, 100 recorded contributor-agent scenarios; no benchmark superiority claim | 35 |
| Cast | Multi-agent serving placement; source-reported *up to* 44% mean call latency and 42% mean job completion time vs Agentix on four workflows | 35 |
| Model Hardware Standard | Provider-labelled captured statement about expanding physical devices with Arm and HHMI Janelia; not independently authenticated, published date/access/sponsorship unknown | 34 |
| Instant-RUA | Robot-use program/skill reuse and explicit future code release; no premature deployability or speed claim | 37 |

Total 141 item text words; 159 whitespace-delimited words including section
heading and caveat, five exact source sentences. All individual item word
counts include label, provenance, quote and exact source link. None was
abstained from this specific open-development hand-selected plan; source
class/sponsorship/future-access/duplicate negatives are exercised in tests.

The compiler refuses captured community popularity-only records, explicit
promotion markers (conservative keyword/raw flag, not a funding adjudicator),
incomplete excerpts from unknown source classes, and dropped explicit future
availability sentences. Source labels must be exact source-title fragments;
paper quote snippets must be whole captured sentences in original order.
Paper metadata and feed sources are visibly different; access and sponsorship
are unassessed even when the captured record states a release or availability.

## Breadth and placement

The old Dec 30 edition had five main stories, three watch-list items, three
still-developing links, and one cooled item. Its narrative breadth is valuable.
It mentioned Instant-RUA in the watch-list; the other three pointers are absent
from those old story groups. Old HN-based hand-written-code coverage relied on
a popularity observation, not research evidence; it is intentionally ineligible.

The curated Radar Next three decision cards + four pointers yield seven distinct
source identities, not seven equally detailed stories. The automatic three-card
baseline + these four also yields seven. This is an explicit breadth/reading-cost
tradeoff, not representative coverage recall or reader preference evidence.
The legacy Markdown is roughly 476 whitespace words after removing Markdown
syntax and URLs (nav labels retained); the current curated email plain text is
320 whitespace words (including links/metadata). These formats are not directly
equivalent. The pointer strip's 159 plain words are independently measured.
Adding the entire strip to the 297-word compact experiment would yield 456
whitespace words and violate its 320-word budget. Place the four items below
the richer website briefing, not in the short email by default; optionally use
one pointer or a link in an email with enough space.

Reproduce with the original captured archive (available through the authorized
artifact library):

```sh
python -m radar_next.discovery --archive "$DEC30" \
  --plan radar_next/replays/2026-12-30-discovery/plan.json \
  --proposal radar_next/replays/2026-12-30-extractive/proposal.json \
  --packet radar_next/replays/2026-12-30/edition.json \
  --packet-plan radar_next/replays/2026-12-30-plan.json \
  --db /tmp/discovery.db --out /tmp/discovery
```
