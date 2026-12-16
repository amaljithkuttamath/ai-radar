<!-- radar:nav -->
`radar`  ·  [← 2026-12-15](2026-12-15-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-16

Self-evolving agent frameworks and full-duplex interaction benchmarks lead this cycle, with Sage Evolve and AV‑DuplexBench both climbing in traction. New open‑source agent tooling (Opensky, freefall) and DeepSeek’s latest Flash model signal rapid iteration in deployable agents. Frontier labs published hardware standards and secure packaging for agentic artifacts.

## What changed

**New to radar**  
- [microsoft/Dayhoff (HF Dataset)](https://huggingface.co/datasets/microsoft/Dayhoff) · 4/5  
- [Opensky – Open-source alternative to OpenAI Skydive](https://github.com/saadkamal/opensky) · 3/5  
- [Generated-Computers/GCPU — The operating system for AI agents, running entirely inside the GPU](https://github.com/Generated-Computers/GCPU) · 3/5  
- [biglam/historical-newspaper-photographs (HF Dataset)](https://huggingface.co/datasets/biglam/historical-newspaper-photographs) · 3/5  
- [Luban-Agents/Luban — Composable embodied agents with observable closed-loop execution](https://github.com/Luban-Agents/Luban) · 3/5  

**Climbing**  
- [Finding scientific opportunities for artificial intelligence](https://arxiv.org/abs/2612.23625) · 2/5 (score +2)  
- [Sage Evolve: A Self-Evolving Framework Driven by Blackbox Dynamic Observation](https://arxiv.org/abs/2612.24800) · 3/5 (score +1)  
- [AV-DuplexBench: Benchmarking Interaction Dynamics in Full-Duplex Audio-Visual Dialogue](https://arxiv.org/abs/2612.11004) · 3/5 (score +1)  
- [TileStream: A Codec-Guided Omni Model for Offline and Streaming Video Understanding](https://arxiv.org/abs/2612.24502) · 2/5 (score +1)  
- [From States to Transitions: Revisiting Representation Alignment in World-Action Models](https://arxiv.org/abs/2612.24271) · 2/5 (score +1)  

**Cooled**  
- [google/magenta-realtime-3 (HF Model)](https://huggingface.co/google/magenta-realtime-3) · 2/5 (score −1)

## Main list

### Sage Evolve: A Self-Evolving Framework Driven by Blackbox Dynamic Observation · 3/5
[InternLM released Sage Evolve 1.0](https://arxiv.org/abs/2612.24800), an open-source dual-loop framework that pairs model optimization with a dynamic evaluation suite (Sage Atlas) to prevent benchmark saturation and gaming.  
Matters if you build post-training pipelines that need continuous capability observation without leakage.  
[GitHub](https://github.com/InternLM/Sage-Evolve) · [Project page](https://sage-evolve.github.io/)

### CertMem: Towards Reliable Long-Term Memory for LLM Agents via Certain Answers · 2/5
[Researchers introduced CertMem](https://arxiv.org/abs/2612.24625), a memory architecture for LLM agents that preserves conflicting fact versions using certain-answer semantics instead of overwriting, addressing partial-order evidence in long-running interactions.  
Matters if you deploy agents that maintain weeks-long user histories and need auditable conflict resolution.

### From States to Transitions: Revisiting Representation Alignment in World-Action Models · 2/5
[A new method DRAWAM](https://arxiv.org/abs/2612.24271) disentangles physical dynamics from visual appearance in world-action models by aligning policies with dynamic representations rather than static frames, improving robustness to visual distribution shifts in robot manipulation.  
Matters if you adapt video generators for robotic control and need sim-to-real transfer.  
[Project page](https://zhxie0117.github.io/drawam/)

### AV-DuplexBench: Benchmarking Interaction Dynamics in Full-Duplex Audio-Visual Dialogue · 3/5
[SeerRay Lab released AV-DuplexBench](https://arxiv.org/abs/2612.11004), a unified benchmark for full-duplex audio-visual interaction that evaluates both behavioral change and preservation across assistant states and cue modalities.  
Matters if you build real-time multimodal assistants and need standardized evaluation of turn-taking and backchanneling.  
[GitHub](https://github.com/SeerRay-Lab/AV-DuplexBench) · [Project page](https://seerray-lab.github.io/AV-DuplexBench/)

### UniBody: One Decoder Is Enough for Label-Free Acceleration of SAM 3D Body · 2/5
[UniBody accelerates whole-body 3D mesh recovery](https://arxiv.org/abs/2612.24195) by replacing per-person hand-crop branching with a single decoder, enabling multi-person scaling without heuristic merging.  
Matters if you run SAM-based 3D human reconstruction at scale and need throughput gains.  
[GitHub](https://github.com/DaraVaram/UniBody) · [Project page](https://daravaram.github.io/UniBody/)

### Finding scientific opportunities for artificial intelligence · 2/5
[The AI Science Navigator analyzed 24,349 research questions](https://arxiv.org/abs/2612.23625) across 24 fields and found 47.2% of AI-ready problems with limited prior progress show substantial advancement when all scientific methods are considered.  
Matters if you map research landscapes or allocate compute to high-impact scientific AI applications.  
[GitHub](https://github.com/Jeryi-Sun/ai-science-navigator) · [Project page](https://aisciencenavigator.top/)

### Advancing the Model Hardware Standard with Arm · 1/5
[Anthropic announced a partnership with Arm and HHMI Janelia](https://www.anthropic.com/news/model-hardware-standard-arm) to expand the Model Hardware Standard, broadening the range of physical devices AI agents can operate.  
Matters if you integrate agents with robotics or IoT hardware and need a vendor-neutral control interface.  
Lab release

### The judgement bubble · 1/5
[OpenAI published an essay](https://openai.com/index/the-judgement-bubble) arguing that the cost of taking advice preserves space for human judgement even with superintelligent AI systems.  
Matters if you design human-AI delegation workflows and need framing for oversight economics.  
Lab release

### AI use is accelerating. So is the gap between companies. · 1/5
[OpenAI reported enterprise AI use more than doubled in 2026](https://openai.com/index/enterprise-ai-in-2027) with agents spreading across industries, outlining frontier-firm practices for agentic enterprises in 2027.  
Matters if you plan organizational AI adoption and want benchmarks for agent deployment maturity.  
Lab release

### Making Agentic Artifact Distribution More Secure with Verifiable, OCI-Packaged Skills · 1/5
[NVIDIA detailed a verifiable, OCI-packaged skill distribution model](https://developer.nvidia.com/blog/making-agentic-artifact-distribution-more-secure-with-verifiable-oci-packaged-skills/) for coding agents, enabling secure installation of executable plugins with supply-chain attestation.  
Matters if you manage agent plugin ecosystems and need signed, sandboxed skill deployment.  
Lab release

## Still developing

- [RSI-Exam/RSI-Exam-1.0 (HF Dataset)](https://huggingface.co/datasets/RSI-Exam/RSI-Exam-1.0) · 3/5 — carryover (3 runs, traction Δ +0.18)  
- [Keyrings and TextOrca: a diversity-preserving, distortion-free watermark](https://mistral.ai/news/keyrings-textorca-watermark/) · 1/5 — seen 14 days, lab release  
- [Introducing Mistral Crash Dynamics](https://mistral.ai/news/mistral-crash-dynamics/) · 1/5 — seen 13 days, lab release  
- [FEATURED (Meta Muse Spark)](https://ai.meta.com/blog/introducing-muse-spark-meta-model-api/) · 1/5 — seen 35 days, lab release  
- [How Meta's AI Models Are Powering the First Wave of Genesis Mission Projects](https://ai.meta.com/blog/genesis-mission-lawrence-berkeley-national-laboratory-segment-anything-dino/) · 1/5 — seen 35 days, lab release  

**Story arcs** (rising traction ≥3 consecutive runs)  
- [Sage-Interaction, an Omni Interaction Model with Agentic Task Delegation](https://arxiv.org/abs/2612.02084) — 13 runs, +69% mag  
- [Video Models as Generative Renderers: Foundations, Interfaces, Systems, and Beyond](https://arxiv.org/abs/2612.02428) — 13 runs, +68.6% mag  
- [Seoul World Model 2: Agentic Simulation of a Real City from Ground to Sky](https://arxiv.org/abs/2612.05086) — 11 runs, +67.3% mag  
- [EmbodiVerse: Benchmarking General Physical Intelligence for Open-World Embodiments](https://arxiv.org/abs/2612.04362) — 12 runs, +65.3% mag  
- [DiffusionPOND: Scalable and Online Reinforcement Learning for Few-step Diffusion Models](https://arxiv.org/abs/2612.03900) — 12 runs, +57.5% mag  

## Action items

- **Try** [Sage Evolve](https://github.com/InternLM/Sage-Evolve) — run the dual-loop self-evolution framework on a post-training task to test dynamic evaluation against benchmark saturation.  
- **Read** [AV-DuplexBench](https://arxiv.org/abs/2612.11004) — the first unified benchmark for full-duplex audio-visual dialogue; essential if you ship real-time multimodal assistants.  
- **Track** [deepseek-ai/DeepSeek-V4.1-Flash-1214](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214) — 3,189 HF likes, 44.5k downloads observed; the Flash variant is beating Sonnet 5.5 and GPT-6 Astra on coding benchmarks per Requesty’s evaluation.

---

Collection was incomplete: lab_blogs.
