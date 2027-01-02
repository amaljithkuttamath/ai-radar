# Dec 30 replay: post-replay source audit (2027-01-02)

A targeted check of three versioned arXiv papers, conducted **January 2, after** the December 30 historical replay. These details were not part of its frozen abstract evidence. They supplement, rather than overwrite, the original packet. This is source checking of selected findings, not independent replication, a complete edition review, or publication approval. Live versioned HTML was consulted; no archived full-text bytes or hashes are asserted.

| Story | Material qualification | Decision impact |
|---|---|---|
| NAVER | H²WA policy matching is conditional on over-requests; 47.2% with self-extracted facts is near the 45% constant baseline. Untuned subset: 46.6%; highest compared SF score: 72.9%. | Hold deployment; compare against simple policy logic and establish workflow-specific acceptance thresholds. |
| PixelWorld | Strong reported primary metrics do not mean photographic superiority: text-only realism 3.378 vs MiniMax H3's 4.672 (1–5 model rating); four-judge plurality realism comparison 6/73/1 (wins/losses/unresolved, 80 items). | Evaluate visual realism separately; stop if the application-specific realism floor fails. |
| Selection Regret | ArmnetBench regret 12.5 success points (95% interval 6.1–18.7); exact one-sided correlation p-values .068 and .119. | Keep regret as a diagnostic beside correlation, with uncertainty and a properly defined reference. |

## Proposed reader corrections (not applied)

- **NAVER:** Email: “On H²WA over-requests, policy matching rose 34.4%→47.2%, near a 45% constant baseline; 46.6% on untuned tasks. Hold adoption.” Web: include the scoring definition, baseline, 39/283 prompt adjustment, and best compared 72.9%. [§4.8.2](https://arxiv.org/html/2612.43893v2#:~:text=4.8.2%20Controllability) · [Table 25 / Appendix C.4](https://arxiv.org/html/2612.43893v2#:~:text=Table%2025%3A). Access and customer pricing remain unverified; not a rollout claim.
- **PixelWorld:** Email: “Authors report primary-metric wins; text-only realism trails MiniMax H3 (3.378 vs 4.672/5).” Web: show Table 17 metrics and Table 18 vote counts, including non-GPT subgroup; distinguish model judges from human assessment. [§6.6](https://arxiv.org/html/2612.47147v1#:~:text=6.6%20How%20Visually%20Realistic) · [Table 17](https://arxiv.org/html/2612.47147v1#:~:text=Table%2017%3A) · [Table 18](https://arxiv.org/html/2612.47147v1#:~:text=Table%2018%3A). No API access or deployment verified.
- **Selection Regret:** Email: “ArmnetBench wrong-pick regret was 12.5 points (95% interval 6.1–18.7); neither rank correlation passed the exact test.” Web: add both correlation intervals, exact p-values, alternate success definition and session-inflated uncertainty. [§4.1](https://arxiv.org/html/2612.47170v1#:~:text=4.1%20Rank%20correlation) · [Table 35 / Appendix L](https://arxiv.org/html/2612.47170v1#:~:text=Table%2035%3A) · [§5.2](https://arxiv.org/html/2612.47170v1#:~:text=5.2%20Limitations). No universal model ranking or artifact replication is established.

See audit.json for structured metrics and explicit source scope. Text-fragment links identify section/table captions in the exact paper version; the base URL remains the fallback.
