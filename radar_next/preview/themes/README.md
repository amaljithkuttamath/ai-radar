# Research theme map

A selected-community lexical graph, not a semantic map, citation network,
quality score or new-research detector. Default components use the frozen
cleaned sparse TF–IDF cosine mutual-nearest-neighbor graph at .25; no more
than 29 default-member nodes are ever rendered. Node sizes are equal and
layout positions are for readable navigation, not evidence strength or
ranking. Evidence remains in the full Explorer.

Search source, captured title terms, member titles/IDs, or cluster size.
Selected community displays source mix and document-type warnings,
a numbered link graph and matching accessible member list. All nodes
and title links navigate to the exact captured ID via Explorer's id URL
parameter. The display threshold changes only edges inside the fixed
default membership; lower-threshold edges are dashed and exploratory.
The global sweep table reveals that lowering the threshold to .15 forms
a 1,194-member component, not necessarily a more meaningful one. The
selected view never draws it.

## Generate private data, integrate static files

    python -m radar_next.preview.themes.title_map --graph "$COMPACT_GRAPH" --catalog "$PRIVATE_EXPLORER_EXPORT" --out radar_next/preview/themes/title_map.json
    cp "$COMPACT_GRAPH" radar_next/preview/themes/theme_graph.json
    node radar_next/preview/themes/test_themes.js
    node radar_next/preview/themes/test_full_graph.js # optional local private replay

Both generated JSON inputs are private/local only and explicitly ignored
from Git. The title-map generator verifies both canonical input digests,
matching snapshot windows, exact observation IDs, source, item ID and membership.
It exports only the exact captured title, source kind, date, observation
ID for each graph/admitted or excluded identity, never source bodies.
This proves a deterministic join, not authenticated source truth.

For owner-private Site deployment only, copy index.html, style.css,
themes.js, app.js, theme_graph.json, and title_map.json into dist/themes/
alongside the owner's existing dist/explorer/. No external resource fetches
are made on load. All title and text values render through textContent;
navigation links are relative fixed route plus encoded exact ID.
The public code, generator, compact synthetic test, manifest and optional
private replay test are separate from both generated data files.

## Current exact data

1,979 identities including 1,937 admitted nodes, 403 connected at default
threshold, 1,534 admitted isolates, 42 excluded. 131 default components.
All five collection snapshots partial; external coverage unassessed.
All 1,979 title joins verified against exact Explorer observation IDs.
Largest selected community: 29 nodes, 38 links at .25; 46 within-component
exploratory links at .15, still 29 nodes. Source filters and queries GGUF/GLM
retrieve the expected captured model community.

Actual Node integration test and deterministic layouts pass for every
default component. Browser desktop/mobile check was not completed here:
preview authorization was denied for a command including private Explorer
corpus data; no retry, preview or deployment was performed.
Verify the selected component and actual exact-ID link in the
owner-private integrated workspace. No human reader preference/time measured.
