# HF Daily Papers: separate curated discovery day from publication

Standalone offline candidate based on public `radar-next` commit `91a194fed0d28c20b1a68648aa3b38539d0952e0`. No changes to collectors, workflows, production ranking or daily archive. No implemented transport or activation.

## Primary documentation and observed schema

- [Hugging Face HfApi.list_daily_papers](https://huggingface.co/docs/huggingface_hub/en/package_reference/hf_api#huggingface_hub.HfApi.list_daily_papers): date, zero-based page `p`, `limit`, `sort`.
- [Official HF papers skill](https://github.com/huggingface/skills/blob/main/skills/huggingface-papers/SKILL.md): GET `/api/daily_papers`, limit 1–100, result list. Daily-paper curation is distinct from arXiv source publication.
- [Hugging Face SDK v2.9.0 PaperInfo and list_daily_papers implementation](https://raw.githubusercontent.com/huggingface/huggingface_hub/v2.9.0/src/huggingface_hub/hf_api.py): PaperInfo distinguishes paper published metadata and HF daily appearance. SDK fallbacks permit ambiguous top-level fields; the narrow adapter does not infer those dates as paper publication or curation. In the observed response, all 21 rows have nested `paper.publishedAt`, nested `paper.submittedOnDailyAt`, and different top-level `publishedAt`. Keep top-level date labelled uninterpreted. A bare ID never gets a fabricated version.

## One selected public GET (not ordinary archive)

At the explicitly retained observation upper bound `2027-01-02T11:06:23.403279+00:00`, one bounded public unauthenticated request to [Jan 1 page 0, limit 100](https://huggingface.co/api/daily_papers?date=2027-01-01&p=0&limit=100&sort=publishedAt) returned 21 rows, 119,477 bytes, SHA-256 `7e69e359f6bc015ae77b3b9bae31e97f91eb7a7be4313a66e6b7726c412eefb3` and a present Link header (not retained or parsed, so no next/terminal certainty). No redirects, tokens, cookie/auth, subsequent fetch or raw response persisted. Bounded in-memory read 2 MiB, timeout 15s; metadata projection contains only modern numeric arXiv ID/version, known date fields, safe request and aggregate response metadata. Unexpected dates/identifiers are sanitized to null in this capture projection, not copied as arbitrary text. Thus raw bytes are not reconstructable, and the recorded raw digest is not reverified by replay. The projection has separately pinned exact-byte SHA-256 `a7d516b95102861d1b7fbf7db75b3f3b2e23aaed47ebe268c544f7211cb30dcd`.

All 21 returned unique identities have `paper.submittedOnDailyAt` on Jan 1, and all 21 have an earlier `paper.publishedAt` **provider-reported date**. This is a selected curated page, not proof of all Jan 1 curated papers or of global publication novelty. The adapter returns `partial: terminal_page_not_established`. Two relevant examples:

| Paper | HF `paper.publishedAt` (UTC day) | HF nested curated day | Ambiguous top-level date (UTC day) | Independent public arXiv history |
|---|---|---|---|---|
| [ABForge](https://arxiv.org/abs/2612.49973v1) | Dec 31 | Jan 1 | Dec 30 | Dec 31 v1 submission |
| [webProgramBench](https://arxiv.org/abs/2612.44359v2) | Dec 29 | Jan 1 | Dec 28 | Dec 28 v1 submission, Dec 29 v2 revision |

HF metadata is not proof of arXiv first submission or publication; webProgramBench is a direct counterexample. Source timestamps here are reduced to UTC days, not claim of exact event times. Midnight `submittedOnDailyAt` does not say the exact moment it appeared. Observation is the later upper bound after the GET, not the queried day. The separate arXiv history cited for context is not reconstructed from HF dates.

## Contract, safety and limitations

- `parse_page` inspects max 2 MiB decoded public JSON bytes in memory, rejects duplicate keys, deep or malformed JSON. Only nested `paper` shape supported; malformed or ambiguous ID rows rejected without leaking source strings. Modern numeric arXiv IDs only (2007 April onward), canonicalized with explicit version if present; no versions inferred from outer metadata. Missing/malformed/future paper dates remain unknown, and later provider paper date than curation is flagged, never promoted. Nested curated day must equal requested day to classify membership; no fallback from top-level `publishedAt`, update time or request date. Top-level `submittedOnDailyAt` if present and contradictory holds membership. Flat payloads unsupported, source status partial on row rejection.
- `assemble_day` accepts contiguous exact day/page/limit, observation cutoff and max 10 pages of max 100 rows. Any missing/malformed rows, conflicting dates or duplicate identities make traversal partial; a short page, absent Link on nonempty page, or reached cap never means complete. Only explicit empty terminal page with absent Link and no detected issues can label bounded page traversal exhausted; mutable numbered pages may shift unseen, no global coverage claim. No fetch is performed; actual caller may stop earlier. Supplied malformed page metadata, including a purported empty page observed before its requested day, fails closed.
- Dedup by canonical arXiv ID while retaining every dated page-row receipt and explicit versions; no first sight inferred even with a caller-supplied incomplete prior ID set. Duplicate canonical IDs never generate multiple candidates; `new_publication` and `first_observed` always unestablished, `promotion_eligible=false` for every item. Across multiple curated days, a caller must carry real prior lineage; this candidate does not equate curation with novelty, does not infer duplicate repromotion from a version or return any publishable event. No paper title, abstract, summary, username, author, link to personal user or engagement count in output. Digest provenance is local/caller-supplied metadata, not source authentication; output explicitly labels source authentication and semantic support as unassessed. Decoded Python input bounds are structural, not protection against arbitrary malicious Python objects.
- HF trending models/datasets' `lastModified`/`createdAt` likewise must be kept as repository activity metadata, not release publication. This focused daily-papers adapter does **not** alter or activate the separate trending collector.

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest -q radar_next.tests.test_hf_daily_papers
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python radar_next/replays/hf-daily-papers-2027-01-01/build.py
```
