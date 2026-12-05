<!-- radar:nav -->
`radar`  ·  [← 2026-12-04](2026-12-04-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-05

The strongest signal today is the EmbodiVerse benchmark, a 1,000-task suite across 143 embodiments for evaluating physical AI in open-world conditions, backed by 215 HF upvotes and 107 GitHub stars. Parallel verification efforts appear in BAIR’s FantasticML platform for expert-validated ML progress and the joint Anthropic–OpenAI disclosure of mathematical weaknesses in deployed cryptography. Agentic tooling also surfaced: OpenAI released mcpfs (MCP filesystem servers), a Blender MCP addon hit 781 stars in one day, and Seoul World Model 2 advances city-scale simulation with agentic viewpoint selection.

## What changed

**New to radar** (41 items):  
- [Oiltheexemplify/ai-crypto-signals](https://github.com/Oiltheexemplify/ai-crypto-signals) — AI crypto signal bot for Windows (180 ★)  
- [okimesem1983/blender-ai-mcp-addon](https://github.com/okimesem1983/blender-ai-mcp-addon) — AI assistant & MCP server for Blender (781 ★)  
- [Fantastic ML Discoveries and Where to Find Them](https://bair.berkeley.edu/blog/2026/12/05/fantasticml/) — BAIR’s expert-verified ML progress platform  
- [BAIR at NeurIPS 2026](https://bair.berkeley.edu/blog/2026/12/04/bair-at-neurips-2026/) — Conference preview with paper listings  
- [Joint statement from Anthropic and OpenAI on recent advances in cryptography](https://www.anthropic.com/news/joint-statement-cryptography) — 268 HN points, 217 comments  
- [OpenAI mcpfs: MCP Filesystem Tools](https://github.com/openai/mcpfs) — 76 HN points, 43 comments  
- [orcarouter/Qwen4-35B-A3B-abliterated-GGUF](https://huggingface.co/orcarouter/Qwen4-35B-A3B-abliterated-GGUF) — 358 HF likes, 188k downloads  
- [black-forest-labs/flung-8b](https://huggingface.co/black-forest-labs/flung-8b) — 180 HF likes, 621 downloads  

**Climbing** (4 items):  
- [phai-lab/ViewNext](https://github.com/phai-lab/ViewNext) — Diffusion-based view synthesis (+1 score, +0.19 mag)  
- [facedev0/cs2-chat-toxicity-5m](https://huggingface.co/datasets/facedev0/cs2-chat-toxicity-5m) — CS2 toxicity dataset (+1 score, +0.11 mag)  
- [Seoul World Model 2](https://arxiv.org/abs/2612.05086) — Agentic city simulation (+2.24 mag)  
- [weavon/weavon](https://github.com/weavon/weavon) — Pandoc replacement in Rust (+0.8 mag)  

**Cooled** (2 items):  
- [nvidia/PhysicalAI-Autonomous-Vehicles](https://huggingface.co/datasets/nvidia/PhysicalAI-Autonomous-Vehicles) — Dataset (−1 score)  
- [Agentic Geometric Perception](https://arxiv.org/abs/2612.06322) — Paper (−1 score, +0.17 mag)

## Main list

### Benchmarks & verification
**[EmbodiVerse: Benchmarking General Physical Intelligence for Open-World Embodiments](https://arxiv.org/abs/2612.04362)** · 4/5  
MirroS Lab released a 1,000-task benchmark spanning 143 embodiments derived from real-world scenarios, with a public GitHub repo and project site. Matters if you evaluate robotic policies or sim-to-real transfer; the scale and embodiment diversity exceed prior benchmarks. [GitHub](https://github.com/MirroS-Lab/EmbodiVerse) · [Project](https://embodiverse.github.io)

**[Fantastic ML Discoveries and Where to Find Them](https://bair.berkeley.edu/blog/2026/12/05/fantasticml/)** · 2/5  
BAIR launched FantasticML, an expert-verified leaderboard and platform for tracking reproducible ML progress, addressing the verification gap that lets LLM claims go unchecked. Matters if you benchmark models or automate AI research; it supplies a trusted signal for paper-with-code validation. [Platform](https://fantastic-ml.com)

**[BAIR at NeurIPS 2026](https://bair.berkeley.edu/blog/2026/12/04/bair-at-neurips-2026/)** · 2/5  
BAIR published its NeurIPS 2026 paper index with categories for interpretability, sparse autoencoders, and probing. Matters if you track conference submissions or need a curated reading list for mechanistic interpretability.

### Agentic systems & tooling
**[Seoul World Model 2: Agentic Simulation of a Real City from Ground to Sky](https://arxiv.org/abs/2612.05086)** · 3/5  
NAVER AI extended its city-scale world model with agentic viewpoint selection—choosing aerial or ground perspectives based on scenario semantics (floods vs. fallen trees). Matters if you build geographic simulators or need dynamic camera control for physical reasoning. [GitHub](https://github.com/naver-ai/seoul-world-model-2) · [Project](https://seoul-world-model-2.github.io/)

**[OpenAI mcpfs: MCP Filesystem Tools](https://github.com/openai/mcpfs)** · 2/5  
OpenAI released MCP filesystem servers (read, write, list, glob) as a reference implementation for the Model Context Protocol. Matters if you integrate local file access into agents or build MCP-compatible tooling; it standardizes sandboxed filesystem ops.

**[okimesem1983/blender-ai-mcp-addon](https://github.com/okimesem1983/blender-ai-mcp-addon)** · 3/5  
A Blender addon exposing an MCP server for visual chat, scene manipulation, and multi-agent workflows, compatible with ChatGPT, Claude, Gemini, Ollama, and OpenCode. Matters if you automate 3D pipelines or want LLMs to drive Blender via structured tool calls; 781 stars in one day signals strong community pull.

**[DiffusionPOND: Scalable and Online Reinforcement Learning for Few-step Diffusion Models](https://arxiv.org/abs/2612.03900)** · 3/5  
Tencent introduced online RL for few-step diffusion generators that removes dependence on pretrained teachers, composite objectives, or reward proxies. Matters if you fine-tune diffusion models for control or generation quality; the method cuts rollout cost and avoids distillation degradation. [GitHub](https://github.com/Tencent-TEXCH/DiffusionPOND) · [Project](https://zhenglin-cheng.com/diffusion_pond)

### Cryptography & security
**[Joint statement from Anthropic and OpenAI on recent advances in cryptography](https://www.anthropic.com/news/joint-statement-cryptography)** · 2/5  
Both labs independently found mathematical weaknesses in widely deployed cryptography during unreleased model testing; the flaws are not in NIST post-quantum standards and pose no immediate public threat. Matters if you maintain crypto libraries or assess model-assisted cryptanalysis risk; the joint disclosure coordinates responsible mitigation.

### Models & data
**[orcarouter/Qwen4-35B-A3B-abliterated-GGUF](https://huggingface.co/orcarouter/Qwen4-35B-A3B-abliterated-GGUF)** · 2/5  
A quantized GGUF release of Qwen4-35B-A3B (MoE) with abliteration, pulling 358 HF likes and 188k downloads in one day. Matters if you serve MoE models locally via llama.cpp; the high download velocity indicates immediate adoption.

**[black-forest-labs/flung-8b](https://huggingface.co/black-forest-labs/flung-8b)** · 2/5  
Black Forest Labs released an 8B “flung” model (tags: language-flow, feature-extraction) with 180 HF likes and 621 downloads. Matters if you evaluate compact text-generation or embedding models; early traction suggests community testing.

**[Sierra completes 3 months of work in 2 days with Codex](https://openai.com/business/customer-stories/sierra-internal-ai-codex)** · 1/5  
OpenAI published a case study where Sierra used Codex to build an internal AI platform for employee productivity. Matters if you evaluate Codex for enterprise code automation; the claim is lab-reported without independent verification.

## Still developing

- **[Agentic Geometric Perception](https://arxiv.org/abs/2612.06322)** · 3/5 — Paper on tool-composing agents for 3D perception; traction cooled (−1 score) but project page active.  
- **[LiquidAI/audio-fc](https://huggingface.co/datasets/LiquidAI/audio-fc)** · 3/5 — Audio benchmark dataset (104 likes, 840 downloads); third day on radar, moderate traction rise.  
- **[RPGForgeAI/librivox-character-voices](https://huggingface.co/datasets/RPGForgeAI/librivox-character-voices)** · 2/5 — CC0/CC-BY character voice dataset (74 likes, 1.4k downloads); second day observed.  
- **[Mistral Keyrings & TextOrca watermark](https://mistral.ai/news/keyrings-textorca-watermark/)** · 1/5 — Diversity-preserving watermark under speculative decoding; third day, lab release.  
- **[NVIDIA NIM Tuning 2× throughput](https://developer.nvidia.com/blog/how-nvidia-nim-tuning-delivers-2x-throughput-for-open-models/)** · 1/5 — Inference optimization post; second day, lab release.  
- **[NVIDIA Tensor Flop Utilization](https://developer.nvidia.com/blog/measure-gpu-compute-efficiency-at-scale-with-nvidia-tensor-flop-utilization/)** · 1/5 — MFU/HFU measurement at scale; second day, lab release.  
- **[Google Commitment Tuning](https://research.google/blog/commitment-tuning-training-reasoning-models-without-annotated-rationales/)** · 1/5 — Reasoning training without rationales; second day, lab release.

**Story arcs** (rising traction ≥3 consecutive runs):  
[3AGameFactory-Motion](https://arxiv.org/abs/2611.30013) (11 runs, +93%), [Mixture-of-Loops Transformer](https://arxiv.org/abs/2611.34923) (9 runs, +75%), [EmbodiVerse](https://arxiv.org/abs/2612.04362) (3 runs, +67%), [Sage-Interaction](https://arxiv.org/abs/2612.02084) (4 runs, +65%), [Video Models as Generative Renderers](https://arxiv.org/abs/2612.02428) (4 runs, +65%), [WeMM-Ecom](https://arxiv.org/abs/2611.30662) (11 runs, +60%), [Improving Video Editing Without Videos](https://arxiv.org/abs/2611.34941) (9 runs, +58%), [PartAgent](https://arxiv.org/abs/2611.32554) (10 runs, +57%), [Embo-Harness](https://arxiv.org/abs/2611.31201) (11 runs, +53%), [DiffusionPOND](https://arxiv.org/abs/2612.03900) (3 runs, +53%).

## Action items

**Read** — [Fantastic ML Discoveries and Where to Find Them](https://bair.berkeley.edu/blog/2026/12/05/fantasticml/): understand the verification gap in ML progress and the platform design for expert-validated leaderboards.  
**Try** — [OpenAI mcpfs](https://github.com/openai/mcpfs): run the reference MCP filesystem servers to add sandboxed file tools to your agent stack.  
**Track** — [EmbodiVerse](https://github.com/MirroS-Lab/EmbodiVerse): monitor the benchmark’s evaluation server and baseline results as labs submit physical-intelligence policies.

---

Collection was incomplete: lab_blogs.
