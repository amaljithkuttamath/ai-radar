"""Metadata-only capture census for release/hardware inventory, not launch claims.

Exact frozen ledger memberships, existing coarse source_class, explicit known
collector lane labels. No source/URL/body/title export, source recall or network.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat

from .ledger import Ledger, canonical, sha, source_class, utc

RELEASE_CATEGORIES={"releases","hardware"}
VENDOR_FEEDS={"OpenAI Blog","Google DeepMind","Microsoft Research","Apple Machine Learning Research",
              "Hugging Face Blog","AWS Machine Learning Blog","Google AI Blog","Amazon Science",
              "Berkeley AI Research","MIT News AI","NVIDIA Blog","AMD Investor News",
              "Google Research","NVIDIA Technical Blog"}
VENDOR_PAGES={"Anthropic News","Meta AI Blog","Mistral AI News"}
EDITORIAL_FEEDS={"TechCrunch AI","Simon Willison","Import AI","Latent Space","MIT Technology Review AI",
                 "IEEE Spectrum AI","Interconnects","One Useful Thing","Ahead of AI","Lil'Log",
                 "Eugene Yan","AI Alignment Forum","CSET Georgetown"}
KNOWN_TYPED={("GitHub Search","ghrepo"):"repository_activity_proxy",
             ("HF Trending Models","hfmodel"):"model_registry_trending_proxy",
             ("HF Trending Datasets","hfdataset"):"dataset_registry_trending_proxy",
             ("Hacker News","hn"):"community_discussion_proxy"}
STAMP=re.compile(r"\d{4}-\d{2}-\d{2}T(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d"
                 r"(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)",re.ASCII)
SAFE_NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}(?:/[A-Za-z0-9][A-Za-z0-9._-]{0,99})?")
SAFE_HN=re.compile(r"[1-9][0-9]{0,19}")
WINDOW_SECONDS=48*3600


def _lane(source,item_id,kind):
    prefix,_,_=item_id.partition(":")
    mapped=KNOWN_TYPED.get((source,prefix))
    if mapped and ((mapped=="community_discussion_proxy" and kind=="community") or
                   (mapped!="community_discussion_proxy" and kind=="unassessed")):
        return mapped,source
    if kind=="unassessed" and prefix=="blog":
        if source in VENDOR_FEEDS:
            return "configured_vendor_or_research_feed_metadata",source
        if source in VENDOR_PAGES:
            return "configured_vendor_page_metadata",source
        if source in EDITORIAL_FEEDS:
            return "configured_editorial_feed_metadata",source
    return "unrecognized_release_metadata","unrecognized_source"


def _field_semantics(lane):
    return {
        "repository_activity_proxy":("pushed_at_activity_not_release","repository_created_at"),
        "model_registry_trending_proxy":("lastModified_or_createdAt_not_release","registry_createdAt"),
        "dataset_registry_trending_proxy":("lastModified_or_createdAt_not_release","registry_createdAt"),
        "community_discussion_proxy":("story_timestamp_not_product_launch","unassessed_created_field"),
        "configured_vendor_or_research_feed_metadata":("feed_reported_publication_not_product_launch","unassessed_created_field"),
        "configured_editorial_feed_metadata":("feed_reported_publication_not_product_launch","unassessed_created_field"),
        "configured_vendor_page_metadata":("page_reported_publication_unassessed","unassessed_created_field"),
    }.get(lane,("unassessed_field_semantics","unassessed_created_field"))


def _time_state(raw_type,value,captured):
    if raw_type is None:
        return {"state":"absent_field","timestamp":None,"age_seconds":None}
    if raw_type=="null":
        return {"state":"explicit_null","timestamp":None,"age_seconds":None}
    if raw_type!="text" or not isinstance(value,str) or not STAMP.fullmatch(value):
        return {"state":"invalid_or_unrecognized_timestamp","timestamp":None,"age_seconds":None}
    try:
        dt=datetime.fromisoformat(value.replace("Z","+00:00")).astimezone(timezone.utc)
    except (ValueError,OverflowError):
        return {"state":"invalid_or_unrecognized_timestamp","timestamp":None,"age_seconds":None}
    age=(captured-dt).total_seconds()
    state="future_vs_capture" if age<0 else "within_48h_of_capture" if age<=WINDOW_SECONDS else "older_than_48h"
    return {"state":state,"timestamp":dt.isoformat(timespec="microseconds"),"age_seconds":age}


def _metadata_rows(ledger,sid):
    # Read metadata via SQL JSON functions: no source bodies, titles, free-text
    # payload or locator loaded into this inventory code.
    sql="""SELECT o.id,o.item_id,o.observed_at,o.published_at,o.source,o.kind,o.raw_sha,
           json_extract(o.raw_json,'$.category') AS category,
           json_type(o.raw_json,'$.published') AS published_type,
           json_extract(o.raw_json,'$.published') AS reported_published,
           json_type(o.raw_json,'$.created') AS created_type,
           json_extract(o.raw_json,'$.created') AS reported_created
           FROM observation o JOIN membership m ON m.observation_id=o.id WHERE m.snapshot_id=?
           ORDER BY o.item_id"""
    return [dict(r) for r in ledger.conn.execute(sql,(sid,))]


def _safe_id(item_id,lane):
    prefix,sep,name=item_id.partition(":")
    if not sep:
        return None
    if lane=="repository_activity_proxy" and prefix=="ghrepo" and SAFE_NAME.fullmatch(name) and "/" in name:
        if not any(part in {".",".."} for part in name.split("/")):
            return item_id
    if lane in {"model_registry_trending_proxy","dataset_registry_trending_proxy"} and prefix in {"hfmodel","hfdataset"}:
        if SAFE_NAME.fullmatch(name) and not any(part in {".",".."} for part in name.split("/")):
            return item_id
    if lane=="community_discussion_proxy" and prefix=="hn" and SAFE_HN.fullmatch(name):
        return item_id
    # Opaque blog IDs can be URLs or secret-bearing queries. No verbatim ID,
    # no locator, no title; identity hash still lets owner match exact local record.
    return None


def _stats(rows):
    identities=Counter(r["identity_sha256"] for r in rows)
    def distinct_by_state(field):
        ids=defaultdict(set)
        for row in rows:
            ids[row[field]["state"]].add(row["identity_sha256"])
        return {k:len(v) for k,v in sorted(ids.items())}
    return {"memberships":len(rows),"distinct_exact_identities":len(identities),
            "repeated_exact_identities_within_group":sum(n>1 for n in identities.values()),
            "repeat_memberships_within_group":sum(n-1 for n in identities.values()),
            "first_seen_in_selected_window":sum(r["capture_recurrence"]=="first_seen_in_window" for r in rows),
            "reobserved_contiguous":sum(r["capture_recurrence"]=="reobserved_contiguous" for r in rows),
            "reobserved_after_gap":sum(r["capture_recurrence"]=="reobserved_after_gap" for r in rows),
            "reported_published_timestamp_states":dict(sorted(Counter(r["reported_published"]["state"] for r in rows).items())),
            "reported_created_timestamp_states":dict(sorted(Counter(r["reported_created"]["state"] for r in rows).items())),
            "reported_published_timestamp_distinct_identity_counts":distinct_by_state("reported_published"),
            "reported_created_timestamp_distinct_identity_counts":distinct_by_state("reported_created")}


def _group(rows,key):
    groups=defaultdict(list)
    for row in rows:
        groups[row[key]].append(row)
    return {k:_stats(v) for k,v in sorted(groups.items())}


def census(ledger,snapshot_ids,*,as_of):
    if not snapshot_ids or len(set(snapshot_ids))!=len(snapshot_ids):
        raise ValueError("explicit unique snapshot set required")
    cutoff=utc(as_of)
    snapshots=sorted((ledger.summary(sid) for sid in snapshot_ids),key=lambda s:s["completed_at"])
    snapshots=[s for s in snapshots if s["completed_at"]<=cutoff]
    if not snapshots or len({s["completed_at"] for s in snapshots})!=len(snapshots):
        raise ValueError("empty or ambiguous capture window")
    captures=[]
    seen={}
    excluded=Counter()
    snapshots_summary=[]
    identity_index={}
    for position,snapshot in enumerate(snapshots):
        sid=snapshot["snapshot_id"]
        members=_metadata_rows(ledger,sid)
        if len(members)!=snapshot["observation_count"] or len({r["item_id"] for r in members})!=len(members):
            raise ValueError("snapshot membership count/identity mismatch")
        day_rows=[]
        day_excluded=Counter()
        for row in members:
            if row["observed_at"]>snapshot["completed_at"] or source_class(row["source"],row["item_id"])!=row["kind"]:
                raise ValueError("capture metadata/class mismatch")
            category=row["category"]
            if category not in RELEASE_CATEGORIES or row["kind"]=="paper_metadata":
                label="paper_metadata" if row["kind"]=="paper_metadata" else "outside_release_hardware_category"
                excluded[label]+=1
                day_excluded[label]+=1
                continue
            lane,public_source=_lane(row["source"],row["item_id"],row["kind"])
            identity_sha=sha(row["item_id"].encode())
            prior=seen.get(identity_sha)
            recurrence="first_seen_in_window" if prior is None else (
                "reobserved_contiguous" if position-prior==1 else "reobserved_after_gap")
            seen[identity_sha]=position
            captured=datetime.fromisoformat(row["observed_at"]).astimezone(timezone.utc)
            published=_time_state(row["published_type"],row["reported_published"],captured)
            created=_time_state(row["created_type"],row["reported_created"],captured)
            if published["timestamp"] is not None and published["timestamp"]!=row["published_at"]:
                raise ValueError("reported publication field differs from ledger timestamp")
            p_sem,c_sem=_field_semantics(lane)
            capture={"identity_sha256":identity_sha,"snapshot_id":sid,"observation_id":row["id"],
                     "captured_at":row["observed_at"],"capture_date_utc":captured.date().isoformat(),
                     "category":category,"ledger_source_kind":row["kind"],"capture_lane":lane,
                     "source_label":public_source,"capture_recurrence":recurrence,
                     "reported_published":published,"reported_created":created,
                     "published_field_semantics":p_sem,"created_field_semantics":c_sem}
            captures.append(capture)
            day_rows.append(capture)
            item=identity_index.setdefault(identity_sha,{"identity_sha256":identity_sha,
                                                            "owner_private_safe_identifier":_safe_id(row["item_id"],lane),
                                                            "captures":[]})
            safe=_safe_id(row["item_id"],lane)
            if item["owner_private_safe_identifier"]!=safe:
                item["owner_private_safe_identifier"]=None
            item["captures"].append(capture)
        snapshots_summary.append({"snapshot_id":sid,"archive_sha256":snapshot["archive_sha"],
                                  "completed_at":snapshot["completed_at"],"collection_status":snapshot["manifest_status"],
                                  "all_snapshot_memberships":len(members),"excluded":dict(sorted(day_excluded.items())),
                                  "release_inventory":_stats(day_rows),"by_lane":_group(day_rows,"capture_lane"),
                                  "by_source":_group(day_rows,"source_label")})
    public={"schema_version":1,"scope":"frozen release/hardware category capture inventory, excludes paper abstracts",
            "as_of":cutoff,"snapshots":snapshots_summary,"excluded_memberships":dict(sorted(excluded.items())),
            "all_selected_memberships":sum(s["observation_count"] for s in snapshots),
            "release_inventory":_stats(captures),"by_capture_date_utc":_group(captures,"capture_date_utc"),
            "by_ledger_source_kind":_group(captures,"ledger_source_kind"),"by_capture_lane":_group(captures,"capture_lane"),
            "by_source_label":_group(captures,"source_label"),"by_category":_group(captures,"category"),
            "recognized_dedicated_release_event_lane_memberships":0,
            "actual_product_launch_count":"unassessed","actual_availability":"unassessed",
            "external_recall":"unassessed","semantic_support":"unassessed","publication_eligible":False,
            "interpretation":"Distinct exact IDs/first-seen/recurrence are capture properties only, not product launches. Capture lane refinement uses known static collector source+prefix and existing coarse source class, not independently authenticated authority. Dated fields compare to their own captured_at (48h inclusive); future and absent/null/invalid explicit for ledger-admitted records. Truthy malformed legacy published inputs may fail closed at ledger import before census; invalid counts do not measure rejected input. Grouped distinct counts may overlap, including across timestamp states where an identity has multiple captured states. GitHub pushed and HF modified/created fallback are activity/registry fields, not release times; no inference of fallback from equality. Vendor/editorial feeds and pages can carry non-release articles. No dedicated stable release-event lane is present in this legacy capture designation; unknown source lanes remain unknown, not evidence of zero real releases."}
    # Commit only public counts to public digest; no private ID-list digest,
    # which could be used as a linkage signal. Owner-private output independently hashed.
    public["aggregate_sha256"]=sha(canonical(public))
    private={"schema_version":1,"scope":"owner-private metadata-only index; never publish or commit",
             "aggregate_sha256":public["aggregate_sha256"],"identities":[v for _,v in sorted(identity_index.items())],
             "exact_identity_basis":"SHA256 of exact UTF8 item ID, safe recognized structured ID only when allowlisted; opaque IDs retained hash-only",
             "raw_text_or_locator_included":False,"actual_launch_verified":False,"publication_eligible":False}
    private["index_sha256"]=sha(canonical(private))
    return public,private


def write_private(path,payload):
    """Create owner-private file exclusively, never overwrite or follow symlink."""
    path=Path(path)
    # Explicit destination must live in owner-only directory, not a repo or shared dir.
    if path.parent.is_symlink() or not path.parent.is_dir():
        raise ValueError("existing private output directory required")
    parent_mode=path.parent.stat()
    resolved=path.parent.resolve()
    if any((p/".git").exists() for p in (resolved,*resolved.parents)):
        raise ValueError("private index output must not be in a Git checkout")
    if parent_mode.st_uid!=os.getuid() or stat.S_IMODE(parent_mode.st_mode)&0o077:
        raise ValueError("owner-only output directory required")
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as f:
        f.write(payload)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,action="append",required=True)
    p.add_argument("--as-of",required=True)
    p.add_argument("--aggregate-out",type=Path,required=True)
    p.add_argument("--owner-private-index",type=Path)
    args=p.parse_args()
    with Ledger(":memory:") as ledger:
        ledger.conn.execute("PRAGMA temp_store=MEMORY")
        ids=[ledger.import_archive(path)["snapshot_id"] for path in args.archive]
        public,private=census(ledger,ids,as_of=args.as_of)
    if args.owner_private_index:
        write_private(args.owner_private_index,canonical(private)+b"\n")
    args.aggregate_out.write_text(json.dumps(public,indent=2,sort_keys=True)+"\n")
    print(json.dumps({"aggregate_sha256":public["aggregate_sha256"],
                      "release_inventory":public["release_inventory"]},sort_keys=True))


if __name__=="__main__":
    main()
