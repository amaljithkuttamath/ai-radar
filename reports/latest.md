<!-- radar:nav -->
`radar`  ·  [← 2026-12-06](2026-12-06-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-08

The strongest signal today is **LoopMax**, a speculative-decoding method tailored for looped transformers that claims to recover the latency penalty of recurrent depth; it arrives with a public repo and 63 HF upvotes. A cluster of new benchmarks and agent frameworks also appeared: WorldGround3D (any-prompt 3D grounding), Seoul Drive Model (city-scale traffic simulation coupled to video generation), DejaVuBench (ultra-long-horizon agent memory), and Luban (composable embodied agents with closed-loop execution). Several frontier labs posted announcements — NVIDIA on scaling coding agents with Amazon Ergo, Perplexity Computer on local accelerated hardware, and Google on a Kaggle AI evaluation intensive — but these carry only lab-release signals without independent artifacts.

## What changed

**New to radar** (509 items; top movers):  
- [LoopMax: Aggressive Speculative Decoding for Looped Transformers](https://arxiv.org/abs/2612.11533) · 4/5  
- [d3xvn/pawn — 0.94M-parameter chess transformer, 74.6% on DeepMind puzzles](https://github.com/d3xvn/pawn) · 4/5  
- [WorldGround3D: Any-Prompt Monocular 3D Grounding in the Wild](https://arxiv.org/abs/2612.11709) · 3/5  
- [Seoul Drive Model: Turning Real-World Streets into Programmable Driving Worlds](https://arxiv.org/abs/2612.11222) · 3/5  
- [Luban-Agents/Luban — Composable embodied agents with observable closed-loop execution](https://github.com/Luban-Agents/Luban) · 3/5  

**Climbing** (3 items):  
- [keirioriawy1989/freelane — Free AI API: 13 top models behind one OpenAI-compatible endpoint](https://github.com/keirioriawy1989/freelane) · 3/5 (Δ+1)  
- [felipebossolani/roadmap-engenharia-ia — IA engineering roadmap in Portuguese](https://github.com/felipebossolani/roadmap-engenharia-ia) · 3/5 (Δ+1)  
- [CohereLabs/cohere-transcribe-2.0 (HF Model)](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) · 2/5 (magnitude Δ+0.56)  

**Cooled** (1 item):  
- [google/medgemma-2-26B-A4B-it (HF Model)](https://huggingface.co/google/medgemma-2-26B-A4B-it) · 2/5 (Δ−1)

## Main list

### LoopMax: Aggressive Speculative Decoding for Looped Transformers · 4/5
Haiquan Lu et al. introduced LoopMax, a speculative-decoding scheme that aligns draft predictions with the recurrent depth of looped transformers to avoid the prefix-shrinkage problem of standard speculative decoding. The method targets models that reuse a shared Transformer block across depths — a architecture family gaining traction for parameter efficiency.  
**Matters if** you serve or research recurrent-depth LLMs and need lower latency without model surgery.  
[GitHub](https://github.com/haiquanlu/LoopMax) · [Project page](https://haiquanlu.github.io/LoopMax/)

### WorldGround3D: Any-Prompt Monocular 3D Grounding in the Wild · 3/5
PolyU VCLab released a system that grounds 3D objects from free-form natural language prompts — descriptions by appearance, spatial relations, or intent — rather than fixed category names or boxes. A GitHub repo and project page are available.  
**Matters if** you build robotics or AR pipelines that need open-vocabulary 3D localization from messy human instructions.  
[GitHub](https://github.com/PolyU-VCLab/WorldGround3D) · [Project page](https://polyu-vclab.github.io/WorldGround3D-page/)

### Seoul Drive Model: Turning Real-World Streets into Programmable Driving Worlds · 3/5
NAVER AI couples a city-scale traffic simulation (lane-level maps, signal data, loop detectors) with video generation to produce a driving world model that captures both street appearance and traffic dynamics. 104 HF upvotes observed.  
**Matters if** you work on autonomous-driving simulation, world models, or need controllable traffic scenarios for training/eval.  
[GitHub](https://github.com/naver-ai/seoul-drive-model) · [Project page](https://seoul-drive-model.github.io/)

### Scale Coding Agents with Amazon Ergo on NVIDIA Vera Rubin and NVIDIA Blackwell · 1/5 (lab release)
NVIDIA’s technical blog describes running long-horizon coding agents (multi-file edits, doc lookup, test loops) on Vera Rubin and Blackwell GPUs using Amazon Ergo. No public artifact linked.  
**Matters if** you plan GPU-cluster deployments for agentic coding workloads and want vendor-validated reference architectures.  
[NVIDIA Blog](https://developer.nvidia.com/blog/scale-coding-agents-with-amazon-ergo-on-nvidia-vera-rubin-and-nvidia-blackwell/)

### Perplexity Computer Runs on NVIDIA Accelerated Computing, Speeding Productivity at NVIDIA · 1/5 (lab release)
Perplexity’s local agent platform (Nemotron models, NVIDIA accelerated compute) is deployed internally at NVIDIA for knowledge retrieval, ops automation, and strategy work. No public artifact.  
**Matters if** you evaluate on-prem agent platforms that blend local LLMs with enterprise knowledge bases.  
[NVIDIA Blog](https://blogs.nvidia.com/blog/perplexity-computer-accelerated-computing-productivity/)

### Join Google and Kaggle’s new AI Evaluation Intensive · 1/5 (lab release)
Google announces a January 2027 intensive course on AI evaluation via Kaggle. Registration link only; no materials released yet.  
**Matters if** you want structured training on eval methodologies for production LLM systems.  
[Google AI Blog](https://blog.google/innovation-and-ai/technology/developers-tools/kaggle-ai-evaluation-intensive-course-january-2027/)

### WorldRender: A Multi-Modal and Multi-Fidelity Dataset for Proxy-Conditioned World Modeling · 2/5
Tencent ARC contributes a dataset pairing agent-built coarse proxies (varying fidelity/modality) with video diffusion renderers, targeting long-term consistency in interactive world models. 3 HF upvotes.  
**Matters if** you train or benchmark hybrid 3D/video world models and need diverse proxy-conditioned trajectories with loop closures.  
[GitHub](https://github.com/TencentARC/WorldRender) · [Project page](https://luocfprime.github.io/WorldRender/)

### BadGNN: Multi-Class, Adaptive, and Learnable Graph Backdoor Attack · 2/5
A unified backdoor attack on GNNs that adapts triggers to structural context, claiming stronger multi-target and defense-aware performance. Code artifact linked.  
**Matters if** you secure graph-based systems (fraud detection, recommendation) and need red-teaming tools that reflect adaptive threat models.  
[arXiv](https://arxiv.org/abs/2612.11681)

### Towards a new topological stopping criterion for Neural Networks using Ricci Flow: The Gap Rule · 2/5
Proposes early stopping based on stabilization of the Ricci Correlation (Pearson correlation between metric and Ricci curvature tensors of feature manifolds), moving beyond loss-based criteria. Artifact linked.  
**Matters if** you seek theoretically grounded, architecture-agnostic stopping rules for long training runs.  
[arXiv](https://arxiv.org/abs/2612.11657)

### SpaVLA: From Explicit 3D Spatial Understanding to Robotic Manipulation · 2/5
A spatially enhanced VLA model that injects manipulation-relevant 3D geometry (via a new 565K trajectory-aligned QA dataset) into action generation. Artifact linked.  
**Matters if** you build vision-language-action policies and need stronger geometric grounding for precise manipulation.  
[arXiv](https://arxiv.org/abs/2612.11628)

## Still developing

- [LiquidAI/audio-fc (HF Dataset)](https://huggingface.co/datasets/LiquidAI/audio-fc) · 4/5 — observed 6 consecutive days, magnitude Δ+98.1%; benchmark dataset for audio evaluation (190 likes, 1.5K downloads).  
- [ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF (HF Model)](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF) · 2/5 — 3 days on radar, momentum 0.79; quantized MoE variant (1.0M downloads observed).  
- [sliderforthewin/Looped-Qwen4-35B-A3B (HF Model)](https://huggingface.co/sliderforthewin/Looped-Qwen4-35B-A3B) · 2/5 — 3 days on radar, momentum 0.25; looped-transformer MoE for Apple Silicon (326 likes).  
- [keirioriawy1989/freelane](https://github.com/keirioriawy1989/freelane) · 3/5 — climbing (Δ+1); unified OpenAI-compatible endpoint for 13 models.  
- [CohereLabs/cohere-transcribe-2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) · 2/5 — climbing (magnitude Δ+0.56); Apache 2.0 speech-to-text models.

## Action items

1. **Try** LoopMax’s [GitHub repo](https://github.com/haiquanlu/LoopMax) on a looped-transformer checkpoint (e.g., the Looped-Qwen4 model above) to measure speculative-decoding speedup on your serving stack.  
2. **Read** the [WorldGround3D paper](https://arxiv.org/abs/2612.11709) and [demo page](https://polyu-vclab.github.io/WorldGround3D-page/) if your pipeline needs open-vocabulary 3D grounding — the any-prompt capability closes a practical gap in current detectors.  
3. **Track** the [LiquidAI/audio-fc dataset](https://huggingface.co/datasets/LiquidAI/audio-fc) — it has risen steadily for six days (190 likes, 1.5K downloads) and may become a standard audio eval benchmark; incorporate it into your next model-audit cycle.

---

Collection was incomplete: lab_blogs.
