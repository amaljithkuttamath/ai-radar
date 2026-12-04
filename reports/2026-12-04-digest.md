<!-- radar:nav -->
`radar`  ·  [← 2026-12-03](2026-12-03-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-04

A wave of new agentic benchmarks and long-horizon world-model evaluations dominates the last 48 hours: six papers introduce testbeds that measure tool use, protein folding, navigation over hours, and city-scale simulation. In parallel, video diffusion distillation advances with AnyFlow 2.0, and an embodied-agent post-training harness (EviPilot) demonstrates evidence-grounded control. Two carryovers — EmbodiVerse and DiffusionPOND — are climbing sharply on traction.

## What changed

**New to radar (553 items)**
- [Agentic Geometric Perception](https://arxiv.org/abs/2612.06322) — agents that dynamically compose perception tools for 3D reconstruction
- [Dream-Folding-Bench](https://arxiv.org/abs/2612.05675) — coding-agent benchmark for all-atom protein structure prediction
- [AnyFlow 2.0](https://arxiv.org/abs/2612.05524) — single-stage video diffusion distillation via distributional trajectory regression
- [WBench-Long](https://arxiv.org/abs/2612.05396) — 840 navigation sessions up to one hour for interactive world models
- [From Visual Questions to Execution](https://arxiv.org/abs/2612.05163) — EviPilot: VLM trained with persistent Python workspace for tool composition

**Climbing (13 items)**
- [EmbodiVerse](https://arxiv.org/abs/2612.04362) — 1,000 tasks across 143 embodiments; traction delta +3.04 (215 HF upvotes, 98 GH stars)
- [nvidia/PhysicalAI-Autonomous-Vehicles](https://huggingface.co/datasets/nvidia/PhysicalAI-Autonomous-Vehicles) — score +1, magnitude +0.03
- [nvidia/USDCraft-Daily-10K](https://huggingface.co/datasets/nvidia/USDCraft-Daily-10K) — score +1, magnitude +1.38
- [Seeing Motion from the Right Perspective](https://arxiv.org/abs/2612.04349) — magnitude +1.44

**Cooled (2 items)**
- [Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B) — score –1
- [nvidia/Nemotron-Labs-Image-30B-A3B](https://huggingface.co/nvidia/Nemotron-Labs-Image-30B-A3B) — score –1

## Main list

### Benchmark

**[Agentic Geometric Perception](https://arxiv.org/abs/2612.06322) · 4/5**  
Researchers introduce a paradigm where agents dynamically compose perception tools, inspect intermediate results, and adapt strategies for 3D structure-from-motion tasks instead of following fixed pipelines. A project page with code is linked.  
Matters if you build vision systems that must handle unexpected inputs or sensor combinations.  
[Project](https://agentic-geometric-perception.github.io/)

**[Dream-Folding-Bench: Can Coding Agents Fold Proteins on Their Own?](https://arxiv.org/abs/2612.05675) · 3/5**  
A new benchmark asks coding agents to predict all-atom protein structures under fixed time budgets across standardized targets, measuring reliability of general-purpose agents on scientific tasks.  
Matters if you evaluate agent capabilities on real-world scientific reasoning or need a reproducible protein-folding testbed.  
[GitHub](https://github.com/google-research/dream-folding-bench)

**[WBench-Long: Benchmarking Interactive World Models from Minute to Hour](https://arxiv.org/abs/2612.05396) · 3/5**  
840 first-person navigation sessions across 120 environments, durations 1–60 minutes, with metrics for pose drift and revisit verification.  
Matters if you train or evaluate world models that must maintain spatial consistency over long horizons.  
[GitHub](https://github.com/meituan-longcat/WBench-Long) · [Project](https://meituan-longcat.github.io/WBench/long/)

**[Seoul World Model 2: Agentic Simulation of a Real City from Ground to Sky](https://arxiv.org/abs/2612.05086) · 3/5**  
An agentic world model that decides viewpoint and altitude for city-scale scenarios (floods, fallen trees) rather than relying on user-specified camera paths.  
Matters if you work on geographic simulation, urban planning tools, or agent-driven camera control.  
[GitHub](https://github.com/naver-ai/seoul-world-model-2) · [Project](https://seoul-world-model-2.github.io/)

**[EmbodiVerse: Benchmarking General Physical Intelligence for Open-World Embodiments](https://arxiv.org/abs/2612.04362) · 4/5**  
Carryover climbing hard: 1,000 tasks spanning 143 embodiments derived from real-world scenarios, now at 215 HF upvotes and 98 GitHub stars (traction delta +3.04).  
Matters if you need a broad, embodiment-agnostic benchmark for physical AI beyond tabletop manipulation.  
[GitHub](https://github.com/MirroS-Lab/EmbodiVerse) · [Project](https://embodiverse.github.io)

**[Toward a Science of RL Dynamics: Introducing Trait Selection Decomposition](https://www.alignmentforum.org/posts/E9autEXtf8kfaGhg8/toward-a-science-of-rl-dynamics-introducing-trait-selection) · 2/5**  
Apollo Research releases a framework decomposing RL dynamics into interpretable traits, with data and code on Hugging Face and GitHub.  
Matters if you study reward-model behavior, policy interpretability, or alignment auditing.  
[ArXiv](https://arxiv.org/abs/2612.04323) · [GitHub](https://github.com/ApolloResearch/rl-dynamics)

### Distillation

**[AnyFlow 2.0: Large-Scale Video Diffusion Distillation with Distributional Trajectory Regression](https://arxiv.org/abs/2612.05524) · 3/5**  
Single-stage distillation framework using distributional trajectory regression to preserve teacher dynamics and diversity in few-step video diffusion models.  
Matters if you deploy video generation at latency-constrained inference or research distillation objectives.  
[Project](https://nvlabs.github.io/AnyFlow/2.0/)

**[DiffusionPOND: Scalable and Online Reinforcement Learning for Few-step Diffusion Models](https://arxiv.org/abs/2612.03900) · 3/5**  
Carryover climbing: RL directly on few-step generators without pretrained teachers or composite objectives; 32 GitHub stars, 64 HF upvotes (traction delta +2.03).  
Matters if you optimize diffusion models for specific rewards while keeping rollout cost low.  
[GitHub](https://github.com/Tencent-TEXCH/DiffusionPOND) · [Project](https://zhenglin-cheng.com/diffusion_pond)

### Agents & embodiment

**[From Visual Questions to Execution: Learning Embodied Agents via Evidence-Grounded Agentic Post-Training](https://arxiv.org/abs/2612.05163) · 3/5**  
EviPilot: a VLM trained through a persistent Python workspace that composes perception tools, computes over outputs, and reuses intermediates; combines cold-start SFT with RL from execution feedback.  
Matters if you build embodied agents that must gather visual evidence before acting.  
[Project](https://xpeng-robotics.github.io/EviPilot)

**[EvEgoIMU: Event-based Egocentric-Inertial 3D Human Motion Capture](https://arxiv.org/abs/2612.06320) · 2/5**  
Fuses event-camera streams with IMU data for robust egocentric motion capture under fast motion, low light, and occlusion.  
Matters if you work on wearable motion capture, AR/VR tracking, or sensor fusion for dynamic scenes.

## Watch-list / Still developing

- [LiquidAI/audio-fc](https://huggingface.co/datasets/LiquidAI/audio-fc) — audio benchmark dataset, carryover (97 likes, 435 downloads)
- [NandhaKishorM/sthiti](https://github.com/NandhaKishorM/sthiti) — continual-learning method beyond fine-tuning, carryover (129 stars)
- [l0K1ngg/how-to-train-your-gpt-zh](https://github.com/l0K1ngg/how-to-train-your-gpt-zh) — Chinese tutorial: tokenizer, attention, training, LoRA/QLoRA/DPO (369 stars)
- [PLAIDEval](https://arxiv.org/abs/2612.06258) — prompt-level instruction-following benchmark with 78 constraint types
- [GlimpseBC](https://arxiv.org/abs/2612.06251) — saccadic visual policies under hard pixel budget
- [Signals, Not Verdicts](https://arxiv.org/abs/2612.06137) — PrismGuard runtime protection for tool-using agents (28 HF upvotes)
- [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) — new MoE model (3,915 HF likes)
- [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) — quantized variant (1,281 likes)
- Lab announcements: [OpenAI alignment measurement](https://openai.com/index/how-we-measure-alignment), [NVIDIA NIM 2× throughput](https://developer.nvidia.com/blog/how-nvidia-nim-tuning-delivers-2x-throughput-for-open-models/), [Google MedGemma 2](https://research.google/blog/introducing-medgemma-2-our-most-capable-open-model-for-health-ai-developers/), [Mistral Crash Dynamics](https://mistral.ai/news/mistral-crash-dynamics/), [Gemini mid-conversation updates](https://blog.google/innovation-and-ai/technology/developers-tools/gemini-api-mid-conversation-updates/), [Apple FastFrames](https://machinelearning.apple.com/research/fastframes-video-generation)

## Action items

**Read** — [Agentic Geometric Perception](https://arxiv.org/abs/2612.06322) and its [project page](https://agentic-geometric-perception.github.io/) for the agentic tool-composition paradigm applied to 3D vision.

**Try** — [Dream-Folding-Bench](https://github.com/google-research/dream-folding-bench) to stress-test a coding agent on protein structure prediction with fixed compute budgets.

**Track** — [EmbodiVerse](https://github.com/MirroS-Lab/EmbodiVerse) as it expands; the 143-embodiment benchmark is becoming the reference for open-world physical intelligence evaluation.

---

Collection was incomplete: lab_blogs.
