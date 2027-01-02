# Offline synthetic pagination red-team replay

Portable narrow patch against the exact local public adapter at commit
`109ab7443fa7d19a07eeca49dc5ab6a141d01608`, path `radar_next/arxiv_paging.py`,
SHA-256 `b25836d10ef934b8f508e737a688d93ae847c7d77472d20388974658c3fe1d7e`.
No duplicate baseline implementation is packaged.

The original pinned fixture, baseline receipt and frozen candidate receipt
are retained byte-for-byte. The fixture's scope label is:
"Synthetic predeclared statuses for a single submittedDate descending lane; not claims of source coverage".
The original scratch candidate SHA was
`6d982cfa4d842273fcda39921c880e140929da3b4de3d0a393e4e8d4cf2ef73b`,
and original replay script SHA was
`241af035be9b7117f51346cbdcb361dd0d93891d541dc7d9b6fb1417cc05a4eb`.
The portable candidate uses Python 3.10's `itertools.pairwise` for the same
descending-order check. Its implementation hash therefore differs; the
replay regenerates the candidate rows and compares every field except the
candidate implementation hash to the frozen receipt. Baseline rows are
historical receipt data, not a second execution of baseline code.

On twelve synthetic fixtures baseline status matches 10/12 and candidate
12/12. False-complete outcomes decrease 2 to 0, from ascending timestamp
inversions within and across pages. Captured observation membership and
accepted raw-page hashes are identical **on these twelve cases only**.
An inversion earlier than the final page may intentionally stop subsequent
collection. UTC-equivalent ties are allowed; version duplicates are retained
and flagged. A page-cap hit is truncated only when records are reported
remaining; a historical census cap-at-default is merely suspicion, not
observed truncation. Empty and transport failure remain distinct.

This is only an observed-order contract. Consistent results, distinct IDs,
stable reported totals and descending timestamps do not prove source
snapshot consistency, external coverage or recall. No network, actual new
data, production configuration, activation, workflow or publication changes.

From the repository root, offline:

    python -m radar_next.evals.arxiv_paging_redteam.replay
    python -m pytest -q radar_next/tests/test_arxiv_paging.py radar_next/tests/test_arxiv_paging_redteam.py
    ruff check radar_next/arxiv_paging.py radar_next/evals/arxiv_paging_redteam/replay.py radar_next/tests/test_arxiv_paging_redteam.py
