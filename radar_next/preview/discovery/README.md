# Worth a glance — reader strip

This website-only static fragment renders an existing, manually curated,
frozen discovery fixture. It adds four distinct source pointers below the
three decision cards, preserving the same lead order and unchanged email.
No new source lookup, judge, publication, or live access check.

Reproduce:
```sh
python -m radar_next.preview.discovery.render --fixture radar_next/preview/discovery/discovery.json --out radar_next/preview/discovery/fragment.html
python -m pytest -q radar_next/preview/discovery/test_render.py
```

Private preview integration: insert `fragment.html` once immediately before
the Dec 30 website's `<section class="bottom">` (inside `#desk`, after
the completed decision/inspector grid); append scoped `style.css` to
the dated preview's stylesheet; copy the frozen `discovery.json` into that
dated preview directory for its receipt link. Do not change the email HTML,
email text or decision packet. Retain the existing partial coverage badge.
All four item title links go directly to the source; the paper and feed labels
differentiate captured author claims from an undated feed statement.
The compact heading marks sponsorship, availability and claims unassessed.

This renderer verifies the passed fixture's canonical digest, exact quote
hashes and lead-exclusion IDs/URLs; it validates HTTPS source links and refuses
trusted-status assertions. As with the preceding frozen fixture, this is not
a tamper-proof artifact against a writer who can edit both fixture and digest;
the existing compiler and archived ledger are authoritative for exact history.
The separate raw fixture remains byte-identical to the evaluated input.

## Navigation proposal (not applied to shared preview)

Replace the three stacked dark banners on the root with a single compact
masthead navigation: **Brief / Questions / Evidence / History**. Treat
`Website / Email / Critique` as inline Brief view controls, not site-wide
navigation. Brief defaults to latest Jan 1 preview, with a date selector
linked to Dec 30 replay; Questions opens `/questions/`; Evidence opens
`/relations/` and links to `/claim-lab/` for audit detail; History opens
`/trends/`. Put counts and provenance under the relevant page title instead
of in global banners. Use a native details menu for narrow screens if the
four links wrap. Retain dated paths, no public links or new evidence claims.
This separates the reader's four jobs from the engineering process.

## Tradeoff

Before: 3 fully analyzed cards, 0 additional discovery pointers. After:
3 unchanged cards, 4 extra source pointers, 7 distinct exact source identities.
The new section is 129 visible whitespace-delimited words, compared with
159 words including exact naked links/metadata in the source text fixture.
Five exact quoted source sentences preserved; no popularity proxy or ranking.
It does not establish full recall or reader preference. Keeping this below
the decision desk avoids forcing a longer inbox; the reader who wants a
complete landscape sees more domains at an explicit reading-cost tradeoff.
Test actual time-to-decision and serendipitous useful discovery independently.
