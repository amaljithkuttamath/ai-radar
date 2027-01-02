# Dec 30 compact quotation experiment: retain or abstain

The actual 505-word automatic extractive preview is reduced to 297
whitespace-delimited words. **Two of three cards retain every original
quotation; one card is explicitly withheld.** There is no 3/3 complete
250–320-word edition under this conservative contract.

Input: original Dec 30 extractive proposal digest
`16e60bf0a9c0f1ac9ae0755336598c5302e0aa949c21e5e6caa4f9e58261ad39`,
from raw archive SHA
`793b483eb9d48b904521aa14f03e0129ac6c6a9830bb1324e587aba9da1c2d1a`.
Compact canonical digest
`0e56968e7b1426c085ab2b90f174c7e53b08154f7f575203c548831e901fece3`.

| Budget | Actual text words | Whole cards retained | Original excerpts retained | Context excerpts added |
|---:|---:|---:|---:|---:|
| 250 | 189 | 1/3 | 3/11 | 0 |
| 280 | 253 | 1/3 | 4/11 | 0 |
| 320 | **297** | **2/3** | **7/11** | 0 |
| 450 | 438 | 3/3 | 11/11 | 1 |

The compact view removes repeated boilerplate and quote-role labels. It never
silently cuts substantive text of a retained original excerpt. Phrase edits
are limited to explicit discourse transitions such as "In summary," with exact
original and displayed spans, and separately recorded removed prefix bytes.
None occurred in this real edition. A bounded exact-sentence antecedent check
can add preceding context where an original excerpt starts with an explicit
reference such as "To address this limitation". It is not full coreference or
semantic completeness assessment.

At budget 320:

- NAVER's four original source quotations preserve internal benchmark scope,
  vision-mode task completion, comparator, GPU-rental cost, conditional policy
  compliance, and future access. No source text removed.
- LexA's three original quotations preserve synthetic biography benchmark,
  lexical-bank scaling, QA and adapter parameter comparison, WikiDYK comparator,
  and source-reported code availability. No source text removed.
- EEG's entire body is withheld: its 4 excerpts and an additional antecedent
  cannot fit alongside the other two. A source-attributed title and source link
  remain; there is no numerical or partial body claim to mislead. The full
  extractive proposal remains available separately. At 450 words, all 11
  original excerpts plus one new exact context sentence fit in 438 words.

In every mode, paper assertions remain attributed, Import AI source failure
stays visible, semantic and material completeness remain unassessed, and the
publication gate remains closed. Exact quote preservation does not prove
the upstream selection found all material claims or qualifiers.

The eight possible card subsets are checked deterministically, maximizing the
number of complete cards that fit and then preserving original rank priority
on ties. Exact word budget is measured on the generated plain text, including
headings, source links, status and abstentions. A budget too small to fit any
honest view fails closed. This is not a claim of superior reader taste or a
fully compressed edition. A possible next step is a separately adjudicated
claim-level paraphrase/compression model; packing exact fragments alone cannot
guarantee material sufficiency.

Reproduce:

```sh
python -m radar_next.compression --archive "$DEC30" \
  --proposal radar_next/replays/2026-12-30-extractive/proposal.json \
  --db /tmp/compact.db --budget 320 --out /tmp/compact
```
