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

## Evidence comparison matrix

Pin two or more exact captured identities in the same project, then choose
2–5 attached items in Compare pinned research. The matrix is built from
six curated studies (PACA, Selection Regret, HyperCLOVA X OMNI, PixelWorld,
C2A, SkillMonitor); other attached identities show unknown/unstructured
rather than fabricated fields. The table keeps task/domain, actor/harness,
metric/unit, denominator, baseline, conditions, adverse finding and
uncertainty distinct. No numeric normalization, ranking or inference across
incompatible metrics and task populations.

Captured cells are shown only if a selected Before or After reference
matches the catalog's exact observation ID **and** body hash, with the
captured replay date inside any explicit notebook cutoff. Matching empty
or different versions remain unstructured; same-body but different
observations are not automatically credited. Every captured cell exposes
its exact fact receipt, excerpt range, span hash and source/version basis.
The selected observation identifiers and cutoff appear in the column
header rather than silently changing the user's chosen versions.

Independent later targeted full-text reading on Jan 2 is **off by default**.
A separate explicit checkbox reveals those cells with dated source and
section links. This is later evidence outside the historical capture
window, not a frozen observation, independent replication, or proof of
semantic support. Selected versions may differ. User claims and experiment
notes are not copied into the matrix as verified results.

Rebuild the small public-source-derived catalog from the existing verified
replay packets and the separate Dec29/Dec30 Jan2 source audits:

    python -m radar_next.preview.notebook.build_matrix
    python -m pytest -q radar_next/preview/notebook/test_matrix_catalog.py
    node radar_next/preview/notebook/test_matrix.js
    node radar_next/preview/notebook/test_matrix_view.js

The generator verifies both replay packet digests, each captured receipt
digest, the Dec29 audit file SHA and referenced Dec30 audit file SHA.
Later numerical cells read structured Dec30 audit fields; Dec29 audited
scope and caveats are manually curated against fixed source anchors and
versioned locations. No captured raw body, authenticated model assessment,
or private user data is included. The generated matrix_catalog.js and
matrix.js are static source assets; load them before app.js in the same
Notebook page. The dataset is a narrow diagnostic catalog, not exhaustive
coverage or a verified universal cross-benchmark comparison.

The actual catalog tests distinguish PACA joint success versus parser
correctness, Selection Regret's wrong-pick regret versus correlation,
NAVER policy adherence versus separate task completion, and PixelWorld
physics versus photographic realism. Synthetic DOM tests 2–5 selection,
later opt-in, unknown columns, and clear/reset behavior. Matrix control
selections are ephemeral, pruned when projects are removed, and cleared
on Notebook clear or external storage reload. Existing no-fetch-on-load,
local deletion and cross-tab protection tests still pass. No browser
preview, private corpus access, real reader performance or deployment tested.

## Batch handoff from Explorer

An Explorer handoff uses repeated exact item IDs and a required UTC capture
cutoff only. Arrival displays a transient pending list and intended date;
nothing attaches or fetches automatically. Explicitly choose an existing
target project (or create a new one), then Attach selected. URL fields are
cleared after attachment/dismiss/clear, and never include questions, notes
or captured bodies. Pending IDs are not written to Notebook storage.
The cutoff is inclusive by capture date, not source publication or
query-supplied dates. Other Explorer filters are not inherited.

The whole 2–5-item batch is preflighted before mutation. Same-scope existing
identities are deduplicated. A missing item at that cutoff is unknown,
not absence. Conflicting existing scope, missing evidence, invalid record
or capacity errors abort the batch with explicit per-item warnings. Remove
unwanted pending IDs or go back to Explorer before retrying. Persistent write
failure restores the prior project view; preexisting session-only mode is
clearly labeled. Existing cross-tab stale-state and deletion protections remain.
Matrix later-context resets on successful batch attachment and project redraw.

    node radar_next/preview/notebook/test_batch.js
    node radar_next/preview/notebook/test_batch_app.js

These tests use synthetic data and actual app event handlers in a mock DOM:
encoded IDs/date only, dedup and bounds, no load on arrival or project creation,
historical cutoff proof, explicit existing/new project confirmation, whole
batch refusal for missing evidence, retry after pending-item removal, duplicate
scope refusal, and rollback on persistent-write failure. No corpus hosting,
browser preview or actual reader timing tested.

### Import a project as a copy
Choose one Notebook JSON export from your device and confirm **Import as copy**.
This reads the file locally; no corpus request, URL parsing/navigation, upload,
latest-observation selection, or overwrite occurs. The imported project gets a new
identity and preserves the question, status, notes, experiment fields, evidence
scope, and exact Before/After metadata. Import rejects unsupported fields, duplicate
identities, malformed dates and inconsistent cutoffs rather than silently dropping
content. Imported metadata is user-supplied and unverified. Explicit **Load captured
evidence** is required to resolve it; a missing/mismatched receipt stays unavailable.
To choose another version or broaden the cutoff, use the version/scope controls
explicitly. Older exports with truncated capture-date lists may fail validation;
there is no guessed reconstruction. File limit: 16 MB, one project. Notes are in
this browser profile/origin (not synced/encrypted by Notebook), and exported files
remain outside the site's control.

Synthetic checks: `node test_import.js` and `node test_import_app.js`.

### Revisit when… (local reader judgment)
Set **Adopt / Test / Watch / Reject** with a rationale and a concrete
revisit criterion. Optional reference binds one of the currently saved exact
Before/After receipts (item, scope, slot, exact captured metadata). Save is
explicit; navigating away discards unsaved edits. Nothing is monitored,
scheduled, fetched, or executed by this form. The decision is a reader-entered
hypothesis, not a verified source finding. A missing/mismatched capture is
unverified. If the selected receipt or its scope is changed or removed, its
decision reference is unlinked; the judgment and criterion remain for review.
Older schema-version-1 projects have no decision until saved; JSON import
validates any optional decision/ref against the attached evidence, Markdown
labels it unverified, and Clear decision / Clear notebook deletes it locally.
Synthetic tests: `node test_decision.js`, `node test_decision_app.js`.

### Question-first investigation
Create a question, then use **Find 2–5 papers** to open Explorer without
transmitting that question. Choose an actual capture cutoff and select papers.
On return, the pending panel displays the current local question, exact IDs
and cutoff, with **Attach selected to this question** as one explicit target +
attach action. The separate target selector remains if another project is
wanted; no attachment or corpus fetch occurs on arrival. The shortcut uses
the same atomic preflight/persistence path and in-flight-clear fence.
Use the existing Review captures / Compare pinned research / Record decision /
Export project anchors to resume steps; no workflow-completion claims.

Offline synthetic question-first workflow at the base commit required one
target selection change event plus one attach click event. The same workflow
with the shortcut requires one explicit attach click, zero target selection
change events. Both open a two-column matrix at the exact cutoff, save a
reader-written revisit criterion, and export it. Each Notebook requests the
synthetic corpus exactly once, only on explicit attachment. This is an event
count, not browser timing or a user study. `node test_guided_app.js` verifies
the new path, alternate target, denied write, and clear during attachment.

### Local evidence receipt (no personal notes)
Use **Export evidence receipt (no personal notes)** to download a separate
`radar-evidence-receipt.json` file. It is not a Notebook project export/import,
not sharing, not fact proof, and does not fetch anything. The default excludes
question, project ID, notes, claims, conditions, experiment details, decision
rationale/criterion and raw source text. The optional unchecked direction
box includes only the saved action enum (adopt/test/watch/reject), explicitly
unverified. A receipt can still disclose research interests and chosen dates:
review it before sharing.

A receipt resolves only exact selected Before/After references from a corpus
already loaded by the user. If not loaded, outside a represented snapshot
cutoff, unavailable, malformed or mismatched, it retains attachment/slot and
scope status but does not echo unverified imported identity/title/URLs.
Conservative metadata admission currently supports only bounded numeric
arXiv IDs and numeric Hacker News IDs; HF slugs and all generic or opaque
identities are unsupported rather than inferred public. No free-text title or
source label is exported, even from a matched capture: source/category labels
are fixed enum literals. The only URL copied is an exact captured arXiv
locator matching the numeric ID, with optional bounded numeric version (no
query, fragment, credentials, trailing controls or other domain). HN external
locator omitted. Syntax is not proof of actual public access. Every exported
cutoff, capture date and observation timestamp is validated against strict
calendar/UTC formats. Malformed metadata stays unknown; no value is echoed.
Body SHA-256 is reported capture metadata, not locally rehashed bytes;
withheld fingerprints are not exported. No source version is inferred.
Collection and body status are captured metadata, not semantic validation.
No raw corpus, private workspace URL, authentication tokens, auto monitoring
or extra local state is written. Original Markdown/JSON export remains unchanged.

Synthetic tests: `node test_receipt.js` and `node test_receipt_app.js` verify
exact matched metadata, unresolved/untrusted placeholders, structured-only URL and identity handling, Unicode/opaque IDs, malformed calendar or UTC values, reported-only hashes,
withheld hashes, opt-in direction, constant filename, unchanged project
exports and no extra fetch or storage mutation.

### Review later captured changes (read only)
For an attached investigation, open **Review later captured changes** and
explicitly select an actual later frozen cutoff, then click **Review captured
changes**. This is distinct from changing the saved Compare scope: it does
not update the exact saved Before/After references, project notes, decision
pin, revisit criterion or any persistent storage. It only uses a previously
loaded catalog; unloaded state directs the reader to the existing explicit
Load captured evidence action. No new fetch, monitor, alert, private export,
or evaluation of the user's criterion occurs.

Each item must have an exact fixed saved snapshot cutoff and a saved After
reference that matches the capture. All-frozen-date scopes have no fixed
historical baseline, malformed/missing/mismatched or ambiguous records are
unknown. Compare the **selected saved After** (even if older than the last
observation before its cutoff, prominently disclosed) with actual captured
membership after that cutoff through the selected later date. Each
reobservation compares with the selected saved After or previous observed
review-window capture, not a guessed latest or intervening unseen state.
The raw attached-entity preflight validates exact version-map keys and
item IDs, integer distinct memberships, one version per identity/snapshot
(including the saved scope), required UTC snapshot completion metadata and
microsecond-precise observation timestamps no later than any declared
completion. It also reconciles each attached identity's index with its raw
version-map entries; an omitted same-item observation is malformed metadata,
not evidence of missing reobservation. The reconciliation reads only version
keys and item IDs, not source body values. Invalid or conflicting metadata
fails closed. Compared title, source, locator and category must have the
expected types. Locators admit null or a conservative HTTPS DNS-host subset
of the exporter's safe URL policy: no private/special-use host, IP literal,
embedded credentials, credential-like query key, token or email pattern.
The browser URL parser differs from Python's, and the review rejects even
globally routed IP literals; no DNS lookups or proof of public access.
The trail retains
intermediate differences, including a return to a prior hash. Report hash change, same hash plus changed compared fields (title,
source, category, locator, body status), same observation, or same hash with
no compared metadata difference (other fields unassessed). Body hashes are
reported metadata, not rehashed bytes; withheld comparison is unknown.
Show exact capture dates/timestamps/observation IDs and explicit version
only if present in the captured arXiv locator. Missing membership remains
unknown even when collection is marked OK; no inferred deletion,
semantic change, materiality or live state.

The fixed **Browse all historical capture changes** link goes to
`/research/changes/` without attaching project/item data. Manually compare
the observation trail against the saved Revisit when… criterion, which is
not evaluated or changed by the review.

Synthetic tests: `node test_change_review.js` and
`node test_change_review_app.js` cover exact old/later references, observed
membership, body and compared metadata transitions, unknown target, selected
older baseline, invalid dates and memberships, withheld body, no state writes
or new fetch, preserved decision pin and cutoff. No private corpus used.

### Copy selected decision handoff (local preview)

The existing evidence receipt JSON is metadata-only and covers all attachments; whole-project Markdown/JSON includes private project content. The new collapsed **Copy selected decision handoff** area under the receipt export allows choosing one to five exact attached Before/After slots (none selected by default), optionally including the saved reader action enum (off by default), then previewing the text and explicitly clicking Copy. Review before copying; clipboard contents may be exposed by the operating system or where you paste them. No sends, new fetches, note serialization, or state/storage changes. Browser clipboard denial leaves the read-only text available for manual copy. Selection or reference changes invalidate the preview or require regeneration.

The handoff reuses the conservative `RadarReceipt` public metadata admission, exact loaded observation/ref match, scope and reported hash policy. Unsupported identity, mismatch, unloaded corpus, missing text or withheld hash stay explicit. Source reference is only the admitted exact captured locator, not actual source access; HN URL still omitted. No titles, project ID, question, raw body, free-text notes/claims/criterion/experiment or private links. Only if an exact **selected** admitted captured observation/body hash/capture date matches the fixed, bundled reviewed matrix can its `captured` fact rows appear, with fact IDs and separate scope/actor/metric/denominator/comparator/conditions/adverse/uncertainty fields. Later post-replay rows are never included; fields lacking captured rows are unknown. The bundled matrix is a repo-controlled reading, not imported user text or a new verification of a paper; this is not an authenticity or semantic support check. Optional direction is a saved unverified user judgment (or imported judgment), not executed or authorized action. The next action is unknown/not included otherwise.

`node test_handoff_app.js` exercises six preregistered fabricated tasks with seven paths (unloaded/mismatch subcases). For exact baseline comparison, set `BASELINE_APP` to `app.js` from commit `6920cea`. Baseline native receipt download requires one control event, or two with optional direction, but exports all attachments and has no equivalent selective finding handoff; manual extraction/reconstruction is not measured. Candidate uses three actual tested selection/preview/copy events for a single slot (five for two slots + direction), with seven exact previews, six simulated successful clipboard calls and one denied manual-copy fallback. Details disclosure and prior explicit evidence loading were not counted; there is no human timing, semantic accuracy, or productivity estimate. No private corpus needed.

### Start next review as local copy

An investigation with an explicitly saved reader decision and pinned evidence can start a clean next review via one confirmed **Start next review as local copy** action. This creates a new uniquely identified, open local draft using the same question (prefixed “Next review · ” only if it fits the existing title limit) and exact pinned item identities, capture cutoffs and Before/After references. The old project, decision, rationale, revisit criterion, notes, claim drafts, conditions and experiment stay in the original; none is adopted in the new draft. The imported flag remains when the old references came from imported data. This is a local copy, not a formal lineage schema or a new source check; the original remains accessible in the project list. Choose any later capture scope explicitly using the existing selector and record a new reader decision yourself. No automatic load, decision change, monitoring, external send or live availability claim.

The copy is shown as active only after the persistent storage write is read back exactly. A denied or silent non-write retains the prior view and creates no confirmed session-only copy. An unconfirmed readback retains the original view, marks storage unavailable, and asks to reload before retrying; it cannot promise the write never reached storage. A prewrite check and exact readback are best-effort cross-tab checks. localStorage has no atomic compare-and-set; they cannot prove that a competing write did not occur between check and write. When an external state is detected it remains authoritative; close other Notebook tabs before reviewing. The entire persisted decoded state must semantically match the normalized view before copying (object key order and whitespace ignored, all fields and array order preserved). Unknown top-level/project fields, duplicate raw decoded keys, duplicate evidence normalization, or default-field insertion refuse the operation and preserve the original raw bytes. The pure helper also rejects duplicate project identities. Repeated activation of the old source control after success does not create another copy. Original records match exactly as decoded records; the standard serialized valid-state fixtures retain the exact original record hashes, while reordered JSON formatting may normalize without changing any value.

`node test_review_copy_app.js` exercises six preregistered fabricated tasks, including changed/unchanged/withheld-or-missing saved-reference setups without loading source text, cancellation, denied/silent write, stale state and repeated old activation. Additional readback-denied/interleaving and frozen `review_copy_adversarial_fixture.json` normalization cases are included (unknown top-level/project field, duplicate evidence/raw decoded keys, default insertion, order/whitespace positive control, duplicate pure-helper project IDs). For exact baseline comparison set `BASELINE_APP` to `app.js` from commit `42172ee`. Across three successful matched scenarios, previous native export/import-as-copy/clear-decision path required three tested control events plus two confirmations, still retaining copied private notes; candidate makes the clean reference-only review with one click plus one confirmation. Native file picker, manual note clearing and human time are not measured; no equivalent native baseline clean-copy artifact or semantic-efficacy claim. No actual corpus needed.

### Mobile investigation navigation and capture-dependency context

On narrow screens the project manager is a native disclosure, closed by default when an investigation is active and open when none exists. Explicit selection or creation moves focus to the selected investigation; background redraws, pending attachment, import and storage events do not force a jump. Desktop remains open. The six predeclared synthetic tasks use width-band and focus/control checks, not an actual device, Safari, VoiceOver or human timing study.

The selective handoff now summarizes repeated captured item roots and observed body fingerprints among the explicitly selected receipts. These are exact local bookkeeping relations within the selected date scope, not evidence of citation, semantic support, independent studies, shared authorship, or replication. The trusted local Receipt.build projection and bundled captured-only matrix are inputs; the browser cannot authenticate original source/receipt preimages. Unknown or inconsistent provenance suppresses curated fact display and keeps the limitation explicit. Counts add no private notes or identifiers. Nothing is copied until the reader explicitly requests it. The 27 fabricated dependency cases and 14 handoff UI paths cover known, reused, unknown, conflicting and malformed nested metadata; no actual corpus or human performance claim.
