"""Third-arm literal recovery on the original open synthetic fixture only."""
from __future__ import annotations
import argparse
from datetime import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
DEFAULT_TRIAL = ROOT.parent / "synthetic_trial"
FIELD = re.compile(r"([A-Z][A-Z0-9_.]*): ([0-9]+)\n?")
TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")


def load_trial(folder):
    """Import original scorer/verifier unchanged; no gold consulted by recovery."""
    path = Path(folder) / "trial.py"
    spec = importlib.util.spec_from_file_location("original_synthetic_trial", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def utc(value):
    if not isinstance(value,str) or not TIME.fullmatch(value):
        raise ValueError("invalid timestamp")
    return datetime.fromisoformat(value[:-1]+"+00:00")


def unique_evidence(case):
    """Return a unique admissible newest revision and exact full literal span.

    This is the original fixture's declared single-field grammar, not a
    general semantic repair. Any ambiguous or malformed eligible latest
    revision is rejected, never resolved using the proposal or the gold.
    """
    try:
        cutoff = utc(case["cutoff"])
        field = case["field"]
        if not isinstance(field,str) or not re.fullmatch(r"[A-Z][A-Z0-9_.]*",field):
            return None,"invalid_requested_field"
        docs = case["documents"]
        ids = [d["id"] for d in docs]
        if any(not isinstance(i,str) or not i for i in ids) or len(set(ids)) != len(ids):
            return None,"duplicate_or_invalid_document_id"
        eligible=[]
        for d in docs:
            if d["field"] != field:
                continue
            if utc(d["available_at"]) > cutoff:
                continue
            if type(d["revision"]) is not int or d["revision"] < 1:
                return None,"invalid_revision"
            eligible.append(d)
        if not eligible:
            return None,"no_admissible_document"
        latest=max(d["revision"] for d in eligible)
        newest=[d for d in eligible if d["revision"]==latest]
        if len(newest)!=1:
            return None,"ambiguous_latest_revision"
        doc=newest[0]
        if not isinstance(doc["text"],str):
            return None,"invalid_source_text"
        starts=[]
        offset=0
        for line in doc["text"].splitlines(keepends=True):
            # Count even malformed field lines so ambiguity cannot be hidden.
            if line.startswith(field+":"):
                starts.append((offset,offset+len(line),line))
            offset+=len(line)
        if len(starts)!=1:
            return None,"missing_or_duplicate_requested_field"
        start,end,line=starts[0]
        m=FIELD.fullmatch(line)
        if not m or m[1]!=field:
            return None,"malformed_requested_field"
        return dict(document=doc["id"],value=int(m[2]),start=start,end=end),"unique_literal_evidence"
    except (KeyError,TypeError,ValueError,OverflowError):
        return None,"invalid_fixture_input"


def verify_then_recover(case, original):
    """Validate even accepted proposals against ambiguity preflight."""
    proposal,reason=unique_evidence(case)
    if proposal is None:
        return original.Review("abstain",None,None,None,None,reason)
    verified=original.verify(case)
    if verified.disposition=="answer":
        # An answer must also equal the unique latest admissible exact field.
        if (verified.document,verified.value,verified.start,verified.end)==(
            proposal["document"],proposal["value"],proposal["start"],proposal["end"]):
            return original.Review("answer",verified.value,verified.document,
                                   verified.start,verified.end,"verified_unique")
        return original.Review("abstain",None,None,None,None,"verified_conflicts_with_unique_contract")
    fixed=dict(case,proposal=proposal)
    checked=original.verify(fixed)
    if checked.disposition!="answer":
        return original.Review("abstain",None,None,None,None,"recovery_failed_reverification")
    return original.Review("answer",checked.value,checked.document,checked.start,checked.end,
                           "recovered_unique_literal_evidence")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(folder):
    folder=Path(folder)
    original=load_trial(folder)
    cases=json.loads((folder/"cases.json").read_text())
    gold=json.loads((folder/"gold.json").read_text())
    prior=original.run(cases,gold)
    recorded=json.loads((folder/"results.json").read_text())
    # Compare all original trial metrics/rows without rewriting the source result.
    for field,value in prior.items():
        if recorded[field]!=value:
            raise ValueError("original trial does not reproduce: "+field)
    clusters=sorted({c["base_id"] for c in cases})
    trial_rows=prior["trials"][:]
    for case in cases:
        result=verify_then_recover(case,original)
        trial_rows.append(dict(id=case["id"],base_id=case["base_id"],condition=case["condition"],
                               arm="verify_then_recover",review=result.__dict__,
                               scores=original.score(result,gold[case["id"]])))
    arms={}
    for arm in ("pass_through","verifier","verify_then_recover"):
        rows=[r for r in trial_rows if r["arm"]==arm]
        sums={k:sum(r["scores"][k] for r in rows) for k in rows[0]["scores"]}
        bad=sum(any(r["scores"]["wrong_or_unsupported_answer"] for r in rows if r["base_id"]==base)
                for base in clusters)
        strict=sum(all(r["scores"]["strict"] for r in rows if r["base_id"]==base) for base in clusters)
        arms[arm]={"episodes":len(rows),**sums,"base_clusters":len(clusters),
                   "clusters_with_any_wrong_or_unsupported_answer":bad,"clusters_with_both_variants_strict":strict,
                   "illustrative_zero_event_upper_95_if_iid_clusters":original.zero_event_upper(len(clusters)) if bad==0 else None}
    deltas=[]
    for base in clusters:
        rows={arm:[r for r in trial_rows if r["arm"]==arm and r["base_id"]==base] for arm in arms}
        for baseline in ("pass_through","verifier"):
            deltas.append({"base_id":base,"baseline":baseline,**{
                metric+"_delta":sum(r["scores"][metric] for r in rows["verify_then_recover"])
                -sum(r["scores"][metric] for r in rows[baseline])
                for metric in ("strict","wrong_or_unsupported_answer","false_abstain")}})
    return {"schema_version":1,"scope":"open_development_synthetic_literal_recovery",
            "input_sha256":{name:sha(folder/name) for name in ("cases.json","gold.json","results.json","trial.py")},
            "unique_base_clusters":len(clusters),"case_variants":len(cases),"total_episodes":len(trial_rows),
            "arms":arms,"paired_base_deltas":deltas,"trials":trial_rows,
            "limitations":["Original fixture and gold are hand-authored development material, not independent held-out data.",
                           "No model, retrieval, external evidence, clinical workflow or semantic entailment is tested.",
                           "Recovery only scans supplied literal structured fields; it abstains on missing, malformed or ambiguous evidence.",
                           "Four clustered synthetic inputs do not support population-risk inference."]}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--trial",type=Path,default=DEFAULT_TRIAL)
    print(json.dumps(run(parser.parse_args().trial),sort_keys=True,indent=2))
