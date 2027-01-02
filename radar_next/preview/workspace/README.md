# Research workspace prototype

The reader's primary task is research, not opening a daily email. Assemble
this private static workspace from the frozen archive generator outputs and
the separated view sources. No login/access enforcement is implemented in
this HTML; use a verified owner-private hosting layer. Do not serve the
generated corpus or title/graph payload in a public preview. Keep them out
of the public repository (ignored by the source directories).

- root: workspace/index.html and workspace.css; search form directs to
  explorer with bounded query parameter. Short-name lexical lookup, not QA.
- explorer/: source files + private corpus.json from the manifest-pinned
  export. Captured versions, source/date/as-of filters, optional local shortlist.
- themes/: source files + private title_map.json and theme_graph.json.
  Lexical navigation only; all isolated/non-vector identities remain in Explorer.
- wide/: reviewed Dec30-wide HTML/JSON/markdown and dated full-text supplement.
  18 selected source identities do not constitute full external coverage.
- experiments/: index.html, app.js, results.json (copy from
  evals/execution_lab/selection_regret_results.json). Illustrative measured
  open-development comparison, not a new independent/held-out sample.
- questions/, trends/, relations/, claim-lab/, source-audit/, and three dated
  replay routes remain separate. Prior Jan1 manual preview goes at
  replays/2027-01-01/. Source audit supplements explicitly postdate the
  relevant frozen corpus. No production email or public publication.

The real-site owner-private deployment succeeded Jan 2. Component checks included
keyword search and all as-of scope combinations, synthetic and full graph
layout checks, independent negative-retrieval diagnostics, and source audit.
The integrated full-data page was not browser-previewed locally after the
private-corpus preview approval denial. Do not represent static or Node checks
as browser QA. The theme map is not a verified semantic/citation graph.

### Inline method-choice guide
The Build section contains six curated engineering decisions: evaluator
selection regret, lexical-first cross-reference retrieval, budget-matched
agent memory, cache-affinity scheduling, durable call/status recovery, and
multi-loop unlearning. They are drawn from already collected selected public
source receipt files and later source-reading records (Cast is capture-only;
LoopNPO later comparison is abstract-only). No new source fetch or private
raw corpus is necessary. The proposed baselines and experiments are not
executed or ranked across unlike metrics. This is a curated methodological
guide, not a source-verification service or automatic recommendation.

`python radar_next/preview/workspace/methods.py --check` validates pinned public
input hashes, exact identity/span provenance, source-anchor phrases, later
source status and deterministic section/data rendering. To deliberately
revise the guide after checking changed input evidence, update the pinned
digests and curated rows and run without `--check`. The generated
`methods.json` holds selected receipt metadata only, not raw source bodies.
