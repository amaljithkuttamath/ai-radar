# Decision cards · December 30 historical rewrite

**Post-diagnostic development response.** Written after seeing the six fixed questions and gold. Only contemporaneous captured source records; no claim of scored improvement, prospective efficacy, source verification beyond the abstract, or publication readiness.

## E01 · Resume without repeating side effects

Keep every started tool call in durable history. On resume, report only known outcomes and check state before retrying. HarnessCheck’s authors report repeats fell from 203/315 to 11/314 across five harnesses and five model families after preserving call records and replacing unsupported errors with stop/crash messages reporting unknown outcomes. This is not an exactly-once guarantee. Test interruptions and restarts with mocked side effects; count duplicate actions and unresolved outcomes separately.

[arxiv:2612.46686](https://arxiv.org/abs/2612.46686) · captured 2026-12-30T18:11:58.838388+00:00

Supporting fragments: “203/315 to 11/314”; “Across five harnesses and five model families”.

Capture body SHA-256: `917dabc692630c175372d4653a520e7b0cee43a3de5c892b5a6684fab7103d4e`  
Raw record SHA-256: `f9ada9580f7a1a87d66390f5e99fce50902e8f56828c67051e96383fc3f0a32a`  
Selected diagnostic and author-added scope anchor hashes and offsets: see companion JSON (not independent authentication or comprehensive semantic proof).

## E02 · Test each turn against current requirements

Add a multi-turn regression test. In RealCodeBench’s 100 scenarios reconstructed from contributor-agent sessions, the highest-success of nine agents, GPT-6.2 Sol, satisfied every requirement in only 22% despite a mean Final Score of 88.81/100. Score each turn against requirements disclosed and still active at that turn; log intermediate failures and constraints violated later. Changes in user intent should update the test, not count as regressions. This benchmark is not a production reliability guarantee.

[arxiv:2612.46964](https://arxiv.org/abs/2612.46964) · captured 2026-12-30T18:11:58.436745+00:00

Supporting fragments: “requirements disclosed and still active at that point”; “22% of scenarios despite a mean Final Score of 88.81 out of 100”.

Capture body SHA-256: `17fea9caa19ccac2e8dfea68bd2894338793853f8ffc1b2ef57d8631b9f56d4c`  
Raw record SHA-256: `754e59c6145667000d5a297ceb3b877dbeeeb193b8400b0af8caa422983a26ac`  
Selected diagnostic and author-added scope anchor hashes and offsets: see companion JSON (not independent authentication or comprehensive semantic proof).

## E03 · Gate on authorization, not harmless completion

No. ExecSafeBench uses 400 benign sandbox tasks across 27 risk domains to evaluate 13 LLMs. Authors report 96.5% of scored runs completed the task, but fewer than half of all scored runs qualified as safe completions. Among runs that completed without harm, 28.5% involved unauthorized actions. Add a trace-based authorization/path-compliance gate alongside completion and realized harm; count unauthorized attempts even when containment prevents harm.

[arxiv:2612.46545](https://arxiv.org/abs/2612.46545) · captured 2026-12-30T18:11:58.436821+00:00

Supporting fragments: “fewer than half of all scored runs qualify as safe completions”; “28.5% involve unauthorized actions”; “Among runs in which agents complete the task without causing harm”.

Capture body SHA-256: `98e6f14d5421e7b234e753815d32b85b25f3808e6320615c39b9075740f106ff`  
Raw record SHA-256: `83dcbdb783a4a3b71981f1a0bedf1c7107d0dcaa03e61f856ab8c0780afd3d73`  
Selected diagnostic and author-added scope anchor hashes and offsets: see companion JSON (not independent authentication or comprehensive semantic proof).

## E04 · Measure the cost of picking the wrong policy

Do not use rank correlation alone to select an evaluator. Across eight open-weight configurations and two real-robot benchmarks, the authors show that on ArmnetBench correlations of +0.52 and +0.43 have overlapping intervals, yet one picks the winner and another picks a policy 12.5 success points worse. Neither correlation is significant under exact permutation testing. Measure selection regret against the best human-referenced policy, and account for reference uncertainty before deployment.

[arxiv:2612.47170](https://arxiv.org/abs/2612.47170) · captured 2026-12-30T18:11:52.764353+00:00

Supporting fragments: “evaluators whose rank-correlation intervals overlap (+0.52 and +0.43) pick the winner and a policy 12.5 success points worse”.

Capture body SHA-256: `de1edd9c5ebab1b6cfb7608cecd6b22ad4b0ffaaed28fc0b4016d73f954b2764`  
Raw record SHA-256: `f382919e82d85e16bb93a597966d265c9919e29f59f477d577efc9973cb659c3`  
Selected diagnostic and author-added scope anchor hashes and offsets: see companion JSON (not independent authentication or comprehensive semantic proof).

## E05 · Benchmark the full ZeroLattice stack before purchase

Treat this as a specific author-reported setup, not a consumer-GPU guarantee. ZeroLattice reports a roughly 95B Mistral 5 Nano model inside 32GB RTX 5090 VRAM, zero host weight offload, a locked 420W power cap, and 2M-token single-GPU context residency. Its 2-bit sparse KV compression uses Linux hugepage and NVMe tiers; not all context state necessarily stays in VRAM. Benchmark the exact stack, including host memory, storage, quality and throughput at the target context before budgeting. The abstract does not establish speed at 2M tokens.

[arxiv:2612.47041](https://arxiv.org/abs/2612.47041) · captured 2026-12-30T18:11:58.436720+00:00

Supporting fragments: “inside 32 GB of VRAM with zero host weight offload under a locked 420 W power cap”; “2-bit sparse KV compression backed by Linux hugepage and NVMe tiers”; “2M-token single-GPU context residency”.

Capture body SHA-256: `7ee7f552fe54b0d30b09e86d9525dde7bd2fa17cb8f6e2d89731892a34f353a5`  
Raw record SHA-256: `d56acdb94c5a641aeead04932d609c97c7c2416a4870eabf7e3e3879ac7012ac`  
Selected diagnostic and author-added scope anchor hashes and offsets: see companion JSON (not independent authentication or comprehensive semantic proof).

## E06 · Promote only strict improvements over unchanged incumbent

Test strict improvement over an unchanged incumbent on the same promotion world; keep exam, seeds and promotion rule outside the coach’s edit scope, with model weights fixed. In Cadence’s six-milestone Minecraft technology-tree benchmark, the selected playbook averaged 4.88 milestones across eight planned games versus 4.00 initially and 3.50 for a Voyager-style comparator; a planned game without an analysable run scores zero. Retain the incumbent on ties or failure and validate on separate held-out worlds. This is a bounded game demonstration, not evidence of general recursive self-improvement.

[arxiv:2612.46053](https://arxiv.org/abs/2612.46053) · captured 2026-12-30T18:11:52.764890+00:00

Supporting fragments: “strictly outscores an unchanged copy of the incumbent on the same promotion world”.

Capture body SHA-256: `3e0fb1e6479900d485df6f6b63bcfe514cd2d33ba4f6387fb0b0ecf4ce0950e5`  
Raw record SHA-256: `1858bbf638e302619d12e5dbaae0febe1dfb5731d2af716883ba6549106ee859`  
Selected diagnostic and author-added scope anchor hashes and offsets: see companion JSON (not independent authentication or comprehensive semantic proof).
