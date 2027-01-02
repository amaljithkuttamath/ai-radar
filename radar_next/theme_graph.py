"""Exploratory lexical theme map over explicitly selected captured snapshots.

Title-weighted sparse TF-IDF and mutual k-nearest-neighbor cosine links are
navigation aids, NOT citation, semantic truth, research agreement, novelty,
or quality. A connected component can chain unlike items; its title terms
and representative titles are lexical descriptors, not an editorial rank.
No model calls, network access, or new dependencies.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from html.parser import HTMLParser
import json
import math
from pathlib import Path
import re

from .ledger import Ledger, canonical, sha, utc

TOKEN = re.compile(r"[^\W_]+", re.UNICODE)
HTML_MARKUP = re.compile(r"<(?:html|body|p|div|img|span|a|ul|li|figure|br|article|h[1-6])\b", re.I)
STOP = set("""
a an and are as at be been being by can could did do does doing for from had has have having
he her here him his how i if in into is it its may me might more most must my no not of on once
only or other our out over own same she should so some such than that the their them then there
these they this those through to too under until up us very was we were what when where which
while who why will with would you your about across also among because both between each further
however thus using use used via new based study studies paper papers research proposed propose
method methods model models approach approaches result results show shows shown provide provides
demonstrate demonstrates performance system systems task tasks improve improvement introduce
work present previous existing current different significant different
""".split())
SHORT = {"ai", "ml", "rl", "cv", "vr", "3d", "2d", "nlp"}
BODY_LIMIT = 20_000
DEFAULT_THRESHOLDS = (0.15, 0.20, 0.25, 0.30, 0.35)


class _HTMLText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.data = []
        self.ignore = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.ignore += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.ignore = max(0, self.ignore - 1)

    def handle_data(self, value):
        if not self.ignore:
            self.data.append(value)


def clean_body(value: str) -> str:
    if HTML_MARKUP.search(value):
        parser = _HTMLText()
        parser.feed(value)
        parser.close()
        value = " ".join(parser.data)
    # URLs are navigation locators, not content terms; remove them, not network fetch.
    value = re.sub(r"https?://\S+", " ", value)
    return " ".join(value.split())


def _source_body(row, clean, filter_hf_metadata):
    """HF trending bodies are pipeline/tag metadata, not abstracts.

    Remove administrative tags (license, format, region, size, creator,
    language, etc.) from *lexical features*. Retain topical task/modality
    values and free tags. The exact captured raw/body hashes stay untouched.
    """
    if row["source"] not in {"HF Trending Models", "HF Trending Datasets"}:
        kind = ("paper_abstract" if row["kind"] == "paper_metadata" else
                "repository_description" if row["source"] == "GitHub Search" else "captured_source_text")
        return clean, kind, 0
    kind = "hf_model_metadata" if row["source"] == "HF Trending Models" else "hf_dataset_metadata"
    if not filter_hf_metadata:
        return clean, kind, 0
    pipeline, sep, tags = clean.partition("· tags:")
    topical = []
    removed = 0
    if sep:
        for tag in tags.split(","):
            key, colon, value = tag.strip().partition(":")
            if colon:
                if key in {"task_categories", "task_ids", "modality", "pipeline_tag"} and value:
                    topical.append(value)
                else:
                    removed += 1
            elif key:
                topical.append(key)
    feature_text = " ".join([pipeline.strip(), *topical]).strip()
    return feature_text, kind, removed


def terms(value: str) -> list[str]:
    return [t for t in (m.group().casefold() for m in TOKEN.finditer(value))
            if (len(t) >= 3 or t in SHORT) and t not in STOP and any(c.isalpha() for c in t)]


def _raw_verified(row):
    raw = row["raw_json"].encode()
    if sha(raw) != row["raw_sha"] or sha(row["body"].encode()) != row["body_sha"]:
        raise ValueError("captured raw/body hash mismatch")
    record = json.loads(raw)
    if row["id"] != "obs:" + sha(canonical({"record": record, "raw_sha": row["raw_sha"]})):
        raise ValueError("captured observation ID mismatch")
    if any(record[key] != row[field] for key, field in (
        ("id", "item_id"), ("title", "title"), ("url", "url"), ("source", "source"),
    )) or (record.get("raw_summary") or "") != row["body"]:
        raise ValueError("captured record metadata/body mismatch")
    if utc(record["fetched"]) != row["observed_at"]:
        raise ValueError("captured observation date mismatch")


def _prepare(ledger, snapshot_ids, cutoff, filter_hf_metadata):
    if not snapshot_ids or len(snapshot_ids) != len(set(snapshot_ids)):
        raise ValueError("explicit unique selected snapshots required")
    snapshots = sorted((ledger.summary(sid) for sid in snapshot_ids), key=lambda s: s["completed_at"])
    snapshots = [s for s in snapshots if cutoff is None or s["completed_at"] <= cutoff]
    if not snapshots or len({s["completed_at"] for s in snapshots}) != len(snapshots):
        raise ValueError("empty or ambiguous temporal window")
    latest = {}
    info = {}
    membership_sources = Counter()
    for snapshot in snapshots:
        sid = snapshot["snapshot_id"]
        rows = ledger.observations(sid)
        if len({r["item_id"] for r in rows}) != len(rows) or len(rows) != snapshot["observation_count"]:
            raise ValueError("duplicate exact ID or membership discrepancy")
        for row in rows:
            _raw_verified(row)
            if row["observed_at"] > snapshot["completed_at"]:
                raise ValueError("observation postdates collection cutoff")
            item = row["item_id"]
            membership_sources[row["source"]] += 1
            if item not in info:
                info[item] = {"first_seen_snapshot_at": snapshot["completed_at"], "membership_count": 0}
            info[item]["membership_count"] += 1
            latest[item] = row, snapshot
    total_sources = Counter(row["source"] for row, _ in latest.values())
    exclusions = []
    nodes = []
    features = {}
    truncated = 0
    removed_admin_tags = 0
    for item, (row, snapshot) in sorted(latest.items()):
        raw_clean = clean_body(row["body"])
        clean, document_kind, removed = _source_body(row, raw_clean, filter_hf_metadata)
        removed_admin_tags += removed
        why = None
        if not raw_clean.strip():
            why = "empty_or_missing_clean_body"
        elif not clean.strip():
            why = "no_topical_text_after_metadata_cleanup"
        elif row["kind"] == "community":
            # Captured HN bodies are engagement summaries, not article content.
            why = "community_engagement_body_not_substantive_evidence"
        elif len(terms(clean)) < (1 if filter_hf_metadata and document_kind.startswith("hf_") else 3):
            why = "insufficient_clean_body_terms"
        if why:
            exclusions.append({"item_id": item, "title": row["title"], "url": row["url"],
                               "source": row["source"], "kind": row["kind"], "document_kind": document_kind,
                               "observed_at": row["observed_at"], "snapshot_id": snapshot["snapshot_id"],
                               "observation_id": row["id"], "body_sha256": row["body_sha"], "reason": why})
            continue
        clipped = len(clean) > BODY_LIMIT
        truncated += clipped
        clean = clean[:BODY_LIMIT]
        title = " ".join(row["title"].split())
        vector_title = re.sub(r" \(HF (?:Model|Dataset)\)$", "", title) if filter_hf_metadata and document_kind.startswith("hf_") else title
        title_terms, body_terms = terms(vector_title), terms(clean)
        text_hash = sha(canonical({"title": vector_title, "body": clean}))
        node = {
            "id": item, "title": title, "url": row["url"], "source": row["source"], "kind": row["kind"],
            "document_kind": document_kind, "administrative_tags_removed_from_vector": removed,
            "observation_id": row["id"], "snapshot_id": snapshot["snapshot_id"],
            "body_sha256": row["body_sha"], "raw_record_sha256": row["raw_sha"],
            "cleaned_vector_input_sha256": text_hash, "body_truncated_for_vector": clipped,
            "observed_at": row["observed_at"], "source_reported_published_at": row["published_at"],
            **info[item], "last_seen_snapshot_at": snapshot["completed_at"],
        }
        nodes.append(node)
        features[item] = Counter(title_terms), Counter(body_terms)
    return snapshots, nodes, features, exclusions, total_sources, membership_sources, truncated, removed_admin_tags


def _vectors(features, title_boost, min_df=2, max_df_fraction=0.25):
    """Sparse l2-normalized sublinear TF-IDF, weighted title counts."""
    df = Counter()
    for titles, bodies in features.values():
        df.update(set(titles) | set(bodies))
    size = len(features)
    max_df = max(min_df, int(size * max_df_fraction))
    idf = {term: 1.0 + math.log((1 + size) / (1 + count))
           for term, count in sorted(df.items()) if min_df <= count <= max_df}
    vectors = {}
    postings = defaultdict(list)
    for item, (title_freq, body_freq) in sorted(features.items()):
        values = {}
        for term in sorted(set(title_freq) | set(body_freq)):
            if term not in idf:
                continue
            title_tf = 1 + math.log(title_freq[term]) if title_freq[term] else 0
            body_tf = 1 + math.log(body_freq[term]) if body_freq[term] else 0
            values[term] = idf[term] * (title_boost * title_tf + body_tf)
        norm = math.sqrt(math.fsum(v * v for v in values.values()))
        vector = {term: val / norm for term, val in values.items()} if norm else {}
        vectors[item] = vector
        for term, weight in vector.items():
            postings[term].append((item, weight))
    return vectors, postings, idf


def _nearest(vectors, postings, *, k, minimum_shared, min_threshold):
    """Accumulate sparse dot products only for shared terms; no dense matrix."""
    nearest = {}
    pair_candidates = 0
    for item, vector in sorted(vectors.items()):
        scores = defaultdict(float)
        shared = Counter()
        for term, weight in vector.items():
            for other, other_weight in postings[term]:
                if other == item:
                    continue
                scores[other] += weight * other_weight
                shared[other] += 1
        candidates = [(min(1., score), other) for other, score in scores.items()
                      if shared[other] >= minimum_shared and score >= min_threshold]
        pair_candidates += len(candidates)
        selected = sorted(candidates, key=lambda x: (-x[0], x[1]))[:k]
        nearest[item] = {other: score for score, other in selected}
    return nearest, pair_candidates // 2


def _mutual_edges(nearest, vectors, threshold):
    edges = []
    adjacency = defaultdict(set)
    for left, neighbors in sorted(nearest.items()):
        for right in sorted(neighbors):
            score = neighbors[right]
            if left >= right or score < threshold or left not in nearest[right] or nearest[right][left] < threshold:
                continue
            intersection = vectors[left].keys() & vectors[right].keys()
            ranked = sorted(intersection, key=lambda term: (
                -vectors[left][term] * vectors[right][term], term))
            edge = {"source": left, "target": right, "cosine": round(score, 6),
                    "shared_term_count": len(intersection), "shared_terms": ranked[:8],
                    "relationship_basis": "mutual_knn_sparse_tfidf_lexical_similarity_only"}
            edges.append(edge)
            adjacency[left].add(right)
            adjacency[right].add(left)
    return edges, adjacency


def _components(adjacency):
    remaining = set(adjacency)
    communities = []
    while remaining:
        root = min(remaining)
        pending = [root]
        seen = {root}
        while pending:
            item = pending.pop()
            for other in sorted(adjacency[item]):
                if other not in seen:
                    seen.add(other)
                    pending.append(other)
        remaining -= seen
        communities.append(sorted(seen))
    return sorted(communities, key=lambda c: (-len(c), c[0]))


def _describe_communities(components, node_by_id, features, edges, idf):
    edge_btw = defaultdict(list)
    centrality = Counter()
    membership = {}
    for members in components:
        community_id = "theme:" + sha(canonical(members))[:16]
        for item in members:
            membership[item] = community_id
    for e in edges:
        left, right = e["source"], e["target"]
        edge_btw[membership[left]].append(e)
        centrality[left] += e["cosine"]
        centrality[right] += e["cosine"]
    communities = []
    for members in components:
        cid = membership[members[0]]
        title_df = Counter()
        for item in members:
            title_df.update(features[item][0].keys())
        ranked_terms = sorted(title_df, key=lambda term: (-title_df[term], -idf.get(term, 0), term))
        members_by_centrality = sorted(members, key=lambda item: (-centrality[item], item))
        links = edge_btw[cid]
        possible = len(members) * (len(members) - 1) / 2
        density = len(links) / possible if possible else 0
        kinds = Counter(node_by_id[i]["document_kind"] for i in members)
        flags = []
        if len(members) >= 8 and density < 0.2:
            flags.append("sparse_component_possible_lexical_chaining")
        if any(k.startswith("hf_") for k in kinds):
            flags.append("hf_topic_metadata_not_paper_abstract")
        if len(kinds) > 1:
            flags.append("mixed_document_types_not_equivalent_evidence")
        communities.append({
            "id": cid, "size": len(members), "member_ids": members,
            "title_terms": [{"term": term, "title_document_count": title_df[term]} for term in ranked_terms[:6]],
            "representative_ids": members_by_centrality[:3],
            "representative_selection": "descending_in_component_lexical_edge_weight_then_exact_id_not_quality",
            "first_seen_snapshot_at": min(node_by_id[i]["first_seen_snapshot_at"] for i in members),
            "last_seen_snapshot_at": max(node_by_id[i]["last_seen_snapshot_at"] for i in members),
            "source_counts": dict(sorted(Counter(node_by_id[i]["source"] for i in members).items())),
            "source_kind_counts": dict(sorted(Counter(node_by_id[i]["kind"] for i in members).items())),
            "document_kind_counts": dict(sorted(kinds.items())), "review_flags": flags,
            "edge_count": len(links), "edge_density": round(density, 6),
            "minimum_lexical_edge": min(e["cosine"] for e in links),
            "maximum_lexical_edge": max(e["cosine"] for e in links),
            "semantic_coherence": "unassessed",
        })
    return communities, membership, centrality


def build_theme_graph(ledger: Ledger, snapshot_ids: list[str], *, as_of=None, k=5, threshold=0.25,
                      sensitivity=DEFAULT_THRESHOLDS, title_boost=2.0, minimum_shared=4, filter_hf_metadata=True):
    if not 1 <= k <= 20 or not 0 < threshold <= 1 or not 0 < title_boost <= 10 or not 1 <= minimum_shared <= 50:
        raise ValueError("invalid graph parameters")
    thresholds = sorted(set(sensitivity) | {threshold})
    if not all(0 < t <= 1 for t in thresholds):
        raise ValueError("invalid sensitivity threshold")
    cutoff = utc(as_of) if as_of else None
    snapshots, nodes, features, exclusions, total_sources, membership_sources, truncated, removed_admin_tags = _prepare(
        ledger, snapshot_ids, cutoff, filter_hf_metadata)
    cutoff = cutoff or snapshots[-1]["completed_at"]
    vectors, postings, idf = _vectors(features, title_boost)
    nearest, threshold_candidates = _nearest(vectors, postings, k=k, minimum_shared=minimum_shared,
                                             min_threshold=min(thresholds))
    sweeps = []
    main_edges, main_adjacency, main_components, exploration_edges = None, None, None, None
    for candidate in thresholds:
        edges, adjacency = _mutual_edges(nearest, vectors, candidate)
        components = _components(adjacency)
        if candidate == min(thresholds):
            exploration_edges = [dict(e) for e in edges]
        sweeps.append({"threshold": candidate, "edges": len(edges), "connected_nodes": len(adjacency),
                       "isolated_nodes": len(nodes) - len(adjacency),
                       "communities_size_ge_2": len(components),
                       "largest_community": max((len(c) for c in components), default=0)})
        if candidate == threshold:
            main_edges, main_adjacency, main_components = edges, adjacency, components
    node_by_id = {n["id"]: n for n in nodes}
    communities, membership, centrality = _describe_communities(
        main_components, node_by_id, features, main_edges, idf)
    duplicates = defaultdict(list)
    for node in nodes:
        item = node["id"]
        duplicates[node["cleaned_vector_input_sha256"]].append(item)
        node["community_id"] = membership.get(item)
        node["lexical_degree"] = len(main_adjacency.get(item, ()))
        node["lexical_edge_weight_sum"] = round(centrality[item], 6)
        node["vector_term_count"] = len(vectors[item])
        node["title_terms"] = sorted(features[item][0].keys())[:30]
        node["lexical_top_terms"] = [term for term, val in sorted(
            vectors[item].items(), key=lambda x: (-x[1], x[0]))[:8]]
    duplicate_text_groups = [sorted(group) for group in duplicates.values() if len(group) > 1]
    default_pairs = {(e["source"], e["target"]) for e in main_edges}
    for edge in main_edges + exploration_edges:
        edge["default_community_edge"] = (edge["source"], edge["target"]) in default_pairs
        edge["identical_cleaned_vector_input"] = (
            node_by_id[edge["source"]]["cleaned_vector_input_sha256"] ==
            node_by_id[edge["target"]]["cleaned_vector_input_sha256"])
        edge["cross_source_kind"] = node_by_id[edge["source"]]["kind"] != node_by_id[edge["target"]]["kind"]
        edge["cross_document_kind"] = (node_by_id[edge["source"]]["document_kind"] !=
                                        node_by_id[edge["target"]]["document_kind"])
    source_node_counts = Counter(n["source"] for n in nodes)
    source_coverage = {
        source: {"memberships": membership_sources[source], "distinct_latest_ids": total_sources[source],
                 "admitted_nodes": source_node_counts[source], "excluded_nodes": total_sources[source] -
                 source_node_counts[source], "connected_nodes": sum(
                     n["source"] == source and n["community_id"] is not None for n in nodes)}
        for source in sorted(set(membership_sources) | set(total_sources))
    }
    result = {
        "schema_version": 1, "as_of": cutoff, "snapshot_ids": [s["snapshot_id"] for s in snapshots],
        "snapshots": snapshots, "external_coverage": "unassessed",
        "graph_kind": "exploratory_lexical_theme_map_not_semantic_citation_or_quality",
        "parameters": {"method": "sparse_title_weighted_sublinear_tfidf_cosine_mutual_knn_connected_components",
                       "k": k, "threshold": threshold, "title_boost": title_boost, "minimum_shared_terms": minimum_shared,
                       "minimum_document_frequency": 2, "maximum_document_frequency_fraction": 0.25,
                       "body_vector_codepoint_limit": BODY_LIMIT, "cache_hf_administrative_tag_filter": filter_hf_metadata,
                       "sensitivity_thresholds": thresholds},
        "counts": {"memberships": sum(s["observation_count"] for s in snapshots),
                   "distinct_exact_ids": sum(total_sources.values()),
                   "duplicate_memberships": sum(s["observation_count"] for s in snapshots) - sum(total_sources.values()),
                   "admitted_nodes": len(nodes), "excluded_nodes": len(exclusions),
                   "vectorless_nodes": sum(not v for v in vectors.values()), "vocabulary_terms": len(idf),
                   "body_vectors_truncated": truncated, "hf_administrative_tags_removed": removed_admin_tags,
                   "similarity_candidate_pairs_at_min_sweep_threshold": threshold_candidates,
                   "lexical_edges": len(main_edges), "exploration_edges_at_min_threshold": len(exploration_edges),
                   "connected_nodes": len(main_adjacency),
                   "isolated_nodes": len(nodes) - len(main_adjacency),
                   "communities_size_ge_2": len(communities),
                   "largest_community": max((c["size"] for c in communities), default=0),
                   "duplicate_cleaned_vector_input_groups": len(duplicate_text_groups)},
        "source_coverage": source_coverage,
        "source_kind_admitted_node_counts": dict(sorted(Counter(n["kind"] for n in nodes).items())),
        "document_kind_admitted_node_counts": dict(sorted(Counter(n["document_kind"] for n in nodes).items())),
        "excluded_node_reason_counts": dict(sorted(Counter(e["reason"] for e in exclusions).items())),
        "threshold_sensitivity": sweeps, "nodes": nodes, "edges": main_edges,
        "exploration_edges": exploration_edges, "exploration_edge_threshold": min(thresholds),
        "communities": communities, "excluded": exclusions, "duplicate_cleaned_vector_input_groups": duplicate_text_groups,
        "guardrails": ["lexical edge is not a citation, semantic agreement, causal claim, quality or novelty score",
                       "connected components can chain dissimilar items; semantic coherence unassessed",
                       "lower-threshold exploratory edges are not default community memberships",
                       "HF artifact topic features omit administrative tag scaffolding; metadata is not abstract text",
                       "representatives and degree indicate lexical connectivity only",
                       "latest captured exact ID used; source publication and external availability unassessed",
                       "community engagement bodies excluded; no external corpus completeness claim"],
    }
    result["graph_sha256"] = sha(canonical(result))
    return result


def compact_theme_graph(graph):
    """Projection for joining the exact-ID Explorer catalog, no full source text."""
    result = {k: v for k, v in graph.items() if k not in {"nodes", "edges", "exploration_edges", "excluded"}}
    node_fields = ("id", "source", "kind", "document_kind", "community_id", "lexical_degree",
                   "lexical_edge_weight_sum", "vector_term_count", "lexical_top_terms",
                   "observation_id", "snapshot_id", "first_seen_snapshot_at", "last_seen_snapshot_at")
    result["nodes"] = [{k: n[k] for k in node_fields} for n in graph["nodes"]]
    edge_fields = ("source", "target", "cosine", "shared_term_count", "shared_terms",
                   "default_community_edge", "identical_cleaned_vector_input", "cross_document_kind")
    result["edges"] = [{k: e[k] for k in edge_fields} for e in graph["edges"]]
    result["exploration_edges"] = [{k: e[k] for k in edge_fields} for e in graph["exploration_edges"]]
    result["excluded"] = [{k: e[k] for k in ("item_id", "source", "document_kind", "reason",
                                          "observation_id", "snapshot_id")} for e in graph["excluded"]]
    result["join_basis"] = "exact_item_id_join_to_explorer_catalog_including_exclusions_and_isolates"
    result["compact_sha256"] = sha(canonical(result))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--snapshot", action="append")
    inputs.add_argument("--archive", type=Path, action="append")
    parser.add_argument("--as-of")
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--threshold", type=float, default=0.25)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--compact", action="store_true")
    parser.add_argument("--raw-metadata-baseline", action="store_true")
    args = parser.parse_args()
    with Ledger(args.db) as ledger:
        ids = args.snapshot or [ledger.import_archive(p)["snapshot_id"] for p in args.archive]
        graph = build_theme_graph(ledger, ids, as_of=args.as_of, k=args.k, threshold=args.threshold,
                                  filter_hf_metadata=not args.raw_metadata_baseline)
    output = compact_theme_graph(graph) if args.compact else graph
    args.out.write_text(json.dumps(output, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(json.dumps({"graph_sha256": graph["graph_sha256"], **graph["counts"],
                      "threshold_sensitivity": graph["threshold_sensitivity"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

