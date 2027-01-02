"""Build the curated evidence comparison catalog from frozen checked artifacts.

No source fetches, inference, raw source bodies or user data. Captured receipt
facts and Jan 2 later full-text reading are separate evidence bases.
"""
from pathlib import Path
import json

from radar_next.ledger import canonical, sha
from radar_next.preview.packet import packet_digest, require_https

ROOT = Path(__file__).resolve().parents[2]
REPLAYS = ROOT / "replays"
AUDIT29 = REPLAYS / "2026-12-29/post-replay-audit-2027-01-02.md"
AUDIT30 = REPLAYS / "2026-12-30-source-audit/audit.json"
EXPECTED29 = "bed99792597a7da93c9f1e034dfcd021f89c96122c9266b48d455bb23e9d698f"
ROWS = ["task", "actor", "metric", "denominator", "baseline", "conditions", "adverse", "uncertainty"]


def load_packet(day):
    p = json.loads((REPLAYS / day / "edition.json").read_text())
    if p["packet_sha256"] != packet_digest(p) or p["edition"] != day:
        raise ValueError("captured packet digest/date mismatch")
    return p


def captured(day, packet, card_id, name):
    c = next(c for c in packet["cards"] if c["id"] == card_id)
    receipts = {r["fact_id"]: r for r in c["receipts"]}
    if len(receipts) != len(c["receipts"]):
        raise ValueError("duplicate fact ID")
    info = next(iter(receipts.values()))
    for r in receipts.values():
        if r["receipt_id"] != "fact:" + sha(canonical({k: v for k, v in r.items() if k != "receipt_id"})):
            raise ValueError("capture receipt digest mismatch")
        if (r["observation_id"], r["item_id"], r["body_sha256"]) != (info["observation_id"], info["item_id"], info["body_sha256"]):
            raise ValueError("nonmatching capture receipts")
        require_https(r["version_url"])
    out = {"item_id": info["item_id"], "name": name, "capture_date": day, "observation": info["observation_id"],
           "body_sha": info["body_sha256"], "source": info["version_url"], "packet_sha256": packet["packet_sha256"],
           "receipts": {k: {field: r[field] for field in ("receipt_id", "value", "start", "end", "span_sha256", "version_url", "version_at", "version_basis")} for k, r in receipts.items()},
           "fields": {key: [] for key in ROWS}}
    def cap(field, text, *refs):
        if not refs or not all(ref in receipts for ref in refs):
            raise ValueError("unknown source receipt")
        out["fields"][field].append({"basis": "captured", "text": text, "refs": list(refs)})
    def value(ref):
        return receipts[ref]["value"]
    return out, cap, value


def post(out, field, text, url, location, audit_file, anchor=None):
    require_https(url)
    out["fields"][field].append({"basis": "post_replay", "text": text, "url": url,
                                 "location": location, "audit": audit_file, "observed_date": "2027-01-02",
                                 **({"anchor": anchor} if anchor else {})})


def build():
    p29, p30 = load_packet("2026-12-29"), load_packet("2026-12-30")
    md = AUDIT29.read_text()
    audit = json.loads(AUDIT30.read_text())
    wide = json.loads((REPLAYS / "2026-12-30-wide/post-replay-audit-2027-01-02.json").read_text())
    if (sha(AUDIT29.read_bytes()) != EXPECTED29 or wide["source_audit_file_sha256"] != sha(AUDIT30.read_bytes())
            or audit["observed_date"] != "2027-01-02" or audit["frozen_archive_evidence"] is not False
            or audit["independent_replication"] is not False):
        raise ValueError("later audit source mismatch")
    a30 = {c["id"]: c for c in audit["cards"]}
    items = {}
    def add(out):
        items[out["item_id"]] = out
    def p29note(o, field, text, url, loc, anchor):
        if anchor not in md or url not in md:
            raise ValueError("missing Dec29 audit anchor")
        post(o, field, text, url, loc, str(AUDIT29.relative_to(REPLAYS)), anchor)
    def note30(o, field, text, cid, location):
        c = a30[cid]
        r = next(x for x in c["locations"] if x["section"] == location)
        post(o, field, text, r["url"], location, str(AUDIT30.relative_to(REPLAYS)), r["anchor"])

    o,c,v = captured("2026-12-29",p29,"paired-audit","PACA")
    c("task","Paired answer scoring on "+v("benchmark")+"; overall "+v("scope")+".","benchmark","scope")
    c("actor",v("model")+" before and after SFT.","model","acceptance")
    c("metric","Joint accepted-and-correct success rises "+v("acceptance")+"; parser-scored extracted-answer accuracy falls "+v("accuracy")+" on the same questions.","acceptance","accuracy")
    c("denominator","Overall audit: "+v("scope")+". Single Gemma denominator specified only in later full-text check.","scope")
    c("baseline","Pre-SFT comparison on the same questions; separate joint success and parser correctness.","acceptance","accuracy")
    c("conditions",v("longer_scope")+".","longer_scope")
    c("adverse",v("reversal")+".","reversal")
    c("uncertainty","Parser-scored outcomes do not establish reasoning quality; longer-budget experiment changes direction.","accuracy","reversal")
    url="https://arxiv.org/pdf/2612.45380v1"
    p29note(o,"denominator","Gemma GSM8K: 100 questions × nine configurations = 900 pairs; 40,500 primary pairs reuse 300 distinct questions.",url,"§3, §4 / Table 1","100 GSM8K questions × nine")
    p29note(o,"uncertainty","One training seed (42); no seed replication. LogiQA fallback treated article “a” as option A: 383/8,855 correct scores (4.3%) depended on it, 382 pre-SFT; not evidence of that defect on GSM8K.",url,"Appendix M.3 and O","383/8,855 responses")
    add(o)

    o,c,v=captured("2026-12-30",p30,"selection-regret","Selection Regret")
    c("task","Policy selection audit across "+v("scope")+". ArmnetBench wrong-pick result; RoboArena separate.","scope","regret")
    c("metric","Wrong-pick regret: "+v("regret")+" on ArmnetBench, not rank correlation.","regret")
    c("baseline","Best policy by human reference vs chosen policy; not a universal evaluator rank.","regret")
    c("adverse",v("exploratory")+".","exploratory")
    c("uncertainty",v("uncertainty")+" under permutation testing.","uncertainty")
    a=a30["selection-regret"]
    q=a["Qwen2.5-VL-72B"]
    r=a["RoboReward-4B"]
    note30(o,"actor","Qwen2.5-VL-72B picks "+q["pick"]+"; RoboReward-4B picks "+r["pick"]+".","selection-regret","4.1")
    note30(o,"denominator",a["metric_scope"]+".","selection-regret","4.1")
    note30(o,"conditions","Fixed full-data policy picks; pooled strict success.","selection-regret","Appendix L, Table 35")
    note30(o,"uncertainty",f"Exact one-sided correlation p={q['exact_one_sided_p']} and {r['exact_one_sided_p']}.","selection-regret","4.1")
    note30(o,"uncertainty",f"Regret 95% interval {r['regret_95_interval'][0]}–{r['regret_95_interval'][1]} success points; session-inflated interval {r['session_inflated_interval'][0]}–{r['session_inflated_interval'][1]}.","selection-regret","Appendix L, Table 35")
    note30(o,"adverse",f"Counting suboptimal success changes the regret to {r['regret_counting_suboptimal_success_points']} points; sensitivity interval {r['sensitivity_interval'][0]}–{r['sensitivity_interval'][1]}.","selection-regret","Appendix L, Table 35")
    add(o)

    o,c,v=captured("2026-12-30",p30,"naver-omni","HyperCLOVA X OMNI")
    c("task","Web-task completion on "+v("scope")+"; policy matching in a companion benchmark.","scope","policy")
    c("actor","NAVER web agent "+v("mode")+".","mode","score")
    c("metric","Completion "+v("score")+"; separately "+v("policy")+". Cost per task "+v("cost")+".","score","policy","cost")
    c("denominator",v("scope")+". Policy benchmark has a separate denominator, not established by this captured scope.","scope")
    c("baseline","Policy matching before vs with request facts stated first; GPU rental cost is not a retail comparison.","policy","policy_condition","cost")
    c("conditions",v("policy_condition")+"; completion "+v("mode")+".","policy_condition","mode")
    c("adverse","Policy compliance is not task completion. Report says it "+v("availability")+"; current access/customer pricing unverified.","policy","availability","cost")
    a=a30["naver-omni"]
    p=a["values_pct"]
    tasks=a["tasks"]
    note30(o,"denominator",f"H²WA: {tasks['total']} tasks on {tasks['websites']} sites; {tasks['prompt_adjusted']} prompt-adjusted, {tasks['remaining']} remaining. Not the web-completion denominator.","naver-omni","Appendix C.4, Table 25")
    note30(o,"conditions",a["metric_scope"],"naver-omni","4.8.2")
    note30(o,"baseline",f"Constant-agent policy matching {p['constant_agent']}%; highest compared SF score {p['highest_compared_SF_Muse_Ember_1_1']}% (Muse Ember 1.1).","naver-omni","4.8.2")
    note30(o,"adverse",f"Prompt-untuned tasks: SP {p['untuned_SP']}%, SF {p['untuned_SF']}%; not a universal compliance guarantee.","naver-omni","Appendix C.4, Table 25")
    add(o)

    o,c,v=captured("2026-12-30",p30,"pixelworld","PixelWorld")
    c("task",v("scope")+".","scope")
    c("actor",v("model")+" uses a "+v("training_free")+" framework; LLM "+v("method")+".","model","training_free","method")
    c("metric",v("result")+" "+v("limit")+"; physical or visual superiority outside those metrics not established.","result","limit")
    c("denominator",v("scope")+"; per-metric sample count not in the captured scope.","scope")
    c("baseline","Compared diffusion and hybrid baselines; primary metrics only.","result","limit")
    c("conditions","Executable Python outputs frames; no claim of universal photographic realism.","method","limit")
    a=a30["pixelworld"]
    x=a["table_17"]["PhyGenBench_text_only_realism"]
    y=a["table_18"]["all_four"]
    note30(o,"metric",f"Text-only PhyGenBench photographic-realism rating: {x['PixelWorld_GPT-6.3-Astra']}/5 vs {x['MiniMax_H3']}/5 (MiniMax H3).","pixelworld","Appendix C.4, Table 17")
    note30(o,"metric",f"Separate VLM physics result: {y['PhyGenBench_physics_80'][0]} PixelWorld wins, {y['PhyGenBench_physics_80'][1]} MiniMax H3 wins, {y['PhyGenBench_physics_80'][2]} unresolved.","pixelworld","Appendix C.4, Table 18")
    note30(o,"denominator",f"Pairwise PhyGenBench results: {sum(y['PhyGenBench_physics_80'])} pairs for physics and {sum(y['PhyGenBench_realism_80'])} pairs for realism; Physics-IQ motion {sum(y['Physics-IQ_motion_66'])} pairs.","pixelworld","Appendix C.4, Table 18")
    note30(o,"conditions",a["table_17"]["metric_scope"],"pixelworld","Appendix C.4, Table 17")
    note30(o,"conditions",a["table_18"]["scope"],"pixelworld","Appendix C.4, Table 18")
    note30(o,"adverse",f"Realism pairwise: PixelWorld {y['PhyGenBench_realism_80'][0]} wins, MiniMax H3 {y['PhyGenBench_realism_80'][1]} wins, {y['PhyGenBench_realism_80'][2]} unresolved. Physics wins do not imply realism wins.","pixelworld","Appendix C.4, Table 18")
    z=a["table_18"]["two_non_GPT"]["PhyGenBench_physics_80"]
    note30(o,"uncertainty",f"Not human ratings; using two non-GPT judges, physics pairwise counts are {z[0]} PixelWorld wins, {z[1]} MiniMax H3 wins, {z[2]} unresolved.","pixelworld","Appendix C.4, Table 18")
    add(o)

    o,c,v=captured("2026-12-29",p29,"kernel-evolution","C2A")
    c("task","Migrate kernels to "+v("hardware")+" under "+v("budget")+".","hardware","budget")
    c("actor",v("models")+"; reported detailed gains for "+v("leaders")+".","models","leaders")
    c("metric",v("speed")+" geometric-mean speedup "+v("passed")+"; first pass median "+v("time")+".","speed","passed","time")
    c("denominator",v("tasks")+"; speedups conditioned on eventual passes.","tasks","passed")
    c("baseline","Initial implementation among eventual passes.","passed")
    c("conditions",v("budget")+" on "+v("hardware")+".","budget","hardware")
    c("adverse",v("variability")+".","variability")
    url="https://arxiv.org/html/2612.44332v1"
    p29note(o,"baseline","Separate normalized speed score uses fastest observed verified candidate as task baseline; failures assigned zero, not absolute optimality.",url,"§3.3–3.4, §4","fastest observed verified")
    p29note(o,"adverse","Retained verified checkpoint beat final workspace in 10.5–22.2% of four leading models' passing submissions.",url,"§5.2, Table 4","10.5–22.2%")
    p29note(o,"uncertainty","One trajectory per model-task, different coding harnesses across model families; model-only ranking confounded.",url,"§4 and §5.2","one trajectory")
    add(o)

    o,c,v=captured("2026-12-29",p29,"skill-monitor","SkillMonitor")
    c("task","Skill applicability and task completion on "+v("benchmarks")+".","benchmarks")
    c("actor",v("models")+"; "+v("monitor")+" "+v("judge")+".","models","monitor","judge")
    c("metric",v("matched_model")+": "+v("tokens")+"; "+v("time")+"; task completion up "+v("gain")+".","matched_model","tokens","time","gain")
    c("baseline",v("comparison")+".","comparison")
    c("conditions","Matched-cost comparison only for "+v("matched_model")+"; accuracy suite list broader than known cost subset.","matched_model","benchmarks")
    url="https://arxiv.org/html/2612.44826v1"
    p29note(o,"denominator","Accuracy covers four benchmark groups; cost analysis covers GAIA, BFCL-V3 and τ²-bench only. Per-group exact sample counts unassessed in this audit.",url,"Table 2, §5.1 and §5.4 / Figure 3","AppWorld was not instrumented")
    p29note(o,"adverse","Vs bare agent, GAIA 7.3% more tokens and 338 vs 296 s; τ²-bench 15.4% more and 468 vs 298 s; only BFCL-V3 beats bare on all measured costs and accuracy.",url,"§5.4 / Figure 3","338 vs 296 s")
    p29note(o,"uncertainty","Online judge uses actor model; online per-task cost excludes offline collection/mining/training (scope inference).",url,"§5.1 and §5.4","Offline failure-trajectory collection")
    add(o)

    out={"schema_version":1,"mode":"curated_comparison_not_semantic_review","publication_eligible":False,
         "later_audits":{"Dec29":sha(AUDIT29.read_bytes()),"Dec30":sha(AUDIT30.read_bytes())},"items":items}
    out["matrix_sha256"]=sha(canonical(out))
    return out


if __name__ == "__main__":
    result=build()
    Path(__file__).with_name("matrix_catalog.js").write_text("const RadarMatrixCatalog = "+json.dumps(result,ensure_ascii=True,separators=(",",":"))+";\n")
    print(result["matrix_sha256"], len(result["items"]))
