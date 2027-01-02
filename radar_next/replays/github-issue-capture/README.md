# Offline GitHub public issue/comment capture receipt

This file documents the V2 experiment frozen in commit
`9a63ce4c07fffc4b1b57806b3f72561a4c06ea59`. For the subsequent V3 parser
and separately dated evaluation, see [V3.md](V3.md). The original V2
receipt remains unchanged.

Portable candidate for public AI Radar `radar-next` base
`494725834f2199c752b765ddc26b86cce3c5b874`. This is a standalone parser in
`radar_next/github_issue_capture.py` and synthetic unittest contract, following
the explicit receipt/candidate boundary of `release_events.py` at that base
(SHA-256 `dc61903b4ffd6f6eaf79307370764821e995209f877e6c53b23ca4948df2621c`).
No new collector, HTTP, credentials, body retrieval, scheduling, production
configuration, editorial claim, UI, launch, or source-coverage claim.

## Input contract

The only initially allowed exact repository is `openai/codex`. A future
separately authorized caller must collect and validate metadata-only projections
from two independently paginated endpoints:

- `/repos/openai/codex/issues?state=all&sort=updated&direction=desc&since=...&per_page=100&page=1`
- `/repos/openai/codex/issues/comments?sort=updated&direction=desc&since=...&per_page=100&page=1`

These endpoints filter **updated activity**, not issuance/creation. The
request's `since` is the UTC start floored to seconds (a broader query for a
fractional start); the actual candidate timestamp window is **(start, end]**
using parsed UTC times, with all observations at/after end and all row creation
and update times at/before observation. Since the list query is strictly
updated-after the requested second, any list row with updated_at at/before
that second is suppressed and makes its lane partial. Parent lookups are not
list queries and are exempt from this since condition. No implicit timezone; exact Z or +00:00,
at most six fractional digits. A date after end but before observed is
out-of-window, not necessarily malformed.

The caller provides tuples of immutable `Capture` records in actual request
order, including actual request URL, HTTP status, observed UTC timestamp,
headers, exact metadata projection bytes, and optionally the separately retained
raw API response SHA-256. Safe lowercase header names are restricted to
`link`, `date`, `retry-after`, `x-ratelimit-remaining`; `None` means header
collection unavailable, `()` means the allowed headers were collected and
absent. Other headers (authorization/cookies etc.) are never accepted or echoed.
The receipt hashes the actual supplied projection bytes; raw API digest is
explicitly `caller_raw_api_sha256_unverified`, because raw source bytes are
not present in this parser. An actual collector must separately establish
transport/source custody and faithful projection; this helper does not prove
it. No body, title, author, user or arbitrary metadata field is accepted.

Exact flat JSON row schemas (API native metadata only):

- Issue: `id`, `number`, `created_at`, `updated_at`, `html_url`,
  `has_pull_request` (the caller MUST faithfully derive this boolean from
  presence of GitHub's native `pull_request` marker; no defaulting).
- Comment: `id`, `issue_url`, `created_at`, `updated_at`, `html_url`.
- Both list endpoints supply JSON lists; an explicitly bounded parent lookup
  `/repos/openai/codex/issues/{number}` supplies one issue object under that
  same schema and is only accepted for missing comment-parent numbers.

The parser allows at most 10 pages per endpoint, 100 rows/page, 20 exact parent
lookups, 256,000 metadata bytes per response and 5,120,000 total supplied bytes.
JSON nesting, duplicate keys, oversized numeric fields, nonfinite/float values,
malformed URLs, invalid/missing row fields and contradictory/future timestamps
fail closed. Invalid rows yield partial receipt and no event for that row.
Bundle shape or overall bound violations raise ValueError rather than produce
claims. No actual response bodies or raw corpus belong in this package.

## Semantics and limitations

- One group is the exact repository + native issue number. Each event has
  native source ID + event type + canonical timestamp identity. Distinct native
  issues are **never** auto-merged. Any editorial relationship is separate.
- If issue/comment creation is in (start,end], emit `new_issue`/`new_comment`
  at created_at; otherwise, an existing item with updated_at in the window
  yields `issue_activity_observed`/`comment_update_observed`. The latter
  means only a source-reported latest activity timestamp. It does not establish
  body editing, prior content, reason, resolution, or a complete activity log.
  Later updates may hide earlier in-window activity. A new item with a later
  in-window update is represented by its creation event only.
- Pull requests, including their issue comments, are excluded. For comments,
  the captured issue or explicit exact parent lookup must establish non-PR
  parent type. Missing/malformed/failed parent lookup suppresses the comment
  and marks partial. Lookup-only rows are not issue event candidates.
- Exact repeats deduplicate by native ID and preserve all row locators, while
  marking pagination overlap partial; conflicting metadata for the same ID,
  multiple IDs for the same issue number, or one comment native ID with
  conflicting parent/timestamp suppress the entire event set. Every surviving
  event has actual request URL, observed timestamp, projection SHA and row
  index; comments also carry resolved parent locators.
- Capture receipts distinguish missing initial page, missing continuation,
  observed absent Link vs unavailable headers, nonsequential/wrong query/next
  or contradictory last page, page cap, unexpected extra page, regressing
  observation time, 429 and other HTTP failures. A page observed before the
previous time high-watermark is suppressed; its lower time cannot reset that
high-watermark. A valid row sequence contradicting requested updated-descending
order (within or across pages; exact ties allowed) suppresses the entire lane.
Valid observed rows may be
  candidates in a partial receipt; no bad/unrequested response is used as
  evidence. The link parser deliberately accepts only exact owner/repo endpoint
  URLs and known fields; alternate numeric repository aliases, unsupported
  link syntax or unexpected query shapes yield partial, never silently follow.
- `bounded_pagination_traversed` means only the bounded supplied page chains
  had valid terminal HTTP/header/projection records, not an exhaustive issue
  inventory, no missed/reordered items, source completeness or real authenticity.
  Updated-sort pagination is mutable and can drift even across a valid chain.
  A zero-candidate receipt is not evidence of no issue activity. Source
  completeness/authentication/semantic support stay unassessed; publication
  eligibility is always false. No actual Codex issue/comment data was opened.

## Verify offline

Run from the AI Radar repository root using its existing lint configuration:

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s radar_next/tests -p 'test_github_issue_capture.py' -v
ruff check radar_next/github_issue_capture.py radar_next/tests/test_github_issue_capture.py
ruff format --check radar_next/github_issue_capture.py radar_next/tests/test_github_issue_capture.py
```

Test dates, issue/comment IDs, content-free metadata and failure conditions
are fabricated. No tests fetch or activate any endpoint. No factual claims,
actual source recall or production coverage are established.

## Separate read-only public-source dogfood (Jan 2, 2027)

`actual_bounded_receipt_2027-01-02.json` records a deliberately limited,
non-production public API observation using the exact reviewed V2 parser:
two HTTP 200 responses, 100 issue and 100 comment metadata rows, 199
distinct candidate events, and both lanes partial. The real service supplied
numeric repository alias continuation links, with an additional cursor on
the issues lane; V2 declined to follow them rather than claim completion.
The target issue and comment were not observed in those first pages. The
receipt is an aggregate of the privately retained metadata projection only;
raw response bodies were not retained and source completeness, authentication
and semantic support remain unassessed. This is not a production activation.

`search_cap_demo_2027-01-02.json` separately records a public connector
search in which a known relevant follow-up is absent from 30 returned
results but at rank 33 in 60. Both requests reached their requested limit.
This is one demonstration of missed material under a cap, not a recall
estimate or evidence of complete discovery.
