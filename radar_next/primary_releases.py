"""Offline-only release/engineering source parsers and transparent coverage receipts.

No HTTP, no activation, no source fetching. Caller provides public response bytes and
actual fetch metadata; source identity is separate from the release's semantic claims.
"""
from collections import Counter
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
import json
import re
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

PYTORCH = "https://pytorch.org/feed/"
REPOS = ("vllm-project/vllm", "sgl-project/sglang", "huggingface/transformers")
MAX_BYTES = 1_000_000
PAGE_SIZE = 5
MAX_JSON_DEPTH = 32
MAX_RSS_ROWS = 100
RFC3339 = re.compile(
    r"\d{4}-\d{2}-\d{2}T(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d"
    r"(?:\.\d+)?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)", re.ASCII,
)


@dataclass(frozen=True)
class Capture:
    url: str
    status: int
    observed_at: datetime
    body: bytes
    # True only where actual response headers establish whether more pages exist.
    next_page: bool | None = None


@dataclass(frozen=True)
class ReleaseObservation:
    source_lane: str
    source_url: str
    response_sha256: str
    entry_index: int
    observed_at: str
    native_id: str
    canonical_id: str
    title: str
    url: str
    published_at: str | None
    created_at: str | None
    publication_kind: str
    time_status: str
    version_tag: str | None


@dataclass(frozen=True)
class Coverage:
    lane: str
    source_url: str
    response_status: int
    response_sha256: str | None
    observed_at: str
    status: str
    coverage: str
    raw_capture: bytes | None
    observations: tuple[ReleaseObservation, ...]
    rejected_rows: int
    reasons: tuple[str, ...]


def _utc(dt):
    if not isinstance(dt, datetime) or dt.tzinfo is None:
        raise ValueError("timestamp requires timezone")
    return dt.astimezone(timezone.utc)


def _parse_date(raw, rss=False):
    try:
        if not isinstance(raw, str) or not raw:
            return None
        if not rss and not RFC3339.fullmatch(raw):
            return None
        return _utc(parsedate_to_datetime(raw) if rss else datetime.fromisoformat(raw.replace("Z", "+00:00")))
    except (ValueError, OverflowError, TypeError):
        return None


def _time(published, start, end, observed):
    if published is None:
        return "publication_unknown"
    if published > observed:
        return "future_publication"
    if published < start:
        return "older"
    if published > end:
        return "after_window"
    return "in_window"


def _publisher_path(link, hosts):
    # Reject transformations on which a browser/URL library could disagree.
    if any(ord(c) <= 32 or ord(c) == 127 for c in link) or "\\" in link:
        raise ValueError("unsafe URL characters")
    p = urlsplit(link)
    if p.scheme != "https" or p.netloc not in hosts:
        raise ValueError("wrong publisher")
    if re.search(r"%(?![0-9a-fA-F]{2})", p.path):
        raise ValueError("invalid percent encoding")
    path = unquote(p.path, errors="strict")
    if (
        any(ord(c) <= 32 or ord(c) == 127 for c in path)
        or any(c in path for c in ("\\", "%", "?", "#"))
        or any(part in (".", "..") for part in path.split("/"))
        or "//" in path
    ):
        raise ValueError("unsafe URL path")
    return p, path


def _canonical_blog(link):
    _, path = _publisher_path(link, ("pytorch.org", "www.pytorch.org"))
    if not re.fullmatch(r"/blog/[^/]+/?", path):
        raise ValueError("wrong blog article path")
    return "blog:https://pytorch.org/" + path.strip("/") + "/"


def _release_tag_path(link, repo, tag):
    p, path = _publisher_path(link, ("github.com",))
    if p.query or p.fragment:
        raise ValueError("release URL must be direct tag path")
    prefix = f"/{repo}/releases/tag/"
    if not path.startswith(prefix) or path[len(prefix):] != tag or not tag or tag.endswith("/"):
        raise ValueError("release URL/tag mismatch")
    return tag


def _load_bounded_json(body):
    # Check nesting before json.loads (size alone cannot bound parser recursion).
    text = body.decode("utf-8")
    depth = 0
    in_string = escaped = False
    for c in text:
        if in_string:
            if escaped:
                escaped = False
            elif c == "\\":
                escaped = True
            elif c == '"':
                in_string = False
        elif c == '"':
            in_string = True
        elif c in "[{":
            depth += 1
            if depth > MAX_JSON_DEPTH:
                raise ValueError("JSON nesting exceeds limit")
        elif c in "]}":
            depth -= 1
            if depth < 0:
                raise ValueError("invalid JSON nesting")
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result
    def invalid_constant(value):
        raise ValueError("nonstandard JSON constant")
    return json.loads(text, object_pairs_hook=unique_pairs, parse_constant=invalid_constant)


def _singular_text(node, name, *, required=False, allow_empty=False, allow_feed_self_link=False):
    candidates = [child for child in node if child.tag.rsplit("}", 1)[-1].lower() == name.lower()]
    if allow_feed_self_link:
        # Narrow compatibility: the official feed's Atom self-link is an extension,
        # not a second RSS publisher link. Do not ignore arbitrary namespace collisions.
        extensions = [child for child in candidates if child.tag == "{http://www.w3.org/2005/Atom}link"]
        if len(extensions) > 1 or any(
            child.attrib != {"href": PYTORCH, "rel": "self", "type": "application/rss+xml"}
            or len(child) or (child.text or "").strip()
            for child in extensions
        ):
            raise ValueError("ambiguous or invalid RSS Atom self-link")
        candidates = [child for child in candidates if child not in extensions]
    if len(candidates) > 1 or (required and not candidates):
        raise ValueError(f"ambiguous or missing RSS field {name}")
    if not candidates:
        return None
    child = candidates[0]
    if child.tag != name or len(child):
        raise ValueError(f"unexpected RSS field structure {name}")
    text = (child.text or "").strip()
    if required and not text and not allow_empty:
        raise ValueError(f"empty RSS field {name}")
    return text or None


def _rss_rows(body, capture, start, end, digest):
    decoded = body.decode("utf-8")
    upper = decoded.upper()
    if "<!DOCTYPE" in upper or "<!ENTITY" in upper or "\x00" in decoded:
        raise ValueError("unsafe XML")
    xml = ET.fromstring(decoded)
    if xml.tag != "rss" or xml.get("version") != "2.0":
        raise ValueError("not supported RSS 2.0")
    channels = xml.findall("./channel")
    all_channels = [x for x in xml.iter() if x.tag.rsplit("}", 1)[-1].lower() == "channel"]
    if len(channels) != 1 or len(all_channels) != 1:
        raise ValueError("RSS must have exactly one direct channel")
    channel = channels[0]
    # RSS 2.0 channel metadata fields are required, including for an empty feed.
    _singular_text(channel, "title", required=True)
    _singular_text(channel, "link", required=True, allow_feed_self_link=True)
    _singular_text(channel, "description", required=True, allow_empty=True)
    items = channel.findall("./item")
    if len(items) > MAX_RSS_ROWS:
        raise ValueError("RSS item count exceeds limit")
    direct_items = set(items)
    all_items = [x for x in xml.iter() if x.tag.rsplit("}", 1)[-1].lower() == "item"]
    if any(x not in direct_items for x in all_items):
        raise ValueError("unexpected nested or namespaced RSS item")
    for i, e in enumerate(items):
        try:
            title = _singular_text(e, "title", required=True)
            link = _singular_text(e, "link", required=True)
            native = _singular_text(e, "guid") or link
            canonical = _canonical_blog(link)
            pub = _parse_date(_singular_text(e, "pubDate"), rss=True)
            yield ReleaseObservation("PyTorch engineering RSS", capture.url, digest, i,
                                     _utc(capture.observed_at).isoformat(), native, canonical, title, link,
                                     pub.isoformat() if pub else None, None, "publisher_blog",
                                     _time(pub, start, end, _utc(capture.observed_at)), None)
        except (ValueError, TypeError):
            yield None


def _release_rows(body, capture, repo, start, end, digest):
    data = _load_bounded_json(body)
    if not isinstance(data, list) or len(data) > PAGE_SIZE:
        raise ValueError("not bounded GitHub release list")
    for i, e in enumerate(data):
        try:
            if not isinstance(e, dict) or type(e.get("id")) is not int or e["id"] <= 0:
                raise ValueError("invalid release ID")
            tag, link = e.get("tag_name"), e.get("html_url")
            if not isinstance(tag, str) or not tag.strip() or not isinstance(link, str):
                raise ValueError("missing tag or link")
            _release_tag_path(link, repo, tag)
            if type(e.get("draft")) is not bool or type(e.get("prerelease")) is not bool:
                raise ValueError("missing release kind")
            kind = "draft" if e["draft"] else "prerelease" if e["prerelease"] else "stable_release"
            pub = _parse_date(e.get("published_at"))
            created = _parse_date(e.get("created_at"))
            observed = _utc(capture.observed_at)
            time_status = _time(pub, start, end, observed)
            if created is None:
                time_status = "creation_unknown"
            elif created > observed or (pub is not None and created > pub):
                time_status = "chronology_inconsistent"
            yield ReleaseObservation(f"GitHub Releases: {repo}", capture.url, digest, i,
                                     _utc(capture.observed_at).isoformat(), str(e["id"]),
                                     f"github-release:{repo}:{e['id']}", tag, link,
                                     pub.isoformat() if pub else None, created.isoformat() if created else None,
                                     kind, time_status, tag)
        except (ValueError, TypeError):
            yield None


def inspect_capture(capture: Capture, *, start: datetime, end: datetime) -> Coverage:
    start, end, observed = _utc(start), _utc(end), _utc(capture.observed_at)
    if not start < end <= observed:
        raise ValueError("invalid collection window")
    repo = next((r for r in REPOS if capture.url == f"https://api.github.com/repos/{r}/releases?per_page=5"), None)
    if capture.url != PYTORCH and repo is None:
        raise ValueError("unregistered source")
    lane = f"GitHub Releases: {repo}" if repo else "PyTorch engineering RSS"
    common = (lane, capture.url, capture.status)
    if not isinstance(capture.body, bytes) or len(capture.body) > MAX_BYTES:
        return Coverage(*common, None, observed.isoformat(), "failed", "unassessed", None, (), 0,
                        ("bounded response size/type exceeded",))
    digest = sha256(capture.body).hexdigest()
    args = (*common, digest, observed.isoformat())
    if capture.status != 200:
        return Coverage(*args, "failed" if capture.status != 304 else "needs_prior_capture", "unassessed",
                        capture.body, (), 0, ("non-200 cannot establish emptiness",))
    try:
        rows = tuple(_release_rows(capture.body, capture, repo, start, end, digest) if repo else
                     _rss_rows(capture.body, capture, start, end, digest))
    except (UnicodeError, ValueError, ET.ParseError, TypeError, RecursionError) as e:
        return Coverage(*args, "failed", "unassessed", capture.body, (), 0, (f"invalid body: {type(e).__name__}",))
    valid = tuple(r for r in rows if r is not None)
    rejected = len(rows) - len(valid)
    canonical_counts = Counter(r.canonical_id for r in valid)
    native_counts = Counter(r.native_id for r in valid)
    tag_counts = Counter(r.version_tag for r in valid) if repo else Counter()
    conflicts = {
        r.entry_index for r in valid
        if canonical_counts[r.canonical_id] > 1 or native_counts[r.native_id] > 1
        or (repo is not None and tag_counts[r.version_tag] > 1)
    }
    duplicates = bool(conflicts)
    valid = tuple(replace(r, time_status="identity_conflict") if r.entry_index in conflicts else r
                  for r in valid)
    unknown = sum(r.time_status in ("publication_unknown", "future_publication", "creation_unknown",
                                    "chronology_inconsistent") for r in valid)
    fresh = sum(r.time_status == "in_window" and r.publication_kind != "draft" for r in valid)
    reasons = []
    if rejected:
        reasons.append("malformed or off-publisher rows")
    if duplicates:
        reasons.append("duplicate canonical/native identity or release tag in same capture")
    if unknown:
        reasons.append("missing invalid or future dates, or inconsistent creation/publication chronology")
    if repo:
        if capture.next_page is True:
            coverage = "page_truncated"
        elif capture.next_page is False:
            coverage = "reported_page_set_exhausted"
        else:
            coverage = "pagination_unassessed"
            reasons.append("actual Link header presence unknown")
    else:
        coverage = "rolling_feed_coverage_unassessed"
        if not any(r.time_status == "older" for r in valid):
            reasons.append("feed does not show any article predating window")
    if rejected or duplicates or unknown:
        status = "partial_or_inconsistent"
    elif not rows:
        status = "successful_empty"
    elif fresh:
        status = "in_window_items"
    else:
        status = "no_in_window_items"
    return Coverage(*args, status, coverage, capture.body, valid, rejected, tuple(reasons))
