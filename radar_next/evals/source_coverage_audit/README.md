# Source coverage and freshness census — Jan 2, 2027

Read-only audit of production main at fae217e82123843c22ee9d12c0f02ec3b52e2a2e,
plus five actual raw collection archives. Small public-source probes are
observed Jan 2, not retroactively part of those archives. External research
coverage remains unassessed. No production code/config/workflow changes, feed
activation, credentials, external code installation, provider inference, or
remote writes.

## Main empirical result

A green fetch is not evidence of fresh, adequate, or uncapped coverage.
The manifests cannot distinguish a quiet lane from a stale or undersized
source without response-level freshness and budget data.

| Archive date | Rows | Research | Releases | Hardware | arXiv category hits → dedup | HF paper hits → HF-labeled final |
|---|---:|---:|---:|---:|---:|---:|
| Dec 28 | 132 | 0 | 132 | 0 | 0→0 | 0→0 |
| Dec 29 | 555 | 412 | 143 | 0 | 532→411 | 15→1 |
| Dec 30 | 572 | 429 | 143 | 0 | 555→425 | 15→4 |
| Dec 31 | 595 | 453 | 142 | 0 | 573→450 | 19→3 |
| Jan 1 | 590 | 455 | 135 | 0 | 584→455 | 4→0 |

All five are degraded: Import AI returned HTTP 403 every day. There are 2,444
observations and 1,979 unique item IDs, 208 recaptured IDs. Each archive SHA,
manifest-byte SHA, date/window, per-collector/per-source lane census, eligible
counts, failure detail, and post-merge row census are in census.json.
Canonical digest:
bfec2f86eeff64d0b6aacbf7df0840c67afb065f8f9a80632e52a4d701ec4d4f.

- **111 successful-empty lane-days**, not failures. On Dec 28 arXiv and HF
  paper collectors returned successful-empty across their lanes. On all five
  dates NVIDIA Blog, NVIDIA Technical Blog, AMD Investor News and Google
  Research contributed zero eligible hardware records; OpenAI Blog also
  contributed zero. The manifests do not record whether these feeds contained
  older entries or quiet windows, so no outage is inferred.
- **14 source-count-at-default-cap flags:** 14/20 arXiv active category-days
  reached 120 (cs.LG/cs.AI/cs.CV all four active days, cs.CL last two).
  This assumes the code's default ARXIV_MAX=120; no runtime cap or total count
  is recorded. Across active dates 2,244 category hits became 1,741 unique
  daily arXiv writes after 503 within-run cross-category duplicates. Zero
  exact duplicate URLs in each final archive does not establish entity dedup.
- 75 lab-page rows are only **15 distinct IDs** (5 per page repeated across
  five dates). All 75 lack publication date. All 25 Meta rows have blank
  summaries; Mistral's 25 are generic labels (20 Research, 5 Engineering).
  A first observation of a featured article is not actual publication or
  availability date.
- HF trending is popularity metadata, not fresh release verification.
  Of 100 model and 100 dataset observations, 68/100 and 95/100 respectively
  have a field called published older than the 48-hour window. That field
  comes from lastModified or createdAt, not necessarily release.

## Confirmed provenance-merging gap

The [runtime collector order](https://github.com/amaljithkuttamath/ai-radar/blob/fae217e82123843c22ee9d12c0f02ec3b52e2a2e/radar/config.py#L12)
overrides YAML ordering: HF papers first, arXiv second.
The [daily upsert](https://github.com/amaljithkuttamath/ai-radar/blob/fae217e82123843c22ee9d12c0f02ec3b52e2a2e/collectors/common.py#L198-L204)
uses previous | incoming record, merging only signal/link maps and keywords.
Thus for a shared paper ID the later arXiv record replaces HF source,
abstract, authors and reported date, while HF popularity and artifact links
survive as unlabeled mixed-source fields. Across 53 HF paper writes, only
eight retain HF as the final source; inferred overlap 45 matches 45 archived
arXiv-labeled rows carrying HF signals.

This is consistent with preferring primary arXiv text, but loses original
source membership and source versions. Overwritten bytes cannot be recovered
from the merged final row. The arXiv collector also uses the query category
as its source label and deduplicates via first hit rather than retaining the
publisher's category list. Nine IDs switch arXiv query-category labels in
adjacent archives; eight have exactly the same body SHA. A lane-label change
is not a topic or paper revision. The current source record strips the version
suffix and does not retain Atom updated or primary_category.

provenance-evidence.json records code locations, totals, selected archive
row/body SHA and retained HF maps, and all nine exact label changes.

Separate in the next registry:

- Entity identity (canonical arXiv ID including namespace for older IDs),
  explicit publisher version, and individual immutable observation IDs.
- Retrieval lane membership (query subject, HF feed/date, source endpoint
  and retrieval time), publisher-declared primary/multiple categories, and
  per-field origin/time for title, abstract, publication/update, artifact links
  and popularity.
- Canonical article URL vs feed GUID; paper, repository and release entities
  linked, not collapsed.
- Release publication vs repository push vs model modification vs first
  observation. Votes and trending ranks are neither truth nor availability.
  A new body for the same version needs a new observation or visible conflict.

## Public probes observed Jan 2

public-probes.json preserves HTTP status, retrieval time, response-byte size
and SHA-256, format/count/freshness metadata, and exact links where returned.
No private data sent; no release assets or full-text files downloaded.

| Source | Probe outcome | Decision |
|---|---|---|
| [Import AI configured Substack feed](https://importai.substack.com/feed) | 403 again | Retain failure visibility. |
| [Import AI author site feed](https://jack-clark.net/feed/) | 200 RSS, 10 entries; newest Dec 7 | Valid but stale alternate, not freshness recovery. |
| [PyTorch official RSS](https://pytorch.org/feed/) | 200 RSS, 10 entries; Dec 30 and 29 engineering posts | Best simple new feed candidate. |
| [vLLM official blog](https://vllm.ai/blog) | website shows Dec 28–30 inference/TPU/agent scheduling posts; feed.xml candidate 404 | No guessed RSS activation; date-aware article adapter later. |
| [arXiv combined-category RSS](https://rss.arxiv.org/rss/cs.CR+cs.SE+cs.IR) | 200 RSS, zero entries Jan 2; official feeds update daily | Successful-empty, not failure or historical backfill. |
| [vLLM releases](https://api.github.com/repos/vllm-project/vllm/releases?per_page=5) | 200, five releases; latest stable v0.36.0 Dec 25 | Optional established-tool monitor; no current 48h release. |
| [SGLang releases](https://api.github.com/repos/sgl-project/sglang/releases?per_page=5) | 200, latest stable v1.0.1 Dec 22 | Same. |
| [Transformers releases](https://api.github.com/repos/huggingface/transformers/releases?per_page=5) | 200, latest stable v5.27.1 Dec 11 | Same. |

PyTorch first-party examples: [Dec 30 AMD inference kernels](https://pytorch.org/blog/faster-muse-spark-open-decoding-on-amd-mi350x-with-tlx-kernels/)
and [Dec 29 index-select backward optimization](https://pytorch.org/blog/from-atomic-contention-to-100x-speedups-redesigning-pytorchs-index_select-backward-on-amd-gpus/).
Performance claims not independently audited here.

Two official arXiv API queries with one result each and 3.3-second spacing
approximate Jan 1 archive's 48-hour submission window, Dec30 18:40 through
Jan1 18:40 UTC. These are retrospective Jan2 results, not historical coverage:

- cs.LG: HTTP200, totalResults **269**, vs archive's 120 eligible category
  hits. Returned 2612.51164v1 primary category stat.ML despite cs.LG query.
  This confirms the fixed first page can be insufficient and a query subject
  is not necessarily primary category.
- Union cs.CR OR cs.SE OR cs.IR: HTTP200, totalResults **94**, newest
  2612.51150v1 primary cs.SE, absent from Jan1 archive.

## Missing source lanes: 19 inspected examples

Official Jan 1 announcements contain [44 cs.CR entries](https://arxiv.org/list/cs.CR/recent),
[36 cs.SE entries](https://arxiv.org/list/cs.SE/recent) and
[24 cs.IR entries](https://arxiv.org/list/cs.IR/recent), observed Jan 2.
These counts may overlap and are not submitted-date totals.

Of 19 deliberately selected relevance examples from those lists, 17 are
absent from the exact Jan1 archived ID set; two cross-listed papers are
present. This is not a random sample or completeness estimate. candidate-gap.json
contains every inspected ID, title, listing, direct primary URL, presence test
and archive hash. Representative absent engineering items:

- [Tool-call governance parsers](https://arxiv.org/abs/2612.50997)
- [Silent agent-team handoff failures](https://arxiv.org/abs/2612.51150)
- [SWE-Steer](https://arxiv.org/abs/2612.50907)
- [SWE-Unship](https://arxiv.org/abs/2612.50871)
- [Midcourse Sentinel](https://arxiv.org/abs/2612.50768)
- [GRADE retrieval compression](https://arxiv.org/abs/2612.50340)
- [Bool-SPLADE](https://arxiv.org/abs/2612.50164)
- [Living Evidence](https://arxiv.org/abs/2612.49624)

Discovered metadata, not evaluation of paper claims.

## Three bounded improvements to propose, not deploy

1. **Fix arXiv pacing, cap status, and identities before expansion.**
   [Official terms](https://info.arxiv.org/help/api/tou.html#rate-limits)
   require a single connection and at most one request every three seconds.
   Apply pacing across all calls including successful requests/retries; current
   category loop has no success pacing. [API manual](https://info.arxiv.org/help/api/user-manual.html)
   describes paging, totalResults, dates and primary category. Record query
   bounds, returned/eligible counts, totalResults and budget exhaustion. Initial
   bounded candidate: two pages per configured lane, alert if incomplete,
   never claim exhaustive retrieval from a cap. Add cs.CR, cs.SE and cs.IR
   ([category taxonomy](https://arxiv.org/category_taxonomy)); shadow current
   windows, retain exact lanes/categories and measure unique IDs. At eight
   lanes × at most two pages, 16 requests/cycle, minimum ~45 seconds request
   spacing, zero model calls. Prefer one explicit union query for the three
   additional lanes if its category metadata and pagination prove adequate.
   Retain version/update evidence separately from actual paper publication.
   Production collector changes require separate owner review.

2. **Add exactly one verified public feed, PyTorch Foundation Blog**, under
   engineering/releases rather than treating every article as hardware.
   One GET per daily collection, existing parser after fixture verification,
   record response freshness and GUID/canonical URL. Cross-posts are one
   article entity with multiple source observations, not two independent
   votes. This feed showed relevant dated engineering posts while all four
   current hardware lanes returned successful-empty. Probe did not establish
   GitHub-runner reliability; shadow for a week, verify eligible coverage
   and freshness; no payment or model calls.

3. **Fix weak provider-page freshness before broadening it.** Page collector
   emits no publication dates, only first matching links. Treat undated
   featured cards as observed-only, not new release; fetch a small bounded
   number of actual article pages and retain date/title provenance, unknown
   where absent. MHS was dated Dec 16 despite repeated Dec28–Jan1 capture;
   Meta/Mistral metadata is not evidence of claims. Keep original Import AI
   failure and alternate feed freshness visible; stale alternate cannot erase
   degradation. If official RSS appears, replace after canonical dedup and
   runner tests. Optional stable release monitor for vLLM/SGLang/Transformers
   is distinct from young-repo popularity; none fresh in the current probe.
   [Releases API](https://docs.github.com/en/rest/releases/releases) exposes
   immutable release IDs, published_at and prerelease flags. Three GETs/day
   within the shared-IP [60 unauthenticated requests/hour limit](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api),
   no assets downloaded.

## Preserve workspace receipts

Archive raw metadata and manifests before current seven-day raw artifact
retention expires. Acquisition receipts should preserve request URL/bounds,
retrieval time, response status/type/hash, source/version IDs and exact
membership. Keep authorized source metadata and raw snapshots in the
owner-private workspace; do not re-host full-text papers without permission.
Official arXiv terms allow descriptive metadata and linking to original works;
full-text redistribution is separate. This directory contains archive/manifest
hashes and summaries, not copies of all raw data.

Offline checker radar_next/source_coverage.py has four focused tests and
computes diagnostics only; no network, scheduling, production mutation or gate
changes. Reproduce with:
python -m radar_next.source_coverage --archive RAW1 --archive RAW2 --archive RAW3 --archive RAW4 --archive RAW5 --out /tmp/census.json

The candidate source registry remains unactivated.
