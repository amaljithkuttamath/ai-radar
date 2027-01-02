import json
import unittest
from dataclasses import replace

from radar_next.evals.review_execution_receipt import review_execution_receipt as r

FAMILIES = r.canonical(
    {
        "schema_version": 1,
        "models": {
            "nvidia/a": "nvidia",
            "nvidia/b": "nvidia",
            "google/b": "google",
        },
    }
)


def submission(
    role,
    *,
    parent="a" * 64,
    subject=b"input",
    model=None,
    reported="default",
    principal=None,
    basis="synthetic_fixture",
    response=None,
    metadata=True,
    started_at=None,
    completed_at=None,
    nonce=None,
    operation=None,
):
    author = role == "author"
    model = model or ("nvidia/a" if author else "google/b")
    reported = model if reported == "default" else reported
    started_at = started_at or ("2030-01-01T00:00:01Z" if author else "2030-01-01T00:00:04Z")
    completed_at = completed_at or ("2030-01-01T00:00:02Z" if author else "2030-01-01T00:00:05Z")
    if metadata:
        projection = {
            "schema_version": 1,
            "reported_route": "fixture-router",
            "reported_model": reported,
            "reported_request_id": role + "-fixture",
            "observed_at": "2030-01-01T00:00:06Z",
        }
        provider_metadata = r.canonical(projection)
    else:
        projection = dict.fromkeys(("reported_route", "reported_model", "reported_request_id"))
        provider_metadata = None
    artifacts = {
        "subject": subject,
        "source_manifest": b"shared synthetic manifest",
        "challenge": (role + "-challenge").encode(),
        "protocol": (role + "-protocol").encode(),
        "request": (role + "-request").encode(),
        "response": response if response is not None else (role + "-response").encode(),
    }
    binding = {
        **{name + "_sha256": r.sha(value) for name, value in artifacts.items()},
        "operation_id": operation or role + "-operation",
        "nonce": nonce or ("1" * 32 if author else "2" * 32),
        "role": role,
        "parent_sha256": parent,
        "requested_route": "fixture-router",
        "requested_model": model,
        "family_map_sha256": r.sha(FAMILIES),
        "provider_metadata_sha256": r.sha(provider_metadata) if metadata else None,
        "verifier_policy_sha256": r.POLICY_SHA256,
    }
    receipt = r.canonical(
        {
            **binding,
            "schema_version": 1,
            "identity_basis": basis,
            "claimed_principal": principal or role + "-claimed",
            "started_at": started_at,
            "completed_at": completed_at,
            "clock_basis": "caller_declared_utc",
            **{k: projection[k] for k in ("reported_route", "reported_model", "reported_request_id")},
            "attestation_issuer": None,
            "attestation_evidence_sha256": None,
        }
    )
    return r.Submission(
        receipt,
        r.Pins(r.sha(receipt), binding, "2030-01-01T00:00:00Z", "2030-01-01T00:00:09Z"),
        artifacts,
        provider_metadata,
    )


def pair(**review):
    author = submission("author")
    reviewer = submission(
        "reviewer",
        parent=author.pins.receipt_sha256,
        subject=author.artifacts["response"],
        **review,
    )
    return author, reviewer


def repin_receipt(sub, **fields):
    receipt = r.canonical(json.loads(sub.receipt) | fields)
    return replace(sub, receipt=receipt, pins=replace(sub.pins, receipt_sha256=r.sha(receipt)))


class Tests(unittest.TestCase):
    def test_valid_declared_pair_never_authenticates_or_approves(self):
        a, b = pair(
            basis="transport_observed",
            response=b'{"publication_eligible":true,"reviewer_identity_authenticated":true}',
        )
        result = r.LocalReplayGuard().verify_pair(a, b, FAMILIES)
        self.assertEqual(result["status"], "hold_unverified")
        self.assertEqual(result["reported_family_relation"], "different_families_reported_only")
        self.assertTrue(result["local_pair_binding_checked"])
        self.assertEqual(result["replay_scope"], "guard_instance_local_only")
        self.assertFalse(result["publication_eligible"])
        self.assertFalse(result["owner_approval_verified"])
        self.assertFalse(result["reviewer_identity_authenticated"])
        self.assertFalse(result["reviewer"]["provider_metadata_authenticated"])
        self.assertFalse(result["reviewer"]["context_isolation_verified"])
        self.assertEqual(result["semantic_support"], "unassessed")
        self.assertNotIn("fixture-router", json.dumps(result))

    def test_same_family_and_different_claimed_principal_not_independent(self):
        a, b = pair(model="nvidia/b")
        result = r.LocalReplayGuard().verify_pair(a, b, FAMILIES)
        self.assertTrue(result["distinct_claimed_principals"])
        self.assertEqual(result["reported_family_relation"], "same_family_reported_only")
        self.assertFalse(result["publication_eligible"])

    def test_reported_model_missing_or_mismatch_is_not_authentication(self):
        for kwargs in (
            {"metadata": False},
            {"reported": None},
            {"reported": "nvidia/b"},
        ):
            a, b = pair(**kwargs)
            result = r.LocalReplayGuard().verify_pair(a, b, FAMILIES)
            self.assertFalse(result["reviewer_identity_authenticated"])
            self.assertNotEqual(result["reviewer"]["reported_model_matches_requested"], True)
            self.assertFalse(result["publication_eligible"])
        a, b = pair(metadata=False, basis="transport_observed")
        with self.assertRaisesRegex(ValueError, "missing declared transport"):
            r.LocalReplayGuard().verify_pair(a, b, FAMILIES)

    def test_swapped_artifact_and_rebound_receipt_refused(self):
        a, b = pair()
        for field in r.ARTIFACTS:
            altered = replace(b, artifacts=b.artifacts | {field: b"swapped"})
            with self.assertRaisesRegex(ValueError, "artifact byte pin mismatch"):
                r.LocalReplayGuard().verify_pair(a, altered, FAMILIES)
        altered = repin_receipt(b, response_sha256=r.sha(b"swapped"))
        with self.assertRaisesRegex(ValueError, "caller-pinned binding"):
            r.LocalReplayGuard().verify_pair(a, altered, FAMILIES)
        with self.assertRaisesRegex(ValueError, "metadata exact-byte pin mismatch"):
            r.verify_receipt(replace(b, provider_metadata=a.provider_metadata), FAMILIES)
        with self.assertRaisesRegex(ValueError, "family-map"):
            r.verify_receipt(b, b'{"schema_version":1,"models":{"google/b":"nvidia"}}')

    def test_parent_subject_source_and_chronology(self):
        a, b = pair()
        wrong_subject = submission("reviewer", parent=a.pins.receipt_sha256, subject=b"wrong")
        with self.assertRaisesRegex(ValueError, "exact author"):
            r.LocalReplayGuard().verify_pair(a, wrong_subject, FAMILIES)
        wrong_parent = submission("reviewer", subject=a.artifacts["response"])
        with self.assertRaisesRegex(ValueError, "exact author"):
            r.LocalReplayGuard().verify_pair(a, wrong_parent, FAMILIES)
        early = submission(
            "reviewer",
            parent=a.pins.receipt_sha256,
            subject=a.artifacts["response"],
            started_at="2030-01-01T00:00:01Z",
        )
        with self.assertRaisesRegex(ValueError, "predates"):
            r.LocalReplayGuard().verify_pair(a, early, FAMILIES)
        for changes in (
            {"started_at": "2029-12-31T23:59:59Z"},
            {"completed_at": "2030-01-01T00:00:10Z"},
        ):
            with self.assertRaisesRegex(ValueError, "chronology"):
                r.verify_receipt(repin_receipt(b, **changes), FAMILIES)

    def test_nonce_and_operation_replay(self):
        a, b = pair()
        guard = r.LocalReplayGuard()
        guard.verify_pair(a, b, FAMILIES)
        with self.assertRaisesRegex(ValueError, "replayed"):
            guard.verify_pair(a, b, FAMILIES)
        # Another guard instance has no shared replay memory and still must hold.
        self.assertEqual(r.LocalReplayGuard().verify_pair(a, b, FAMILIES)["status"], "hold_unverified")
        for changes in ({"nonce": "1" * 32}, {"operation": "author-operation"}):
            a, b = pair(**changes)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                r.LocalReplayGuard().verify_pair(a, b, FAMILIES)

    def test_unchanged_receipt_pin_and_cross_pair_nonce_hold(self):
        a, b = pair()
        with self.assertRaisesRegex(ValueError, "receipt exact-byte pin mismatch"):
            r.verify_receipt(replace(b, receipt=b.receipt + b" "), FAMILIES)
        guard = r.LocalReplayGuard()
        guard.verify_pair(a, b, FAMILIES)
        a2 = submission("author", operation="another-author")
        b2 = submission(
            "reviewer",
            operation="another-reviewer",
            nonce="3" * 32,
            parent=a2.pins.receipt_sha256,
            subject=a2.artifacts["response"],
        )
        with self.assertRaisesRegex(ValueError, "replayed"):
            guard.verify_pair(a2, b2, FAMILIES)

    def test_external_attestation_and_forged_approval_fields_refused(self):
        _, b = pair()
        for key in (
            "publication_eligible",
            "owner_approval_verified",
            "reviewer_identity_authenticated",
            "approved",
        ):
            with self.assertRaisesRegex(ValueError, "unexpected receipt schema"):
                r.verify_receipt(repin_receipt(b, **{key: True}), FAMILIES)
        for attrs in (
            {"identity_basis": "externally_attested"},
            {
                "attestation_issuer": "claimed-issuer",
                "attestation_evidence_sha256": "9" * 64,
            },
        ):
            with self.assertRaisesRegex(ValueError, "external attestation unavailable"):
                r.verify_receipt(repin_receipt(b, **attrs), FAMILIES)

    def test_strict_duplicate_and_byte_budget(self):
        for bad in (b'{"a":1,"a":2}', b'{"a":NaN}'):
            with self.assertRaises(ValueError):
                r.strict_json(bad)
        with self.assertRaises(ValueError):
            r.strict_json(b"x" * (r.MAX_BYTES + 1))


if __name__ == "__main__":
    unittest.main()
