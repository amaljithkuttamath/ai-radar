# Dec30 evidence receipt map

Standalone static preview, built from public repository snapshots at exact
base 18aa7124c08b969a6b4c756b923a17c8d4363e9e. This is not an evidence discovery,
semantic graph, citation network, truth, causal, or replication graph. It
literally maps existing public diagnostic records. No current corpus access,
new evidence collection, model calls, inference, workflow, build deploy or
external asset requests. Source links are the unchanged captured unversioned
URLs, not live-version or availability checks. No body/raw record re-read.

Open index.html or serve the checkout as ordinary static files. Native
disclosure, anchor links, desktop side-by-side / stacked mobile layout; no
JavaScript. The actual author wording pair is visible with two separately
labeled verdicts, and both source excerpts/recorded receipt digests available
on disclosure. A minimum excerpt ID on a negative/insufficient decision
identifies the decisive flaw or gap, not proof of every other clause. Gold
labels are the original author-created diagnostic, not human gold. Reviewer
identity is unauthenticated same-family context-separated; labels do not
establish correctness outside the supplied excerpts.

Graph JSON is 54 nodes (6 source receipts, 12 exact excerpt receipts, 12
authored claims, 12 declared reviewer verdicts, 12 gold-label records) and 142
typed edges, each bound to a named input artifact/record. Edge semantics are
limited to source supplied membership, exact span reference, authored wording
pair, reported label, and recorded reviewer/gold minimum/contradiction/context
references. No inferred relations. All 4 input file digests are pinned;
generator reconstructs excerpt text SHA, span ID and codepoint length, checks
pair/source consistency, receipt links and aggregate counts; body hashes
and raw record hashes are preserved as recorded, not independently rehashed
here. Historical figures: 6 entailed, 4 contradicted, 2 insufficient; 12/12
match and 6/6 pairs as in the existing open-development diagnostic. This is
not held-out or production evidence.

From this directory:

    PYTHONDONTWRITEBYTECODE=1 python generate.py
    PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_generate.py

7 offline tests check node/edge counts and semantics, source/hash binding,
span mutation and foreign references, bad pair/link refusal, exact declared
labels, safe HTML escaping and fragment/file links, and reproducible output.
Responsive styling is source-checked, not measured human readability or
browser/mobile QA. No production workflow or existing preview navigation changed.
