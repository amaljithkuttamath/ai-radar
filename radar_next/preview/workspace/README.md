# Research workspace prototype

The reader's primary task is seeing what's new each day, with archived
research tools available below the briefing. Assemble this private static
workspace from the reviewed dated preview, frozen archive generator outputs
and separated view sources. No login/access enforcement is implemented in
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

### Start-here orientation (static navigation candidate)
The cutoff and degraded collection warning precede the search and actions:
latest archive Jan 1, 2027 at 18:40 UTC (minute precision), five degraded
collections, Import AI failed in each, 2,444 observations, 1,979 captured
identities, external coverage unassessed. January 2 later source readings
are not a new collection. Public capture manifest is the count/date/status
source, not the private corpus.

The visible Start here links cover full Explorer, Notebook, methods,
experiments and reader diagnostic. Full search remains the primary task,
both lexical and experimental ranked modes. No identity cap is introduced;
the matrix compares 2–5 attached items at once, not the inventory.
Discover keeps the complete inventory, lexical graph and wider historical
brief separate. Additional worked examples and experiments use native
disclosures; all existing destinations remain. The actual generated methods
guide stays open and unmodified so its same-page fragment still works.

Static task-path comparison vs f734c1e:
- Full inventory, new investigation, and execution lab already had direct
  navigation links; the Start here strip adds explicit purpose labels.
- Method choices previously existed lower in Build, without a same-page
  entry link. Now a visible fragment links directly to the still-rendered guide.
- Reader diagnostic previously had its entry link below the entire method
  section. Now a direct route is also in Start here.
- Five additional investigation-example routes and two additional experiment
  routes use one named disclosure before selecting their links. This
  deliberately trades one optional disclosure for a shorter initial scan.
- All 32 original distinct link/form destinations persist; only the new
  same-page method fragment adds a destination. The local source for the manual
  January 1 deployed replay is absent; the route is retained, not verified live.

`python test_start.py` checks the capture manifest, static link/alias and
fragment targets, and a synthetic navigation-task set including visibility
under native disclosures. `python methods.py --check` and
`python test_methods.py` retain the generated method-section contract.
These are static source/DOM-structure checks, not browser QA, actual click
counts, task timing, accessibility certification or a human taste study.

## Daily-first source preview

The homepage leads with the explicitly dated, selective Jan 2 public-source preview (checked approximately 10:18 UTC) rather than the tools. It is separate from the last archived Jan 1 18:40 UTC cutoff; Jan 2 ordinary capture was pending at the check. Four supplied verified source-specific updates and their limits are frozen in `daily_source_preview.json`; no extra source access or launch claims are implied. The lower Jan 1 archive context is the independently supplied historical aggregate, not a current scan count: first captured is not newly published/launch, fingerprint equality/change is not semantic equality/change, and all collections are degraded. The Jan 1 private briefing remains a link; its contents are not included in this public-source package. Explorer, Notebook, coverage, archive and experiment routes are preserved below the daily results.

`python daily_source_preview.py` regenerates only the marked homepage section and the short unsent plaintext/HTML email and subject from the same reviewed manifest. `--check` verifies exact deterministic render. The email includes the same ordered claims, limits, sources and dated scope; the previous private briefing link remains on the website (no guessed private absolute email URL). No delivery, network access or actual browser test is performed. Source content is reviewed and pinned; to use a future source preview, verify and replace the dated manifest and explicitly update its pin, source list, and dependent scope tests. This is a fixed Jan 2 source-check preview, not automatic daily ingestion or a new archive.

`python -m unittest test_daily_source_preview.py test_start.py test_methods.py` verifies the dated content/source/qualifier parity, first main hierarchy, prior exact route inventory and preserved methods marker. The prior public static baseline is recorded in `daily_prior_hierarchy.json`; no live site/human speed or accuracy inference is made. The new four-item preview appears before the archive navigation and all prior research tools. No raw corpus/archive content or private credentials are used.
