"""Portable aggregate-only reserved semantic replay section."""

import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).parent
HASH = "89dd1e6bcdfecb4ee23257030a0622cbd0f58fc705bc914a5ae5426c5dd99372"


def read(path=ROOT / "aggregate.json"):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != HASH:
        raise ValueError("aggregate digest mismatch")
    return json.loads(raw)


def e(x):
    return html.escape(str(x), quote=True)


def render(x):
    b, s = (x["arms"][k] for k in ("X", "Y"))

    def row(label, left, right):
        return f"<tr><th scope='row'>{e(label)}</th><td>{e(left)}</td><td>{e(right)}</td></tr>"

    def ratio(a, g, k, n="n"):
        return f"{a[g][k]}/{a[g][n]}"

    def both(label, g, k, n="n"):
        return row(label, ratio(b, g, k, n), ratio(s, g, k, n))

    rows = [
        both("Strict local label + exact minimal spans", "all", "strict_joint"),
        both("Local reference matches intended target (descriptive)", "all", "reference_target"),
        both("Reader matches intended target (descriptive)", "all", "reader_target"),
        both("Intended E/C target + strict local joint", "proof_eligible", "target_joint"),
        both(
            "Intended insufficient: strict local empty abstention",
            "scope_only",
            "local_empty_abstention_joint",
        ),
        both("Local proof-eligible exact joint", "all", "local_proof_joint", "local_proof_n"),
        row("Actual selected characters", f"{b['all']['chars']:,}", f"{s['all']['chars']:,}"),
    ]
    delta = (1 - s["all"]["chars"] / b["all"]["chars"]) * 100
    return f"""<section id="crossdate-reserved-semantic" aria-labelledby="crossdate-reserved-semantic-title" style="margin:2rem 0;padding:1rem;border:1px solid #b5c6cb;border-radius:8px">
<p><small>DEC 28–30 · RETROSPECTIVE RESERVED REPLAY · SEMANTIC DIAGNOSTIC</small></p>
<h2 id="crossdate-reserved-semantic-title">Same local agreement, two more intended-target matches</h2>
<p>Both readers matched their separate packet-local references on {ratio(b, "all", "strict_joint")} strict verdicts and exact minimal span sets. Sentence-aware packets used <b>{delta:.2f}% fewer selected characters</b> and resolved two locally insufficient baseline packets whose source-relative intended labels were proof-eligible.</p>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;text-align:left"><thead><tr><th scope="col">Observed diagnostic</th><th scope="col">Baseline</th><th scope="col">Sentence-aware</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<p><small>Strict local agreement compares a reader's verdict and exact minimal span set against its separately authored packet reference; intended target means an earlier source-relative authored label, not truth. E/C is intended entailed or contradicted, excluding insufficient claims.</small></p>
<p><b>Paired results:</b> 24 strict local ties across eight family ties; two intended-target joint gains, zero losses, 22 ties (two family gains, six ties). Two baseline abstentions were locally justified by clipped scope or provenance. All eight intended-insufficient queries remained correctly abstained locally despite one partial-to-missing boundary regression and another missing in both arms. {s["all"]["unavailable"]} selected document occurrences had no excerpt and were unavailable as evidence; zero out-of-packet citations.</p>
<details><summary>Ambiguity sensitivity, separate from strict proof</summary><p>{b["all"]["explicit_alternate"]} baseline and {s["all"]["explicit_alternate"]} sentence-aware explicit alternate adjudications were recorded; none was needed to improve strict joint agreement. Strict, label-only alternate and explicit alternate-proof sensitivity all remain 24/24 in both packets.</p></details>
<p><small>The reservation selected {x["selected_families"]}/{x["planned_families"]} planned source families, {x["completed_queries"]}/{x["planned_queries"]} variants; Dec 28 left {x["missing_queries"]} missing without replacement. Excluded {x["excluded_prior_ids"]} enumerated previous IDs; overlap beyond that list is unknown. Three correlated variants per source family; different context-isolated same-family readers and references. Not human gold, a true held-out study, generalization or superiority, equal cost, token savings or promotion evidence.</small></p>
<details><summary>Aggregate receipt provenance</summary><p><small>Semantic grade SHA-256: <code>{e(x["semantic_sha256"])}</code><br>Boundary grade SHA-256: <code>{e(x["boundary_sha256"])}</code><br>Roster SHA-256: <code>{e(x["roster_sha256"])}</code><br>Public aggregate SHA-256: <code>{HASH}</code></small></p></details>
</section>
"""


if __name__ == "__main__":
    (ROOT / "section.html").write_text(render(read()))
