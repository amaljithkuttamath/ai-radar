"""Synthetic-only offline normalized Actions metadata + existing sidecar checks."""
from dataclasses import replace
import io
import json
import zipfile

import pytest

from radar_next.ledger import canonical, sha
from radar_next.producer_receipt import (ARTIFACT_NAME, ATTEMPT_BASIS, COMPLETION_BASIS, WORKFLOW_NAME,
                                         Pins, build_producer, main)
from radar_next.receipt_sidecar import REPO, WORKFLOW, build_receipt
from radar_next.tests.test_receipt_sidecar import ASOF, HEAD, MANIFEST, NAME, ROW, START, fixture

RUN_FINISH = "2030-01-02T10:02:30Z"
ARTIFACT_CREATED = "2030-01-02T10:02:10Z"


def example():
    blob=io.BytesIO()
    with zipfile.ZipFile(blob,"w",compression=zipfile.ZIP_STORED) as z:
        for name,data in (("collection.json",MANIFEST),(NAME,ROW)):
            z.writestr(zipfile.ZipInfo(name,date_time=(2030,1,2,10,2,10)),canonical(data))
    archive=blob.getvalue()
    run={"metadata_version":1,"provenance":"synthetic_fixture","repository":REPO,"repository_id":"91",
         "head_repository":REPO,"head_repository_id":"91","workflow_path":WORKFLOW,
         "workflow_name":WORKFLOW_NAME,"workflow_id":"92","event":"schedule","head_branch":"main",
         "head_sha":HEAD,"run_id":"7","run_attempt":1,"status":"completed","conclusion":"success",
         "run_started_at":START,"run_completed_at":RUN_FINISH,"completion_time_basis":COMPLETION_BASIS,
         "metadata_observed_at":ASOF}
    artifact={"metadata_version":1,"provenance":"synthetic_fixture","artifact_id":"8",
              "artifact_name":ARTIFACT_NAME,"digest":"sha256:"+sha(archive),"size_in_bytes":len(archive),
              "expired":False,"created_at":ARTIFACT_CREATED,"expires_at":"2030-01-09T10:02:10Z",
              "workflow_run_id":"7","workflow_run_attempt":1,"workflow_repository_id":"91",
              "workflow_head_repository_id":"91","workflow_head_branch":"main","workflow_head_sha":HEAD,
              "attempt_binding_basis":ATTEMPT_BASIS,"metadata_observed_at":ASOF}
    pins=Pins(sha(canonical(run)),sha(canonical(artifact)),"7",1,"8","91","92",HEAD,"schedule",ASOF)
    return archive,run,artifact,pins


def build_modified(run_changes=None,artifact_changes=None,pin_changes=None,*,remove_run=None,remove_artifact=None):
    archive,run,artifact,pins=example()
    run.update(run_changes or {})
    artifact.update(artifact_changes or {})
    if remove_run:
        run.pop(remove_run)
    if remove_artifact:
        artifact.pop(remove_artifact)
    rb,ab=canonical(run),canonical(artifact)
    pins=replace(pins,run_metadata_sha256=sha(rb),artifact_metadata_sha256=sha(ab),**(pin_changes or {}))
    return build_producer(archive,rb,ab,pins=pins)


def test_exact_reproducible_receipt_reuses_sidecar():
    archive,run,artifact,pins=example()
    raw,result=build_producer(archive,canonical(run),canonical(artifact),pins=pins)
    old=build_receipt(archive,raw,expected_receipt_sha=sha(raw),expected_run=pins.run_id,
                      expected_head=pins.head_sha,as_of=pins.as_of)
    assert result["sidecar_validation"]==old
    expected=json.loads(fixture()[1])
    expected["archive_sha256"]=sha(archive)
    expected["run_completed_at"]=RUN_FINISH
    assert raw==canonical(expected)  # same exact v1 schema; deterministic synthetic archive timestamp
    assert result["producer_receipt_sha256"]==sha(raw)
    assert result["sidecar_validation"]["manifest_status"]=="degraded"
    assert not result["producer_identity_authenticated"] and not result["connector_identity_authenticated"]
    assert not result["artifact_origin_authenticated"] and not result["publication_eligible"]
    assert not old["producer_identity_authenticated"] and not old["publication_eligible"]
    assert result["provider_calls"]==0
    assert build_producer(archive,canonical(run),canonical(artifact),pins=pins)==(raw,result)
    for v in (ROW["title"],ROW["raw_summary"],ROW["url"],ROW["id"]):
        assert v not in json.dumps(result)


@pytest.mark.parametrize("changes",[
    {"workflow_path":"other.yml"},{"workflow_name":"Collect Corpus"},{"workflow_id":"93"},{"event":"push"},
    {"event":"workflow_dispatch"},{"head_branch":"dev"},{"head_sha":"c"*40},{"head_repository":"fork/repo"},
    {"repository_id":"99"},{"head_repository_id":"100"},{"run_id":"9"},{"run_attempt":True},
    {"run_attempt":2},{"status":"in_progress"},{"conclusion":"failure"},{"completion_time_basis":"updated_at"},
    {"run_completed_at":"2030-01-02T10:05:00Z"},{"metadata_observed_at":"2030-01-02T10:01:00Z"},
    {"provenance":"authenticated"},{"updated_at":RUN_FINISH},{"metadata_version":True},{"archive_download_url":"https://example.invalid"}
])
def test_wrong_run_metadata_fails_closed(changes):
    with pytest.raises(ValueError):
        build_modified(run_changes=changes)


@pytest.mark.parametrize("changes",[
    {"artifact_id":"10"},{"artifact_name":"collection-failure"},{"digest":None},{"digest":"0"*64},
    {"digest":"sha256:"+"0"*64},{"size_in_bytes":True},{"size_in_bytes":1},{"expired":True},{"expired":0},
    {"workflow_run_id":"9"},{"workflow_run_attempt":2},{"workflow_run_attempt":True},{"workflow_repository_id":"99"},
    {"workflow_head_repository_id":"99"},{"workflow_head_branch":"dev"},{"workflow_head_sha":"c"*40},
    {"attempt_binding_basis":"copied_from_run"},{"created_at":"2030-01-02T09:59:00Z"},
    {"created_at":"2030-01-02T10:03:00Z"},{"expires_at":ASOF},{"expires_at":"2030-01-02T10:02:00Z"},
    {"metadata_observed_at":"2030-01-02T10:04:00Z"},{"metadata_observed_at":"2030-01-02T10:01:00Z"},
    {"provenance":"provided_unverified"},{"workflow_run":{}},{"updated_at":RUN_FINISH},
])
def test_wrong_artifact_metadata_fails_closed(changes):
    with pytest.raises(ValueError):
        build_modified(artifact_changes=changes)


@pytest.mark.parametrize("missing",["run_completed_at","completion_time_basis","event","workflow_id","status"])
def test_missing_run_fields_not_inferred(missing):
    with pytest.raises(ValueError):
        build_modified(remove_run=missing)


@pytest.mark.parametrize("missing",["digest","expired","expires_at","workflow_run_attempt","attempt_binding_basis"])
def test_missing_artifact_fields_not_inferred(missing):
    with pytest.raises(ValueError):
        build_modified(remove_artifact=missing)


@pytest.mark.parametrize("changes",[
    {"artifact_id":"9"},{"run_id":"9"},{"run_attempt":True},{"repository_id":"0"},
    {"workflow_id":"0"},{"head_sha":"bad"},{"event":"push"},{"as_of":"2030-01-02T10:02:30Z"},
    {"max_age_seconds":29},{"as_of":"2030-01-10T10:00:00Z"}
])
def test_independent_pin_mismatch(changes):
    with pytest.raises(ValueError):
        build_modified(pin_changes=changes)


def test_both_allowed_event_and_origin_values():
    _,result=build_modified(run_changes={"event":"workflow_dispatch","provenance":"provided_unverified"},
                            artifact_changes={"provenance":"provided_unverified"},
                            pin_changes={"event":"workflow_dispatch"})
    assert result["event"]=="workflow_dispatch"
    assert result["sidecar_validation"]["producer_provenance"]=="provided_unverified"
    assert not result["producer_identity_authenticated"]


def test_duplicate_json_stale_pins_and_exact_bytes():
    archive,run,artifact,pins=example()
    raw=canonical(run)
    ar=canonical(artifact)
    collision=raw[:-1]+b',"run\\u005fid":"7"}'
    with pytest.raises(ValueError):
        build_producer(archive,collision,ar,pins=replace(pins,run_metadata_sha256=sha(collision)))
    with pytest.raises(ValueError):
        build_producer(archive,raw+b" ",ar,pins=pins)
    with pytest.raises(ValueError):
        build_producer(archive+b"x",raw,ar,pins=pins)


def test_full_sidecar_rejects_invalid_archive_even_with_matching_metadata():
    _,run,artifact,pins=example()
    bad,_=fixture(row=ROW|{"category":"hardware"})
    artifact.update(digest="sha256:"+sha(bad),size_in_bytes=len(bad))
    ar=canonical(artifact)
    with pytest.raises(ValueError):
        build_producer(bad,canonical(run),ar,pins=replace(pins,artifact_metadata_sha256=sha(ar)))


def test_default_off_no_input_read(monkeypatch,capsys):
    import sys
    from radar_next import producer_receipt
    monkeypatch.setattr(sys,"argv",["producer_receipt"])
    def blocked(*args):
        pytest.fail("default off must not read")
    monkeypatch.setattr(producer_receipt,"bounded_read",blocked)
    main()
    assert capsys.readouterr().out==""


def test_coherently_rehashed_artifact_before_manifest_completion_rejected():
    # Inside the pinned run and otherwise internally consistent. Rehashing
    # the caller metadata cannot justify an upload preceding collection finish.
    with pytest.raises(ValueError,match="artifact created before collection completed"):
        build_modified(artifact_changes={"created_at":"2030-01-02T10:01:59.999999Z"})


@pytest.mark.parametrize("created",["2030-01-02 10:02:10Z","2030-01-02T10:02:10",
                                     "2030-01-02T11:02:10+01:00","2030-01-02T10:02:10+0000"])
def test_artifact_creation_strict_utc_timestamp(created):
    with pytest.raises(ValueError):
        build_modified(artifact_changes={"created_at":created})


def test_artifact_creation_at_manifest_completion_allowed():
    _,result=build_modified(artifact_changes={"created_at":"2030-01-02T10:02:00+00:00"})
    assert result["sidecar_validation"]["collection_finished_at"]=="2030-01-02T10:02:00.000000+00:00"
    assert not result["producer_identity_authenticated"]
