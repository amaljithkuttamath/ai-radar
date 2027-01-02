"""Extra deterministic routing counterexamples; run as module from repo root."""
import json
from dataclasses import asdict
from radar_next.evals import temporal_lexical_v2 as v2
from radar_next.evals.independent_redteam_retrieval_runner import record
from radar_next.evals.retrieval_benchmark import bm25,sha
from radar_next.evals.temporal_lexical import temporal_rank
from pathlib import Path
c="2027-01-01T18:00:00Z"
rows=[record('a','repo:team/bluewidget','Blue Widget','2026-12-28','performance speed and latency'),record('b','repo:team/redwidget','Red Widget','2026-12-29','performance speed latency')]
queries=['What is the difference between Blue Widget and Red Widget?', 'Blue Widget and Red Widget latency comparison', 'Blue Widget since Dec 28', 'Blue Widget December 2026','Blue Widget 2026-12-28 and 2027-02-01']
print(json.dumps({"v2_sha256":sha(Path(v2.__file__).read_bytes()),"cutoff":c,"rows":rows,"queries":[{"query":q,"intent":asdict(v2.parse_intent(q,c)),"bm25":bm25(rows,q),"v1":temporal_rank(rows,q,c),"v2":v2.temporal_rank(rows,q,c)} for q in queries]},indent=2,default=str))
