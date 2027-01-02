# A new paper version is not necessarily a new result

**Shared Weights, Uneven Forgetting: Unlearning in Looped Language Models** · arXiv:2612.49111

| Historical capture (UTC) | Source version matched later | Reported Huginn GPU-time saving | Proposed decision |
|---|---|---:|---|
| Dec 31, 2026, 18:20:09 | [v1](https://arxiv.org/abs/2612.49111v1) | 62% | TEST |
| Jan 1, 2027, 18:40:19 | [v2](https://arxiv.org/abs/2612.49111v2) | 62% | TEST unchanged |

The compared experiment uses Huginn, supervising loops 1, 2, 4 and 8; the authors report forgetting across all 64 loops and GPU-time savings against NPO at loop 32. Both captures contain exactly the same comparison sentence (same SHA-256). **Change in the reported scoped metric: 0 percentage points**, not a measured replication or proof the full-paper result is unchanged.

**What changed:** the abstract adds “thus” and replaces “therefore suggest” with “recommend”. The source text changed, its declared feed switched from cs.LG to cs.CL, and a later primary-source comparison matches v1 and v2. Stronger recommendation wording does not establish stronger evidence.

**Decision:** keep the same proposed test: reproduce on a looped model, measure forgetting at every user-queryable loop, compare GPU time under matched conditions with the stated baseline, and examine retained capability before adoption. No evidence to upgrade confidence or urgency. Absolute GPU time, full-paper experiment changes, statistical uncertainty and independent replication are unknown.

**Timing trap:** both captured URLs were unversioned. An existing Jan 2 audit of pinned arXiv abstracts found that v2 was submitted ~59 minutes before the Dec 31 capture, but that captured text still matches v1. Submission is not necessarily availability or feed propagation; this is not proof of collector error. Version identification is a post-capture annotation rather than contemporaneous attestation.

Companion receipt records exact captured UTC timestamps, selected public span offsets/hashes, immutable observation and archive digests, and version links. The decision above is an analyst's worked historical proposal, not evidence that Radar executed this decision on either date.
