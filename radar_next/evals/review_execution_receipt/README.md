# Offline review execution receipt v1 (synthetic-only candidate)

Separate scratch prototype. No changes to the existing Radar gate/transport,
no provider, keys, service calls, source retrieval, actual reviewer, signed
trust root, autonomy or publication. It intentionally **never authenticates
an author/reviewer or permits publication**, including when the bytes contain
approval claims or are supplied with nonzero independently pinned digests.

The strict local receipt binds a declared role/principal, one-time operation
and nonce, parent receipt digest, exact subject/author output, source manifest,
challenge, protocol, request and response bytes, explicit route/model and
separately declared reported route/model/request ID, pinned local model-family
map and an offline verifier policy hash. Actual provider messages are not
parsed or emitted; metadata is an optional separate strictly pinned normalized
projection, not an authenticated transport transcript. All timestamps must
be caller-declared UTC in a separately supplied window; start <= finish <=
metadata observation <= cutoff. Exact-byte pins and canonical JSON bindings
are checked; they do not prove an external transmission, labeler identity,
timing, model weights, family lineage or semantic verdict.

identity_basis is a **declared** label: synthetic_fixture, caller_declared,
or transport_observed (requires matching supplied metadata projection).
Externally attested is not a valid mode; non-null issuer/evidence fields are
rejected by this version's hardcoded offline verifier policy. Unknown and
unavailable metadata stays explicit null; the family map is purely local
and pin-bound, not independently verified lineage. No owner approval or
verified semantic/publication claim is a permissible receipt field.

Call verify_receipt(Submission, family_map_bytes) to check one receipt. The
Submission contains exact bytes, independent caller Pins for the receipt
and all binding fields, caller time bounds, six exact artifact byte strings
and optional normalized provider metadata bytes. The family map is
{"schema_version":1,"models":{"model-id":"family-id"}}. Inputs are bounded;
JSON metadata rejects duplicates/nonfinite constants. Only compact receipt
metadata is returned, not source body/response text. There is no credential
field; callers must never encode secrets in label values.

LocalReplayGuard.verify_pair(author, reviewer, family_map_bytes) validates
the author and reviewer independently and requires reviewer parent to equal
the author receipt digest, reviewer subject to equal exact author response
digest, same source manifest, distinct roles and nonce/operation IDs, and
declared review start not before author completion. Multiple claimed actors
or different reported families never authenticate separation. A guard-instance-local
duplicate barrier rejects replay within that particular guard instance only.
A new instance has no shared memory, even in the same process; this is not
durable or externally trusted custody, and it is not a dispatcher. Even a structurally valid pair is hold_unverified;
unknown, same-family or requesting/reported-model disagreement is called out.
The current policy has no authenticated signer or independent verifier, no
exception flag, no provider calls and no publication eligibility. Real future
attestation would require separately authorized trust roots, role separation
and verified execution/consent evidence; not this prototype.

Nine synthetic tests cover exact byte pins, swapped inputs/response/metadata,
same claimed-family routes, unknown/reported model mismatch, chronology,
parent/subject linkage, nonce/operation replay, forged auth/approval fields
inside receipts and response body, and unavailable external attestation.
Python 3.10-compatible explicit UTC normalization. Run from repository root. Run offline:

    PYTHONDONTWRITEBYTECODE=1 python -m pytest -q radar_next/evals/review_execution_receipt

This is contract falsification, not actual independent review or semantic accuracy.
