"""Portable aggregate-only centered semantic diagnostic HTML."""

import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).parent
HASH = "b631324499f9bbd580e52cffae948eb5f1e8ce2ab0eafdfedebe5d6714d97ab7"


def read(path=ROOT / "aggregate.json"):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != HASH:
        raise ValueError("aggregate hash mismatch")
    return json.loads(raw)


def e(x):
    return html.escape(str(x), quote=True)


def render(x):
    b, c = (x["arms"][k] for k in ("baseline", "centered"))

    def ratio(a, k, n="n"):
        return f"{a[k]}/{a[n]}"

    def tr(label, left, right):
        return f"<tr><th scope='row'>{e(label)}</th><td>{e(left)}</td><td>{e(right)}</td></tr>"

    rows = [
        tr("Strict local label + exact minimal proof", ratio(b, "strict_joint"), ratio(c, "strict_joint")),
        tr(
            "Local reference agrees with intended target",
            ratio(b, "local_reference_vs_target"),
            ratio(c, "local_reference_vs_target"),
        ),
        tr(
            "Reader agrees with intended target (descriptive)",
            ratio(b, "reader_vs_target"),
            ratio(c, "reader_vs_target"),
        ),
        tr(
            "Intended proof-eligible target + local exact joint",
            ratio(b, "intended_proof_target_and_local_joint", "intended_proof_eligible_n"),
            ratio(c, "intended_proof_target_and_local_joint", "intended_proof_eligible_n"),
        ),
        tr(
            "Six original gaps: strict local joint",
            ratio(b["gaps"], "strict_joint"),
            ratio(c["gaps"], "strict_joint"),
        ),
        tr(
            "Six gaps: local reference + exact joint agree with target",
            ratio(b["gaps"], "target_and_local_exact_joint"),
            ratio(c["gaps"], "target_and_local_exact_joint"),
        ),
        tr(
            "Actual selected characters",
            f"{b['actual_chars']:,}",
            f"{c['actual_chars']:,} (−{(1 - c['actual_chars'] / b['actual_chars']) * 100:.2f}%)",
        ),
    ]
    return f"""<section id="centered-semantic-grade" aria-labelledby="centered-semantic-grade-title" style="margin:2rem 0;padding:1rem;border:1px solid #b5c6cb;border-radius:8px">
<p><small>DEC 31 · HISTORICAL OPEN DEVELOPMENT · CENTERED CHARACTER-CAPPED PASSAGES</small></p>
<h2 id="centered-semantic-grade-title">More intended-target matches, two strict local losses</h2>
<p>Centered passages contained more of the intended references at fewer actual characters. The strict local label and proof score nevertheless fell from <b>17/18 to 16/18</b>. No promotion or superiority conclusion.</p>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;text-align:left"><thead><tr><th scope="col">Observed diagnostic</th><th scope="col">Baseline</th><th scope="col">Centered</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<p><small>Strict local agreement compares a reader's verdict and exact minimal span set against its separately authored packet-local reference. Intended target means earlier source-relative authored label, not truth. Intended proof-eligible excludes target-insufficient claims.</small></p>
<p><b>Paired strict outcome:</b> one gain, two losses, fifteen ties. No citations outside the supplied packets. All 18 centered queries consumed no more characters than baseline; lower realized characters are not equal actual cost, tokens, or measured runtime.</p>
<details><summary>Three explicit alternate adjudications (sensitivity only)</summary>
<p>{e(x["negative_interpretation"])}</p><p>{e(x["third_alternate"])}</p>
<p>Centered explicit alternate label + proof sensitivity <b>{ratio(c, "joint_sensitivity_explicit_proof_only")}</b>; strict remains {ratio(c, "strict_joint")}. Baseline alternate reading resolves a label disagreement only, but its alternate proof was not adjudicated: label sensitivity {ratio(b, "label_sensitivity")}, exact proof score remains {ratio(b, "strict_joint")}. These are not interchangeable scores.</p></details>
<p><small>Reused historical query texts, six correlated source families, different context-isolated same-family readers and references. No human gold, held-out, authenticated provider, production or general semantic support claim.</small></p>
<details><summary>Aggregate receipt provenance</summary><p><small>Frozen mechanical grade SHA-256: <code>{e(x["grade_receipt_sha256"])}</code><br>Public aggregate SHA-256: <code>{HASH}</code></small></p></details>
</section>
"""


if __name__ == "__main__":
    (ROOT / "section.html").write_text(render(read()))
