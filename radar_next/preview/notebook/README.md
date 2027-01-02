# Research Notebook — local user investigations

A standalone notebook for turning a discovered research item into a reader-owned
investigation. The reader creates a question, attaches an exact captured item
ID or pastes an Explorer item URL, selects before/after observations, and
records conditions and their own notes. The optional structured claim draft
contains predicate, scope, unit, denominator, comparator, negative finding,
unknown, and the selected evidence identity/reference. Proposed experiments
have baseline, acceptance, stop and budget fields. Nothing runs a model,
executes an experiment or marks a user's claim verified.

Project status is open/watch/test/closed. Sample question buttons only
pre-fill an editable form; they do not create projects or attach any evidence.
The optional notebook URL id parameter pre-fills a captured item ID but
never fetches evidence automatically.

## Private integration

Copy index.html, style.css, notebook.js, app.js into the owner-private Site's
dist/notebook/ alongside dist/explorer/. Existing Explorer corpus data remains
in its authorized owner-private path. No raw data, notebook content or source
body files are included here or should be checked into public GitHub.

Only explicit Add evidence or Load captured evidence actions fetch the fixed
same-origin ../explorer/corpus.json, with same-origin mode, redirect refusal,
and same-origin credentials. A pasted URL is parsed only for its item ID,
never fetched or navigated. Identity links do not inherit Explorer cutoff
filters; set an optional UTC capture date before attaching or explicitly change
the pinned item scope. Empty cutoff uses all frozen dates. Scope changes
require confirmation and reset before/after only to eligible observations;
notes remain unverified. A duplicate ID with a different cutoff is rejected
with guidance to change the existing scope. Captured author/metadata text is inserted via
textContent; external HTTPS source references require a reader click.
Opening or restoring a notebook does not load the corpus. Exact source
metadata remains unassessed for semantic support and live access.

Comparison uses actual before and after captured observation IDs, dates,
title and text with an exact reconstruction-preserving lexical diff. Long
text falls back to a contiguous changed span with grouping explicitly labeled;
missing or withheld bodies are unavailable, not identical; unchanged text
does not establish unchanged meaning. Reverse chronological comparisons
are labeled. User-entered notes never become source claims.

Notebook state is in browser localStorage for this browser profile and site
origin only, not encrypted by the notebook, including user-entered notes,
question, status, item/observation IDs and short exact title/source/date/hash
references, never full captured bodies. If storage is unavailable or corrupt,
retain the existing stored value and show session-only state. No account sync,
server persistence or telemetry. Export project Markdown or JSON using local
Blob downloads; Markdown includes exact evidence reference links and explicitly
unverified notes; JSON carries the portable notebook schema. There is no
automatic import/overwrite. Export a project before deleting or clearing.
Confirmed Delete Project and Remove Evidence remove the corresponding local
notes/references, with failed persistent writes rolled back in the view.
Confirmed Clear Notebook removes only its storage key; exported downloads,
other site data and Explorer shortlist/corpus remain untouched. No undo.
Close other Notebook tabs before clearing: a storage event listener and
pre-write comparison invalidate stale state but localStorage provides no
atomic cross-tab transaction. If storage cannot be cleared, report failure;
do not claim deletion.

## Verification

    node radar_next/preview/notebook/test_notebook.js
    node radar_next/preview/notebook/test_app.js
    node --check radar_next/preview/notebook/app.js
    node --check radar_next/preview/notebook/notebook.js

The first test uses tiny invented source observations to check exact ID and
URL parsing, link scheme handling, local-state roundtrip, selected versions,
unverified-note export, and exact lexical diff reconstruction (including
unchanged, unavailable and grouped long input). The second exercises the
actual application event handlers in a synthetic in-memory DOM: create,
sample prefill, attach, compare, save notes, export Markdown/JSON and reload.
It verifies that page load, question selection, starter suggestions, and
notebook restore generate no corpus fetch: one explicit Add or Load action
does, with the fixed same-origin redirect-denied options. It additionally
checks historical cutoff, differing duplicate scope refusal, scope-change
cancel, canceled/confirmed local deletion and clear, failed persistence/clear
reporting, and delayed cross-tab stale state refusal after another tab clears. No private corpus was accessed or served. Responsive CSS is statically
checked; actual owner-private site desktop/mobile, native file saving and
assistive-technology behavior remain to test. No hosted preview or deployment
was attempted.
