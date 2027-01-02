"""Static/synthetic route tasks; no live site, browser, corpus or clicks."""
from html.parser import HTMLParser
import json
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent
PREVIEW=HERE.parent
ROOT=PREVIEW.parent

class Structure(HTMLParser):
    VOID={"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
    def __init__(self,page):
        super().__init__()
        self.stack=[]
        self.ids={}
        self.links=[]
        self.forms=[]
        self.text=[]
        self.feed(page)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        entry={"tag":tag,"attrs":a,"ancestors":list(self.stack)}
        if "id" in a:
            assert a["id"] not in self.ids, f"Duplicate ID {a['id']}"
            self.ids[a["id"]]=entry
        if tag=="a" and a.get("href"):
            self.links.append(entry)
        if tag=="form" and a.get("action"):
            self.forms.append(entry)
        if tag not in self.VOID:
            self.stack.append(entry)
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i]["tag"]==tag:
                del self.stack[i:]
                break
    def handle_data(self,data):
        self.text.append((data,[x["attrs"].get("id") for x in self.stack]))

def ancestor(entry,id):
    return any(x["attrs"].get("id")==id for x in entry["ancestors"])

def closed_disclosures(entry):
    return [x["attrs"].get("id") for x in entry["ancestors"] if x["tag"]=="details" and "open" not in x["attrs"]]

# Existing owner-private route aliases documented by source layout. The January 1
# manual replay is not checked into this public source checkout, so preserve but
# do not represent it as locally verified. Never inspect private artifacts.
ALIASES={
 "claim-lab/":"claim-lab/index.html",
 "experiments/":"experiments/index.html",
 "experiments/author-trial/":"author-trial/index.html",
 "experiments/status-trial/":"status-trial/index.html",
 "explorer/":"explorer/index.html",
 "notebook/":"notebook/index.html",
 "questions/":"questions/index.html",
 "relations/":"relations/index.html",
 "research/clinical-reliability/":"applied-research/index.html",
 "research/decision-revision/":"decision-revision/index.html",
 "research/reader-diagnostic/":"reader-diagnostic/index.html",
 "research/changes/":"change-triage/index.html",
 "research/packet-diagnostic/":"packet-diagnostic/index.html",
 "research/release-inventory/":"release-inventory/index.html",
 "research/recovery-diagnostic/":"recovery-diagnostic/index.html",
 "experiments/memory-regression/":"memory-regression/index.html",
 "source-audit/":"source-audit/index.html",
 "source-coverage/":"source-coverage/index.html",
 "themes/":"themes/index.html",
 "trends/":"temporal/index.html",
}
QUICK_TASKS={
 "browse complete inventory":"explorer/",
 "start investigation":"notebook/",
 "choose algorithm":"#method-guide",
 "inspect controlled experiment":"experiments/",
 "inspect reader diagnostic":"research/reader-diagnostic/",
}
PROGRESSIVE_TASKS={
 "check version example":("research/decision-revision/","investigate-examples"),
 "check policy counterevidence":("source-audit/","investigate-examples"),
 "audit bad-claim discrimination":("claim-lab/","investigate-examples"),
 "inspect status trial":("experiments/status-trial/","build-examples"),
 "inspect author trial":("experiments/author-trial/","build-examples"),
}

class StartHere(unittest.TestCase):
    def setUp(self):
        self.html=(HERE/"index.html").read_text()
        self.page=Structure(self.html)
    def test_capture_status_before_orientation(self):
        assert self.html.index('id="capture-health"')<self.html.index('class="hero start-hero"')<self.html.index('id="start-here"')
        manifest=json.loads((PREVIEW/"explorer/corpus_manifest.json").read_text())
        health="".join(value for value,ids in self.page.text if "capture-health" in ids)
        self.assertEqual(manifest["snapshots"][-1]["date"],"2027-01-01")
        self.assertTrue(manifest["snapshots"][-1]["completed_at"].startswith("2027-01-01T18:40"))
        self.assertIn("Jan 1, 2027 · 18:40 UTC",health)
        self.assertIn("DEGRADED",health)
        self.assertIn("five degraded collections",health)
        self.assertEqual(len(manifest["snapshots"]),5)
        self.assertTrue(all(s["status"]=="degraded" and any(i["source"]=="Import AI" and i["status"]=="failed" for i in s["issues"]) for s in manifest["snapshots"]))
        for count in [manifest["counts"]["unique_observations"],manifest["counts"]["identities"]]:
            self.assertIn(f"{count:,}",health)
        self.assertIn("Jan 2 source readings are later checks, not a fresh collection",health)
    def test_all_old_routes_and_anchor_targets(self):
        baseline=set(json.loads((HERE/"start_route_baseline.json").read_text())["destinations"])
        destinations={e["attrs"]["href"] for e in self.page.links}|{e["attrs"]["action"] for e in self.page.forms}
        daily=json.loads((HERE/"daily_source_preview.json").read_text())
        daily_public={source["url"] for item in daily["current"] + daily["research"] + daily["items"] + daily["field_notes"] for source in item["sources"]}|{daily["coverage_source"]["url"]}
        daily_routes=daily_public|{daily["previous"]["url"],"#daily-title","#daily-research","#daily-engineering"}
        self.assertEqual(destinations-baseline,{"#method-guide","research/changes/","research/packet-diagnostic/","research/release-inventory/","research/recovery-diagnostic/","experiments/memory-regression/"}|daily_routes)
        self.assertTrue(baseline<=destinations)
        for dest in destinations:
            if dest.startswith("#"):
                self.assertIn(dest[1:],self.page.ids)
            elif dest in ALIASES:
                self.assertTrue((PREVIEW/ALIASES[dest]).is_file(),dest)
            elif dest=="wide/":
                self.assertTrue((ROOT/"replays/2026-12-30-wide/index.html").is_file())
            elif dest in {"replays/2026-12-29/","replays/2026-12-30/"}:
                self.assertTrue((ROOT/dest/"index.html").is_file())
            elif dest in {"replays/2027-01-01/",daily["previous"]["url"]}:
                continue  # owner-private manual routes; public source missing
            elif dest in daily_public:
                continue  # exact supplied public source references, no live fetch
            else:
                self.assertTrue(dest.startswith("https://arxiv.org/"),dest)
    def test_latest_release_signal_public_inventory_and_single_link(self):
        inventory=json.loads((PREVIEW/"release-inventory/aggregate.json").read_text())
        latest=inventory["snapshots"][-1]["release_inventory"]
        first=latest["first_seen_in_selected_window"]
        repeat=latest["reobserved_contiguous"]+latest["reobserved_after_gap"]
        assert (latest["memberships"],first,repeat,latest["reobserved_contiguous"],latest["reobserved_after_gap"])==(135,28,107,104,3)
        assert self.html.count('href="research/release-inventory/"')==1
        assert self.html.index('class="latest-release-signal"')<self.html.index('id="start-here"')
        assert "28 first seen here, 107 reobserved (104 contiguous, 3 after a gap) among 135 captured identities" in self.html
        assert "Launch dates and live availability unknown" in self.html
        assert self.html.count('href="research/recovery-diagnostic/"')==1

    def test_task_paths_without_hidden_primary_actions(self):
        for task,dest in QUICK_TASKS.items():
            candidates=[x for x in self.page.links if x["attrs"]["href"]==dest and ancestor(x,"start-here")]
            self.assertEqual(len(candidates),1,task)
            self.assertFalse(closed_disclosures(candidates[0]),task)
        # The methods anchor target remains visible even though exact individual
        # receipt proofs use native disclosures; no JS fragment hack.
        self.assertFalse(closed_disclosures(self.page.ids["method-guide"]))
        self.assertIn("method-guide",self.page.ids)
        self.assertEqual([e["attrs"]["action"] for e in self.page.forms],["explorer/"])
        self.assertEqual(self.page.ids["q"]["attrs"]["name"],"q")
        self.assertIn('name="mode" value="ranked"',self.html)
        for task,(dest,container) in PROGRESSIVE_TASKS.items():
            matches=[e for e in self.page.links if e["attrs"]["href"]==dest]
            self.assertTrue(any(container in closed_disclosures(e) for e in matches),task)
            self.assertEqual(self.page.ids[container]["tag"],"details")
        self.assertNotIn("<script",self.html)

if __name__=="__main__":
    unittest.main()
