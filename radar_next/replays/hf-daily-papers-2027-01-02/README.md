# HF Daily Papers Jan 2 selected public endpoint receipt

One bounded unauthenticated GET to [the requested Jan 2 page](https://huggingface.co/api/daily_papers?date=2027-01-02&p=0&limit=100&sort=publishedAt) returned HTTP 200, zero rows (2 bytes, reported raw response SHA-256 `4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945`), with no Link header. Observation upper bound **2027-01-02 11:13:00.035026 UTC**. No raw body retained, no further GET. The metadata-only projection is pinned by exact-byte SHA-256 `a2c2ee41fd043c31963766f5fa1fa1a7ae11f5919716b0654eddd6a67e76b7c2`; the recorded raw digest is not recomputed from the projection. The prior comparison uses only the Jan 1 selected partial page, its separate projection pinned by `a7d516b95102861d1b7fbf7db75b3f3b2e23aaed47ebe268c544f7211cb30dcd`.

This confirms the selected HF endpoint page was empty at the recorded observation, not an exhaustive survey, not absence of new publications or research, not evidence that future curation will be empty, and not the scheduled archive. The adapter labels bounded traversal exhausted, global coverage/source authentication/semantic support unassessed, and publication eligibility false. Reproduce from repo root without network:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python radar_next/replays/hf-daily-papers-2027-01-02/build.py | cmp - radar_next/replays/hf-daily-papers-2027-01-02/result.json
```
