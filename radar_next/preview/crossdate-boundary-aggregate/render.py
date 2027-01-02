"""Portable aggregate-only boundary section."""

import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).parent
HASH = "2b6302896ae94e75cc64789d1800aa185981507eb51574d09f6e3470723f9ae6"


def read(path=ROOT / "aggregate.json"):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != HASH:
        raise ValueError("aggregate digest mismatch")
    return json.loads(raw)


def e(x):
    return html.escape(str(x), quote=True)


def render(x):
    groups = x["groups"]

    def outcome(g, m):
        d = g["methods"][m]
        return "/".join(str(d[k]) for k in ("complete", "partial", "missing"))

    def wlt(g):
        return "/".join(str(g["ordinal"][k]) for k in ("wins", "losses", "ties"))

    def row(label, key):
        g = groups[key]
        return f"<tr><th scope='row'>{e(label)} (n={g['n']})</th><td>{outcome(g, 'baseline_exact')}</td><td>{outcome(g, 'sentence_matched')}</td><td>{wlt(g)}</td></tr>"

    b = groups["all"]["methods"]["baseline_exact"]["chars"]
    s = groups["all"]["methods"]["sentence_matched"]["chars"]
    return f"""<section id="crossdate-reserved-boundary" aria-labelledby="crossdate-reserved-boundary-title" style="margin:2rem 0;padding:1rem;border:1px solid #b5c6cb;border-radius:8px">
<p><small>DEC 28–30 · RETROSPECTIVE RESERVED REPLAY · BOUNDARY DIAGNOSTIC</small></p>
<h2 id="crossdate-reserved-boundary-title">More complete boundaries, with one regression</h2>
<p>New source-relative queries used {x["selected_families"]}/{x["planned_families"]} planned source families and {x["completed_queries"]}/{x["planned_queries"]} planned variants. Dec 28 had zero eligible papers, leaving {x["absent_queries"]} variants missing; no replacements. The reservation excluded {x["prior_excluded_ids"]} enumerated previous item identities; overlap outside that enumeration is unknown.</p>
<p>Within the eight-document pool, the intended source ranked first and in the top three for all {x["rank1"]}/{x["completed_queries"]} queries. This is not corpus retrieval recall.</p>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;text-align:left"><thead><tr><th scope="col">Query group</th><th scope="col">Baseline<br>complete / partial / missing</th><th scope="col">Sentence-aware<br>complete / partial / missing</th><th scope="col">Paired ordinal<br>win / loss / tie</th></tr></thead><tbody>{row("All", "all")}{row("Intended E/C proof-eligible", "proof_eligible")}{row("Intended insufficient: scope-only", "scope_only")}</tbody></table></div>
<p><b>Actual selected characters:</b> {b:,} → {s:,} (−{(1 - s / b) * 100:.2f}%). The source ranking was fixed and each selected document stayed within its query-specific baseline cap. {x["unavailable_sentence_docs"]} selected document occurrences supplied no complete sentence excerpt and were explicitly unavailable, not evidence.</p>
<p><b>Negative outcome:</b> one insufficient scope-only query regressed from partial to missing target boundary. Another was missing in both arms. The intended E/C group had no boundary regression; its complete spans do not establish semantic entailment. Scope-only anchors are not positive evidence of an insufficient claim.</p>
<p><small>Exact target-offset coverage only, not semantic verification, truth, general retrieval recall, equal cost or token savings. The 24 queries are correlated within eight families spanning two available dates; prior overlap outside the enumerated IDs is unknown. Not a true held-out, human, provider, universal or production result; no promotion conclusion.</small></p>
<details><summary>Aggregate receipt provenance</summary><p><small>Boundary grade SHA-256: <code>{e(x["grade_sha256"])}</code><br>Roster SHA-256: <code>{e(x["roster_sha256"])}</code><br>Public aggregate SHA-256: <code>{HASH}</code></small></p></details>
</section>
"""


if __name__ == "__main__":
    (ROOT / "section.html").write_text(render(read()))
