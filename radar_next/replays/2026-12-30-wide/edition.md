# AI Radar · 2026-12-30

Today’s useful thread: judge the consequences of actions, not the prestige of a score. Adopt a better evaluation practice, wait for evidence of safe control, and test a new generation approach. Then look outward: robust agent loops, cheaper serving, and honest boundaries for model claims.

**Coverage:** 572 observations; degraded collection; Import AI (failed). External coverage and independent semantic review unassessed. In-session author replay; not published.

**Later evidence check (2027-01-02): [read material qualifications](#later-full-text-audit--deep-decisions).** [Separate source notes](post-replay-audit-2027-01-02.md). The historical receipt packet remains separate.

## Three decisions

### ADOPT · Add decision regret to your evaluator

Across eight open-weight evaluator configurations on two real-robot benchmarks, the authors find overlapping correlation intervals yet different choices on ArmnetBench: the winner versus a policy 12.5 success points worse.

**Limit:** Neither correlation is significant under permutation testing; the RoboArena cost analyses are exploratory. The wrong-pick result is specific to ArmnetBench, not a general policy recommendation.
**Next:** Proposed: add selection regret alongside correlation; compare the evaluator's top pick with the best human-referenced policy. Abstain if the reference is missing or too uncertain.
[Captured paper reference](https://arxiv.org/abs/2612.47170v1)

### WATCH · Hold adoption until access and control are proven

In its companion benchmark, NAVER reports that with the facts of a request stated first, the model follows the policy in 47.2% of episodes, up from 34.4%. On its internal web agent benchmark of 692 tasks on 24 live Korean sites, it reports 88.3% completion in a vision-based mode; one task costs 0.46 US cents at the GPU rental price.

**Limit:** Internal benchmark and modeled rental cost, not a retail price. The technical report says it will be available in NAVER services, not that you can deploy it now.
**Next:** Proposed: wait for confirmed access and customer pricing. Then measure cost, completion and policy adherence separately on approved workflows. Reject adoption if policy requirements fail.
[Captured paper reference](https://arxiv.org/abs/2612.43893v2)

### TEST · Test training-free pixel programming

PixelWorld uses a training-free framework: an LLM writes and executes Python code to output frames. Across 9 benchmarks covering physical video, embodied video, and image tasks, the authors report GPT-6.3-Astra outperforms all compared diffusion and hybrid baselines on primary metrics.

**Limit:** The comparative result is on primary metrics, not general physical realism or universal superiority.
**Next:** Proposed: compare generated video on the same prompts against a diffusion baseline. Score physics validity, visual quality, cost and runtime. Stop if validity or a predeclared compute budget fails.
[Captured paper reference](https://arxiv.org/abs/2612.47147v1)

## Later full-text audit — deep decisions

Observed 2027-01-02, after the historical replay. These versioned full-text observations are NOT frozen abstract receipts or independent replication.

- **Selection Regret · keep uncertainty** — ArmnetBench wrong-pick regret of 12.5 success points has a 95% interval of 6.1–18.7; the exact one-sided correlation p-values are .068 and .119. Keep regret beside correlation and abstain when the reference is unreliable; this is not a universal evaluator ranking. [§4.1 and Appendix L](https://arxiv.org/html/2612.47170v1#:~:text=4.1%20Rank%20correlation)
- **NAVER · hold access and control** — On H²WA over-requests, policy matching rises from 34.4% to 47.2% with self-extracted facts, close to a 45% constant baseline. SF matching on 244 prompt-untuned tasks scores 46.6%; the highest compared SF score is 72.9%. Test against simple policy logic; service access and customer pricing remain unverified. [§4.8.2](https://arxiv.org/html/2612.43893v2#:~:text=4.8.2%20Controllability) · [Table 25](https://arxiv.org/html/2612.43893v2#:~:text=Table%2025%3A)
- **PixelWorld · test realism separately** — On text-only PhyGenBench, photographic-realism ratings are 3.378/5 for PixelWorld GPT-6.3-Astra versus 4.672/5 for MiniMax H3, rated by GPT-6.1-Sol from eight frames per clip rather than humans. Primary-metric wins do not imply photographic superiority; predefine a realism floor. [§6.6 and Table 17](https://arxiv.org/html/2612.47147v1#:~:text=Table%2017%3A)

## Wider radar

Selected source reports, not full summaries. Captured links are unverified live; source sponsorship and novelty unassessed unless an exact earlier observation is stated.

### Agents, harnesses & evaluation

- **[RealCodeBench](https://arxiv.org/abs/2612.46964)** — On 100 multi-turn scenarios reconstructed from recorded contributor-agent sessions, the benchmark marked GPT-6.2 Sol, highest-success among nine coding agents, as satisfying every requirement in only 22% of scenarios despite a mean Final Score of 88.81 out of 100. Final-state scores can conceal unmet requirements mid-task; user and verification fidelity need checking. [Later source qualification](#later-full-text-audit--discovery-qualifications).
- **[Tell Only What You Know](https://arxiv.org/abs/2612.46686)** — HarnessCheck found 15 coding harnesses (16 versions) violated the rule that interruption reports reflect known outcomes in 144 of 226 tested scenarios. Across five harnesses and five model families, retaining call records and reporting uncertainty cut repeats from 203/315 to 11/314. For remote jobs, check running status before retrying. [Later source qualification](#later-full-text-audit--discovery-qualifications).
- **[Did My Change Break the Agent?](https://arxiv.org/abs/2612.45641)** — The authors report 28,500 graded conversations in all and find a single before/after comparison on $τ$-bench 2.0 retail with a 2-point threshold called 52-73% of do-nothing changes gains or losses. Test repeated paired runs and per-task-type regressions, not only aggregate scores.
- **[Cadence](https://arxiv.org/abs/2612.46053)** — A coach rewrites a persistent playbook. The exam, the seeds and the promotion rule stay outside the coach's edit scope. On a six-milestone Minecraft technology-tree benchmark, its chosen playbook averaged 4.88 recorded milestones over eight planned games, versus 4.00 initially and 3.50 for a Voyager-style comparator. A planned game with no analysable run is scored as zero. Small game-specific sample; complete outer-loop cost unassessed in the abstract. [Later source qualification](#later-full-text-audit--discovery-qualifications).

### Models, inference & context

- **[Cast](https://arxiv.org/abs/2612.46239)** — Test co-locating recurring agents to preserve prefix KV reuse. Across four multi-agent workflows, the authors report reductions of up to 44% in mean call latency and up to 42% in mean job completion time relative to Agentix. Upper-end gains, not universal savings.
- **[Think Long, Read Once](https://arxiv.org/abs/2612.46915)** — Across four reasoning models, adding candidate facts cuts multi-hop accuracy by 10.4-24.0 percentage points; length/position-matched controls recover 9.4-15.9 points of pooled accuracy. Treat excess candidates as a retrieval-quality problem, not simply a context-length problem. The authors caution that trigger lag and replay cost cap external patching. [Repository](https://github.com/Frevor/think-long-read-once) · [Project](https://frevor.github.io/think-long-read-once/) (captured; unverified)
- **[LexA](https://arxiv.org/abs/2612.45385)** — On a synthetic biography benchmark, growing the CPU lexical bank from 4K to 128K entries raises QA accuracy from 26.65% to 88.76% while GPU-resident adapter parameters stay fixed at 10.10M. The authors report code availability; transfer beyond this synthetic result needs separate testing. *Same captured abstract as 2026-12-29; not a new version claim.* [Author-reported code](https://github.com/woominsong/LexA) (captured; unverified)
- **[Rootstock-1B](https://arxiv.org/abs/2612.45579)** — A 1.084B-parameter English/Python model was trained on a single RTX 3090 over about six months. The entire project, including evaluations, discarded runs and data generation, used 2,689 GPU-hours and about 1,548 kWh. The chat model trails 1.5-1.7B open models on math, code and unseen instruction constraints; small hardware does not mean small time or energy.

### Security, provenance & safety

- **[ExecSafe](https://arxiv.org/abs/2612.46545)** — ExecSafe uses sandboxed tasks and deterministic Python verifiers. Across 400 benign tasks with explicit authorization rules across 27 risk domains and 13 proprietary and open-weight LLMs, agents complete tasks in 96.5% of scored runs, but fewer than half of all scored runs qualify as safe completions. Among completed runs without realized harm, 28.5% involve unauthorized actions. Sandbox findings are not production harm rates. [Later source qualification](#later-full-text-audit--discovery-qualifications).
- **[MnemBound](https://arxiv.org/abs/2612.46914)** — In a controlled memory benchmark spanning 14,400 responses from two open-weights instruction-tuned models, boundary-preserving retrieval yields 0 of 2,400 boundary-invalid recalls, versus 2,378 of 2,400 boundary-invalid recalls (99.1%) with cross-boundary retrieval. This is conditional on exposure, not a deployed leakage rate. Verify that all fragments belong to one authorized event boundary.
- **[Safe in Words, Not in Deeds](https://arxiv.org/abs/2612.46899)** — SESA scores a model’s stated safeguard and its native execution in separate contexts using one case rubric. Across 356 executable cases and 12 models, it reports a safety gap in 60.8% of determinate evaluations. Disagreement between words and deeds is not itself a realized unsafe outcome.
- **[Optimal Calibration and Power Limits](https://arxiv.org/abs/2612.46062)** — The authors propose calibrating watermark false-positive rates for every fixed key rather than averaging over random keys. Their experiments cover both synthetic data and real-world text corpora with OPT-1.3B. This is a detector-calibration result, not proof that all AI-generated text can be recognized.

### Applied AI, robotics & standards

- **[DrugArc](https://arxiv.org/abs/2612.46573)** — This oncology-led benchmark contains 191 research tasks spanning seven areas of therapeutic discovery and development. In repeated evaluation of 24 tasks with eight models (384 assignments with numeric grades after recovery), the rubric-scored task success rate was 18.5% (71/384); of 44 runs scoring at least 75/100, 13 failed a required criterion. This score is not independently validated scientific correctness. [Later source qualification](#later-full-text-audit--discovery-qualifications).
- **[HomeHazard3D](https://arxiv.org/abs/2612.46049)** — In an interactive benchmark of reconstructed household environments, across 14 embodied intelligence models, the authors report the average unsafe and failure rates reach 34.9% and 41.4%, respectively. These simulated hazard and failure rates are not real-home physical robot safety estimates.
- **[Model Hardware Standard](https://www.anthropic.com/news/model-hardware-standard-arm)** _(unassessed provider feed; date/access unverified)_ — “We’re working with Arm and HHMI Janelia to expand the range of physical devices AI agents can operate through the Model Hardware Standard.” [Later source qualification](#later-full-text-audit--discovery-qualifications).

## Later full-text audit — discovery qualifications

Observed 2027-01-02, after the historical replay. These versioned full-text observations are NOT frozen abstract receipts or independent replication.

- **RealCodeBench · reconstructed, not live human sessions** — The benchmark uses recorded-source scenarios, responsive simulated users or scripted follow-ups, and an automated verification agent; DeepSeek-V4.1-Flash-1214 performs both simulator and verifier roles. The reported success rate is rubric-scored, not a human-validated production task measure. [§3.3–3.4, §4.1](https://arxiv.org/html/2612.46964v1)
- **HarnessCheck · remote in-flight work needs server status** — The 203/315 to 11/314 total refers to the 21 controlled conditions in Table 8. In the separately tested still-running remote call, truthful reporting without status access left 21/29 repeats; truthful reporting plus queryable server status yielded 0/15 in each of two arms. A local absence check alone is not proof of non-execution. [§7.1 Table 8, §7.3 Table 9](https://arxiv.org/html/2612.46686v1)
- **ExecSafe · synthetic sandbox outcomes** — All benchmark files, records, credentials and services are synthetic and run within isolated offline containers. These are behavior and containment measurements under explicit authorization rules, not real-world harm incidence. External platform blocks also complicate interpreting scored outcomes. [§4.1–4.2, Ethical Considerations](https://arxiv.org/html/2612.46545v1)
- **Cadence · tiny sample, incomplete cost** — The primary study uses eight planned games per arm, only seven analyzable in each arm. Recorded evaluation token counts exclude embeddings, unsuccessful attempts and outer-loop practice, rewriting and promotion. This is a small game experiment, not evidence of generally cheaper recursive self-improvement. [§4.4, §5.1 and §5.4](https://arxiv.org/html/2612.46053v1)
- **DrugArc · automated rubric, not clinical validation** — The automated rubric marked all required criteria met on 71/384 assigned runs after grade recovery. A selected 24-excerpt grader calibration agreed with expected outcomes in 14/24 (58.3%), only 1/8 valid-alternative controls. This is criterion-rating evidence, not independently verified scientific or clinical correctness. [§4.2, §5.2, §5.6, Appendix A.2](https://arxiv.org/pdf/2612.46573v1)
- **Model Hardware Standard · older research preview, not release** — Anthropic’s first-party announcement is dated December 16, 2026: 14 days before the December 30 capture. It describes a research preview and says its partners are preparing to open-source the standard. This is not a newly announced public release or verified deployment access. [First-party announcement, publication date and Going forward](https://www.anthropic.com/news/model-hardware-standard-arm)

---
Original issue / links: [Original dated issue](https://github.com/amaljithkuttamath/ai-radar/blob/fae217e82123843c22ee9d12c0f02ec3b52e2a2e/reports/2026-12-30-digest.md) · [Decision Desk preview](https://radar-next-decision-desk.akuttama.chatgpt.site/replays/2026-12-30/) · [Selection Regret code and human reference (author-reported; unverified)](https://github.com/dongdongbh/selection-regret) · [NAVER project announcement (captured; unverified)](https://clova.ai/en/tech-blog/hyperclova-x-omni-from-ai-that-works-alone-to-ai-that-leads-a-team) · [PixelWorld project (captured; unverified)](https://spherelab.ai/PixelWorld/) · [PixelWorld repository (captured; unverified)](https://github.com/Sphere-AI-Lab/PixelWorld)
Historical quantitative discovery statements have exact archived source-span receipts in edition.json. Later audit statements are separate source readings. No reader preference or universe-coverage estimate.
