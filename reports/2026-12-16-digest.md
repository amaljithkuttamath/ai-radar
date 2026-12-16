<!-- radar:nav -->
`radar`  ·  [← 2026-12-15](2026-12-15-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-16

Frontier labs published a wave of agentic tooling and enterprise analyses today, while researchers released a cluster of new benchmarks for surgical vision-language models, RL expert merging, and document faithfulness. The strongest signal is the convergence on dynamic evaluation: OpenAI, NVIDIA, and academic groups all framed the next bottleneck as continuous, gaming-resistant assessment rather than static leaderboards.

## What changed

**New to radar**  
- [ricky12808/kronos-autotrader-bot](https://github.com/ricky12808/kronos-autotrader-bot) — Kronos Autotrader Bot schedules daily scans, ranks signals and paper-trades top stocks.  
- [Meh4058/crypto-analytics-platform](https://github.com/Meh4058/crypto-analytics-platform) — Crypto Analytics Platform lets you place simulated trades and track wallet values.  
- [aporiafox/AI-Xue](https://github.com/aporiafox/AI-Xue) — Foundations of AI (《AI学》/ AI-Xue) — Free-to-read high-school AI & LLM math textbook (Typst + interactive labs).  
- [uni-medical/Sage-Med-Harness](https://github.com/uni-medical/Sage-Med-Harness) — An open component ecosystem for medical AI agents: discover capabilities, build agents, improve through task feedback.  
- [banbanzhige/zeqi](https://github.com/banbanzhige/zeqi) — ZeQi · 面向普通人的免费本地 AI 求职决策工作台.

**Climbing**  
- [momozi1996/awesome-gpt-6.3-astra-games](https://github.com/momozi1996/awesome-gpt-6.3-astra-games) — GPT-6.3 Astra 游戏合集 🎮 154+ 款可直接在浏览器体验的 AI / 实验性 / 独立小游戏.  
- [DSFFGFG456/fable-5-coding-and-debugging-traces](https://huggingface.co/datasets/DSFFGFG456/fable-5-coding-and-debugging-traces) — HF Dataset.  
- [biglam/europeana-newspaper-photographs](https://huggingface.co/datasets/biglam/europeana-newspaper-photographs) — HF Dataset.  
- [walidboulanouar/freefall](https://github.com/walidboulanouar/freefall) — The #1 open-source alternative to OpenAI Skydive. Voice + screen agent for macOS.

**Cooled**  
- [nvidia/USDCraft-Daily-10K](https://huggingface.co/datasets/nvidia/USDCraft-Daily-10K) — HF Dataset.  
- [ScaleMore: Scaling Object Motion Representations for Robotic Manipulation](https://arxiv.org/abs/2612.22658) — arXiv paper.

## Main list

### Agents
**[AI use is accelerating. So is the gap between companies.](https://openai.com/index/enterprise-ai-in-2027) · 1/5**  
OpenAI published a report showing enterprise AI use more than doubled in 2026, with agents spreading across industries.  
Matters if you track enterprise adoption curves and need to plan for agentic workflows in 2027.

**[NVIDIA Nemotron 3.5 Decision Brings Fast, Accurate Decisions to AI Agents](https://developer.nvidia.com/blog/nvidia-nemotron-3-5-decision-brings-fast-accurate-decisions-to-ai-agents/) · 1/5**  
NVIDIA released Nemotron 3.5 Decision, a model tuned for the rapid judgment calls agents make at each step.  
Matters if you build agent pipelines that need low-latency tool selection and safety checks.

**[SEA: Stateful Execution Environment for Conversational Big Data Analytics](https://arxiv.org/abs/2612.24641) · 2/5**  
Researchers introduced SEA, a stateful environment that encodes the predictable workflow of conversational data analytics.  
Matters if you deploy LLM agents for multi-turn data exploration and want to avoid re-planning from scratch.

**[Repair or Recall? Measuring Document Faithfulness with Counterfactual PDF Perturbations](https://arxiv.org/abs/2612.24622) · 2/5**  
A new benchmark, WikiPDF-VQA, perturbs answer-bearing cells in rendered PDFs to separate reading from recall in vision-language models.  
Matters if you evaluate document understanding systems and need to measure faithfulness to the provided context.

### Evaluation
**[Sage Evolve: A Self-Evolving Framework Driven by Blackbox Dynamic Observation](https://arxiv.org/abs/2612.24800) · 2/5**  
InternLM researchers released Sage Evolve, a dual-loop framework where a dynamic evaluator (Sage Atlas) continuously steers training priorities without leaking into the optimization loop.  
Matters if you work on self-improving models and need evaluation that resists overfitting and rubric gaming.

**[VisualReasoningGym: Adaptive and Verifiable RLVR Datasets for Compositional Reasoning](https://arxiv.org/abs/2612.24740) · 2/5**  
The paper argues visual datasets should be generative processes, with questions generated at the policy’s learning frontier during training and evaluation.  
Matters if you train multimodal reasoning models with RL and need datasets that adapt to model capability.

### Cost
**[The judgement bubble](https://openai.com/index/the-judgement-bubble) · 1/5**  
OpenAI researchers Hemanth Asirvatham and Elliott Mokski analyze why the cost of taking advice leaves room for human judgement even with superintelligent AI.  
Matters if you design systems where AI advice is a paid input and need to understand the economics of delegation.

**[Merging RL Experts: Skills Add, Drifts Compound](https://arxiv.org/abs/2612.24751) · 2/5**  
Merging independently trained RL experts preserves specialized skills but produces superadditive drift on general-domain predictions (1.2–2× the sum of individual drifts).  
Matters if you merge policies to save compute and must quantify the trade-off between skill retention and base-model degradation.

### Benchmark
**[Benchmarking vision-language models for surgical action anticipation](https://arxiv.org/abs/2612.24762) · 2/5**  
STABench is the first benchmark asking VLMs to predict the complete set of concurrent actions in the next surgical segment from video frames and workflow history.  
Matters if you develop or evaluate vision-language models for intraoperative assistance.

**[FAVOR: Robust Audio-Visual 4D Face Reconstruction Under Occlusion](https://arxiv.org/abs/2612.24746) · 2/5**  
FAVOR integrates cross-modal attention and a Soft-DTW loss to reconstruct 4D faces from monocular video when facial regions are occluded.  
Matters if you build audio-visual face reconstruction pipelines that must handle real-world occlusions.

## Watch-list / Still developing

**Carryover candidates**  
- [AxiomicLabs/DCLM-X (HF Dataset)](https://huggingface.co/datasets/AxiomicLabs/DCLM-X) — 216 likes, 2.4k downloads; tracked 3 runs.  
- [biglam/europeana-newspaper-photographs (HF Dataset)](https://huggingface.co/datasets/biglam/europeana-newspaper-photographs) — 149 likes, 2.3k downloads; seen 3 days.  
- [ACE-Music/ACE-Music-V1-Flash (HF Model)](https://huggingface.co/ACE-Music/ACE-Music-V1-Flash) — 892 likes, 6.7k downloads; seen 4 days.  
- [Keyrings and TextOrca: a diversity-preserving, distortion-free watermark](https://mistral.ai/news/keyrings-textorca-watermark/) — Mistral lab release; 14 days on radar.  
- [Introducing Mistral Crash Dynamics.](https://mistral.ai/news/mistral-crash-dynamics/) — Mistral lab release; 13 days on radar.  
- [FEATURED — Muse Spark Meta Model API](https://ai.meta.com/blog/introducing-muse-spark-meta-model-api/) — Meta lab release; 35 days on radar.  
- [How Meta’s AI Models Are Powering the First Wave of Genesis Mission Projects](https://ai.meta.com/blog/genesis-mission-lawrence-berkeley-national-laboratory-segment-anything-dino/) — Meta lab release; 35 days on radar.

**Story arcs (rising traction ≥3 consecutive runs)**  
- [Sage-Interaction, an Omni Interaction Model with Agentic Task Delegation](https://arxiv.org/abs/2612.02084) — 13-day streak, +69% magnitude.  
- [Video Models as Generative Renderers: Foundations, Interfaces, Systems, and Beyond](https://arxiv.org/abs/2612.02428) — 13-day streak, +68.6% magnitude.  
- [Seoul World Model 2: Agentic Simulation of a Real City from Ground to Sky](https://arxiv.org/abs/2612.05086) — 11-day streak, +67.3% magnitude.  
- [EmbodiVerse: Benchmarking General Physical Intelligence for Open-World Embodiments](https://arxiv.org/abs/2612.04362) — 12-day streak, +65.3% magnitude.  
- [DiffusionPOND: Scalable and Online Reinforcement Learning for Few-step Diffusion Models](https://arxiv.org/abs/2612.03900) — 12-day streak, +57.5% magnitude.  
- [Beers: Unlocking Pixel-Space Generation in Pretrained Vision-Language Model](https://arxiv.org/abs/2612.03216) — 12-day streak, +52.3% magnitude.  
- [LoopMax: Aggressive Speculative Decoding for Looped Transformers](https://arxiv.org/abs/2612.11533) — 8-day streak, +50.3% magnitude.  
- [Seoul Drive Model: Turning Real-World Streets into Programmable Driving Worlds](https://arxiv.org/abs/2612.11222) — 8-day streak, +47.9% magnitude.  
- [google/cellgemma-e4b (HF Model)](https://huggingface.co/google/cellgemma-e4b) — 13-day streak, +28.6% magnitude.  
- [google/medgemma-2-E4B-it (HF Model)](https://huggingface.co/google/medgemma-2-E4B-it) — 10-day streak, +26.8% magnitude.

## Action items

- **Read** the [Sage Evolve paper](https://arxiv.org/abs/2612.24800) and browse the [GitHub repo](https://github.com/InternLM/Sage-Evolve) to see how a dynamic evaluator can steer self-improving training without leakage.  
- **Try** the [Nemotron 3.5 Decision model](https://developer.nvidia.com/blog/nvidia-nemotron-3-5-decision-brings-fast-accurate-decisions-to-ai-agents/) for agentic tool selection and safety gating; NVIDIA provides a hosted endpoint and weights.  
- **Track** the [STABench surgical anticipation benchmark](https://arxiv.org/abs/2612.24762) — it is the first to test VLMs on concurrent action prediction from real operative video, and the leaderboard will reveal which architectures generalize to the OR.

---

Collection was incomplete: lab_blogs.
