<!-- radar:nav -->
`radar`  ·  [← 2026-12-02](2026-12-02-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-03

The strongest signal today is a cluster of new benchmarks and methods for physical and multimodal intelligence: EmbodiVerse introduces a 1,000-task, 143-embodiment benchmark for open-world robotics; DiffusionPOND demonstrates online RL for few-step diffusion without teacher models; and Beers unlocks pixel-space generation inside a pretrained VLM. Frontier labs also shipped updates: OpenAI highlighted Momentic’s agentic testing workflow, Mistral released a watermark+detection system under speculative decoding, and NVIDIA documented Nemotron post-training for scientific domains.

## What changed

**New to radar** (534 items):  
- [EmbodiVerse: Benchmarking General Physical Intelligence for Open-World Embodiments](https://arxiv.org/abs/2612.04362) — large-scale benchmark across 143 embodiments with real-to-sim pipeline  
- [DiffusionPOND: Scalable and Online Reinforcement Learning for Few-step Diffusion Models](https://arxiv.org/abs/2612.03900) — teacher-free online RL for few-step generators via distribution matching  
- [Beers: Unlocking Pixel-Space Generation in Pretrained Vision-Language Model](https://arxiv.org/abs/2612.03216) — end-to-end UMM preserving native VLM encoder/backbone for generation and editing  
- [Momentic builds software tests that adapt as products change](https://openai.com/business/customer-stories/momentic) — OpenAI case study on agentic testing with GPT-6.2 Sol/Luna  
- [Keyrings and TextOrca: a diversity-preserving, distortion-free watermark and a stronger detector](https://mistral.ai/news/keyrings-textorca-watermark/) — Mistral’s speculative-decoding watermark release  

**Climbing** (3 items):  
- [LumineResearch/Lumine2-data (HF Dataset)](https://huggingface.co/datasets/LumineResearch/Lumine2-data) — traction rising (mag +1.2)  
- [poseljacob/tweet-human-vs-ai-v5 (HF Dataset)](https://huggingface.co/datasets/poseljacob/tweet-human-vs-ai-v5) — traction rising (mag +0.37)  
- [Video Models as Generative Renderers: Foundations, Interfaces, Systems, and Beyond](https://arxiv.org/abs/2612.02428) — traction rising (mag +2.8)  

**Cooled** (14 items):  
- [nvidia/PhysicalAI-Human-1M-100K (HF Dataset)](https://huggingface.co/datasets/nvidia/PhysicalAI-Human-1M-100K) — traction falling (mag –0.72)  
- [SniffQA: Smelling and Reasoning about Hidden Sources in Odor Mixtures](https://arxiv.org/abs/2612.02438) — traction falling (mag –1.61)  
- [nvidia/USDCraft-10K (HF Dataset)](https://huggingface.co/datasets/nvidia/USDCraft-10K) — score –1, traction falling  
- [nvidia/PhysicalAI-Autonomous-Vehicles (HF Dataset)](https://huggingface.co/datasets/nvidia/PhysicalAI-Autonomous-Vehicles) — score –1, traction falling  
- [Freehand: The Bitter Lesson Comes to Agent Harnesses](https://arxiv.org/abs/2612.02442) — score –1, traction falling (mag –3.3)  

## Main list

### Benchmark
**[EmbodiVerse: Benchmarking General Physical Intelligence for Open-World Embodiments](https://arxiv.org/abs/2612.04362) · 4/5**  
MirroS-Lab released a 1,000-task benchmark spanning 143 embodiments built through a real-to-sim pipeline, including disruption scenarios for adaptation testing. Matters if you evaluate robot policies beyond narrow platforms. [GitHub](https://github.com/MirroS-Lab/EmbodiVerse) · [Project](https://embodiverse.github.io)

**[Rehearse Before You Act: Closed-Loop Scene Reconstruction for Robotic Manipulation](https://arxiv.org/abs/2612.04330) · 2/5**  
StageCraft introduces a training-free agentic framework that reconstructs articulated 3D scenes from RGB-D and rehearses motions in a resettable sandbox before robot execution. Matters if you build manipulation systems that need verifiable geometric reasoning.

**[StratEdit: Curing Overthinking via 0.3% Weight Edits Without RL](https://arxiv.org/abs/2612.04220) · 2/5**  
A static weight-editing method extracts length-coupled Fisher directions from easy-stratified rollouts to suppress overthinking in long-CoT models, with zero inference overhead. Matters if you serve reasoning models and need latency control without RL.

**[Variable-size Discovery and Representation of Atomic Propositions](https://arxiv.org/abs/2612.04123) · 2/5**  
Atomic Proposition Embeddings (APE) use a slot mechanism over an encoder to dynamically encode sentences as variable-size bags of proposition vectors, trained on a decomposed WikiSplit. Matters if you work on semantic representation or retrieval beyond fixed-size embeddings.

**[LiquidAI/audio-fc (HF Dataset)](https://huggingface.co/datasets/LiquidAI/audio-fc) · 2/5**  
Official benchmark dataset for audio classification with eval YAML, CC-BY-4.0, ~1K–10K samples in Parquet. Matters if you need a standardized audio classification eval.

**[Delete the Paper, Beat the Authors: Introducing FrontierCS 2](http://bair.berkeley.edu/blog/2026/12/02/fcs2/) · 2/5**  
Berkeley AI Research deleted key contributions from 48 published CS repos and tasked frontier agents to restore them; best agent succeeded on 28. Matters if you track agentic code generation capability. [Paper](https://arxiv.org/abs/2610.29932) · [Leaderboard](https://frontier-cs.org/#leaderboard) · [Code](https://github.com/FrontierCS/FrontierCS-2)

### Agents
**[Momentic builds software tests that adapt as products change](https://openai.com/business/customer-stories/momentic) · 1/5**  
OpenAI case study: Momentic uses GPT-6.2 Sol and Luna to run agentic test workflows, bug bashes, and failure diagnosis. Matters if you explore agentic QA in production.

**[Post-Training NVIDIA Nemotron to Increase Accuracy in Your Scientific Domain](https://developer.nvidia.com/blog/post-training-nvidia-nemotron-to-increase-accuracy-in-your-scientific-domain/) · 1/5**  
NVIDIA documents post-training Nemotron for scientific agentic workflows where researchers delegate complex hypotheses to autonomous agents. Matters if you adapt foundation models for domain-specific agent loops.

**[Sage-Interaction, an Omni Interaction Model with Agentic Task Delegation](https://arxiv.org/abs/2612.02084) · 3/5**  
InternLM’s Sage-Interaction combines full-duplex communication with asynchronous background task delegation via a role-playing multi-agent training framework. Matters if you build real-time assistants that offload long-horizon tasks. [GitHub](https://github.com/InternLM/Sage-Interaction) · [Project](https://internlm.github.io/Sage-Interaction/)

**[Locally Correct, Globally Wrong: The Defects Humans Had to Catch in an Agent-Built System](https://arxiv.org/abs/2612.04234) · 2/5**  
Study of 95 defects across 57 agent commits in a deployed system; many involve inconsistent sources of truth and incomplete change propagation, most missed by automated tests. Matters if you rely on coding agents and need better defect detection.

### Beers
**[Beers: Unlocking Pixel-Space Generation in Pretrained Vision-Language Model](https://arxiv.org/abs/2612.03216) · 4/5**  
Ernie Research’s Beers preserves a pretrained VLM’s native encoder and language backbone for unified understanding, generation, and editing without separate diffusion backbones or VAEs. Matters if you want native VLM generation without auxiliary decoders. [GitHub](https://github.com/ernie-research/Beers) · [Project](https://ernie-research.github.io/Beers/)

**[WAMderer: Spatially Grounded World-Action Model for Coherent Traversals](https://arxiv.org/abs/2612.04359) · 3/5**  
KAIST CVLab introduces image-aligned camera-ray tokens and shared spatiotemporal positional encoding to jointly generate camera trajectories and video, with an auxiliary depth branch. Matters if you need coherent 3D-consistent video generation from sparse views. [GitHub](https://github.com/cvlab-kaist/WAMderer) · [Project](https://cvlab-kaist.github.io/WAMderer/)

### Other
**[DiffusionPOND: Scalable and Online Reinforcement Learning for Few-step Diffusion Models](https://arxiv.org/abs/2612.03900) · 4/5**  
Tencent TEXCH proposes online RL for few-step generators using only distribution matching over policy rollouts with black-box rewards, eliminating teacher models and proxy objectives. Matters if you fine-tune diffusion for downstream rewards efficiently. [GitHub](https://github.com/Tencent-TEXCH/DiffusionPOND) · [Project](https://zhenglin-cheng.com/diffusion_pond)

**[Keyrings and TextOrca: a diversity-preserving, distortion-free watermark and a stronger detector](https://mistral.ai/news/keyrings-textorca-watermark/) · 1/5**  
Mistral releases a watermark+detection system served under speculative decoding, preserving output diversity. Matters if you deploy LLMs and need provenance without quality loss.

**[Seeing Motion from the Right Perspective: Improving MLLMs with Question-Aligned Relative Trajectories for 4D Understanding](https://arxiv.org/abs/2612.04349) · 3/5**  
Quartet4D constructs question-aligned relative trajectories for MLLMs, showing world-coordinate trajectories give limited gains while perspective-aligned motion substantially improves 4D QA. Matters if you build video-language models for spatial reasoning. [GitHub](https://github.com/cvlab-kaist/Quartet4D) · [Project](https://cvlab-kaist.github.io/Quartet4D/)

**[JeVLM: System 1.5 Made Easy for VLMs](https://arxiv.org/abs/2612.04177) · 3/5**  
JeVLM interleaves a frozen VLM’s fast “Pilot” decisions with slower “Reasoner” passes to create a System 1.5 reasoner without extra training. Matters if you need efficient VLM reasoning with adaptive compute. [GitHub](https://github.com/SuhZhang/JeVLM) · [Project](https://suhzhang.github.io/JeVLM/)

**[Recurloop Transformer: Superposition Across Depth and Tokens](https://arxiv.org/abs/2612.03907) · 2/5**  
Unifies vertical depth loops (shared layers per token) and horizontal cross-token loops (state passing) into a single recurrent architecture to compound efficiency gains at fixed parameter count. Matters if you explore parameter-efficient scaling beyond standard depth/width.

## Still developing

- [Sage-Interaction](https://arxiv.org/abs/2612.02084) — carryover (2 runs, traction Δ +2.5), 106 GH stars, 57 HF upvotes  
- [Accurate scientific data curation and citation verification with Google Antigravity](https://deepmind.google/blog/scientific-data-curation-citation-verification-with-google-antigravity/) — carryover (2 runs), DeepMind release  
- [Delete the Paper, Beat the Authors: Introducing FrontierCS 2](http://bair.berkeley.edu/blog/2026/12/02/fcs2/) — carryover (2 runs)  
- [LumineResearch/Lumine2-data (HF Dataset)](https://huggingface.co/datasets/LumineResearch/Lumine2-data) — carryover (2 runs, momentum +1.2), 77 likes, 7,829 downloads  
- [ScienceGradient/shoal](https://github.com/ScienceGradient/shoal) — carryover (2 runs), 64 GH stars  
- [NVIDIA’s Justin Boitano: Building the Technology Foundation for Safe, Secure Agents](https://blogs.nvidia.com/blog/gtc-washington-dc-justin-boitano-agents-security/) — carryover (2 runs), NVIDIA release  
- [CellGemma: Predicting cell responses to help accelerate cancer research](https://deepmind.google/blog/cellgemma-predicting-cell-responses-to-help-accelerate-cancer-research/) — carryover (2 runs), DeepMind release  
- [Amazon Ergo 1.1T-A55B: new US Open Weights Leader](https://latent.space/p/ainews-amazon-ergo-1-1t-a55b-new-us-open-weights-leader-beating-thinky/) — carryover (2 runs)  

## Watch-list

- [NandhaKishorM/sthiti](https://github.com/NandhaKishorM/sthiti) — new, 108 GH stars, continuous learning method with change verification  
- [LumineResearch/Lumine2 (HF Model)](https://huggingface.co/LumineResearch/Lumine2) — new, 231 likes, 1,208 downloads, game-agent multimodal model  
- [alesha-pro/Looped-Qwen3.8-Flash-Next (HF Model)](https://huggingface.co/alesha-pro/Looped-Qwen3.8-Flash-Next) — new, 199 likes, recurrent-depth Looped Transformer  
- [Anatomy of an AI Kill Chain](https://ai-killchain.airwars.org) — HN 283 pts, interactive threat-model visualization  
- [Post Quantum WireGuard, WireGuard v2, ongoing AI discoveries](https://lists.zx2c4.com/pipermail/wireguard/2026-December/009817.html) — HN 874 pts, crypto+AI mailing list discussion  

## Action items

**Read:** [EmbodiVerse paper](https://arxiv.org/abs/2612.04362) — the first large-scale open-world embodiment benchmark; useful for designing robot evaluation that goes beyond tabletop tasks.

**Try:** [DiffusionPOND GitHub](https://github.com/Tencent-TEXCH/DiffusionPOND) — teacher-free online RL for few-step diffusion; test on your own reward functions if you distill or fine-tune diffusion models.

**Track:** [Beers GitHub](https://github.com/ernie-research/Beers) — native VLM pixel-space generation without auxiliary decoders; watch for release of training code and model weights to unify understanding/generation in one backbone.

---

Collection was incomplete: lab_blogs.
