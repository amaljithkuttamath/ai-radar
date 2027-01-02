import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).parent
HASH = "a5e82684f880b73d39c96ecafdcee0ac343c79cab782876c7bb4805cd7cd097a"


def read(path=ROOT / "aggregate.json"):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != HASH:
        raise ValueError("aggregate digest mismatch")
    return json.loads(raw)


def e(x):
    return html.escape(str(x), quote=True)


def render(x):
    g = x["groups"]

    def row(label, key):
        a = g[key]
        b = a["methods"]["baseline_exact"]
        s = a["methods"]["sentence_matched"]
        pair = a["ordinal"]
        vals = [
            f"{b['complete']}/{b['partial']}/{b['missing']}",
            f"{s['complete']}/{s['partial']}/{s['missing']}",
            f"{pair['wins']}/{pair['losses']}/{pair['ties']}",
            f"{s['small_complete']}/{a['n']}",
        ]
        return (
            f"<tr><th scope='row'>{e(label)} (n={a['n']})</th>"
            + "".join(f"<td>{e(v)}</td>" for v in vals)
            + "</tr>"
        )

    b = x["selected_characters"]["baseline_exact"]
    s = x["selected_characters"]["sentence_matched"]
    return f"""<section id="captured-day-boundary" aria-labelledby="captured-day-boundary-title" style="margin:2rem 0;padding:1rem;border:1px solid #b5c6cb;border-radius:8px">
<p><small>DEC 29–30 · FULL MATCHING-DAY CAPTURE · RETROSPECTIVE BOUNDARY DIAGNOSTIC</small></p>
<h2 id="captured-day-boundary-title">Broader captured inventory, one additional proof-boundary loss</h2>
<p>Same 24 reserved queries, broadened from eight selected documents to all captured paper metadata for their matching day: {x["candidate_counts"]["2026-12-29"]} papers on Dec 29 and {x["candidate_counts"]["2026-12-30"]} on Dec 30. Dec 28 had zero papers and {x["missing_queries"]} of {x["planned_queries"]} planned variants remain absent without replacement.</p>
<p>Intended targets still rank first and in the top three for {g["all"]["rank1"]}/{x["completed_queries"]} queries. Queries name source entities and have strong lexical cues; this is not generic search or external corpus recall.</p>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;text-align:left"><thead><tr><th scope="col">Group</th><th scope="col">Baseline<br>complete / partial / zero overlap</th><th scope="col">Sentence-aware<br>complete / partial / zero overlap</th><th scope="col">Paired ordinal<br>win / loss / tie</th><th scope="col">Earlier eight-doc sentence complete</th></tr></thead><tbody>{row("All", "all")}{row("Intended E/C proof-eligible", "proof_eligible")}{row("Intended insufficient scope-only", "scope_only")}</tbody></table></div>
<p><b>Regression:</b> one proof-eligible query went from partial to zero overlap; complete proof boundaries fell from 16/16 in the eight-document replay to 15/16 in the broader sentence-aware replay. One insufficient scope-only query also went partial → zero; one had zero overlap in both arms. All intended targets were selected; missing boundary coverage is not missing document retrieval.</p>
<p><b>Actual selected characters:</b> {b:,} → {s:,} (−{(1 - s / b) * 100:.1f}%). Every document stayed within its baseline query-specific cap, with {x["per_document_budget"]["unavailable"]} selected document occurrence supplying no complete excerpt. Unavailable content is not evidence.</p>
<p><small>Independent checks verified exact captured membership, cutoff, stored rank ordering and selected offsets/hashes; BM25 was not independently rescored on all bodies. Boundary overlap is not semantic support. Semantic grading of this broader replay is pending. Eight correlated target families, retrospective reserved, no true held-out, generalization, corpus recall, token savings or equal-cost/promotion claim.</small></p>
<details><summary>Aggregate receipt provenance</summary><p><small>Matching-day grade SHA-256: <code>{e(x["full_sha256"])}</code><br>Earlier eight-doc grade SHA-256: <code>{e(x["small_sha256"])}</code><br>Public aggregate SHA-256: <code>{HASH}</code></small></p></details>
</section>
"""


if __name__ == "__main__":
    (ROOT / "section.html").write_text(render(read()))
