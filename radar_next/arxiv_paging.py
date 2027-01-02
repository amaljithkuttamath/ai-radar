"""Offline-first candidate contract. No HTTP implementation or automatic activation."""
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from itertools import pairwise
import re
from threading import Lock
import time
from typing import Callable
from urllib.parse import urlencode
import xml.etree.ElementTree as ET

EXISTING = ("cs.LG", "cs.CL", "cs.AI", "cs.RO", "cs.CV")
EXPANSION = ("cs.CR", "cs.SE", "cs.IR")
ATOM = "{http://www.w3.org/2005/Atom}"
OS = "{http://a9.com/-/spec/opensearch/1.1/}"
ARX = "{http://arxiv.org/schemas/atom}"
ENDPOINT = "https://export.arxiv.org/api/query"
ID = re.compile(r"https?://arxiv\.org/abs/((?:\d{4}\.\d{4,5}|[a-z.-]+/\d{7}))(v\d+)")


@dataclass(frozen=True)
class Request:
    lane: str
    query: str
    offset: int
    limit: int
    url: str
    timeout_seconds: float
    max_bytes: int


@dataclass(frozen=True)
class Observation:
    lane: str
    query: str
    offset: int
    response_sha256: str
    observed_at: str
    entry_index: int
    canonical_id: str
    version_id: str
    source_id: str
    title: str
    summary: str
    published: str
    updated: str
    primary_category: str
    categories: tuple[str, ...]


@dataclass(frozen=True)
class Page:
    offset: int
    total_results: int
    items_per_page: int
    response_sha256: str
    observed_at: str
    raw_atom: bytes
    observations: tuple[Observation, ...]


@dataclass(frozen=True)
class LaneResult:
    lane: str
    query: str
    status: str
    reason: str
    pages: tuple[Page, ...]
    next_offset: int
    fresh_observations: int
    outside_window: int


class Pacer:
    """Use one shared instance and exclusive transport across all lanes/callers.

    Does not coordinate other machines. Deployment must provide global exclusivity.
    Timing bounds require transport honoring supplied timeout and bounded reads.
    """

    def __init__(self, monotonic=time.monotonic, sleeper=time.sleep):
        self.clock = monotonic
        self.sleep = sleeper
        self.last_finished = None
        self.lock = Lock()

    def fetch(self, fetch: Callable[[Request], bytes], request: Request, deadline: float) -> bytes:
        with self.lock:
            now = self.clock()
            delay = max(0.0, 3.0 - (now - self.last_finished)) if self.last_finished is not None else 0
            if now + delay >= deadline:
                raise TimeoutError("wall budget before next request")
            if delay:
                self.sleep(delay)
            remaining = deadline - self.clock()
            if remaining <= 0:
                raise TimeoutError("wall budget before next request")
            bounded = Request(request.lane, request.query, request.offset, request.limit,
                              request.url, min(request.timeout_seconds, remaining), request.max_bytes)
            try:
                raw = fetch(bounded)
            finally:
                self.last_finished = self.clock()
            if self.clock() > deadline:
                raise TimeoutError("transport exceeded wall budget")
            if not isinstance(raw, bytes) or len(raw) > request.max_bytes:
                raise ValueError("response size/type limit")
            return raw


def _required(node, path):
    value = node.findtext(path)
    if value is None or not value.strip():
        raise ValueError(f"missing required Atom field {path}")
    return value.strip()


def _timestamp(value: str) -> datetime:
    x = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if x.tzinfo is None:
        raise ValueError("timezone missing")
    return x.astimezone(timezone.utc)


def parse_page(raw: bytes, request: Request, observed_at: str) -> Page:
    if len(raw) > request.max_bytes:
        raise ValueError("response size limit")
    # Refuse DTD and entity declarations, including non-UTF-8 XML encodings.
    # arXiv Atom uses UTF-8; reject other encodings to keep this check explicit.
    decoded = raw.decode("utf-8")
    if "\x00" in decoded or re.search(r"<!\s*(?:DOCTYPE|ENTITY)", decoded, re.I):
        raise ValueError("unsafe XML declaration")
    encoding = re.match(r'<\?xml[^>]*encoding\s*=\s*["\']([^"\']+)', decoded, re.I)
    if encoding and encoding.group(1).lower() not in ("utf-8", "utf8"):
        raise ValueError("unsupported XML encoding")
    root = ET.fromstring(decoded)
    if root.tag != ATOM + "feed":
        raise ValueError("not an Atom feed")
    total = int(_required(root, OS + "totalResults"))
    start = int(_required(root, OS + "startIndex"))
    per_page = int(_required(root, OS + "itemsPerPage"))
    if total < 0 or start != request.offset or not 0 <= per_page <= request.limit:
        raise ValueError("invalid paging metadata")
    digest = sha256(raw).hexdigest()
    observations = []
    for i, entry in enumerate(root.findall(ATOM + "entry")):
        source_id = _required(entry, ATOM + "id")
        match = ID.fullmatch(source_id)
        if not match:
            raise ValueError("invalid or unversioned source ID")
        bare, version = match.groups()
        pub = _required(entry, ATOM + "published")
        upd = _required(entry, ATOM + "updated")
        if _timestamp(upd) < _timestamp(pub):
            raise ValueError("updated precedes published")
        primary = entry.find(ARX + "primary_category")
        categories = tuple(x.get("term", "") for x in entry.findall(ATOM + "category"))
        if primary is None or not primary.get("term") or not categories or "" in categories:
            raise ValueError("missing category metadata")
        if primary.get("term") not in categories or request.lane not in categories:
            raise ValueError("source category mismatch")
        observations.append(Observation(request.lane, request.query, start, digest, observed_at, i,
                                        "arxiv:" + bare, bare + version, source_id,
                                        _required(entry, ATOM + "title"), _required(entry, ATOM + "summary"),
                                        pub, upd, primary.get("term"), categories))
    if len(observations) > per_page or len(observations) > max(0, total - start):
        raise ValueError("inconsistent entry count")
    return Page(start, total, per_page, digest, observed_at, raw, tuple(observations))


def collect(start: datetime, end: datetime, *, fetch: Callable[[Request], bytes],
            pacer: Pacer, observed_at: Callable[[], datetime], include_expansion=False,
            page_size=120, max_pages=2, max_bytes=2_000_000,
            wall_seconds=150.0, request_seconds=15.0) -> tuple[LaneResult, ...]:
    """Run injected offline transport; no real network unless caller explicitly supplies one.

    Window is exact UTC minute-inclusive submittedDate; no claim of announcement freshness.
    A complete lane means the reported result set was paged consistently, not all relevant papers.
    """
    if start.tzinfo is None or end.tzinfo is None:
        raise ValueError("timezone required")
    start, end = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
    if start >= end or any(x.second or x.microsecond for x in (start, end)):
        raise ValueError("window must have increasing UTC minute boundaries")
    if not (1 <= page_size <= 200 and 1 <= max_pages <= 3 and 1 <= max_bytes <= 4_000_000
            and 0 < wall_seconds <= 300 and 0 < request_seconds <= 30):
        raise ValueError("budget invalid")
    deadline = pacer.clock() + wall_seconds
    results = []
    lanes = EXISTING + (EXPANSION if include_expansion else ())
    for lane in lanes:
        query = f"cat:{lane} AND submittedDate:[{start:%Y%m%d%H%M} TO {end:%Y%m%d%H%M}]"
        pages = []
        status, reason = "truncated", "page_cap"
        offset = 0
        seen = set()
        fresh = outside = 0
        previous_published = None
        for _ in range(max_pages):
            url = ENDPOINT + "?" + urlencode({
                "search_query": query, "sortBy": "submittedDate", "sortOrder": "descending",
                "start": offset, "max_results": page_size})
            req = Request(lane, query, offset, page_size, url, request_seconds, max_bytes)
            try:
                raw = pacer.fetch(fetch, req, deadline)
                observed = observed_at()
                if observed.tzinfo is None:
                    raise ValueError("observation timestamp requires timezone")
                page = parse_page(raw, req, observed.astimezone(timezone.utc).isoformat())
            except (OSError, ValueError, ET.ParseError) as e:
                status = "partial_failure" if pages else "failed"
                reason = f"{type(e).__name__}: {e}"
                break
            observations = page.observations
            pages.append(page)
            fresh += sum(start <= _timestamp(o.published) <= end for o in observations)
            outside += sum(not start <= _timestamp(o.published) <= end for o in observations)
            keys = [o.canonical_id for o in observations]
            offset += len(observations)
            if page.total_results != pages[0].total_results or len(set(keys)) != len(keys) or seen.intersection(keys):
                status, reason = "inconsistent", "result set changed or repeated canonical ID within lane"
                break
            seen.update(keys)
            if outside:
                status, reason = "inconsistent", "entry outside submittedDate window"
                break
            # Descending order is explicitly requested; inversions disprove consistent paging.
            # UTC-equivalent ties are allowed. This does not prove API snapshot consistency.
            published = [_timestamp(o.published) for o in observations]
            if previous_published is not None:
                published.insert(0, previous_published)
            if any(a < b for a, b in pairwise(published)):
                status, reason = "inconsistent", "submittedDate descending order violated"
                break
            if published:
                previous_published = published[-1]
            if page.total_results == 0:
                status, reason = "successful_empty", "reported zero results"
                break
            if offset >= page.total_results:
                status, reason = "complete", "reported result set exhausted"
                break
            if len(observations) < page_size:
                status, reason = "inconsistent", "short page before reported end"
                break
        results.append(LaneResult(lane, query, status, reason, tuple(pages), offset, fresh, outside))
    return tuple(results)
