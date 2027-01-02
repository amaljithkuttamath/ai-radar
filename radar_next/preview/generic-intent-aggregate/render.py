import hashlib
import html
import json
from pathlib import Path

HERE = Path(__file__).parent
HASH = "1dc129fda2869e4dfc2a382aa1813874129c29e5a137797220038a41ce547ec1"


def read(path=HERE / "aggregate.json"):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != HASH:
        raise ValueError("aggregate digest mismatch")
    return json.loads(raw)


def render(d):
    n, a = d["queries"], d["overall_relevance"]
    rows = "".join(
        f'<tr><th scope="row">Top {k}</th><td>{d["intended_at_cutoff"][k]}/{n}</td><td>{d["direct_queries_at_cutoff"][k]}/{n}</td><td>{d["partial_queries_at_cutoff"][k]}/{n}</td></tr>'
        for k in ("1", "3", "5", "10")
    )
    return f"""<section id="generic-intent" aria-labelledby="generic-intent-title" style="margin:2rem 0;padding:1rem;border:1px solid #b5c6cb;border-radius:8px">
<p><small>DEC 29–30 · GENERIC INTENT QUESTIONS · BLIND EXCERPT REVIEW</small></p>
<h2 id="generic-intent-title">Generic questions expose a discovery gap.</h2>
<p>When the question no longer named the source or its numeric fingerprint, the intended observation came first for <b>{d["intended_at_cutoff"]["1"]}/{n}</b> queries. It appeared in the top ten for {d["intended_at_cutoff"]["10"]}/{n}; the remaining intended observation was rank 15. A separate excerpt-only reviewer found seven queries with directly relevant material in the top three and one without any direct result in the top ten.</p>
<div class="table-scroll" role="region" aria-label="Generic discovery comparison table; scroll horizontally if needed" tabindex="0"><table><caption>Queries with at least one observed hit at each cutoff</caption><thead><tr><th scope="col">Cutoff</th><th scope="col">Intended source</th><th scope="col">Any direct excerpt</th><th scope="col">Any partial excerpt</th></tr></thead><tbody>{rows}</tbody></table></div>
<p><b>{a["direct"]} direct, {a["partial"]} partial, {a["none"]} unrelated, {a["unknown"]} unknown</b> among {d["candidate_pairs"]} retrieved query–excerpt pairs. Seven retrieved intended sources were direct; two other sources were also direct. The intended source at rank 15 was not graded. Direct and partial query counts can overlap. Partial means useful adjacent evidence, not a sufficient answer.</p>
<p><b>HOLD a ranker promotion.</b> Compare generic and source-named query sets prospectively; preserve alternate relevant results and inspect the missing-direct query. The earlier source-named test ranked its intended source first in {d["previous_source_named"]["rank1"]}/{d["previous_source_named"]["queries"]} variants across these families, but the denominator and question intent differ: this is not a paired ranker comparison.</p>
<p><small>{n}/{d["planned_source_slots"]} planned source slots; four missing on Dec 28, no replacement. Matching-day inventories: 412 and 429 captured papers, degraded captures. {d["rank_rows_verified"]:,} stored rank rows verified without rescoring. One context-isolated same-family reviewer judged opaque, shuffled excerpts without titles, source IDs, target crosswalk or rank metadata; text can contain naturally occurring names. {d["truncated_candidate_pairs"]}/{d["candidate_pairs"]} prefixes clipped at 1,200 Unicode characters. Local relevance opinion is not whole-document relevance, corpus precision/recall, held-out quality, human or production performance.</small></p>
<details><summary>Aggregate provenance</summary><p><small>Rank receipt SHA-256: <code>{html.escape(d["rank_receipt_sha256"])}</code><br>Blind grade join SHA-256: <code>{html.escape(d["relevance_receipt_sha256"])}</code><br>Aggregate SHA-256: <code>{HASH}</code></small></p></details>
</section>
"""


if __name__ == "__main__":
    (HERE / "section.html").write_text(render(read()))
