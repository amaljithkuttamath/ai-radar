"""Generate and replay explicit synthetic captures; deterministic JSON output."""
import json
from revision import digest, evaluate, human_record, ref

A="2027-01-01T00:00:00Z"
B="2027-01-02T00:00:00Z"
LATER="2027-01-03T00:00:00Z"

def observation(ident, value, date, *, unit="pct", source="synthetic", field="support", kind="decimal"):
    body=f"Fictional structured record\n{field}: {value}{' '+unit if unit!='none' else ''}\n"
    start=body.index("\n")+1
    return dict(observation_id=ident,item_id="fictional:policy", observed_at=date,source_class=source,
                field=field,unit=unit,kind=kind,body=body, body_sha256=digest(body),
                start=start,end=len(body),span_sha256=digest(body[start:]))

def fixture():
    old=observation("a","47",A)
    before=dict(as_of=A,observations=[old])
    decision=dict(decision_id="fictional:wait-1",question="Should the fictional workflow enter a test?",
                  action="watch",rationale="Test only after the fictional threshold is met.",
                  criteria=[dict(criterion_id="policy",item_id=old["item_id"],field="support",
                                 kind="decimal",unit="pct",operator="ge",threshold="60",source_class="synthetic",
                                 pinned_observation_id=old["observation_id"],pinned_ref=ref(old))])
    def snapshot(obs):
        return dict(as_of=B,observations=obs)
    return decision,before, {
        "threshold_crossed":snapshot([observation("b","65",B)]),
        "below_threshold_change":snapshot([observation("b","53",B)]),
        "unchanged":snapshot([observation("b","47",B)]),
        "missing":snapshot([]),
        "wrong_unit":snapshot([observation("b","0.65",B,unit="ratio")]),
        "wrong_source":snapshot([observation("b","65",B,source="official_release")]),
        "future":snapshot([observation("b","65",LATER)]),
        "conflict":snapshot([observation("b","65",B),observation("c","53",B)]),
        "stale":snapshot([old]),
    }

def main():
    d,a,variants=fixture()
    receipts={name:evaluate(d,a,b) for name,b in variants.items()}
    response=human_record(receipts["threshold_crossed"],choice="revise",actor="fictional_reader",
                         note="Fictional criterion now met; choose test, not deployment.",
                         recorded_at=LATER,revised_action="test")
    print(json.dumps({"schema_version":1,"scope":"synthetic_development_replay_not_heldout",
                      "decision":d,"before":a,"after_variants":variants,
                      "receipts":receipts,"synthetic_reader_event":response},
                     sort_keys=True,indent=2))

if __name__=="__main__":
    main()
