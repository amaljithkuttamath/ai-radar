<!-- radar:nav -->
`radar`  ·  [← 2026-12-14](2026-12-14-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-15

OpenAI and Anthropic published joint guidance on AI liability insurance and cryptography standards, while NVIDIA outlined infrastructure investment priorities as models improve. A wave of new agent benchmarks (AS1Bench, RuleReveal, SWE-Quant) and robotics papers (Bayesian-RUA, MARCS, ScaleMore) signals a shift toward evaluating decision-making over raw capability. Meanwhile, open-source tools like freefall (551★) and keytremor (264★) demonstrate macOS voice/screen agents and hardware side-channel attacks respectively.

## What changed

- [walidboulanouar/freefall — The #1 open-source alternative to OpenAI Skydive. Talk, it clicks. Voice + screen agent for macOS that works with any model.](https://github.com/walidboulanouar/freefall) · 3/5
- [ds-kimi/keytremor — Your MacBook can feel what you type: reads keystrokes from the built-in motion sensor (accelerometer + gyroscope). A browser game, the full evaluation, and defenses.](https://github.com/ds-kimi/keytremor) · 3/5
- [Linus-Ma/CryptoPerpML — Deep learning CTA system for cryptocurrency perpetual futures. Quantitative research and systematic trading with PyTorch, walk-forward validation, event-driven backtesting, portfolio risk controls and autonomous cloud paper trading. Includes an offline replay.](https://github.com/Linus-Ma/CryptoPerpML) · 3/5
- [dmoliveira/scikit-learn-in-rust — Scikit-learn in Rust 🦀 | A personal, experimental machine learning project for learning by doing. Explore interactive 3D models, Rust notebooks and Python examples on GitHub Pages.](https://github.com/dmoliveira/scikit-learn-in-rust) · 3/5
- [deepseek-ai/DeepSeek-V4.1-Flash-1214 (HF Model)](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214) · 3/5

## Main list

### [What Should Companies Invest in When AI Models Keep Getting Better?](https://blogs.nvidia.com/blog/investing-when-models-keep-getting-better/) · 2/5
NVIDIA’s Nemotron Labs series argues that as model quality rises, competitive advantage shifts to data flywheels, evaluation infrastructure, and hardware-aware optimization rather than chasing the latest weights. Matters if you allocate compute budget or design model-serving platforms.

### [Is insurance the answer?](https://openai.com/index/is-insurance-the-answer) · 1/5
Dean Ball explores how insurers could use independent assessments to price the risk of losing control of frontier AI agents inside research labs. Matters if you work on AI governance, risk modeling, or agent deployment guardrails.

### [Ollive AI keeps agents in check with the Decisions API and Codex](https://openai.com/business/customer-stories/ollive-ai-decisions-api) · 1/5
Ollive AI builds an insurance layer for AI liability using OpenAI’s Decisions API to flag potential violations and Codex to test fixes automatically. Matters if you implement compliance checks or automated remediation for agent workflows.

### [Discover Reusable MIP Algorithms with Coding Agents and NVIDIA cuOpt](https://developer.nvidia.com/blog/discover-reusable-mip-algorithms-with-coding-agents-and-nvidia-cuopt/) · 1/5
NVIDIA shows coding agents discovering mixed-integer programming formulations and tuning cuOpt solver parameters, producing reusable algorithm components. Matters if you combine LLMs with combinatorial optimization or build agent-driven solver pipelines.

### [walidboulanouar/freefall — The #1 open-source alternative to OpenAI Skydive. Talk, it clicks. Voice + screen agent for macOS that works with any model.](https://github.com/walidboulanouar/freefall) · 3/5
A macOS voice-and-screen agent that clicks, types, and navigates any application using local or remote models, positioned as an open alternative to OpenAI’s Skydive. Matters if you prototype desktop automation, accessibility tooling, or model-agnostic agent runtimes.

### [Wait till AI turns its attention to papers in the humanities and social sciences](https://news.ycombinator.com/item?id=50894420) · 2/5
Hacker News discussion (166 points, 217 comments) on Paul Graham’s tweet about LLMs transforming humanities research, surfacing workflow ideas and tooling gaps. Matters if you build research assistants, citation graph tools, or domain-specific fine-tunes.

### [Finite Difference Flow Optimization: RL Post-Training for Flow-Based Image Generators](https://bair.berkeley.edu/blog/2026/12/13/fdfo/) · 2/5
Berkeley researchers apply RL with finite-difference gradients to post-train flow-based image generators, improving human preference alignment without classifier-free guidance. Matters if you serve diffusion or flow models and need preference tuning with lower inference overhead.

### [GenMap: Scaling Feed-Forward 3D Reconstruction with Video Generative Priors](https://arxiv.org/abs/2612.22925) · 2/5
GenMap replaces image-encoder pretraining (DINO) with video diffusion priors for multi-view 3D reconstruction, showing better geometric scaling as pretrained capacity grows. Matters if you work on 3D asset pipelines, Gaussian splatting, or view-synthesis models.

### [Bayesian-RUA: Posterior-Guided Epistemic Control Across Robot-Use Agents](https://arxiv.org/abs/2612.22791) · 2/5
A model-agnostic epistemic control layer that maintains posterior distributions over depth, mask, and execution feedback, preventing empty-grasp loops under sensor drift without simulator resets. Matters if you deploy vision-language agents on physical manipulators with noisy perception.

### [HGS-Former: Hodge-Filtered Simplicial Reasoning and 2D Gaussian Splatting for Single-Image Deraining](https://arxiv.org/abs/2612.22742) · 2/5
A deraining framework that models rain streaks as anisotropic Gaussian primitives within a simplicial complex, capturing geometric structure and higher-order spatial dependencies. Matters if you build low-level vision restoration or study geometric priors in diffusion models.

## Still developing

- [cfahlgren1/oneshot-3d-bench (HF Dataset)](https://huggingface.co/datasets/cfahlgren1/oneshot-3d-bench) · 3/5 — 310 likes, 3,312 downloads; 5 radar runs, traction rising
- [avbiswas/gta-6-driving-84K (HF Dataset)](https://huggingface.co/datasets/avbiswas/gta-6-driving-84K) · 3/5 — 389 likes, 2,176 downloads; 6 radar runs, traction rising
- [ACE-Music/ACE-Music-V1-Flash (HF Model)](https://huggingface.co/ACE-Music/ACE-Music-V1-Flash) · 2/5 — 762 likes, 5,367 downloads; 3 radar runs, traction rising
- [Updating the alignment and AI R&D risk assessments from our August Risk Report](https://www.anthropic.com/news/risk-report-updates) · 1/5 — Anthropic lab release; 11 radar runs
- [Joint statement from Anthropic and OpenAI on recent advances in cryptography](https://www.anthropic.com/news/joint-statement-cryptography) · 1/5 — Joint lab release; 11 radar runs
- [Keyrings and TextOrca: a diversity-preserving, distortion-free watermark](https://mistral.ai/news/keyrings-textorca-watermark/) · 1/5 — Mistral lab release; 13 radar runs
- [Introducing Mistral Crash Dynamics.](https://mistral.ai/news/mistral-crash-dynamics/) · 1/5 — Mistral lab release; 12 radar runs
- [FEATURED](https://ai.meta.com/blog/introducing-muse-spark-meta-model-api/) · 1/5 — Meta lab release; 34 radar runs
- [How Meta’s AI Models Are Powering the First Wave of Genesis Mission Projects](https://ai.meta.com/blog/genesis-mission-lawrence-berkeley-national-laboratory-segment-anything-dino/) · 1/5 — Meta lab release; 34 radar runs

## Action items

- **Read** the [FDFO blog post](https://bair.berkeley.edu/blog/2026/12/13/fdfo/) for a practical RL post-training recipe that avoids CFG at inference — relevant if you serve flow-based generators.
- **Try** [freefall](https://github.com/walidboulanouar/freefall) to prototype a local macOS voice/screen agent; it works with any OpenAI-compatible endpoint and exposes a simple Python API.
- **Track** the [AS1Bench](https://arxiv.org/abs/2612.22634) and [RuleReveal](https://arxiv.org/abs/2612.22586) benchmarks — they define the first agent-lifecycle and deployment-aware evaluation suites, useful for regression testing agent decision quality.

---

Collection was incomplete: lab_blogs.
