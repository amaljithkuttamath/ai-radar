<!-- radar:nav -->
`radar`  ·  [← 2026-12-11](2026-12-11-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-12

OpenAI’s GPT-6.3 Astra launch dominates discussion with two Hacker News threads exceeding 1,400 combined points, while NVIDIA, Google, and DeepMind each published frontier-lab updates on retail assistants, eye-screening deployment, and grid optimization. A batch of 10 new arXiv papers arrives together, covering metric geometry estimation, streaming 3D Gaussian splatting, document forgery twins, historical document restoration, SystemVerilog testbench checking, forecast auditing, Chinese medical benchmarks, and recursive self-improvement regressions.

## What changed

**New to radar**  
- [MANMAY01-bug/local-llm-chat-ui](https://github.com/MANMAY01-bug/local-llm-chat-ui) — Portable Windows exe for chatting with local GGUF models  
- [ThinkOffApp/tensorfold-iphone](https://github.com/ThinkOffApp/tensorfold-iphone) — Offline voice and text chat running Qwen4-35B-A3B on an 8 GB iPhone  
- [gogoymh/ontology-anything](https://github.com/gogoymh/ontology-anything) — Turn any data into a verified, schema-grounded ontology with provenance  
- [AxiomicLabs/DCLM-X (HF Dataset)](https://huggingface.co/datasets/AxiomicLabs/DCLM-X)  
- [DicSeek/gemlatch](https://github.com/DicSeek/gemlatch) — Turn Gemini Web into a local Coding Agent or subagent for Claude Code  

**Climbing**  
- [Steelman-Labs/dexter](https://github.com/Steelman-Labs/dexter) — Dexter-1 visual-language-action model for computer use (score +1, mag +0.36)  
- [uni-medical/Sage-Med-Harness](https://github.com/uni-medical/Sage-Med-Harness) — Open component ecosystem for medical AI agents (score +1, mag +0.02)  
- [51bodila/all-uncensored-ai](https://github.com/51bodila/all-uncensored-ai) — Uncensored AI installer for Ollama (mag +0.53)  

**Cooled**  
- [Into the Continuum: Efficient Semi-Continuous Diffusion LLMs](https://arxiv.org/abs/2612.16310) (mag −2.08)  
- [Qwen/Qwen4-35B-A3B-FP8](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8) (score −1, mag +0.04)  
- [google/medgemma-2-26B-A4B-it](https://huggingface.co/google/medgemma-2-26B-A4B-it) (score −1, mag +0.05)  
- [PyRUA-Coder 1.0](https://arxiv.org/abs/2612.17172) (score −1, mag −2.83)  
- [C³-Edit](https://arxiv.org/abs/2612.16893) (score −1, mag −0.69)  

## Main list

### [Serve More Shoppers at Once: Scale Your Retail AI Assistant with NVIDIA Nemotron](https://developer.nvidia.com/blog/serve-more-shoppers-at-once-scale-your-retail-ai-assistant-with-nvidia-nemotron/) · 1/5  
NVIDIA published a technical guide for scaling retail AI assistants using Nemotron models, targeting third-party agent traffic. Matters if you serve LLM-based shopping assistants and need throughput optimization. Lab release.

### [GPT-6.3 Astra](https://openai.com/index/introducing-gpt-6-3-astra/) · 2/5  
OpenAI announced GPT-6.3 Astra; the Hacker News thread drew 1,205 points and 686 comments. Matters if you track frontier model releases and community reception signals.

### [GPT-6.3 Astra is 1 point behind Claude Fable 5.2 at ~4x lower cost per task](https://artificialanalysis.ai/articles/gpt-6-3-astra-new-number-two-intelligence) · 2/5  
Artificial Analysis benchmarks Astra one point below Claude Fable 5.2 at roughly one-quarter the cost per task. Matters if you evaluate cost-performance tradeoffs for production LLM routing.

### [Ambitious mechanistic estimation](https://www.alignmentforum.org/posts/eG9usfcFGtC8okkrS/ambitious-mechanistic-estimation) · 2/5  
ARC published a detailed framework for indefinitely scalable alignment via mechanistic estimation of model intentions. Matters if you follow alignment research and want a concrete, artifact-backed roadmap.

### [MAGE: Metric Agentic Geometry Estimation using Accidental Rulers](https://arxiv.org/abs/2612.17342) · 2/5  
A method that unlocks in-the-wild metric scale estimation by detecting “accidental rulers” of known size in images, avoiding synthetic data reliance. Matters if you build 3D vision pipelines needing absolute scale without controlled sensors.

### [Feed-Forward Long Sequence Streaming 3D Gaussian Splatting with Token Memory Retrieval](https://arxiv.org/abs/2612.17335) · 2/5  
ReMemSplat introduces token-memory retrieval to streaming 3D Gaussian splatting, reducing redundant Gaussians and misalignment in long sequences. Matters if you work on real-time 3D reconstruction from video streams.

### [DocTwin: A Paired, Factorized Dataset for Generative Document Forgery Detection](https://arxiv.org/abs/2612.17277) · 2/5  
A 43k-sample paired dataset where forgeries differ from genuine documents only by targeted edits, spanning receipts, invoices, forms, and technical docs. Matters if you develop document forensics or need evaluation benchmarks for generative forgery detection.

### [RealHDR: AIGC-Synthesized Realistic Degradations and Radical-Aware DiTs for Color Historical Document Restoration](https://arxiv.org/abs/2612.17201) · 2/5  
Uses AIGC to synthesize realistic color degradations for historical documents and a radical-aware DiT for Chinese character fidelity. Matters if you restore archival materials or need synthetic degradation pipelines.

### [From Coverage to Checking: A Post-Training Recipe for SystemVerilog Testbench Stimulus and Checking](https://arxiv.org/abs/2612.17179) · 2/5  
A post-training approach that generates both stimulus and functional checking code for SystemVerilog, using faulty design variants to train checking capability. Matters if you apply LLMs to hardware verification and need automated assertion generation.

### [An Audit Framework for Forecast Influence, Latent Localization, and Channel Coupling in Multivariate Forecasting](https://arxiv.org/abs/2612.17169) · 2/5  
Post-hoc diagnostics separating forecast influence, latent localization, and channel coupling with matched statistical tests. Matters if you audit or deploy multivariate forecasting systems and need interpretability tooling.

## Still developing

**Carryovers (rising traction)**  
- [51bodila/all-uncensored-ai](https://github.com/51bodila/all-uncensored-ai) — 5,133 ★, traction +0.53 (2 runs)  
- [hfdataset:cfahlgren1/oneshot-3d-bench](https://huggingface.co/datasets/cfahlgren1/oneshot-3d-bench) — 258 likes, 2,553 downloads, traction +0.07 (2 runs)  
- [EL4CTEO/rust-blender-mcp](https://github.com/EL4CTEO/rust-blender-mcp) — 1,338 ★, traction +0.05 (2 runs)  
- [hfdataset:r3nzsec/air-ds-2026-001-artex-mizan-chain](https://huggingface.co/datasets/r3nzsec/air-ds-2026-001-artex-mizan-chain) — 348 likes, 4,895 downloads, traction +1.05 (5 runs)  
- [Nanbeige/Nanbeige4.3-3B](https://huggingface.co/Nanbeige/Nanbeige4.3-3B) — 1,118 likes, 5,992 downloads, traction +0.63 (3 runs)  
- [ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF) — 1,789 likes, 2.79M downloads, traction +1.19 (7 runs)  

**Story arcs (≥3 consecutive runs, rising traction)**  
- [Sage-Interaction](https://arxiv.org/abs/2612.02084) — 9 runs, +68.3% mag  
- [Video Models as Generative Renderers](https://arxiv.org/abs/2612.02428) — 9 runs, +67.5% mag  
- [Seoul World Model 2](https://arxiv.org/abs/2612.05086) — 7 runs, +65.9% mag  
- [EmbodiVerse](https://arxiv.org/abs/2612.04362) — 8 runs, +63.7% mag  
- [DiffusionPOND](https://arxiv.org/abs/2612.03900) — 8 runs, +55.9% mag  
- [Beers](https://arxiv.org/abs/2612.03216) — 8 runs, +52.1% mag  
- [LoopMax](https://arxiv.org/abs/2612.11533) — 4 runs, +49.8% mag  
- [Seoul Drive Model](https://arxiv.org/abs/2612.11222) — 4 runs, +46.3% mag  
- [Seeing Motion from the Right Perspective](https://arxiv.org/abs/2612.04349) — 8 runs, +42.8% mag  
- [google/cellgemma-e4b](https://huggingface.co/google/cellgemma-e4b) — 9 runs, +27.6% mag  

## Action items

- **Read** the [MAGE paper](https://arxiv.org/abs/2612.17342) for a practical metric-scale estimation technique that works on arbitrary in-the-wild images without synthetic training data.  
- **Try** the [DocTwin dataset](https://arxiv.org/abs/2612.17277) (32k train / 3.7k val / 7.6k test) to benchmark document forgery detectors on paired, factorized edits.  
- **Track** the [GPT-6.3 Astra cost-performance discussion](https://artificialanalysis.ai/articles/gpt-6-3-astra-new-number-two-intelligence) and [OpenAI’s announcement](https://openai.com/index/introducing-gpt-6-3-astra/) for API pricing and availability signals that affect production routing decisions.

---

Collection was incomplete: lab_blogs.
