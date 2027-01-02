# Primary release event vs activity intake (offline candidate)

Isolated parser/fixture contract, no configured feed, transport, source
collection, fresh Jan2 release data, provider, production or remote changes.
Seven synthetic tests and Ruff pass. Copies the preceding primary release parser
unchanged (SHA dc53323befed863b66e5425b640b229b06a274ccd678cd080bb5be8f4b55a967)
and wraps only its official GitHub Releases result. This is a contract candidate,
not release evidence.

## Existing architecture audit

- Legacy GitHub Search collector stores pushed_at as published; its topics,
  age/stars filter and activity score are not official release events.
- Legacy HF Trending Models/Datasets uses lastModified or createdAt fallback
  in published, and likes/downloads/trending score. None is model publication
  or a particular immutable version. The existing release inventory correctly
  separates those lanes: 487/695 capture memberships are repo/registry
  activity/trending proxies; zero recognized dedicated event lane does not
  mean zero actual launches.
- The existing primary_releases adapter already checks official GitHub Releases
  ID/tag, draft/prerelease, published_at, chronology, pagination, raw capture
  hash and URL; reuse it rather than adding another HTTP route. Its PyTorch RSS
  result is publisher_article metadata, not release-note/launch evidence.
  GitHub official docs explicitly say latest-release ordering uses created_at
  (commit date, not release publication); use the captured published_at field
  instead, and keep source adapter's conservative chronology checks.
- HF documentation exposes branches and tags through list_repo_refs and
  GitRefInfo(name, ref, target_commit). No publication timestamp is guaranteed;
  target commit, tag name or trending is not a release date.

Documentation consulted (schema only):
- https://docs.github.com/en/rest/releases/releases#get-the-latest-release
- https://huggingface.co/docs/huggingface_hub/guides/repository
- https://huggingface.co/docs/huggingface_hub/v0.21.1/package_reference/hf_api

## Contract

Each emitted Event contains explicit event type/entity/event identity,
version label and optional commit, event date and precision, field provenance,
observed UTC/capture digest/entry index, source schema and optional exact
locator. Unknown dates remain None or date-only with unknown boundary/timezone.
Every record has availability/authentication/semantic support unassessed.
No counts of verified launches, no combined cross-source dedup claim.

- github(Capture(...), start/end): existing three allowlisted GitHub Releases
  endpoints only. Stable identity is native release ID scoped to repo, version
  tag is NOT immutable target commit, published_at differs from pushed_at or
  created_at. Draft, undated/invalid/ambiguous/chronologically impossible
  records not release candidates. Prereleases separate. Empty, 304, partial
  and pagination remain coverage states, not recall. No GitHub target commit
  resolution or tag-to-publication inference.
- hf_refs(repo, projection, observed): normalized SDK projection, not raw HTTP
  bytes, shape {schema_version:1,repo_id,repo_type:model,tags:[...],branches:[...]};
  each ref exactly {name,ref,target_commit}. Distinct model ref ID is stable
  even if target commit moves. Duplicate ref conflicts quarantined, no release
  event/date counted. compare_ref_observations compares two nonconflicting
  observed ref targets only, not meaning or release. No actual HF endpoint called.
- vendor_notes(VendorSchema(...), projection, observed, start/end): explicit
  inactive caller-defined vendor mapping and normalized fixture schema. Each
  row exactly event_type=release_note_published, product, native_note_id,
  version, publication_date, date_basis (UTC_calendar_date,
  local_calendar_date_unknown_timezone or RFC3339_timestamp), exact note_url.
  Source and note host/path verified, invalid/unknown/future dates quarantined,
  date-only never fabricated midnight and overlapping/unknown-timezone values
  not counted fresh. Counts release-note metadata candidates, not product
  availability, tag immutability or deployment. Mapping for a real vendor's
  exact artifacts and date provenance still required.
- activities(kind, projection, observed): synthetic GitHub Search/HF trending
  metadata only; separately preserve bounded reported activity timestamps and
  popularity fields with explicit status, no release date/version/primary event
  inference even when extra claimed fields are supplied.

All functions are pure and offline. Raw response bodies not exported by the
new contract, only supplied-byte digest and source/field receipts. JSON size
and nesting bounded by copied parser. No implicit vendor registration or
network client. Future authorized adapter requires exact official repository/
publisher identity, real transport and capture metadata, explicit parser
mapping, pagination/conditional cache/coverage receipts, immutable custody,
cross-observation conflict handling and human/source-supported editorial
review. This synthetic wrapper does not itself authenticate publisher data,
perform deploys, or prove release availability.

Independent tag-grammar hardening: wrapper rejects a malformed GitHub tag
even when the prior parser's exact URL/tag check accepts matching malformed
text. Conservative component-safe validation rejects empty/hidden/dot-suffix
or .lock-suffix components, leading/trailing/doubled slash, consecutive dots,
@{ and standalone @, whitespace, control/format characters and Git meta
characters. Exact legitimate slash-separated and Unicode names are retained.
Invalid rows increment rejection count and mark receipt partial rather than
becoming release candidates. The copied primary parser remains unchanged.
The seventh synthetic test exercises malformed matched URL/tag pairs and
valid encoded slash/Unicode tags.
