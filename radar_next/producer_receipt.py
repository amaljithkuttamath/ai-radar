"""Offline caller-supplied GitHub Actions metadata to sidecar receipt candidate.

No connector, API, secret, network, workflow, schedule or producer authentication.
The strict normalized schema intentionally is NOT the raw GitHub API schema.
Future separately authorized read-only metadata acquisition must establish
completion and exact attempt association; this module never invents them.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import io
from pathlib import Path
import zipfile

from .ledger import MAX_UNCOMPRESSED, canonical, sha
from .receipt_sidecar import (REPO, WORKFLOW, RECEIPT_KEYS, HEX, HEAD, RUN, bounded_read,
                              build_receipt, date, parse, require, strict_member, zip_envelope)

WORKFLOW_NAME = "collect-corpus"
ARTIFACT_NAME = "corpus-raw"
ALLOWED_EVENTS = {"schedule", "workflow_dispatch"}
MAX_METADATA = 65_536
ORIGINS = {"synthetic_fixture", "provided_unverified"}
RUN_KEYS = {
    "metadata_version", "provenance", "repository", "repository_id", "head_repository",
    "head_repository_id", "workflow_path", "workflow_name", "workflow_id", "event",
    "head_branch", "head_sha", "run_id", "run_attempt", "status", "conclusion",
    "run_started_at", "run_completed_at", "completion_time_basis", "metadata_observed_at",
}
ARTIFACT_KEYS = {
    "metadata_version", "provenance", "artifact_id", "artifact_name", "digest",
    "size_in_bytes", "expired", "created_at", "expires_at", "workflow_run_id", "workflow_run_attempt",
    "workflow_repository_id", "workflow_head_repository_id", "workflow_head_branch", "workflow_head_sha",
    "attempt_binding_basis", "metadata_observed_at",
}
COMPLETION_BASIS = "caller_supplied_explicit_completion_time_unverified"
ATTEMPT_BASIS = "caller_supplied_explicit_attempt_association_unverified"


@dataclass(frozen=True)
class Pins:
    run_metadata_sha256: str
    artifact_metadata_sha256: str
    run_id: str
    run_attempt: int
    artifact_id: str
    repository_id: str
    workflow_id: str
    head_sha: str
    event: str
    as_of: str
    max_age_seconds: int = 86400


def _decimal(value):
    return isinstance(value, str) and RUN.fullmatch(value) is not None


def _hex(value, pattern=HEX):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _metadata(data, expected, pinned):
    require(type(data) is bytes and len(data) <= MAX_METADATA, "metadata byte budget")
    require(_hex(pinned) and sha(data) == pinned, "metadata digest mismatch")
    try:
        value = parse(data)
        require(type(value) is dict and set(value) == expected and
                type(value["metadata_version"]) is int and value["metadata_version"] == 1,
                "strict normalized metadata schema/version mismatch")
        require(isinstance(value["provenance"], str) and value["provenance"] in ORIGINS,
                "metadata provenance invalid")
        return value
    except (TypeError, KeyError, UnicodeError, RecursionError, ValueError):
        raise ValueError("invalid normalized metadata") from None


def _manifest_digest(archive):
    """Extract one exact original manifest via existing bounded ZIP validators.

    The full archive then goes through existing sidecar build_receipt validation.
    Do not use ZipFile.read's declared-size prefix as an integrity assertion.
    """
    require(type(archive) is bytes and len(archive) <= MAX_UNCOMPRESSED, "archive byte budget")
    central_offset, entries = zip_envelope(archive)
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        infos = z.infolist()
        require(z.start_dir == central_offset and [(i.orig_filename,i.header_offset) for i in infos] == entries,
                "ZIP envelope mismatch")
        members = sorted(infos,key=lambda i:i.header_offset)
        manifests = [i for i in members if i.filename == i.orig_filename == "collection.json"]
        require(len(manifests) == 1, "missing or ambiguous manifest")
        info=manifests[0]
        idx=members.index(info)
        next_offset=members[idx+1].header_offset if idx+1<len(members) else z.start_dir
        payload=strict_member(archive,info,next_offset,0)
        return sha(payload)


def build_producer(archive: bytes, run_metadata: bytes, artifact_metadata: bytes, *, pins: Pins):
    """Return exact v1 sidecar producer bytes and metadata-only validation receipt.

    All pins and metadata are caller claims. Exact-byte checking never authenticates
    GitHub, an artifact download, a completion event, or an attempt association.
    """
    require(type(pins) is Pins, "explicit independent caller pins required")
    require(all(_decimal(x) for x in (pins.run_id,pins.artifact_id,pins.repository_id,pins.workflow_id))
            and type(pins.run_attempt) is int and 1 <= pins.run_attempt <= 100 and _hex(pins.head_sha,HEAD)
            and isinstance(pins.event,str) and pins.event in ALLOWED_EVENTS
            and type(pins.max_age_seconds) is int and 0 < pins.max_age_seconds <= 604800,
            "invalid independent pin")
    run = _metadata(run_metadata,RUN_KEYS,pins.run_metadata_sha256)
    artifact = _metadata(artifact_metadata,ARTIFACT_KEYS,pins.artifact_metadata_sha256)
    require(run["provenance"] == artifact["provenance"], "metadata origin mismatch")
    require(run["repository"] == run["head_repository"] == REPO and
            run["repository_id"] == run["head_repository_id"] == pins.repository_id and
            run["workflow_id"] == pins.workflow_id and run["workflow_path"] == WORKFLOW and
            run["workflow_name"] == WORKFLOW_NAME and run["head_branch"] == "main" and
            run["head_sha"] == pins.head_sha and run["run_id"] == pins.run_id and
            type(run["run_attempt"]) is int and run["run_attempt"] == pins.run_attempt and
            run["event"] == pins.event and run["status"] == "completed" and run["conclusion"] == "success",
            "producer run identity/status mismatch")
    require(run["completion_time_basis"] == COMPLETION_BASIS, "explicit completion time required")
    require(artifact["artifact_id"] == pins.artifact_id and artifact["artifact_name"] == ARTIFACT_NAME and
            artifact["workflow_run_id"] == pins.run_id and type(artifact["workflow_run_attempt"]) is int and
            artifact["workflow_run_attempt"] == pins.run_attempt and artifact["workflow_repository_id"] == pins.repository_id
            and artifact["workflow_head_repository_id"] == pins.repository_id and
            artifact["workflow_head_branch"] == "main" and artifact["workflow_head_sha"] == pins.head_sha and
            artifact["attempt_binding_basis"] == ATTEMPT_BASIS, "artifact identity/attempt mismatch")
    require(artifact["expired"] is False and type(artifact["size_in_bytes"]) is int and
            0 < artifact["size_in_bytes"] <= MAX_UNCOMPRESSED and type(archive) is bytes and
            len(archive) == artifact["size_in_bytes"], "expired artifact or archive size mismatch")
    archive_sha=sha(archive)
    require(isinstance(artifact["digest"],str) and artifact["digest"]=="sha256:"+archive_sha,
            "artifact digest missing or not exact archive SHA256")
    start,finish,cutoff = date(run["run_started_at"]),date(run["run_completed_at"]),date(pins.as_of)
    created,expires = date(artifact["created_at"]),date(artifact["expires_at"])
    run_seen,artifact_seen = date(run["metadata_observed_at"]),date(artifact["metadata_observed_at"])
    require(start <= created <= finish <= run_seen <= cutoff and finish <= artifact_seen <= cutoff and
            cutoff < expires and (cutoff-finish).total_seconds() <= pins.max_age_seconds,
            "producer/artifact time, expiry or freshness mismatch")
    manifest_sha=_manifest_digest(archive)
    receipt={"receipt_version":1,"provenance":run["provenance"],"repository":REPO,"head_repository":REPO,
             "workflow":WORKFLOW,"branch":"main","run_id":pins.run_id,"run_attempt":pins.run_attempt,
             "artifact_id":pins.artifact_id,"artifact_name":ARTIFACT_NAME,"head_sha":pins.head_sha,
             "run_started_at":run["run_started_at"],"run_completed_at":run["run_completed_at"],
             "conclusion":"success","archive_sha256":archive_sha,"manifest_sha256":manifest_sha}
    require(set(receipt)==RECEIPT_KEYS,"existing sidecar receipt schema changed")
    raw=canonical(receipt)
    sidecar=build_receipt(archive,raw,expected_receipt_sha=sha(raw),expected_run=pins.run_id,
                          expected_head=pins.head_sha,as_of=pins.as_of,max_age_seconds=pins.max_age_seconds)
    # The pinned workflow collects the corpus before uploading the artifact.
    # Use the already strictly parsed original collection manifest timestamp.
    require(date(sidecar["collection_finished_at"]) <= created <= finish,
            "artifact created before collection completed")
    metadata={"schema_version":1,"scope":"offline normalized supplied metadata integrity only",
              "binding":"caller_pins_match_supplied_unverified_metadata_and_archive",
              "producer_receipt_sha256":sha(raw),"run_metadata_sha256":pins.run_metadata_sha256,
              "artifact_metadata_sha256":pins.artifact_metadata_sha256,"workflow_id":pins.workflow_id,
              "workflow_name":WORKFLOW_NAME,"event":pins.event,"repository_id":pins.repository_id,
              "artifact_created_at":artifact["created_at"],"artifact_expires_at":artifact["expires_at"],
              "run_metadata_observed_at":run["metadata_observed_at"],
              "artifact_metadata_observed_at":artifact["metadata_observed_at"],
              "completion_time_basis":COMPLETION_BASIS,"attempt_binding_basis":ATTEMPT_BASIS,
              "producer_identity_authenticated":False,"connector_identity_authenticated":False,
              "artifact_origin_authenticated":False,"publication_eligible":False,"provider_calls":0,
              "sidecar_validation":sidecar}
    return raw,metadata


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--enable-offline-builder",action="store_true")
    for x in ("archive","run-metadata","artifact-metadata"):
        p.add_argument("--"+x,type=Path)
    for x in ("run-metadata-sha256","artifact-metadata-sha256","run-id","artifact-id","repository-id","workflow-id",
              "head-sha","event","as-of"):
        p.add_argument("--"+x)
    p.add_argument("--run-attempt",type=int)
    p.add_argument("--max-age-seconds",type=int,default=86400)
    args=p.parse_args()
    if not args.enable_offline_builder:
        return
    try:
        pins=Pins(args.run_metadata_sha256,args.artifact_metadata_sha256,args.run_id,args.run_attempt,
                  args.artifact_id,args.repository_id,args.workflow_id,args.head_sha,args.event,args.as_of,args.max_age_seconds)
        raw,metadata=build_producer(bounded_read(args.archive,MAX_UNCOMPRESSED),bounded_read(args.run_metadata,MAX_METADATA),
                                    bounded_read(args.artifact_metadata,MAX_METADATA),pins=pins)
    except Exception:
        p.exit(2,"Offline producer receipt blocked; verify exact metadata/archive pins.\n")
    # Canonical bytes text, not a pretty-printed alternative receipt. No raw
    # member, metadata payload, URL list, title or body in output.
    import json
    print(json.dumps({"producer_receipt_canonical_utf8":raw.decode(),"validation":metadata},sort_keys=True))


if __name__=="__main__":
    main()
