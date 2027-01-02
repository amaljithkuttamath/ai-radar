"""Public-source selective retrospective editorial demonstration; no source fetch."""
import json
from hashlib import sha256
from pathlib import Path

from radar_next.editorial_issue import assemble_issue, digest, group_events

HERE = Path(__file__).resolve().parent
START = "2027-01-01T18:40:36.642327Z"
# Public arXiv recheck was performed in this prototype after the earlier scan.
END = "2027-01-02T10:57:39Z"
SCAN_BOUND = "2027-01-02T10:53:00Z"
BASE_COMMIT = "494725834f2199c752b765ddc26b86cce3c5b874"
BASE_SHA256 = "8b606a93443207c24dcbe9783bf6fbd04cb36c799c6785245379064ff1cc4247"
BASE_FILENAME = "prior_public_preview_v34.json"


def load_prior_preview(path=HERE / BASE_FILENAME):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != BASE_SHA256:
        raise ValueError("prior public preview fixture differs from pinned exact bytes")
    return json.loads(raw)


OLD_PREVIEW = load_prior_preview()


def source(rid, url, kind, when, precision, support, bound=SCAN_BOUND, role="primary", occurrence_id=None):
    return {"receipt_id": rid, "url": url, "role": role, "support_role": "occurrence" if occurrence_id else "context",
            "occurrence_id": occurrence_id, "time_field": kind, "source_time": when,
            "precision": precision, "observed_by": bound, "observation_precision": "upper_bound",
            "support": support, "source_status": "public_source_read"}


def event(key, topic, title, prior, new, consequence, scope, limits, kind, when, precision, receipts):
    result = dict(zip(("event_id", "topic", "title", "previous_state", "new_state", "consequence", "scope",
                     "limitations", "event_type", "event_time", "precision", "receipts"),
                    (key, topic, title, prior, new, consequence, scope, limits, kind, when, precision, receipts)))
    result["anchor_occurrence_id"] = key + ":anchor"
    return result


def candidate_rows():
    when = "2027-01-02T00:36:48Z"
    # One event family; two distinct follow-up source records, not two incidents.
    codex = event("codex-privacy-remediation", "Agent privacy", "Codex privacy report: new follow-up, unresolved safeguards",
                  "The Dec 31 issue reporter described four live network observations in controlled synthetic-workspace Linux tests, two with same-turn native analytics disabled flags. HTTP 200 acceptance was reported, not actual credential disclosure or retention/training.",
                  "At 00:36 UTC a Jan 2 auditor comment asks for per-user receipts/deletion visibility and raises retention concerns. In a separate 04:01 UTC issue, a reporter says old raw-diff identifiers were not found in the updated Windows bundle; distinct Git-state code remains.",
                  "Enterprise agent privacy: verify opt-out and inspect evidence before treating the boundary as resolved.",
                  "Dec 31 controlled synthetic-workspace Linux report; Jan 2 auditor comment and separate limited Windows static inspection/post-update logs.",
                  "No verified new breach or recorded successful specific post-update submission. Earlier raw-diff mitigation was reported, not independently verified here; the remaining Git-state, opt-out gating and deletion questions lack vendor-verified resolution in this packet. The absence of a log result is not proof of absence.",
                  "followup", when, "timestamp", [source("codex-comment", "https://github.com/openai/codex/issues/71902#issuecomment-8294833502",
                                                          "followup", when, "timestamp", "Auditor comment requests per-user receipts/deletion visibility and raises local storage and retention concerns; earlier EU exports reportedly excluded payloads/sessions, not independent verification of user data.",
                                                          occurrence_id="codex-privacy-remediation:anchor"),
                                                  source("codex-dec31-context", "https://github.com/openai/codex/issues/71902", "published", "2026-12-31", "day",
                                                         "Original Linux synthetic-workspace report: four live network observations, including two same-turn native analytics disabled flags; HTTP 200 acceptance reported, no real credential disclosure or retention/training established.")])
    second = {**codex, "receipts": [source("codex-windows-followup", "https://github.com/openai/codex/issues/72162", "followup",
                                        "2027-01-02T04:01:59Z", "timestamp", "Reporter describes Windows static bundle inspection: old raw-diff identifiers not found, distinct Git-state code remains. Limited post-update logs show no successful specific submission; no opt-out bypass confirmed.",
                                        occurrence_id="codex-privacy-remediation:windows-followup")]}
    abdate = "2026-12-31T07:26:24Z"
    ab = event("abforge", "Evaluation", "ABForge tests whether models can design controlled ablations",
               "Qwen-3-8B base scored 45.8 on objective identification and 51.8 on experiment synthesis.",
               "Ab Forge-8B scored 59.2 and 67.8 on the same fixed 200-instance subset; removing audit-in-the-loop training synthesis reduced task 2 by 10.3 points.",
               "Worth inspecting the separation of target identification from test design and comparing against a matched judge/workload before adopting.",
               "Dec 31 arXiv v1 author report, fixed 200-instance Ablation-Eval subset.",
               "The main numbers are LLM-judged, not execution validity; baseline decoding uses temperature 1.0, trained model greedy.",
               "submitted", abdate, "timestamp", [source("abforge-v1", "https://arxiv.org/html/2612.49973v1", "submitted", abdate,
                                                         "timestamp", "Table 2 and 3: base versus full model and removal of audit-in-the-loop; different decoding.", END, occurrence_id="abforge:anchor")])
    webdate = "2026-12-28T06:59:09Z"
    web = event("webprogrambench", "Agent evaluation", "webProgramBench checks more than a visual clone",
                "Earlier reconstruction evaluations can rely on visual similarity or partial functional checks.",
                "The authors report 40 apps and 14,302 verified executable tests spanning interface, service and persistence; none of five evaluated models hit 95% on any app.",
                "A useful reference for stronger end-to-end agent acceptance tests.",
                "Submitted Dec 28, revised Dec 29 11:24:37 UTC; author-reported application reconstruction without source access.",
                "Not a new Jan 2 paper, not a general claim about all coding tasks or agents.", "submitted", webdate,
                "timestamp", [source("webprogrambench-v1", "https://arxiv.org/abs/2612.44359v1", "submitted", webdate,
                                     "timestamp", "arXiv submission history identifies first submission.", END, occurrence_id="webprogrambench:anchor"),
                              source("webprogrambench-v2", "https://arxiv.org/abs/2612.44359v2", "revised",
                                     "2026-12-29T11:24:37Z", "timestamp", "Abstract reports cross-layer test counts and five-model result; version history gives Dec 29 revision.", END, occurrence_id="webprogrambench:v2")])
    old = OLD_PREVIEW["items"] + OLD_PREVIEW["research"]
    times = {"magi2": ("merged", "2027-01-02"), "hermes": ("released", "2027-01-01"),
             "opencode": ("released", "2027-01-01"), "llamacpp": ("released", None),
             "confrac": ("published", "2027-01-02"), "tots": ("published", "2027-01-02")}
    priors = {"magi2": "Existing base and previous 16-step preset.", "hermes": "Overflow could involve extra summarization and retry sleep.",
              "opencode": "Bundled server 2.7.0 supports the standard URL/QR pairing path.",
              "llamacpp": "Earlier loader and template behavior before the listed prerelease changes.",
              "confrac": "Base R3 author-reported HumanEval was 20/164.",
              "tots": "Checkpoint 8 had lower validation loss."}
    old_rows = []
    for a in old:
        kind, d = times[a["id"]]
        precision = "day" if d else "unknown"
        refs = [source(a["id"] + ":" + str(i), s["url"], kind if i == 0 and d else "unknown",
                       d if i == 0 else None, precision if i == 0 else "unknown", a["finding"],
                       occurrence_id=a["id"] + ":anchor" if i == 0 and d else None)
                for i, s in enumerate(a["sources"])]
        old_rows.append(event(a["id"], "Engineering" if a in OLD_PREVIEW["items"] else "Research notes", a["title"],
                              priors[a["id"]], a["finding"], a["why"], a["event"], a["limit"], kind, d, precision, refs))
    return [codex, second, ab, web, *old_rows]


def build():
    rows = candidate_rows()
    # Transcribed contextual editor labels, NOT the reviewer's signed exact-event
    # response; independent exact-packet review remains pending. No model judges.
    labels = {"codex-privacy-remediation": ("major", True, "Strong relevance to daily Codex use and enterprise privacy; new follow-up, not incident."),
              "abforge": ("worth_reading", False, "Substantive eval technique, old source date."),
              "webprogrambench": ("worth_reading", False, "Relevant cross-layer agent evaluation, older paper."),
              "magi2": ("tape", False, "Niche implementation, not measured performance gain."),
              "hermes": ("tape", False, "Small scoped canary update."),
              "opencode": ("tape", False, "Experimental client compatibility note."),
              "llamacpp": ("tape", False, "Small scoped prerelease fixes; occurrence timestamp/day not established here."),
              "confrac": ("hold", False, "Weak consequence compared with enterprise-agent/privacy and eval reports."),
              "tots": ("hold", False, "Weak consequence; author-specific checkpoint note.")}
    reviews = []
    for row in group_events(rows):
        tier, material, reason = labels[row["event_id"]]
        reviews.append({"event_id": row["event_id"], "event_sha256": digest(row), "reviewer": "separate-editor-label-transcription",
                        "review_origin": "transcribed_editorial_label", "tier": tier, "reason": reason,
                        "supports_delta": True, "supports_scope": True, "material_consequence": material,
                        "primary_occurrence_reviewed": row["precision"] != "unknown", "dedup_reviewed": True})
    result = assemble_issue(window_start=START, cutoff=END, candidates=rows, reviews=reviews, claimed_writer="prototype-writer",
                            coverage={"status": "selective", "checked": ["Supplied GitHub and paper receipts", "Prior public preview", "arXiv source recheck"],
                                      "gaps": ["Jan 2 ordinary archive pending", "All five prior captures degraded", "Selective source scan, not a global census", "Per-source observation times not retained; upper bounds only"]})
    return {"schema": "editorial-comparison-demonstration-v1", "prior_public_preview_sha256": digest(OLD_PREVIEW),
            "prior_public_preview_provenance": {"base_commit": BASE_COMMIT, "fixture": BASE_FILENAME,
                                                "raw_sha256": BASE_SHA256},
            "prior": {"lead": OLD_PREVIEW["title"], "research_notes": [a["id"] for a in OLD_PREVIEW["research"]],
                      "engineering_notes": [a["id"] for a in OLD_PREVIEW["items"]]},
            "scope": "Open development on selected public source summaries and context-separated same-family editorial labels; not authenticated, held out or learned accuracy. This draft is not publication eligible.",
            "candidate": result}


if __name__ == "__main__":
    print(json.dumps(build(), ensure_ascii=False, indent=2))
