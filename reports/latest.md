<!-- radar:nav -->
`radar`  ·  [← 2026-12-06](2026-12-06-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-08

The strongest signal today is the EmbodiVerse benchmark (score 4), a 1,000-task suite spanning 143 embodiments for open-world physical intelligence, alongside LiquidAI's audio-fc benchmark (score 4) and Google/Kaggle's new evaluation intensive course. These point to a convergence on rigorous evaluation infrastructure. Meanwhile, NVIDIA released open models for researchers at NeurIPS, and meshmuse debuted an AI assistant for Blender with 396 GitHub stars in its first day.

### What changed

**New to radar**
- [liebridunin1973/meshmuse](https://github.com/liebridunin1973/meshmuse) — AI assistant and MCP bridge for Blender
- [NVlabs/nanolize](https://github.com/NVlabs/nanolize) — Repository reduction preserving selected behaviors
- [EL4CTEO/rust-blender-mcp](https://github.com/EL4CTEO/rust-blender-mcp) — Blender MCP in Rust, 20x faster tool calls
- [superj0107/dsh-pojia](https://github.com/superj0107/dsh-pojia) — DeepSeek Harness integration package
- [Ramakm/agentic-ai-from-scratch](https://github.com/Ramakm/agentic-ai-from-scratch) — Learn agentic AI from scratch

**Climbing**
- [RPGForgeAI/librivox-character-voices](https://huggingface.co/datasets/RPGForgeAI/librivox-character-voices) — Character voice dataset (score +1)
- [PrevisWorld/PrevisWorld](https://huggingface.co/datasets/PrevisWorld/PrevisWorld) — Dataset (score +1)
- [ScienceGradient/shoal](https://github.com/ScienceGradient/shoal) — Universal coding agent sign-in (score +1)
- [HKUDS/Game-Anything](https://github.com/HKUDS/Game-Anything) — Game-playing learning framework (magnitude +0.86)
- [ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF) — Quantized model (magnitude +0.66)

### Main list

1. [Join Google and Kaggle's new AI Evaluation Intensive](https://blog.google/innovation-and-ai/technology/developers-tools/kaggle-ai-evaluation-intensive-course-january-2027/) · 1/5 (lab release)  
   Google and Kaggle launched an AI Evaluation Intensive course starting January 2027. Matters if you need structured training on model evaluation methodologies.

2. [NVIDIA Open Models Invite Researchers to Break Ground Across Fields](https://blogs.nvidia.com/blog/neurips-open-models-research/) · 1/5 (lab release)  
   NVIDIA released open models at NeurIPS for researchers to own and adapt. Matters if you work on domain-specific model adaptation.

3. [American Manufacturing Needs You, NVIDIA's Suppliers Say](https://blogs.nvidia.com/blog/reindustrializing-america-advanced-semiconductors-supply-chains/) · 1/5 (lab release)  
   NVIDIA's suppliers discuss advanced semiconductor supply chains and factory simulation. Matters if you track hardware infrastructure for AI.

4. [liebridunin1973/meshmuse — AI assistant and MCP bridge for Blender](https://github.com/liebridunin1973/meshmuse) · 3/5  
   An AI assistant and MCP bridge for Blender lets users chat with local or cloud models to build objects, materials, and lights. Matters if you integrate LLMs into 3D content pipelines.

5. [HKUDS/Game-Anything — Game-Anything: Play Games. Learn Anything](https://github.com/HKUDS/Game-Anything) · 3/5  
   A framework for agents to play games and learn general skills, now at 2,346 stars. Matters if you research game-based agent training.

6. [EmbodiVerse: Benchmarking General Physical Intelligence for Open-World Embodiments](https://arxiv.org/abs/2612.04362) · 4/5  
   A 1,000-task benchmark across 143 embodiments for open-world physical intelligence, with GitHub repo and project page. Matters if you evaluate robotic or embodied AI systems.

7. [Seoul World Model 2: Agentic Simulation of a Real City from Ground to Sky](https://arxiv.org/abs/2612.05086) · 3/5  
   An agentic world model that simulates scenarios in Seoul from multiple viewpoints, with code and project page. Matters if you build city-scale simulation or agentic video generation.

8. [DiffusionPOND: Scalable and Online Reinforcement Learning for Few-step Diffusion Models](https://arxiv.org/abs/2612.03900) · 3/5  
   A new RL method for few-step diffusion models that eliminates teacher dependencies, with Tencent implementation. Matters if you optimize diffusion model inference speed.

9. [ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF) · 2/5  
   A mixed-precision quantized Qwen4-35B-A3B model (GSQ-RCO) with 491K downloads. Matters if you deploy large MoE models on limited hardware.

10. [Agentic Geometric Perception](https://arxiv.org/abs/2612.06322) · 3/5  
    An agentic approach to 3D structure and motion recovery that dynamically composes tools and adapts strategies. Matters if you work on geometric computer vision with LLM agents.

### Watch-list / Still developing

- [LiquidAI/audio-fc](https://huggingface.co/datasets/LiquidAI/audio-fc) · 4/5 — Audio benchmark dataset with 1,246 downloads
- [sliderforthewin/Looped-Qwen4-35B-A3B](https://huggingface.co/sliderforthewin/Looped-Qwen4-35B-A3B) · 2/5 — Looped transformer variant for Qwen4 MoE
- [RPGForgeAI/librivox-character-voices](https://huggingface.co/datasets/RPGForgeAI/librivox-character-voices) · 3/5 — Character voice dataset, 2,501 downloads
- [3AGameFactory-Motion](https://arxiv.org/abs/2611.30013) — 13-day streak, agentic rigging for 3D assets (+93% traction)
- [Mixture-of-Loops Transformer](https://arxiv.org/abs/2611.34923) — 11-day streak, recurrent depth architecture (+76% traction)
- [Sage-Interaction](https://arxiv.org/abs/2612.02084) — 6-day streak, omni interaction model with task delegation (+67% traction)

### Action items

- **Read** the [EmbodiVerse paper](https://arxiv.org/abs/2612.04362) and [GitHub repo](https://github.com/MirroS-Lab/EmbodiVerse) for the 1,000-task physical intelligence benchmark.
- **Try** the [meshmuse Blender addon](https://github.com/liebridunin1973/meshmuse) for AI-assisted 3D scene building via chat.
- **Track** the [LiquidAI/audio-fc dataset](https://huggingface.co/datasets/LiquidAI/audio-fc) for audio model evaluation benchmarks.

---

Collection was incomplete: hf_papers, lab_blogs.
