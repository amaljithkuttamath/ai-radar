import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).parent
HASH = "962e01cb8525ca8b732dd0344025b410ae8539f1d395011051f505458ed69d7e"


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

    def both(label, g, k, n="n"):
        return row(label, *[f"{a[g][k]}/{a[g][n]}" for a in (b, s)])

    rows = [
        both("Strict local verdict + exact minimal span set", "all", "strict_joint"),
        both("Local reference matches intended target", "all", "reference_target"),
        both("Reader matches intended target", "all", "reader_target"),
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
    p = x["target_pairs"]["queries"]
    f = x["target_pairs"]["families"]
    return f"""<section id="captured-day-semantic" aria-labelledby="captured-day-semantic-title" style="margin:2rem 0;padding:1rem;border:1px solid #b5c6cb;border-radius:8px">
<p><small>DEC 29–30 · FULL MATCHING-DAY CAPTURE · SEMANTIC DIAGNOSTIC</small></p>
<h2 id="captured-day-semantic-title">Local agreement unchanged; one intended-target regression</h2>
<p>Broadened to 412 and 429 captured papers on the two matching days, both readers matched their separate packet-local references on all 24 verdicts and exact minimal span sets (including empty abstentions). Sentence-aware selected characters fell <b>{delta:.2f}%</b>, but target agreement did not improve on every query.</p>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;text-align:left"><thead><tr><th scope="col">Observed diagnostic</th><th scope="col">Baseline</th><th scope="col">Sentence-aware</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<p><small>Local joint compares verdict and exact minimal proof/empty abstention with a separately authored packet reference. Intended target is the earlier source-relative authored label, not truth. E/C denotes intended entailed or contradicted, excluding insufficient claims.</small></p>
<p><b>Paired strict local:</b> 24 query ties and eight family ties. Intended target + local joint: {p["win"]} gains / {p["loss"]} loss / {p["tie"]} ties ({f["win"]} family gains, {f["loss"]} loss, {f["tie"]} ties). Earlier eight-document replay improved from 22/24 to 24/24 without a loss. Broader matching-day replay moves 22/24 to 23/24, exposing one regression.</p>
<p><b>Failure is not local misjudgment:</b> one intended-entailed claim became locally insufficient; both the reader and local reference correctly matched on empty abstention. One selected document occurrence was unavailable, not evidence. All eight intended-insufficient claims remain correctly empty-abstained locally. The local proof-eligible denominator rose from 14 to 15, not 16.</p>
<details><summary>Ambiguity sensitivity</summary><p>Two alternate adjudications in baseline, none in sentence-aware. Neither altered strict joint scores. Both arms remain 24/24 under label-only or explicit proof alternate sensitivity.</p></details>
<p><small>24/36 planned variants, 12 missing on Dec 28 (no replacement); eight reused correlated source families, source-name lexical cues, target rank first within matching captured day, not generic or external retrieval recall. Separate context-isolated same-family readers and references; not human gold, true held-out, production, general superiority, equal cost or token savings.</small></p>
<details><summary>Aggregate receipt provenance</summary><p><small>Matching-day semantic grade SHA-256: <code>{e(x["semantic_sha256"])}</code><br>Matching-day boundary grade SHA-256: <code>{e(x["boundary_sha256"])}</code><br>Earlier eight-document semantic grade SHA-256: <code>{e(x["earlier_semantic_sha256"])}</code><br>Public aggregate SHA-256: <code>{HASH}</code></small></p></details>
</section>
"""


if __name__ == "__main__":
    (ROOT / "section.html").write_text(render(read()))
