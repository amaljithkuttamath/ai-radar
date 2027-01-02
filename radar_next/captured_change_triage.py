"""Compact all-transition captured-change review queue, never semantic judgments.

Uses temporal membership and material_changes exact captured lexical comparison.
No network, raw corpus export, publication, ranking or deletion inference.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re

from .ledger import Ledger, canonical, sha, utc
from .material_changes import build_material_changes, verify_transition, _lexical_text
from .temporal_graph import build_temporal_graph

FIELDS = ("title","source_label","url","source_reported_published_at","body_state")
SCOPE = re.compile(r"\b(?:not|no|never|without|cannot|can't|only|except|unless|all|some|"
                   r"may|might|must|should|at least|at most|up to|before|after|within|"
                   r"available|unavailable|future|withdraw(?:n|al|s|ing)?|"
                   r"preliminary|exploratory|limited|limitation(?:s)?|recommend|suggest)\b", re.I)
LOOP_ID = "arxiv:2612.49111"
LOOP_ANCHOR = "saving 62% in GPU time compared to NPO at loop 32"
AUDIT_PATH = Path(__file__).resolve().parent/"replays/2027-01-02-independent-audit/loopnpo-post-capture-audit.json"
AUDIT_SHA = "e8ef69071619aa92ccd9ad7a5dca62713056f60272f5f6c4764b95d58cf5f6ee"
# Do not display non-paper or HTML source fragments. Short paper lexical changes
# may be surfaced only as exact bounded phrases; all operation anchors retain hashes.
EXCERPT_CODEPOINTS = 80
EXCERPTS_PER_SIDE = 2
TOKEN_DISPLAY_LIMIT = 8
UNSAFE = re.compile(r"://|www\.|@|[<>\x00-\x1f\x7f]|\b(?:curl|wget|sudo|bash|ignore instructions)\b", re.I)


def _later_audit(include):
    if not include:
        return {}
    raw=AUDIT_PATH.read_bytes()
    if sha(raw)!=AUDIT_SHA:
        raise ValueError("pinned historical version audit changed")
    audit=json.loads(raw)
    if audit["source_item"]!=LOOP_ID or audit["audit_date_utc"]!="2027-01-02":
        raise ValueError("unexpected version audit")
    matches={}
    for row in audit["observations"]:
        key=(LOOP_ID,utc(row["observed_at"]),row["captured_body_sha256"],row["captured_url"])
        if key in matches:
            raise ValueError("ambiguous later version match")
        matches[key]={"audit_sha256":AUDIT_SHA,"audit_date_utc":audit["audit_date_utc"],
                      "matched_abstract_version":row["source_version_abstract_match"],
                      "versioned_reference":row["comparison_url"],
                      "basis":"later recorded displayed-abstract comparison, not contemporaneous or cryptographic attestation"}
    return matches


def _ref(row, captured, later):
    url=row["url"]
    match=re.fullmatch(r"https://arxiv\.org/abs/[^/]+(v[1-9]\d*)",url)
    # Explicit version in locator is just a locator label, not authentication.
    version={"contemporaneous_source_version_authenticated":False,
             "captured_locator_version_label":match.group(1) if match else None,
             "status":"explicit_locator_label_unverified" if match else "unknown_or_unversioned_locator"}
    key=(row["item_id"],row["observed_at"],row["body_sha"],url)
    if key in later:
        version["later_match"]=later[key]
    return {"snapshot_id":captured["snapshot_id"],"observation_id":row["id"],
            "captured_at":row["observed_at"],"body_sha256":row["body_sha"],"raw_record_sha256":row["raw_sha"],
            "body_state":captured["body_state"],"source_label":row["source"],"source_kind":row["kind"],
            "title_sha256":sha(row["title"].encode()),"locator_sha256":sha(url.encode()),
            "source_reported_published_at":row["published_at"],"version":version}


def _tokens(delta):
    if delta is None:
        return None
    # Full token delta stays in its deterministic hash; excerpt count bounded,
    # identities/transitions never capped. Excess token values are not exported.
    result={k:delta[k] for k in ("sequence_changed","old_count","new_count","same_ordered_sequence")}
    for key in ("removed","added"):
        values=delta[key]
        ordered=sorted(values.items())
        result[key+"_distinct"]=len(ordered)
        result[key+"_occurrences"]=sum(values.values())
        result[key+"_examples"]=[{"token":t,"count":n} if len(t)<=48 and not UNSAFE.search(t) else
                                  {"token_sha256":sha(t.encode()),"count":n}
                                  for t,n in ordered[:TOKEN_DISPLAY_LIMIT]]
    result["full_delta_sha256"]=sha(canonical(delta))
    return result


def _scope_delta(a,b):
    old=[m.group().casefold() for m in SCOPE.finditer(a)]
    new=[m.group().casefold() for m in SCOPE.finditer(b)]
    return {"sequence_changed":old!=new,"same_ordered_sequence":old==new,"old_count":len(old),"new_count":len(new),
            "removed":dict(Counter(old)-Counter(new)),"added":dict(Counter(new)-Counter(old))}


def _compact_fragments(diff,a,b,*,paper):
    if not diff:
        return None
    output={k:v for k,v in diff.items() if k!="changes"}
    ops=[]
    allowed={"old":EXCERPTS_PER_SIDE,"new":EXCERPTS_PER_SIDE}
    for edit in diff.get("changes",[]):
        op={"operation":edit["operation"]}
        for name,body in (("old",a),("new",b)):
            span=edit[name]
            value=body[span["start"]:span["end"]]
            if sha(value.encode())!=span["sha256"]:
                raise ValueError("changed fragment digest mismatch")
            rec={k:span[k] for k in ("start","end","sha256","codepoints")}
            if (paper and allowed[name] and 0<len(value)<=EXCERPT_CODEPOINTS and len(value.split())<=12
                    and len(value)*4<len(body) and not UNSAFE.search(value)):
                rec["exact_short_excerpt"]=value
                allowed[name]-=1
            op[name]=rec
        ops.append(op)
    output["operations_receipts"]=ops
    return output


def build_triage(ledger,snapshot_ids,*,as_of=None,include_existing_loopnpo_audit=False):
    anchors={LOOP_ID:[LOOP_ANCHOR]}
    material=build_material_changes(ledger,snapshot_ids,as_of=as_of,anchors=anchors)
    temporal=build_temporal_graph(ledger,snapshot_ids,as_of=as_of)
    if material["counts"]["body_hash_changed_item_ids"]!=temporal["counts"]["captured_body_changed_item_ids"]:
        raise ValueError("change/membership disagreement")
    if material["counts"]["memberships"]!=temporal["counts"]["memberships"]:
        raise ValueError("change/membership denominator disagreement")
    later=_later_audit(include_existing_loopnpo_audit)
    body_changes=[]
    metadata_changes=[]
    flags=Counter()
    for t in material["transitions"]:
        changed=[k for k in FIELDS if t["old"][k]!=t["new"][k]]
        body_changed=t["captured_body_hash_changed"]
        if not changed and not body_changed:
            continue
        verify_transition(ledger,t,material["snapshot_ids"])
        a,b=[ledger.observation(t[k]["snapshot_id"],t[k]["observation_id"]) for k in ("old","new")]
        flags.update(changed)
        entry={"item_id":t["item_id"],"transition_sha256":t["transition_sha256"],
               "old":_ref(a,t["old"],later),"new":_ref(b,t["new"],later),
               "gap_snapshot_count":t["gap_snapshot_count"],"captured_body_hash_changed":body_changed,
               "metadata_fields_changed":changed,"lexical_triage":t["triage"],
               "material_significance":"unassessed","causality":"unassessed"}
        if body_changed:
            if a["body"].strip() and b["body"].strip():
                aa,_=_lexical_text(a["body"])
                bb,_=_lexical_text(b["body"])
                scope=_scope_delta(aa,bb)
                entry["numeric_token_delta"]=_tokens(t.get("lexical_numeric_token_delta"))
                entry["standalone_unit_delta"]=_tokens(t.get("lexical_standalone_unit_delta"))
                entry["scope_marker_delta"]=_tokens(scope)
                entry["raw_numeric_token_delta"]=_tokens(t.get("raw_numeric_token_delta"))
                paper=a["kind"]==b["kind"]=="paper_metadata" and t.get("old_lexical_mode")==t.get("new_lexical_mode")=="raw_text"
                # Word spans give meaningful short phrases; character spans may
                # be markup or partial-token churn, so retain hashes only.
                entry["word_change_receipts"]=_compact_fragments(t.get("whitespace_token_diff"),a["body"],b["body"],paper=paper)
                entry["character_change_receipts"]=_compact_fragments(t.get("character_diff"),a["body"],b["body"],paper=False)
                numeric=any(v and v["sequence_changed"] for v in
                            (entry["numeric_token_delta"],entry["standalone_unit_delta"]))
                entry["reader_review_candidate"]="numeric_or_unit_tokens" if numeric else (
                    "scope_or_negation_markers" if scope["sequence_changed"] else "other_captured_change")
                retained=[]
                for anchor in t.get("exact_retained_anchors",[]):
                    # Pinned short comparison anchor for known LoopNPO example.
                    if anchor["status"]=="exact_literal_retained_once_each":
                        retained.append({"anchor":anchor["phrase"],"status":anchor["status"],
                                         "old":{k:anchor["old"][k] for k in ("start","end","sha256")},
                                         "new":{k:anchor["new"][k] for k in ("start","end","sha256")},
                                         "meaning":"literal retention only"})
                entry["retained_literal_anchors"]=retained
            else:
                entry["reader_review_candidate"]="captured_body_availability_changed"
            body_changes.append(entry)
        else:
            entry["reader_review_candidate"]="metadata_only_no_body_hash_change"
            metadata_changes.append(entry)
    missing=[e["entity_id"] for e in temporal["entities"] if e["current_window_state"] not in
             {"first_seen_in_window","reobserved_contiguous","rediscovered_after_gap"}]
    result={"schema_version":1,"scope":"explicit historical captured-change diagnostic, no external recall or material significance",
            "as_of":material["as_of"],"snapshots":[{"snapshot_id":s["snapshot_id"],"archive_sha256":s["archive_sha"],
                   "completed_at":s["completed_at"],"status":s["manifest_status"],"observation_count":s["observation_count"]}
                   for s in material["snapshots"]],
            "counts":{**material["counts"],"metadata_only_changed_transitions":len(metadata_changes),
                      "all_changed_transitions":len(body_changes)+len(metadata_changes),
                      "all_changed_item_ids":len({r["item_id"] for r in body_changes+metadata_changes}),
                      "metadata_field_change_counts":dict(sorted(flags.items())),
                      "repeated_item_ids":temporal["counts"]["repeated_item_ids"],
                      "rediscovered_item_ids":temporal["counts"]["rediscovered_item_ids"],
                      "not_observed_latest_existence_unknown":len(missing)},
            "material_graph_sha256":material["graph_sha256"],"temporal_graph_sha256":temporal["graph_sha256"],
            "body_changes":body_changes,"metadata_only_changes":metadata_changes,
            "missing_membership_note":"No current membership is not external deletion, withdrawal or source inactivity. No absent-body inference.",
            "not_observed_latest_exact_id_list_sha256":sha(canonical(sorted(missing))),
            "external_coverage":"unassessed","source_authority":"unassessed","semantic_support":"unassessed",
            "publication_eligible":False,
            "limits":"All matched body or selected metadata changes enumerated, no item cap. Short excerpts only for bounded paper fragments; complete changed-fragment hash/offset receipts; token examples bounded, full token delta hashes. No source-reported publication field treated as release time; GitHub/HF metadata may represent activity. Source labels are captured lanes, not true primary categories. Later source match is separate from historical capture."}
    result["report_sha256"]=sha(canonical(result))
    return result


def brief(report):
    """Compact navigation summary; full companion retains every exact receipt."""
    entries=[]
    for row in report["body_changes"]:
        entry={k:row[k] for k in ("item_id","transition_sha256","gap_snapshot_count","lexical_triage","reader_review_candidate")}
        for name in ("old","new"):
            entry[name]={k:row[name][k] for k in ("captured_at","body_sha256","source_label","version")}
        for k in ("numeric_token_delta","standalone_unit_delta","scope_marker_delta","retained_literal_anchors"):
            if k in row:
                entry[k]=row[k]
        entries.append(entry)
    all_ids=sorted({x["item_id"] for x in report["body_changes"]+report["metadata_only_changes"]})
    result={"scope":"compact index; full companion retains all old/new receipts and changed fragment anchors",
            "full_report_sha256":report["report_sha256"],"as_of":report["as_of"],"counts":report["counts"],
            "body_changes":entries,"all_changed_exact_item_ids":all_ids,
            "metadata_only_transition_counts":{
                "+".join(fields):n for fields,n in sorted(Counter(tuple(x["metadata_fields_changed"])
                                                    for x in report["metadata_only_changes"]).items())},
            "external_coverage":"unassessed","material_significance":"unassessed","publication_eligible":False}
    result["brief_sha256"]=sha(canonical(result))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,action="append",required=True)
    p.add_argument("--as-of",required=True)
    p.add_argument("--include-existing-loopnpo-audit",action="store_true")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--brief-out",type=Path)
    args=p.parse_args()
    with Ledger(":memory:") as ledger:
        ledger.conn.execute("PRAGMA temp_store=MEMORY")
        ids=[ledger.import_archive(path)["snapshot_id"] for path in args.archive]
        report=build_triage(ledger,ids,as_of=args.as_of,include_existing_loopnpo_audit=args.include_existing_loopnpo_audit)
    args.out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    if args.brief_out:
        args.brief_out.write_text(json.dumps(brief(report),ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"counts":report["counts"],"report_sha256":report["report_sha256"]},sort_keys=True))


if __name__=="__main__":
    main()
