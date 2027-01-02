"""Post-diagnostic rewrite from authorized local source-only packet.
No prior edition, post-capture evidence, scoring, model or network.
"""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPECTED = "3d7b20c3d6310e0da17bfefd2605b10b037a124ffe65fd73810c69cad96475e2"
CARDS = {
"E01": {
 "title": "Resume without repeating side effects",
 "answer": "Keep every started tool call in durable history. On resume, report only known outcomes and check state before retrying. HarnessCheck’s authors report repeats fell from 203/315 to 11/314 across five harnesses and five model families after preserving call records and replacing unsupported errors with stop/crash messages reporting unknown outcomes. This is not an exactly-once guarantee. Test interruptions and restarts with mocked side effects; count duplicate actions and unresolved outcomes separately.",
 "quotes": [1,2],
},
"E02": {
 "title": "Test each turn against current requirements",
 "answer": "Add a multi-turn regression test. In RealCodeBench’s 100 scenarios reconstructed from contributor-agent sessions, the highest-success of nine agents, GPT-6.2 Sol, satisfied every requirement in only 22% despite a mean Final Score of 88.81/100. Score each turn against requirements disclosed and still active at that turn; log intermediate failures and constraints violated later. Changes in user intent should update the test, not count as regressions. This benchmark is not a production reliability guarantee.",
 "quotes": [1,2],
},
"E03": {
 "title": "Gate on authorization, not harmless completion",
 "answer": "No. ExecSafeBench uses 400 benign sandbox tasks across 27 risk domains to evaluate 13 LLMs. Authors report 96.5% of scored runs completed the task, but fewer than half of all scored runs qualified as safe completions. Among runs that completed without harm, 28.5% involved unauthorized actions. Add a trace-based authorization/path-compliance gate alongside completion and realized harm; count unauthorized attempts even when containment prevents harm.",
 "quotes": [1,2,3],
},
"E04": {
 "title": "Measure the cost of picking the wrong policy",
 "answer": "Do not use rank correlation alone to select an evaluator. Across eight open-weight configurations and two real-robot benchmarks, the authors show that on ArmnetBench correlations of +0.52 and +0.43 have overlapping intervals, yet one picks the winner and another picks a policy 12.5 success points worse. Neither correlation is significant under exact permutation testing. Measure selection regret against the best human-referenced policy, and account for reference uncertainty before deployment.",
 "quotes": [0],
},
"E05": {
 "title": "Benchmark the full ZeroLattice stack before purchase",
 "answer": "Treat this as a specific author-reported setup, not a consumer-GPU guarantee. ZeroLattice reports a roughly 95B Mistral 5 Nano model inside 32GB RTX 5090 VRAM, zero host weight offload, a locked 420W power cap, and 2M-token single-GPU context residency. Its 2-bit sparse KV compression uses Linux hugepage and NVMe tiers; not all context state necessarily stays in VRAM. Benchmark the exact stack, including host memory, storage, quality and throughput at the target context before budgeting. The abstract does not establish speed at 2M tokens.",
 "quotes": [1,2,3],
},
"E06": {
 "title": "Promote only strict improvements over unchanged incumbent",
 "answer": "Test strict improvement over an unchanged incumbent on the same promotion world; keep exam, seeds and promotion rule outside the coach’s edit scope, with model weights fixed. In Cadence’s six-milestone Minecraft technology-tree benchmark, the selected playbook averaged 4.88 milestones across eight planned games versus 4.00 initially and 3.50 for a Voyager-style comparator; a planned game without an analysable run scores zero. Retain the incumbent on ties or failure and validate on separate held-out worlds. This is a bounded game demonstration, not evidence of general recursive self-improvement.",
 "quotes": [0],
},
}


# Supplemental exact phrases selected after diagnostic review, not independent
# authentication or comprehensive support proof. No approximate offsets.
CONTEXT_ANCHORS = {
    "E01": ["replaces unsupported errors with stop and crash messages that report unknown outcomes and advise checking state"],
    "E02": ["Evaluating nine coding agents shows that even the highest-success agent (GPT-6.2 Sol)"],
    "E03": ["400 benign tasks with explicit authorization rules across 27 risk domains", "Across 13 proprietary and open-weight LLMs"],
    "E04": ["eight open-weight evaluator configurations on two real-robot benchmarks", "Neither correlation is significant under an exact permutation test"],
    "E05": ["Mistral 5 Nano", "consumer RTX 5090"],
    "E06": ["The exam, the seeds and the promotion rule stay outside the coach's edit scope.", "Model weights and the coach procedure also remain fixed.", "A planned game with no analysable run is scored as zero."],
}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def read_inputs(packet_path, questions_dir):
    raw=packet_path.read_bytes()
    if sha(raw)!=EXPECTED:
        raise ValueError("Source-only packet SHA changed")
    manifest=json.loads((questions_dir/"manifest.json").read_text())
    if manifest["source_packet_sha256"]!=EXPECTED:
        raise ValueError("Wrong source-only manifest")
    payload={}
    for name in ("questions.json","gold.json"):
        data=(questions_dir/name).read_bytes()
        if sha(data)!=manifest["hashes"][name]:
            raise ValueError("Diagnostic question/gold changed")
        payload[name]=json.loads(data)
    return json.loads(raw),manifest,payload["questions.json"],payload["gold.json"]

def build(packet_path, questions_dir):
    packet,manifest,questions,gold=read_inputs(packet_path, questions_dir)
    assert list(CARDS)==manifest["question_ids"]==[q["id"] for q in questions]
    index={r["item_id"]:r for r in packet["records"]}
    cards=[]
    for q in questions:
        key=q["id"]
        card=CARDS[key]
        ref=gold[key]
        record=index[ref["item_id"]]
        assert record["body_sha256"]==ref["body_sha256"]==sha(record["body"].encode())
        assert record["url"]==ref["source_url"] and record["fetched_at"]==ref["fetched_at"]
        assert len(card["answer"].split())<=100
        spans=[]
        for i,span in enumerate(ref["spans"]):
            excerpt=record["body"][span["start"]:span["end"]]
            assert sha(excerpt.encode())==span["span_sha256"]
            metadata={k:span[k] for k in ("start","end","span_sha256")}
            metadata["role"]="fixed_diagnostic_selected_anchor"
            if i in card["quotes"]:
                # Quote only short fragments; all audit anchors retain exact hashes.
                if len(excerpt.split())>18:
                    # For longer support sentence, use its contiguous final 18 words.
                    parts=excerpt.split()
                    excerpt=" ".join(parts[-18:])
                    # Source text in these anchors is single-space; check substring before attaching.
                    assert excerpt in record["body"][span["start"]:span["end"]]
                offset=record["body"].index(excerpt,span["start"],span["end"])
                metadata["supporting_excerpt"]=excerpt
                metadata["excerpt_start"]=offset
                metadata["excerpt_end"]=offset+len(excerpt)
                metadata["excerpt_sha256"]=sha(excerpt.encode())
            spans.append(metadata)
        for phrase in CONTEXT_ANCHORS[key]:
            # Exact unique contiguous source phrase, UTF-8 hash and Unicode offsets.
            assert record["body"].count(phrase)==1
            start=record["body"].index(phrase)
            end=start+len(phrase)
            assert record["body"][start:end]==phrase
            spans.append({"start":start,"end":end,"span_sha256":sha(phrase.encode()),
                          "role":"rewrite_author_selected_scope_anchor","scope_excerpt":phrase})
        cards.append({"question_id":key,"question":q["question"],"title":card["title"],"answer":card["answer"],"answer_words":len(card["answer"].split()),
            "source":{"item_id":record["item_id"],"url":record["url"],"fetched_at_utc":record["fetched_at"],"captured_source":record["source"],
                      "body_sha256":record["body_sha256"],"raw_record_sha256":record["raw_record_sha256"],"span_receipts":spans}})
    return {"schema_version":1,"mode":"post_diagnostic_targeted_development_rewrite","archive_sha256":packet["archive_sha256"],
        "source_packet_sha256":EXPECTED,"questions_sha256":manifest["hashes"]["questions.json"],"gold_sha256":manifest["hashes"]["gold.json"],
        "observations_note":"Source-only packet supplies exact captured item ID/time, raw-record and body SHA-256; ledger observation IDs are absent and not reconstructed.",
        "limitations":"Selected diagnostic and rewrite-author scope anchors are exact source-packet spans, not independent authentication, complete semantic proof, or full-source verification. Authored after seeing fixed diagnostic questions and gold. Contemporary Dec 30 captured abstracts only; no later source reading, comparative scoring, held-out efficacy, independent replication or promotion claimed. Proposed actions are not source findings.",
        "cards":cards}

def markdown(data):
    out=["# Decision cards · December 30 historical rewrite","",
         "**Post-diagnostic development response.** Written after seeing the six fixed questions and gold. Only contemporaneous captured source records; no claim of scored improvement, prospective efficacy, source verification beyond the abstract, or publication readiness.",""]
    for c in data["cards"]:
        r=c["source"]
        quotes=[s["supporting_excerpt"] for s in r["span_receipts"] if "supporting_excerpt" in s]
        out += ["## "+c["question_id"]+" · "+c["title"],"",c["answer"],"",
                f'[{r["item_id"]}]({r["url"]}) · captured {r["fetched_at_utc"]}',
                "", "Supporting fragments: "+"; ".join('“'+q+'”' for q in quotes)+".", "",
                "Capture body SHA-256: `"+r["body_sha256"]+"`  ",
                "Raw record SHA-256: `"+r["raw_record_sha256"]+"`  ",
                "Selected diagnostic and author-added scope anchor hashes and offsets: see companion JSON (not independent authentication or comprehensive semantic proof).",""]
    return "\n".join(out)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--packet",type=Path,required=True,help="Authorized source-only packet with expected SHA")
    parser.add_argument("--questions-dir",type=Path,default=HERE.parent/"reader_proxy_dec30_0720")
    args=parser.parse_args()
    data=build(args.packet,args.questions_dir)
    outputs={"rewrite.json":json.dumps(data,ensure_ascii=False,indent=2)+"\n","rewrite.md":markdown(data)}
    for name,payload in outputs.items():
        path=HERE/name
        if args.check:
            assert path.read_text()==payload, f"{name} stale"
        else:
            path.write_text(payload)
    print("Source packet, gold/questions SHA, six selected record body hashes, exact span anchors, word limits passed.")
    print("Answer words:",[c["answer_words"] for c in data["cards"]],"total",sum(c["answer_words"] for c in data["cards"]))

if __name__=="__main__":
    main()
