"""Distillation: load scored items in WINDOW, send them to a model with distill/digest.md
as the system prompt, write reports/<date>-digest.md.

Backend-agnostic. Set RADAR_MODEL_BACKEND:
  auto       -> anthropic if ANTHROPIC_API_KEY, else openai if OPENAI_API_KEY, else
                template (default in CI)
  anthropic  -> uses ANTHROPIC_API_KEY (synthesis quality)
  openai     -> the shared provider (llm.py): RADAR_LLM_BASE_URL + RADAR_LLM_API_KEY,
                one OpenAI-compatible endpoint used by synthesis AND the grader. A
                gateway such as OpenRouter serves many model families through it, which
                is what lets one account satisfy the grader's separation rule.
  ollama     -> uses local http://localhost:11434 (cheap)
  template   -> no model; deterministic digest assembled from the scored items
  dryrun     -> no model; dumps the assembled prompt for inspection (default locally)
  github     -> RETIRED, see below. Accepted and redirected so old configs still run.

GitHub Models was fully retired on 2026-07-30 (announced 2026-06-16, brownouts on
07-16 and 07-23). `models.github.ai/inference` now returns `410 Gone` for both
chat completions and embeddings, permanently. This pipeline ran on it as the
default CI backend, so distill failed on every run from 2026-07-31 and published
no digest for ten days while collect-corpus stayed green.

Two things changed as a result, and both matter more than the endpoint swap:

  * A permanent backend failure now DEGRADES to the template digest instead of
    killing the run. Ten days of nothing was not caused by the retirement — it
    was caused by an uncaught exception on a code path with no fallback. A dead
    provider should cost quality, not the entire product.

  * The degraded digest says so, in the digest itself. A reader must be able to
    tell a synthesized brief from an assembled list; silently shipping the
    latter under the former's name is the `X2 instrument_honesty` failure the
    rubric exists to catch.

Run: python -m distill.synthesize
"""

from __future__ import annotations
import html
import os
import re
import sys
import json
import time
import urllib.request
import urllib.error
import urllib.parse
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from collectors.common import ROOT, PROJECT_ROOT, parse_window, timestamp, validate_item  # noqa: E402
from distill import news  # noqa: E402
from distill.delta import _load_state, compute_delta, save_state, story_arcs  # noqa: E402
from distill.focus import active_terms as _focus_active_terms, _term_hit, _blob as _focus_blob  # noqa: E402
from distill.cluster import cluster_items  # noqa: E402
from distill.diversity import diversify  # noqa: E402
from radar.storage import atomic_text, atomic_json
import llm  # noqa: E402  (leaf: provider config shared with grader/)

WINDOW = os.environ.get("WINDOW", "48h")
MAX_ITEMS = int(os.environ.get("MAX_ITEMS", "10"))
MARKET = os.environ.get("MARKET", "off").lower() == "on"
THRESHOLD = int(os.environ.get("INCLUDE_THRESHOLD", "2"))
_REQUESTED_BACKEND = os.environ.get("RADAR_MODEL_BACKEND", "dryrun").lower()

# HTTP codes no amount of retrying or payload-shrinking can fix. 410 is the one that
# bit us (a retired product), but a revoked key (401) or a deleted model (404) fail
# exactly as permanently, and all of them should degrade rather than abort.
PERMANENT_HTTP = frozenset({400, 401, 403, 404, 410})

# Backends that reach a model over the network, and therefore can fail permanently.
_MODEL_BACKENDS = frozenset({"anthropic", "openai", "ollama"})


def resolve_backend(requested: str, env: dict | None = None) -> tuple[str, str | None]:
    """(backend, note). `note` is a human-facing warning, or None when nothing surprising
    happened. Pure so the selection rules are testable without touching the network.

    `github` is accepted rather than rejected. Hard-failing on it would break every
    existing config — distill.yml, the README, anyone's shell — and re-create the
    outage it is meant to end. It redirects, loudly.
    """
    env = os.environ if env is None else env
    if requested == "github":
        chosen, _ = resolve_backend("auto", env)
        return chosen, (
            "RADAR_MODEL_BACKEND=github is retired (GitHub Models shut down "
            f"2026-07-30); using '{chosen}'. Set the variable explicitly to silence this."
        )
    if requested != "auto":
        return requested, None
    # The shared provider comes first: one base URL + one key serves synthesis and the
    # grader alike, and it is the configuration the docs and `python3 -m llm` describe.
    if env.get("RADAR_LLM_BASE_URL") and (env.get("RADAR_LLM_API_KEY") or env.get("OPENAI_API_KEY")):
        return "openai", None
    # Direct-vendor keys, still supported for anyone who had them before the unification.
    if env.get("ANTHROPIC_API_KEY"):
        return "anthropic", None
    if env.get("OPENAI_API_KEY"):
        return "openai", None
    # Neither key. Still has to publish something: the template digest is a real digest —
    # scored items, observed signals, no invented prose — just not a synthesized one.
    return "template", (
        "no model provider configured (set RADAR_LLM_BASE_URL + "
        "RADAR_LLM_API_KEY); falling back to the template backend "
        "(deterministic, no synthesis)"
    )


BACKEND, _BACKEND_NOTE = resolve_backend(_REQUESTED_BACKEND)
if _BACKEND_NOTE:
    print(f"[distill] {_BACKEND_NOTE}", file=sys.stderr)
SCORED = ROOT / "data" / "scored"
ENRICHED = ROOT / "data" / "enriched"
SPEC = (PROJECT_ROOT / "distill" / "digest.md").read_text()

# Payload caps. These were sized around GitHub Models' ~16k-token INPUT ceiling, which is
# why the per-backend override table existed (github: 24 candidates / 360 summary chars).
# That backend is gone and every remaining one takes a far larger prompt, so the table is
# empty and everything gets the roomy default. The 413 shrink ladder in
# `synthesize_with_fallback` stays regardless — it is the generic defence against a
# provider-specific input limit, and the next backend will have one too.
# Overridable via env for tuning.
_PER_BACKEND_CAND: dict[str, int] = {}
_PER_BACKEND_SUMMARY: dict[str, int] = {}
_CAND_DEFAULT = _PER_BACKEND_CAND.get(BACKEND, 60)
_SUMMARY_DEFAULT = _PER_BACKEND_SUMMARY.get(BACKEND, 600)
MAX_CANDIDATES = int(os.environ.get("MAX_CANDIDATES", _CAND_DEFAULT))
SUMMARY_CHARS = int(os.environ.get("SUMMARY_CHARS", _SUMMARY_DEFAULT))

# Reserve main-list slots for non-research so hardware/releases (which score lower than
# research papers structurally) aren't crowded out. 0/0 reverts to research-only behavior.
HARDWARE_SLOTS = int(os.environ.get("HARDWARE_SLOTS", "2"))
RELEASE_SLOTS = int(os.environ.get("RELEASE_SLOTS", "5"))

# Carryover budget. Items the radar is already tracking (distill/track.py) re-enter the
# candidate pool with freshly observed traction. They get a small reserved slice so the digest
# stays mostly about what's new — but when the fresh window is thin, that slice widens to
# QUIET_FLOOR. A quiet collection day is precisely when a radar should fall back on what it is
# already watching; the alternative, historically, was publishing a digest with zero items.
CARRYOVER_SLOTS = int(os.environ.get("CARRYOVER_SLOTS", "4"))
QUIET_FLOOR = int(os.environ.get("QUIET_FLOOR", "6"))

# How many ranked movers to send per bucket. The model only writes a sentence or two for the
# "What changed" section, so it needs counts + a ranked sample, not every mover serialized in
# full. A busy 7d window can mark 300+ items "new"; dumping them all blew past GitHub Models'
# ~16k-token input ceiling (HTTP 413). This caps the MOVERS block losslessly for the report's
# purposes: exact counts and category breakdowns are preserved; only the long tail of
# per-item detail (which never reaches the digest) is summarized away.
MOVERS_TOP = int(os.environ.get("MOVERS_TOP", "30"))


def _build_provenance(i: dict) -> str:
    """Assemble a concise, deterministic provenance string from available item signals.
    Omits any field that is missing or zero — never fabricates information."""
    parts: list[str] = []
    # Score reasons from heuristic (e.g. 'frontier/strong-group authorship')
    for r in i.get("score_reasons") or []:
        if r:
            parts.append(r)
    # Traction figures — only emit non-zero values
    sig = i.get("signals") or {}
    gh = sig.get("gh_stars") or 0
    hf_up = sig.get("hf_upvotes") or 0
    hn = sig.get("hn_points") or 0
    if gh:
        parts.append(f"{gh} gh_stars")
    if hf_up:
        parts.append(f"{hf_up} hf_upvotes")
    if hn:
        parts.append(f"{hn} hn_points")
    # FOCUS term hits — which specific term matched
    if i.get("focus_match"):
        try:
            blob = _focus_blob(i)
            terms = _focus_active_terms()
            hit_terms = [t for t in terms if _term_hit(t, blob)]
            if hit_terms:
                parts.append("matches FOCUS:" + ",".join(hit_terms[:3]))
            else:
                parts.append("matches FOCUS")
        except Exception:
            parts.append("matches FOCUS")
    return " · ".join(parts) if parts else ""


def _shown_before() -> dict:
    """URL -> date of the first published digest that linked it. Empty when there is no
    archive (previews in a fresh root, tests)."""
    try:
        from distill import frontpage

        return frontpage.first_seen(frontpage.load_digests(ROOT / "reports"))
    except (OSError, ValueError):
        return {}


def load_scored() -> list[dict]:
    # Enforce the window on read too: synthesize can be run independently of score.py, so
    # don't trust data/scored/ to contain only in-window items.
    cutoff = datetime.now(timezone.utc) - parse_window(WINDOW)
    items = []
    if SCORED.exists():
        for p in SCORED.glob("*.json"):
            try:
                it = validate_item(json.loads(p.read_text(encoding="utf-8")))
                fetched = timestamp(it["fetched"])
            except (OSError, ValueError) as exc:
                print(f"[distill] skipped {p.name}: {exc}", file=sys.stderr)
                continue
            if cutoff <= fetched <= datetime.now(timezone.utc) + timedelta(minutes=5):
                items.append(it)
    # Order like a news page: importance x freshness x relevance (distill/news.py). The
    # integer score still gates routing; it just no longer decides the order on its own,
    # which is what kept evergreen repositories at the top edition after edition.
    news.annotate(items, _load_state(), datetime.now(timezone.utc).date(), _shown_before())
    items.sort(key=news.news_key, reverse=True)
    return items


def load_enriched() -> dict[str, dict]:
    """Per-item enrichment briefs from the (optional) enrich stage, keyed by item id.
    Empty when RADAR_AGENT never ran — synthesis then behaves exactly as before."""
    out: dict[str, dict] = {}
    if os.environ.get("RADAR_AGENT", "off").lower() != "on" or BACKEND in {"dryrun", "template"}:
        return out
    cutoff = datetime.now(timezone.utc) - parse_window(WINDOW)
    if ENRICHED.exists():
        for p in ENRICHED.glob("*.json"):
            try:
                e = json.loads(p.read_text())
            except Exception:
                continue
            if not isinstance(e, dict):
                continue
            try:
                fresh = timestamp(e.get("enriched_at")) >= cutoff
            except ValueError:
                continue
            if fresh and e.get("item_id"):
                out[e["item_id"]] = e
    return out


def build_prompt(
    items: list[dict],
    _strip_briefs: bool = False,
    max_candidates: int | None = None,
    summary_chars: int | None = None,
) -> tuple[str, str, int]:
    # max_candidates / summary_chars let the 413 fallback shrink the request below the
    # backend's input ceiling. Default to the module caps when unset.
    max_candidates = MAX_CANDIDATES if max_candidates is None else max_candidates
    summary_chars = SUMMARY_CHARS if summary_chars is None else summary_chars
    enriched = load_enriched()
    # Fresh (first seen this window) vs carryover (already on the radar, re-observed today).
    # The category quotas below are about balancing *today's* collection, so they run over
    # fresh items only; carryovers get their own budget afterwards.
    fresh = [i for i in items if not i.get("carryover")]
    carried = [i for i in items if i.get("carryover")]
    # Reserve category coverage, then backfill every unused slot. Diversifying the
    # whole ranked pool first avoids leaving holes after near-duplicate removal.
    eligible = [i for i in fresh if (i.get("score") or 0) >= 1]
    if any("news_rank" not in i for i in items):
        news.annotate(items, _load_state(), datetime.now(timezone.utc).date(), _shown_before())
    eligible.sort(key=news.news_key, reverse=True)
    eligible = diversify(eligible)
    reserved = []
    for category, slots in (("hardware", HARDWARE_SLOTS), ("releases", RELEASE_SLOTS)):
        reserved.extend([i for i in eligible if i["category"] == category][:slots])
    chosen = reserved[:max_candidates]
    selected_ids = {i["id"] for i in chosen}
    chosen.extend(i for i in eligible if i["id"] not in selected_ids)
    chosen = chosen[:max_candidates]

    # Carryover slice, widened when today's collection was quiet (see CARRYOVER_SLOTS).
    slots = CARRYOVER_SLOTS if len(chosen) >= QUIET_FLOOR else max(CARRYOVER_SLOTS, QUIET_FLOOR - len(chosen))
    carried.sort(key=news.news_key, reverse=True)
    chosen += carried[:slots]
    chosen.sort(key=news.news_key, reverse=True)  # model sees a single ranked list
    # Diversity pass: collapse near-duplicate titles (e.g. Foo-1.0-9B / -35B / -GGUF)
    # and cap items-per-source so one lab's release sweep can't dominate the digest.
    # Applied AFTER category quotas + ranking so higher-signal exemplars survive.
    chosen = diversify(chosen)

    compact = []
    for i in chosen:
        sig = i.get("signals") or {}
        prov = _build_provenance(i)
        # Secondary artifact links (github / project page) the collectors captured. The spec
        # REQUIRES surfacing these as visible links, so they must reach the model.
        links = {k: v for k, v in (i.get("links") or {}).items() if v}
        row = {
            "id": i["id"],
            "observed_at": i.get("fetched"),
            "title": i["title"],
            "url": i["url"],
            "source": i["source"],
            "category": i["category"],
            "score": i["score"],
            "reasons": i.get("score_reasons", []),
            "focus_match": i.get("focus_match", False),
            "summary": (i.get("raw_summary") or "")[:summary_chars],
            "published": i.get("published"),
            "project_age_days": i.get("project_age_days"),
            "fetched": i.get("fetched"),
            # Promote traction to explicit named fields so the spec can REQUIRE citing them
            # (buried inside `signals` the model flattens them into "growing interest").
            "hf_upvotes": sig.get("hf_upvotes") or 0,
            "gh_stars": sig.get("gh_stars") or 0,
            "hn_points": sig.get("hn_points") or 0,
            "reddit_score": sig.get("reddit_score") or 0,
            "hf_likes": sig.get("hf_likes") or 0,
            "hf_downloads": sig.get("hf_downloads") or 0,
        }
        # Reader-facing news signals (distill/news.py). first_seen / days_on_radar tell the
        # model what is genuinely new; news_rank is the order it should keep.
        row["news_rank"] = i.get("news_rank", 0.0)
        row["first_seen"] = i.get("first_seen", "")
        row["days_on_radar"] = i.get("days_on_radar", 1)
        row["new_to_radar"] = bool(i.get("new_to_radar"))
        row["seen_before"] = bool(i.get("seen_before"))
        row["momentum"] = i.get("momentum", 0.0)
        row["lab_release"] = bool(i.get("lab_release"))
        if links:
            row["links"] = links
        if prov:
            row["provenance"] = prov
        if i.get("carryover"):
            # Tell the model this is a carryover so it can route it to "Still developing"
            # rather than presenting a week-old item as today's news. traction_delta is the
            # magnitude change since we started tracking: positive means still climbing.
            row["carryover"] = True
            row["runs_tracked"] = i.get("streak", 1)
            row["first_seen"] = i.get("first_seen", "")
            row["traction_delta"] = i.get("traction_delta", 0)
        if not _strip_briefs:
            e = enriched.get(i["id"])
            if e and e.get("brief") and e.get("observed_at") == i.get("fetched"):
                # A generated brief is interpretation, not replacement source evidence.
                row["brief"] = e["brief"][:summary_chars]
        compact.append(row)
    system = SPEC
    today = f"{datetime.now(timezone.utc):%Y-%m-%d}"
    # Movers vs. the previous run — turns a standalone digest into a radar. Computed over the
    # full scored set (not just `chosen`) so a climbing item that fell out of the cut still
    # registers. Empty/first-run delta degrades to no "What changed" section.
    delta = compute_delta(items)
    delta_note = (
        "\n\nMOVERS since the previous run (use `climbing` and `cooled` to write the 'What changed' "
        "section; if first_run is true, skip that section). Counts are exact; `top` lists the highest-"
        "ranked movers in each bucket (the long tail is summarized to counts):\n"
        + json.dumps(_compact_delta(delta), indent=2)
        + "\n"
    )
    # Story arcs: items with multi-run streak + rising traction. Cap at 10; skip when none.
    arcs = story_arcs()
    arcs_note = ""
    if arcs:
        arcs_note = (
            "\n\nSTORY ARCS (items with rising traction across >= 3 consecutive runs; "
            "evidence for calling an item Climbing; do not write a separate section for them):\n"
            + json.dumps(arcs, indent=2)
            + "\n"
        )
    # Topic clusters: group candidates into emergent themes. Degrade to empty when
    # clustering yields nothing useful, which keeps the main list flat.
    clusters: list[dict] = []
    try:
        clusters = cluster_items(chosen)
    except Exception:
        clusters = []
    clusters_note = ""
    if clusters:
        # Build a compact id->label map for items in a named cluster
        id_to_label: dict[str, str] = {}
        for c in clusters:
            for iid in c.get("item_ids") or []:
                id_to_label[iid] = c["label"]
        clusters_note = (
            "\n\nTOPIC CLUSTERS (candidates about the same theme; use them to avoid picking several "
            "stories that say the same thing. Do not add theme headings to the report):\n"
            + json.dumps(clusters, indent=2)
            + "\n"
        )
    user = (
        f"TODAY={today}  WINDOW={WINDOW}  MAX_ITEMS={MAX_ITEMS}  "
        f"MARKET={'on' if MARKET else 'off'}  INCLUDE_THRESHOLD={THRESHOLD}\n\n"
        f"Date the report {today}. Use ONLY that date in any header; do not infer a date from "
        "your training data or the items.\n\n"
        + delta_note
        + arcs_note
        + clusters_note
        + "\nHere are the scored candidate items (JSON). Produce the digest per the spec. "
        "The traction score is 0–5 from observable signals. Preserve the supplied score; "
        "explain its evidence without adding model-awarded points. "
        "Items with focus_match=true are in a FOCUS area — use that ONLY as a re-rank boost "
        "for ordering and relevance, never added to the score. Skip low-signal items rather "
        "than padding.\n"
        "Items with carryover=true are NOT new: the radar has been tracking them for "
        "`runs_tracked` runs since `first_seen`, and their traction figures were re-observed "
        "just now. Put them under 'Still developing', unless "
        "traction_delta is strongly positive — a carryover that is still climbing hard has "
        "earned a main-list slot. Never describe a carryover as new.\n"
        "Candidates are already in news order (news_rank: importance x freshness x "
        "relevance). Keep that order. Lead the main list with new_to_radar items. Items with "
        "seen_before=true have been on the radar for days_on_radar days: put them under "
        "'Still developing' unless their momentum is clearly positive, or unless fewer than "
        "three newer items qualify for the main list. A candidate with lab_release=true is a "
        "frontier lab's own announcement: it qualifies for the main list at score 1.\n\n"
        f"CANDIDATES_JSON\n{json.dumps(compact, indent=2)}"
    )
    return system, user, len(compact)


def _compact_delta(delta: dict, top: int = MOVERS_TOP) -> dict:
    """Condense the movers delta for the prompt without losing reader-visible signal.
    Keeps the exact per-bucket count plus the highest-scoring sample of each bucket as the
    rows the delta actually stores (title/url/score, and score/mag deltas for climbing/
    cooled). The digest's 'What changed' section is a sentence or two, so the full per-item
    dump — which can be 300+ objects on a busy window and overflow the model's ~16k input
    limit — is unnecessary. Counts stay exact; only the long tail of rows is dropped."""
    out: dict = {"first_run": delta.get("first_run")}
    for bucket in ("new", "climbing", "cooled"):
        rows = [x for x in (delta.get(bucket) or []) if isinstance(x, dict)]
        # Sort by the strongest signal each bucket carries: score-tier change for
        # climbing/cooled, else raw score. (Delta rows don't carry traction signals, so
        # rank_key can't be used here.)
        rows = sorted(rows, key=lambda r: (r.get("score_delta", 0), r.get("score", 0)), reverse=True)
        out[bucket] = {"count": len(rows), "top": rows[:top]}
    return out


def call_anthropic(system: str, user: str, model: str | None = None) -> str:
    body = json.dumps(
        {
            "model": model or os.environ.get("RADAR_ANTHROPIC_MODEL", "claude-opus-4-8"),
            # Matches llm.MAX_TOKENS. The native Anthropic path does not go through llm.chat,
            # so the two ceilings are set separately and a test asserts they agree — a digest
            # budget that depends on which caller you took is a bug waiting for a provider
            # switch.
            "max_tokens": llm.MAX_TOKENS,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        }
    ).encode()
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=body,
        headers={
            "x-api-key": os.environ["ANTHROPIC_API_KEY"],
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.loads(r.read())
    return "".join(b.get("text", "") for b in data.get("content", []))


def call_openai_compat(
    system: str, user: str, model: str | None = None, deadline: float | None = None
) -> str:
    """The shared provider path — see `llm.py`.

    This used to carry its own base-URL/key/model env vars, mirroring a near-identical
    set in the grader. Providers are no longer divided by responsibility: both stages
    read one `RADAR_LLM_BASE_URL` + `RADAR_LLM_API_KEY` and differ only in which model
    they name, which is the thing the separation fence actually cares about.
    """
    return llm.chat(system, user, model or llm.model_for(llm.SYNTHESIS), deadline=deadline)


# `call_github` lived here until 2026-08. GitHub Models was retired on 2026-07-30 and
# https://models.github.ai/inference returns 410 Gone permanently, so the function is
# deleted rather than kept behind a flag: a helper that dials a dead host is a trap for
# the next person wiring up a backend. History has it if the shape is ever wanted again.
# `call_openai_compat` above is its successor: same free-tier role, no vendor baked in.


def call_ollama(system: str, user: str, model: str | None = None) -> str:
    body = json.dumps(
        {
            "model": model or os.environ.get("RADAR_OLLAMA_MODEL", "qwen3:4b"),
            "system": system,
            "prompt": user,
            "stream": False,
        }
    ).encode()
    req = urllib.request.Request(
        "http://localhost:11434/api/generate", data=body, headers={"content-type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read()).get("response", "")


_DECODER = json.JSONDecoder()


def extract_candidates(user: str) -> list | None:
    """Recover the candidate array `build_prompt` appends to the end of the user message.

    The obvious regex — `\\[\\s*\\{.*\\}\\s*\\]` with DOTALL — is wrong, and wrong in a way
    that only shows up on real data. The prompt carries several top-level JSON blocks
    (MOVERS, story arcs, clusters, then candidates), so a greedy match spans from the first
    to the last and yields a string that is not valid JSON. With an empty delta there is
    only one array and it appears to work, which is why it survived: every test fixture had
    a quiet window. In production it made the template backend emit "Could not parse items
    JSON" — harmless while template was a testing mode, load-bearing now that it is the
    fallback a dead provider degrades to.

    So: walk the top-level array starts from the end and take the last one that actually
    decodes. `raw_decode` stops at the end of the value and ignores trailing text, and a
    literal newline never appears inside a JSON string (it is escaped), so `\\n[` at column
    zero reliably marks a top-level array rather than a nested or quoted one.
    """
    for idx in reversed([m.start() + 1 for m in re.finditer(r"\n\[", user)]):
        try:
            value, _ = _DECODER.raw_decode(user, idx)
        except ValueError:
            continue
        if isinstance(value, list):
            return value
    return None


def plain_text(value: str) -> str:
    """Source text as inert prose: no tags, no bare URLs, no Markdown link syntax.

    The backup edition quotes sources directly, and `validate_report` rightly refuses raw
    HTML and unknown URLs. On 2026-12-18, 12-20 and 12-21 that combination made the safety
    net reject itself: an RSS summary full of `<span>`, a post titled "The <datasette-lite>
    Web Component", and a provider error message that contained the provider's own URL.
    """
    text = re.sub(
        r"</?(?:p|br|div|span|a|b|i|em|strong|ul|ol|li|h[1-6]|img|code|pre|blockquote)\b[^>]*>",
        " ",
        html.unescape(value),
        flags=re.I,
    )
    text = re.sub(r"https?://\S+", "", text)
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"([\\`*\[\]])", r"\\\1", " ".join(text.split()))


def _excerpt(text: str, limit: int = 240) -> str:
    """Cut raw source text at a word boundary, before escaping, so no entity is split."""
    text = " ".join(re.sub(r"<[^>]*>?", " ", html.unescape(text)).split()) if "<" in text else text
    if len(text) <= limit:
        return plain_text(text)
    return plain_text(text[:limit].rsplit(" ", 1)[0]) + "…"


_OBSERVED = (
    ("hf_upvotes", "HF upvotes"),
    ("gh_stars", "GitHub stars"),
    ("hn_points", "HN points"),
    ("hf_likes", "HF likes"),
    ("hf_downloads", "HF downloads"),
    ("reddit_score", "Reddit score"),
)


def call_template(system: str, user: str) -> str:
    """No-model backend: generate a structured report from the top scored items directly.
    Runs without an API key, and is what a permanent backend failure degrades to. It keeps
    the model edition's shape (short list, `### [title](url)`), so every reader page parses it."""
    items = extract_candidates(user)
    if items is None:
        # Loud, because this is the floor. Nothing catches a bad digest below this point.
        print(
            "[distill] template backend could not recover the candidate array from the "
            "prompt; emitting an error digest",
            file=sys.stderr,
        )
        return (
            "# AI Radar — Template Error\n\n"
            "Could not recover the candidate items from the assembled prompt. "
            "This is a bug in `distill/synthesize.py:extract_candidates`, not a "
            "collection failure — the corpus is intact and re-running distill after "
            "a fix will produce the digest.\n"
        )

    # Same routing rule the model gets: a frontier lab's own announcement qualifies at
    # score 1, so the no-model fallback does not bury a launch the model path would lead with.
    main = [
        i
        for i in items
        if (i.get("score") or 0) >= THRESHOLD or (i.get("lab_release") and (i.get("score") or 0) >= 1)
    ]
    main_ids = {id(i) for i in main}
    watch = [i for i in items if (i.get("score") or 0) == max(1, THRESHOLD - 1) and id(i) not in main_ids]
    lines = [
        f"# AI Radar — {datetime.now(timezone.utc):%Y-%m-%d}",
        "",
        f"Today's top {min(len(main), MAX_ITEMS)} stories, in ranked order. No model was available to "
        "explain them, so the descriptions are quoted from the sources.",
        "",
        "## Main list",
        "",
    ]
    if not main:
        lines += [f"_No items scored ≥{THRESHOLD} in this window._", ""]
    for i in main[:MAX_ITEMS]:
        lines += [f"### [{plain_text(i['title'])}]({i['url']}) · {i['score']}/5", ""]
        if summary := _excerpt(i.get("summary") or i.get("brief") or ""):
            lines += [summary, ""]
        counts = [f"{i[key]} {label}" for key, label in _OBSERVED if i.get(key)]
        note = f"From {plain_text(i['source'])}"
        if counts:
            note += " · " + " · ".join(counts)
            if i.get("observed_at"):
                note += f" (observed {i['observed_at']})"
        lines += [note, ""]
    if watch:
        lines += ["## Watch-list", ""]
        lines += [f"- [{plain_text(i['title'])}]({i['url']}) · {plain_text(i['source'])}" for i in watch[:5]]
        lines.append("")
    return "\n".join(lines)


def _log_prompt_stats(system: str, user: str, n_items: int, candidates: int, shrink_level: int) -> None:
    """Log approximate prompt token count and key sizing metrics to stderr.
    Token estimate: len // 4 (industry-standard rough conversion). No deps.
    Format: [distill] prompt ~NNNN tok | candidates=N | shrink_level=N | items=N"""
    tok = (len(system) + len(user)) // 4
    print(
        f"[distill] prompt ~{tok} tok | candidates={candidates} "
        f"| shrink_level={shrink_level} | items={n_items}",
        file=sys.stderr,
    )


def degraded_banner(backend: str, reason: str) -> str:
    """The notice prepended to a digest that lost its synthesis step.

    Load-bearing, not decorative. A degraded digest is an assembled list of scored
    items, not a written brief, and a reader who cannot tell the two apart has been
    misled about what produced the words in front of them — `X2 instrument_honesty`
    in the rubric. It also names the cause, because the alternative is a reader
    concluding the radar got worse rather than that a provider went away.
    """
    return (
        f"> **Degraded run — no model synthesis.** The `{backend}` model did not give a usable "
        f"answer ({plain_text(reason)[:200]}), so nobody has summarized today's stories. The ranking "
        "and the numbers are real; the descriptions are quoted from the sources.\n\n"
    )


# Reasoning models wrap their working in these before answering. Stripped rather than
# trusted-absent, because the pipeline now runs on whatever free model the catalogue
# offers (`llm.auto_model`) and half of those think out loud by default.
_REASONING_BLOCK = re.compile(r"<\s*(think|thinking|reasoning|scratchpad)\s*>.*?<\s*/\s*\1\s*>", re.I | re.S)
# An unclosed opener means the response was cut off mid-thought — everything after it is
# working, not output.
_REASONING_OPEN = re.compile(r"<\s*(?:think|thinking|reasoning|scratchpad)\s*>", re.I)
_DIGEST_H1 = re.compile(r"^#\s+\S.*$", re.M)


class NotADigest(Exception):
    """The model returned 200 and the body is not a digest."""


def usable_digest(raw: str) -> str:
    """Return the digest inside a model response, or raise `NotADigest`.

    This exists because on 2026-08-14, 2026-08-25 and 2026-09-18 the newsletter that
    shipped was the model's own planning notes — 13KB opening "Let me analyze this task
    carefully", truncated mid-sentence, no title, no sections. A reasoning model spent its
    entire token budget thinking, the HTTP call returned 200, and the body was written to
    `reports/` without anyone looking at it. Nothing in the pipeline asked whether a
    successful response was a *digest*; it only asked whether the request succeeded.

    Two recoveries and one refusal:

      * Explicit reasoning blocks (`<think>...</think>`) are removed. A truncated,
        never-closed opener means everything after it is working, so that is dropped too.
      * Prose before the first H1 is dropped. Models routinely narrate before answering,
        and the digest that follows is perfectly good — losing the day over a preamble
        would be its own bug.
      * Whatever is left must actually look like a digest. If it does not, this raises
        and the caller degrades to the template with a banner, which is ADR-0006's rule:
        an honest degraded digest beats a confident wrong one.

    Deliberately shape-based, not phrase-based. Matching "Let me analyze" would catch the
    three known transcripts and nothing else; requiring a title and a section catches the
    class.
    """
    text = _REASONING_BLOCK.sub("", raw)
    if opener := _REASONING_OPEN.search(text):
        text = text[: opener.start()]

    if h1 := _DIGEST_H1.search(text):
        text = text[h1.start() :]

    body = text.strip()
    if not body:
        raise NotADigest("model returned nothing but reasoning")
    if not _DIGEST_H1.search(body):
        raise NotADigest(
            f"no H1 title in {len(body)} chars of model output — this is the shape of a "
            "reasoning transcript, not a digest"
        )
    # Sections count whether they are headings or standalone bold labels: 2026-06-04 and
    # 2026-06-11 are legitimate quiet-window digests that label sections in bold, and
    # refusing those would trade three bad digests for two good ones. `grader/
    # deterministic.py` accepts the same two forms; `tests/test_synthesize_output.py`
    # asserts the pair does not drift, which is the same pairing discipline the duplicated
    # DEGRADED_MARKER already has.
    if not (re.search(r"^#{2,3}\s+\S", body, re.M) or re.search(r"^\*\*[^*\[\]]{1,40}\*\*\s*$", body, re.M)):
        raise NotADigest(
            f"title but no sections in {len(body)} chars — the response was cut off "
            "before the digest was written"
        )
    return body


_ARC_SECTION = re.compile(
    r"^(?:#{2,3}[ \t]+Story arcs|\*\*Story arcs\*\*)[ \t]*\n"
    r".*?(?=^#{1,6}[ \t]+|^\*\*[^*\[\]\n]{1,40}\*\*[ \t]*$|\Z)",
    re.M | re.S | re.I,
)


def ground_story_arcs(report: str, user: str) -> str:
    """Replace model-written arc sections with the exact records sent in this request.

    The 2026-10-01 model repeated GameHorizon under a shortened title even though
    the source list contained it once. Rendering the optional section from its data
    avoids fuzzy title matching and also preserves its measured numbers and links.
    An omitted section stays omitted; an invented section without evidence is removed.
    Use this request's prompt, not a second ledger read, including after a 413 shrink.
    """
    if not _ARC_SECTION.search(report):
        return report
    arcs = []
    if marker := re.search(r"^STORY ARCS[^\n]*:\n", user, re.M):
        try:
            value, _ = _DECODER.raw_decode(user[marker.end() :].lstrip())
            if isinstance(value, list):
                arcs = value
        except ValueError:
            pass
    lines = []
    seen = set()
    for arc in arcs:
        url = arc["url"]
        if not url or url in seen:
            continue
        seen.add(url)
        title = " ".join(arc["title"].split())
        title = re.sub(r"([\\\[\]*_`])", r"\\\1", title)
        # Parentheses in a source URL must not terminate the Markdown destination.
        link = urllib.parse.quote(url, safe=":/?#=&%+@~,-._")
        lines.append(
            f"- [{title}]({link}) — seen {arc['streak']} runs, "
            f"traction +{arc['mag_pct_change']}% since first seen on "
            f"{arc['first_seen']}."
        )
    replacement = "## Story arcs\n\n" + "\n".join(lines) + "\n\n" if lines else ""

    def replace(match):
        nonlocal replacement
        section, replacement = replacement, ""
        return section

    # Removing an invented section must not turn an otherwise empty response into a
    # published title with no digest. Reuse the existing honest-template fallback.
    return usable_digest(_ARC_SECTION.sub(replace, report))


# Seconds for the whole synthesis step, all models together. distill.yml stops the job at
# twenty minutes, and a job killed there publishes nothing at all.
SYNTHESIS_BUDGET = int(os.environ.get("RADAR_SYNTHESIS_BUDGET", "840"))

# A rejected key fails the same way for every model behind it.
_KEY_FAULTS = frozenset({401, 403})

# Set to the model id when a stand-in wrote the digest, so the replay case names its author.
_STANDIN: str | None = None


def try_standins(system: str, user: str, n_cand: int, started: float) -> str | None:
    """A digest from the first free stand-in that produces a publishable one, or None.

    Added after 2026-12-23, when the one free endpoint behind the configured model went
    down and six digests in a row shipped without summaries while other free models on the
    same account were answering.

    A stand-in has not earned the trust the usual model has, so its report must pass the
    publication check here. Failing it later would cost the day's edition, not just its prose.
    """
    global _STANDIN
    if BACKEND != "openai":
        return None
    for model in llm.synthesis_standins():
        left = SYNTHESIS_BUDGET - (time.monotonic() - started)
        if left < 60:
            print("[distill] no time left for another model", file=sys.stderr)
            return None
        print(f"[distill] trying stand-in model {model}", file=sys.stderr)
        try:
            raw = call_openai_compat(system, user, model=model, deadline=min(left, llm.DEADLINE))
            report = drop_unsupported_links(ground_story_arcs(usable_digest(raw), user), user)
            validate_report(report, user, n_cand)
        except (llm.LLMError, urllib.error.URLError, NotADigest, ValueError) as ex:
            print(f"[distill] {model} gave no publishable digest ({ex})", file=sys.stderr)
            continue
        _STANDIN = model
        title, _, body = report.partition("\n")
        return (
            f"{title}\n\n> Written by `{plain_text(model)}` because the usual model "
            f"was unavailable.\n\n{body.lstrip()}"
        )
    return None


def synthesize_with_fallback(items: list[dict], system: str, user: str, n_cand: int) -> str:
    """Call the configured backend, then free stand-ins, then the template digest.

    Every failure except a rejected key tries `try_standins` first. What happens when no
    stand-in helps is unchanged: permanent failures degrade, transient ones raise.

    The shrink ladder handles 413 (payload too large) by rebuilding a smaller prompt.
    That was the only error class the old code handled, and every other HTTP error
    re-raised straight out of `main()` — which is why a `410 Gone` took the pipeline
    down for ten days instead of costing one day's prose.
    """
    attempts = [
        dict(),
        dict(_strip_briefs=True),
        dict(_strip_briefs=True, max_candidates=18, summary_chars=240),
        dict(_strip_briefs=True, max_candidates=12, summary_chars=180),
        dict(_strip_briefs=True, max_candidates=max(MAX_ITEMS, 8), summary_chars=120),
    ]
    global _LAST_REQUEST, _STANDIN
    _STANDIN = None
    started = time.monotonic()

    def degrade(reason: str) -> str:
        return try_standins(system, user, n_cand, started) or (
            degraded_banner(BACKEND, reason) + call_template(system, user)
        )

    caller = {"anthropic": call_anthropic, "openai": call_openai_compat, "ollama": call_ollama}[BACKEND]

    for n, kw in enumerate(attempts):
        if n:
            print(
                f"[distill] 413 on synthesis; shrinking payload (attempt {n}/{len(attempts) - 1}: {kw})",
                file=sys.stderr,
            )
            system, user, n_cand = build_prompt(items, **kw)
        _LAST_REQUEST = (system, user, n_cand)
        _log_prompt_stats(system, user, len(items), n_cand, n)
        try:
            try:
                raw = caller(system, user)
            except llm.EmptyResponse as ex:
                # Usually a transient upstream fault; one more try is cheaper than a
                # degraded edition. A second empty answer falls to the handler below.
                print(f"[distill] {ex}; retrying once", file=sys.stderr)
                raw = caller(system, user)
        except llm.Truncated as ex:
            # The budget ran out. Whatever arrived may still contain a complete digest
            # ahead of the cut, so it is worth looking before discarding — but it is never
            # published unread, which is exactly how the three transcripts shipped.
            print(f"[distill] synthesis truncated: {ex}", file=sys.stderr)
            try:
                return ground_story_arcs(usable_digest(ex.partial), user)
            except NotADigest as why:
                print(
                    f"[distill] truncated output is not a digest ({why}); trying stand-ins, then the template digest",
                    file=sys.stderr,
                )
                return degrade(f"response truncated — {why}")
        except llm.LLMError as ex:
            # No usable answer (empty twice, malformed, or no model). The corpus is still
            # good, so publish the honest template edition rather than lose the day.
            print(
                f"[distill] {BACKEND} backend gave no usable answer ({ex}); trying stand-ins, then the template digest",
                file=sys.stderr,
            )
            return degrade(str(ex))
        except urllib.error.HTTPError as ex:
            if ex.code == 413:
                continue
            if ex.code in PERMANENT_HTTP:
                print(
                    f"[distill] {BACKEND} backend failed permanently (HTTP {ex.code} "
                    f"{ex.reason}); trying stand-ins, then the template digest",
                    file=sys.stderr,
                )
                reason = f"HTTP {ex.code} {ex.reason}"
                if ex.code in _KEY_FAULTS:
                    return degraded_banner(BACKEND, reason) + call_template(system, user)
                return degrade(reason)
            print(f"[distill] {BACKEND} backend failed (HTTP {ex.code})", file=sys.stderr)
            if report := try_standins(system, user, n_cand, started):
                return report
            raise
        except urllib.error.URLError as ex:
            # DNS failure / refused connection / TLS error. Indistinguishable from a
            # retired host at this layer, and equally not worth losing the digest over.
            print(
                f"[distill] {BACKEND} backend unreachable ({ex.reason}); trying stand-ins, then the template digest",
                file=sys.stderr,
            )
            return degrade(str(ex.reason))

        # A 200 is not yet a digest. Everything above this line asks whether the *request*
        # succeeded; this asks whether the *answer* did, which is the question nobody was
        # asking when three planning transcripts went out as the newsletter.
        try:
            return ground_story_arcs(usable_digest(raw), user)
        except NotADigest as why:
            print(
                f"[distill] model returned 200 but not a digest ({why}); trying stand-ins, then the template digest",
                file=sys.stderr,
            )
            return degrade(str(why))

    print("[distill] still 413 after shrinking to the floor; degrading to template", file=sys.stderr)
    return degrade(f"HTTP 413 after {len(attempts)} shrink attempts")


def markdown_text(value: str) -> str:
    return re.sub(r"([\\`*{}\[\]<>])", r"\\\1", " ".join(value.split()))


def reference_key(url: str) -> str:
    """Match arXiv's canonical paper URL to the API's versioned HTTP spelling.

    Limit equivalence to this known host and identifier grammar; arbitrary hosts,
    paths, query strings, and paper IDs still must match the supplied URL exactly.
    """
    url = url.rstrip(".,;:!?)")
    match = re.fullmatch(
        r"https?://arxiv\.org/abs/(\d{4}\.\d{4,5}|[a-z-]+(?:\.[A-Z]{2})?/\d{7})(?:v\d+)?", url
    )
    return "https://arxiv.org/abs/" + match[1] if match else url


def validate_report(report: str, user: str, candidates: int) -> None:
    """Reject empty, misdated, unsafe, or ungrounded-link output before publication.

    This checks structure and supplied URLs, not the truth of model-written prose;
    editorial evaluation remains independent.
    """
    date_match = re.search(r"TODAY=(\d{4}-\d{2}-\d{2})", user)
    if not isinstance(report, str) or not report.strip():
        raise ValueError("model returned an empty report")
    if (
        not date_match
        or next((line.strip() for line in report.splitlines() if line.startswith("# ")), "")
        != f"# AI Radar — {date_match[1]}"
    ):
        raise ValueError("report header does not match the requested date")
    if re.search(r"<\s*/?\s*[a-zA-Z][^>]*>", report):
        raise ValueError("report contains raw HTML")
    inline_link = re.compile(r"\]\(([^\s()]+(?:\([^\s()]*\)[^\s()]*)*)\)")
    links = inline_link.findall(report)
    # Scan bare URLs separately: Markdown emphasis after a destination is not
    # part of that URL. Validate every extracted destination before removing it.
    without_destinations = inline_link.sub("]", report)
    allowed = {reference_key(url) for url in re.findall(r'https?://[^\s<>"\\\[\]]+', user)}
    links += re.findall(r"^\s*\[[^\]]+\]:\s*<?([^\s>]+)", report, re.MULTILINE)
    links += re.findall(r'https?://[^\s<>"\\\[\]]+', without_destinations)
    for url in links:
        if reference_key(url) not in allowed:
            raise ValueError(f"report contains an unsupported URL: {url}")
    if candidates and not links:
        raise ValueError("report has candidates but no source links")


def drop_unsupported_links(report: str, user: str) -> str:
    """Unlink invented *secondary* URLs so one of them does not cost the whole edition.

    On 2026-12-22 a sound digest was refused for a single made-up "weights" link. A link
    after a ` · ` separator is removed; one inside a sentence keeps its words. A link that
    leads its line identifies the story itself, so an unsupported one is left in place for
    `validate_report` to reject: a story without a real source must not be published.
    """
    allowed = {reference_key(url) for url in re.findall(r'https?://[^\s<>"\\\[\]]+', user)}

    def fix(match: re.Match) -> str:
        if reference_key(match["url"]) in allowed:
            return match[0]
        before = report[report.rfind("\n", 0, match.start()) + 1 : match.start()]
        if not match["sep"] and not re.search(r"\w", re.sub(r"^[\s#*-]*\d+\.", "", before)):
            return match[0]
        print(f"[distill] removed unsupported link: {match['url']}", file=sys.stderr)
        return "" if match["sep"] else match["text"]

    return re.sub(
        r"(?P<sep>[ \t]*·[ \t]*)?\[(?P<text>[^\]\n]+)\]\((?P<url>[^\s()]+(?:\([^\s()]*\)[^\s()]*)*)\)",
        fix,
        report,
    )


def main() -> Path:
    if BACKEND not in {"openai", "anthropic", "ollama", "template", "dryrun"}:
        raise ValueError(f"unknown model backend: {BACKEND}")
    if MAX_ITEMS <= 0 or MAX_CANDIDATES <= 0 or SUMMARY_CHARS <= 0 or not 1 <= THRESHOLD <= 5:
        raise ValueError("invalid synthesis limits")
    parse_window(WINDOW)
    global _LAST_REQUEST
    items = load_scored()
    system, user, n_cand = build_prompt(items)
    _LAST_REQUEST = (system, user, n_cand)
    if not n_cand and BACKEND not in {"dryrun", "template"}:
        raise ValueError("no usable candidates; refusing to replace the published digest")
    if BACKEND in _MODEL_BACKENDS:
        report = synthesize_with_fallback(items, system, user, n_cand)
        system, user, n_cand = _LAST_REQUEST
        report = drop_unsupported_links(report, user)
    elif BACKEND == "template":
        report = call_template(system, user)
    else:
        _log_prompt_stats(system, user, len(items), n_cand, 0)
        report = (
            "# DRYRUN — assembled prompt (no model called)\n\n"
            "Set RADAR_MODEL_BACKEND=auto, anthropic, ollama, or template to generate the digest.\n\n"
            "## SYSTEM\n" + system + "\n\n## USER\n" + user
        )
    if BACKEND == "dryrun" or (BACKEND == "template" and _REQUESTED_BACKEND not in {"auto", "github"}):
        out = ROOT / "data" / "previews" / f"{datetime.now(timezone.utc):%Y-%m-%d}-{BACKEND}.md"
        atomic_text(out, report)
    else:
        try:
            validate_report(report, user, n_cand)
        except ValueError as exc:
            try:
                atomic_json(
                    ROOT / "data/previews" / f"rejected-{datetime.now(timezone.utc):%Y%m%dT%H%M%S%f}.json",
                    {"system": system, "user": user, "report": report, "backend": BACKEND, "error": str(exc)},
                )
            except OSError as diagnostic_error:
                print(f"[distill] could not retain rejected output: {diagnostic_error}", file=sys.stderr)
            raise
        out = ROOT / "reports" / f"{datetime.now(timezone.utc):%Y-%m-%d}-digest.md"
        previous = out.read_text(encoding="utf-8") if out.exists() else None
        atomic_text(out, report)
        try:
            if os.environ.get("RADAR_NO_STATE") != "1":
                save_state(items)
                from distill.track import load_ledger, promote, save_ledger

                save_ledger(promote(items, load_ledger()))
        except Exception:
            if previous is None:
                out.unlink(missing_ok=True)
            else:
                atomic_text(out, previous)
            raise
        try:
            from distill.evolution import capture_case

            capture_case(ROOT, system, user, report, BACKEND, model=_STANDIN)
        except Exception as exc:
            print(f"[distill] replay capture skipped: {exc}", file=sys.stderr)
    print(f"[distill] wrote {out}  (backend={BACKEND}, {len(items)} scored items)")
    return out


if __name__ == "__main__":
    main()
