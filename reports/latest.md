<!-- radar:nav -->
`radar`  ·  [← 2026-12-05](2026-12-05-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-06

Embodiment benchmarks and agentic world models are gaining traction: EmbodiVerse (score 4) and Seoul World Model 2 (score 3, rising) lead a cluster of physical-intelligence evaluations, while DiffusionPOND (score 3, rising) shows online RL for few-step diffusion. Meanwhile, multiple Qwen4-35B-A3B variants (Looped, GSQ-RCO, Strata, Uncensored) appeared on Hugging Face in the last 48 hours, signaling active community experimentation with the new MoE architecture. Practical LLM engineering guidance also surged, with “LLM UI Smells” hitting 383 HN points.

## What changed

**New to radar**
- [LLM UI Smells and How to Avoid Them](https://gist.github.com/birep/bb865b2799d3f86d55fde62d7911afbb) · 3/5
- [HKUDS/Game-Anything — Game-Anything: Play Games. Learn Anything](https://github.com/HKUDS/Game-Anything) · 3/5
- [OpenAI's CFO reveals "$3B ad run rate" was annualized off ONE DAY](https://twitter.com/ns123abc/status/2128911006709457268) · 2/5
- [sliderforthewin/Looped-Qwen4-35B-A3B (HF Model)](https://huggingface.co/sliderforthewin/Looped-Qwen4-35B-A3B) · 2/5
- [ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF (HF Model)](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF) · 2/5

**Climbing**
- [nvidia/USDCraft-Daily-10K (HF Dataset)](https://huggingface.co/datasets/nvidia/USDCraft-Daily-10K) · 4/5
- [LiquidAI/audio-fc (HF Dataset)](https://huggingface.co/datasets/LiquidAI/audio-fc) · 4/5
- [commoncrawl/atlantic-cc-v1.0 (HF Dataset)](https://huggingface.co/datasets/commoncrawl/atlantic-cc-v1.0) · 3/5
- [Inception3D/HABI-12K (HF Dataset)](https://huggingface.co/datasets/Inception3D/HABI-12K) · 3/5
- [codepawl/kicad-3d-glb (HF Dataset)](https://huggingface.co/datasets/codepawl/kicad-3d-glb) · 3/5

## Main list

[LLM UI Smells and How to Avoid Them](https://gist.github.com/birep/bb865b2799d3f86d55fde62d7911afbb) · 3/5  
A curated catalog of recurring UX anti-patterns in LLM-powered interfaces (streaming latency, silent failures, context loss) with concrete mitigations. Matters if you ship chat or agent UIs and want a checklist to catch regressions before users do. [HN discussion](https://news.ycombinator.com/item?id=50783703)

[HKUDS/Game-Anything — Game-Anything: Play Games. Learn Anything](https://github.com/HKUDS/Game-Anything) · 3/5  
A framework that turns arbitrary video games into training environments for generalist agents, with a plugin architecture for game integration and a benchmark suite. Matters if you build agentic systems and need diverse, interactive task distributions beyond static datasets. (420 ★ observed)

[OpenAI's CFO reveals "$3B ad run rate" was annualized off ONE DAY](https://twitter.com/ns123abc/status/2128911006709457268) · 2/5  
A viral thread dissecting OpenAI’s disclosed advertising revenue figure, arguing it extrapolates from a single-day test. Matters if you track AI business models or need to pressure-test public financial claims. [HN discussion](https://news.ycombinator.com/item?id=50784182)

[sliderforthewin/Looped-Qwen4-35B-A3B (HF Model)](https://huggingface.co/sliderforthewin/Looped-Qwen4-35B-A3B) · 2/5  
A recurrent-depth (“looped”) variant of Qwen4-35B-A3B that reuses layers to trade compute for depth at inference time. Matters if you experiment with depth-recurrent architectures or need a smaller-footprint MoE for long-context tasks. (229 likes observed)

[ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF (HF Model)](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF) · 2/5  
A mixed-precision GGUF quant (GSQ + RCO) of Qwen4-35B-A3B targeting better quality/size trade-offs on consumer GPUs. Matters if you deploy quantized MoE models locally and want a ready-made artifact to benchmark against. (328 likes observed)

[Seoul World Model 2: Agentic Simulation of a Real City from Ground to Sky](https://arxiv.org/abs/2612.05086) · 3/5  
An agentic world model that chooses viewpoint and altitude to simulate hypothetical scenarios (floods, traffic, construction) across a real-city 3D reconstruction. Carryover — 3 runs, traction rising (momentum 2.0). Matters if you build simulation-driven planners or need a testbed for geographic reasoning. [GitHub](https://github.com/naver-ai/seoul-world-model-2) · [Project](https://seoul-world-model-2.github.io/)

[Oiltheexemplify/ai-crypto-signals — AI crypto signal bot for Windows](https://github.com/Oiltheexemplify/ai-crypto-signals) · 3/5  
A desktop/Telegram bot that emits real-time BTC/ETH/altcoin entry, take-profit, and stop-loss signals. Matters if you study LLM-assisted trading workflows or need a reference for local-first, auditable agent tooling. (177 ★ observed)

[EmbodiVerse: Benchmarking General Physical Intelligence for Open-World Embodiments](https://arxiv.org/abs/2612.04362) · 4/5  
A 1,000-task, 143-embodiment benchmark for open-world robotic generalization, with a unified evaluation protocol and baseline results. Carryover — 4 runs, traction rising (momentum 2.0). Matters if you evaluate physical-intelligence policies or need a standardized suite beyond single-robot tasks. [GitHub](https://github.com/MirroS-Lab/EmbodiVerse) · [Project](https://embodiverse.github.io)

[Fantastic ML Discoveries and Where to Find Them](https://bair.berkeley.edu/blog/2026/12/05/fantasticml/) · 2/5  
BAIR launches FantasticML, an expert-verified leaderboard for ML research automation, addressing the verification gap that blocks superhuman progress in empirical ML. Matters if you build AI research agents or need trustworthy benchmarks for automated experimentation. [FantasticML](https://fantastic-ml.com)

[Joint statement from Anthropic and OpenAI on recent advances in cryptography](https://www.anthropic.com/news/joint-statement-cryptography) · 1/5  
Frontier labs jointly disclose cryptographic weaknesses found during model testing and endorse rapid migration to post-quantum standards. Lab release. Matters if you manage crypto-dependent infrastructure or track AI-assisted vulnerability discovery.

## Watch-list / Still developing

- [Agentic Geometric Perception](https://arxiv.org/abs/2612.06322) · 3/5 — carryover, 3 runs, low momentum (0.2)
- [LiquidAI/audio-fc (HF Dataset)](https://huggingface.co/datasets/LiquidAI/audio-fc) · 4/5 — carryover, 4 runs, climbing (momentum 0.7)
- [RPGForgeAI/librivox-character-voices (HF Dataset)](https://huggingface.co/datasets/RPGForgeAI/librivox-character-voices) · 2/5 — carryover, 3 runs
- [DiffusionPOND: Scalable and Online Reinforcement Learning for Few-step Diffusion Models](https://arxiv.org/abs/2612.03900) · 3/5 — carryover, 4 runs, rising (momentum 2.1) [GitHub](https://github.com/Tencent-TEXCH/DiffusionPOND)
- [3AGameFactory-Motion: Agentic Rigging and Reliable Complex Motion Generation](https://arxiv.org/abs/2611.30013) — STORY ARC, 12-day streak, +93% traction
- [Mixture-of-Loops Transformer](https://arxiv.org/abs/2611.34923) — STORY ARC, 10-day streak, +76% traction
- [EmbodiVerse: Benchmarking General Physical Intelligence](https://arxiv.org/abs/2612.04362) — STORY ARC, 4-day streak, +67% traction
- [Sage-Interaction, an Omni Interaction Model with Agentic Task Delegation](https://arxiv.org/abs/2612.02084) — STORY ARC, 5-day streak, +65% traction
- [Video Models as Generative Renderers](https://arxiv.org/abs/2612.02428) — STORY ARC, 5-day streak, +65% traction
- [Mistral Crash Dynamics](https://mistral.ai/news/mistral-crash-dynamics/) · 1/5 — lab release, carryover
- [Keyrings and TextOrca watermark](https://mistral.ai/news/keyrings-textorca-watermark/) · 1/5 — lab release, carryover
- [Joint statement on post-quantum cryptography](https://www.anthropic.com/news/joint-statement-post-quantum-cryptography) · 1/5 — lab release, carryover

## Action items

**Read** — [EmbodiVerse paper](https://arxiv.org/abs/2612.04362) and [GitHub](https://github.com/MirroS-Lab/EmbodiVerse): the first large-scale open-world embodiment benchmark; useful for designing evals that go beyond single-robot tasks.

**Try** — [LLM UI Smells gist](https://gist.github.com/birep/bb865b2799d3f86d55fde62d7911afbb): run the checklist against your chat/agent frontend to catch streaming, context, and error-handling regressions.

**Track** — Qwen4-35B-A3B variant proliferation on Hugging Face (Looped, GSQ-RCO, Strata, Uncensored): signals active community optimization of the new MoE; watch for a consolidated best-practice quant or adapter strategy to emerge.

---

Collection was incomplete: lab_blogs.
