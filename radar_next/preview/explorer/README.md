# Radar Next research explorer

A static, owner-private research workspace across the entire five-snapshot
frozen corpus. Search locally over all captured identities, filter by
as-of snapshot, capture date, exact source feed and evidence type, then
inspect the actual captured body, separately typed related links, and prior
observations of the selected exact item ID. The shortlist is browser-local
only and stores item IDs, not text or account information; it is not synced.

## Reproduce

From the repository root, use the original authorized archives, ordered
or unordered (the generator orders by capture completion):

```sh
python -m radar_next.preview.explorer.export_corpus --archive "$DEC28" --archive "$DEC29" --archive "$DEC30" --archive "$DEC31" --archive "$JAN1" --out radar_next/preview/explorer/corpus.json
node radar_next/preview/explorer/test_search.js
node radar_next/preview/explorer/test_full_corpus.js
```

The complete `corpus.json` is **private/local only, excluded from Git** by
the local .gitignore. The manifest, generator, static files and tiny
synthetic test do not include the full captured text. The browser validates structural references and counts; hashes are captured references, not recomputed digest verification. Signal metadata is excluded, so popularity/download statistics may be absent even when present in raw archives. Use short names/keywords plus date dropdowns and prior captures; not natural-language question answering. The full-corpus test
requires the privately generated export. Copy `index.html`, `style.css`,
`app.js`, `search.js` and the exact private `corpus.json` into the
owner-private Site's `dist/explorer/`; do not publish that corpus or include
it in a public repository. Link `/explorer/?q=Selection%20Regret` for a
prefilled search, or `/explorer/?id=arxiv%3A2612.47147` to focus an exact
captured identity. Url parameters are used as a bounded search input, not HTML.

## Scope and integrity

2,444 unique observations/memberships across five partial captures,
1,979 exact identities, 1,974 deduplicated exported bodies; one unsafe link
omitted, zero sensitive-pattern bodies withheld. Full export 4,439,100 bytes.
See `corpus_manifest.json` for exact file/canonical hashes, counts and
snapshot provenance. The exporter excludes arbitrary raw JSON, signal
metadata, nonallowlisted linked fields and unsafe URL schemes/credentials.
The public-source text is rendered with textContent only; source links
are clicked explicitly by the reader, never fetched automatically. Bodies
with detected contact/credential patterns would be withheld rather than
edited into a fake exact receipt.

The local search requires all normalized terms across title, canonical ID,
captured text and source fields, with exact identity and phrase preference.
The result label distinguishes exact canonical ID (literal input only), matching aliases (ambiguous when shared by multiple eligible IDs), exact phrase, and separate term
matches (not necessarily the same named entity). Sorting by lexical
relevance and observation time is not popularity ranking. Source links
are captured historical references, not live availability checks; exact
item IDs do not establish semantic equivalence of distinct entities. Punctuation-only queries are invalid, not browse mode. Scope source options, reported issues and the visible shortlist counter to the chosen cutoff; saved IDs remain local so later selections reappear when advancing the date.
Semantic support, global novelty and external coverage remain unassessed.
All observations are historical metadata, not synthesized answers.

## Dogfood receipts

- Empty query: all 1,979 identities searchable, 2,444 memberships, four
  filters and paginated 20-row result list.
- `GLM-5.4`: three results, matching HF model alias first; one actual
  phrase match in a paper and one incidental all-term match, explicitly
  differentiated. No conflation.
- `Selection Regret` with capture/as-of Dec 30: two results, exact
  paper first, one prior observation and 572 eligible identities; full
  Jan 1 cutoff shows two prior observations of that exact item.
- Import AI source filter: zero captured matches with five dated reported
  failure records; explicitly not world-state absence.
- Browser desktop (1363 CSS px): tested keyboard Enter search, local
  shortlist add/filter/remove, date cutoff, failed source, URL query prefill,
  exact ID deep-link to PixelWorld with both captured project/code links.
  At 320px iframe, search and keyboard selection worked, inspector focused
  at its heading, 305px client/scroll width after scrollbar (no horizontal
  overflow). Native mobile browser, screen reader, real reader speed and
  preferences not measured.

## Experimental ranked lexical leads

Keyword lookup remains the default. The reader may opt into a separate
BM25-like lexical ranking module, loaded on demand, over the same private
captured index. It can surface evidence leads for a longer query, but is
not a question-answering engine, semantic similarity proof, or verified
temporal interpretation. Explicit date/source/evidence-type controls define
the scope; the ranked mode's prior-history list obeys all those selected
controls, whereas the keyword mode shows the exact item's previous
versions through the selected as-of cutoff (visibly labeled). Clear
additional filters to access other eligible captures. Empty and date-only
ranked requests ask for topic terms. The cutoff is an analytical filter,
not a replacement for owner-private access control.

Frozen open-development results distinguish identity matches from exact
observation rankings and the extra historical versions accessible through
a chosen identity. Independent red-team suites found failures with
descriptive paraphrases. Do not treat history-expanded recall as ranked
observation recall or evidence of semantic answer quality. Exact keyword
lookup remains available. No promotion to the production pipeline.

For an owner-private preview also copy ranked_search.js and
ranked_search_v2.js alongside the existing search/app assets.

## Begin an investigation from several captured items

Independent result-row checkboxes select 2–5 exact identities across result
pages and searches. Selection is transient, not the saved shortlist. The
visible batch toolbar shows the effective UTC cutoff: selected as-of date or
an earlier exact capture-date filter. Changing that effective cutoff clears
the selection. The handoff uses only repeated encoded exact item IDs and the
explicit cutoff date; current source/type/exact-date filters, search text,
captured bodies and user notes are not transferred. Notebook can inspect
all eligible captures through that cutoff after the reader explicitly chooses
or creates a project and presses Attach selected.

    node radar_next/preview/explorer/test_batch_explorer.js

The test uses an invented seven-item index and actual application event
handlers in a synthetic DOM: bound checkboxes, remove/clear, search persistence,
cutoff-change reset, and URL fields. No network or private corpus access.

### Optional engineering starter searches
Four explicitly clicked presets fill the existing query field and switch to
the **experimental ranked lexical leads** mode:
- Evaluation & reliability: `evaluation benchmark reliability verification`
- Inference & memory: `inference latency cache memory`
- Retrieval: `retrieval ranking grounding citations`
- Agent runtime: `agent orchestration tool trace interruption`

These are literal editable search seeds, not semantic categories, research
quality/popularity ranks or inferred preferences. Presets do not change
as-of/capture date, source, type or shortlist filters. The status line shows
actual query, mode, scope and partial capture count; shown ranked-result
indexed terms are returned by the same ranker, not a support assessment.
Missing items remain unknown. Manual query or mode changes deactivate the
preset. Existing URL query/ranked routing works without selecting a preset.

**Clear query** returns to browse mode at the current filters.
**Reset filters · browse all** clears the query and filters, selects the
latest available frozen cutoff and returns to unbounded exact browse, while
retaining saved shortlist entries (the shortlist-only filter is unchecked).
The existing batch selection fence still clears selected IDs if the capture
cutoff changes. There is no new stored query/lens/user data, no extra fetch,
no automatic semantic interpretation, and no item limit in browse. The
owner-private manifest currently reports 1,979 captured identities.

`node test_lenses_app.js` uses 1,979 manufactured identities (not the private
corpus) and actual lexical engines to verify the four preset clicks, preserved
filters, scope/degradation text, real indexed query terms, shortlist behavior,
manual clear and full reset, URL opt-in path, existing storage key only and
one initial synthetic corpus request. This is offline synthetic UI behavior,
not actual browser performance, source coverage or retrieval-quality evidence.

### Explicit interrupted-search checkpoint

Explorer offers a single browser-local checkpoint. Click **Save current search** to store the selected query, search method, exact cutoff identity/date/completion, capture-date/source/type/shortlist filters, referenced export SHA, search-contract revision and result page. Save again replaces that single checkpoint. **Resume saved search** explicitly restores it after validating the current capture export reference, search-contract revision, exact snapshot and filters. Export SHA is a referenced local identifier, not recomputed integrity or authenticity proof. Maintain `SEARCH_CONTRACT` when search semantics change. No saved query is applied automatically or placed in a URL. The current shortlist membership is used; unavailable saved page falls back to the first page with notice. Evidence selection, batch selections, source text, result contents, notes, and Notebook data are not saved or exported by this feature. The browser-local query is not encrypted; other scripts on the same site origin can access local storage, so avoid saving sensitive queries. **Forget saved search** removes only that checkpoint, not shortlist data or existing URL history, and leaves the current search untouched. Storage availability may be stale across active tabs until reload; resume reads current local storage, and no autosave can recreate a forgotten checkpoint.

Six fabricated matched interrupted-search tasks were preregistered in `resume_fixture.json` before implementation. `node test_resume_app.js` exercises real Explorer handlers against a synthetic 40-item capture; optionally set `BASELINE_APP` to the exact prior `app.js` file from commit `ec30f74` for the exact baseline replay. Six restored query/filter/mode/page/result states match. In the exact baseline run, manual reconstruction needed 20 control events; resume needed 6 plus 6 initial save events (one simple case has no net event saving). These are deterministic observed synthetic event counts, not a human timing, relevance, real-corpus or production evaluation. The private captured corpus is not needed for this test.

### Local captured text availability

The inline availability phrase describes the **exact observation's locally exported `raw_summary` text**, not an abstract, full paper, claim-specific evidence excerpt, current source access or semantic support. Source kind and historical URL are separate. Both lookup and ranked search gate source text before indexing: only `captured` with an own readable string data property can be tokenized or previewed. `empty`, `withheld`, unknown status and blank captured text never contribute body terms; a captured status with missing/inherited/accessor/nonstring body reference fails the index rather than pretending text is available. Result/Inspector phrases distinguish these states; selecting an earlier cutoff does not report later-version availability. No new source fetch or storage. Search-contract revision bumped because body-index semantics changed; old incompatible checkpoints refuse explicit resume instead of silently changing their saved result context. This is narrow text handling, not a full corpus schema or authenticity audit.

`node test_availability_app.js` uses the frozen synthetic `source_availability_fixture.json`; optionally set `BASELINE_DIR` to exact baseline `search.js`, `ranked_search.js`, `ranked_search_v2.js`, `batch.js`, `app.js` from commit `91e1a9e` to reproduce comparison. Twenty valid Explorer row paths (10 cases × 2 modes) show explicit correct availability phrases in the candidate, versus zero matching explicit phrases at baseline; two malformed missing-text paths fail closed in both and now show explicit unknown. Baseline lookup on a contradictory withheld body key displayed and matched a fabricated sentinel; candidate does neither. The fixture's measured protocol attempted 20 additional target-inspector selection events before versus 0 for explicit row classification after; legacy previews and Inspector already convey some availability, so this is not human time or demonstrated user speed. A12 verifies the unchanged Notebook absent/mismatched reference boundary, not a Notebook UI change. No actual corpus or live coverage claim.
