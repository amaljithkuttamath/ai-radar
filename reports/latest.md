<!-- radar:nav -->
`radar`  ·  [← 2026-12-16](2026-12-16-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-19

Three new benchmarks — AutoCV-Bench, WorldAtlas, and PEAR-Go — arrived together with open repositories and human-expert baselines, signaling a push to evaluate frontier models as autonomous engineers rather than predictors. At the same time, ESPA and chonk.cpp demonstrate trillion-parameter inference on consumer hardware, and Anthropic’s Rattle language offers an agent-native programming surface.

## What changed

**New to radar**
- [AutoCV-Bench: Can Frontier Models Autonomously Solve Computer Vision Problems?](https://arxiv.org/abs/2612.29408)
- [WorldAtlas: A Unified Large-Scale Benchmark for World Generation toward World Intelligence](https://arxiv.org/abs/2612.29238)
- [PEAR-Go: Learning to Use Robots Efficiently](https://arxiv.org/abs/2612.29072)
- [ESPA: An Efficient and Secure Personal Assistant Powered by Trillion-Parameter Models on Consumer Devices](https://arxiv.org/abs/2612.29160)
- [Recurva: Explicit Recursive Self-Improvement via Nested Loops](https://arxiv.org/abs/2612.29132)

**Climbing**
- [nanafy/memhole — 99.1% LongMemEval recall](https://github.com/nanafy/memhole)
- [AV-DuplexBench: Benchmarking Interaction Dynamics in Full-Duplex Audio-Visual Dialogue](https://arxiv.org/abs/2612.11004)
- [baselabs/nibbling-environments (HF Dataset)](https://huggingface.co/datasets/baselabs/nibbling-environments)
- [ernie-research/Unlimited-SVG-Bench (HF Dataset)](https://huggingface.co/datasets/ernie-research/Unlimited-SVG-Bench)

## Main list

[AutoCV-Bench: Can Frontier Models Autonomously Solve Computer Vision Problems?](https://arxiv.org/abs/2612.29408) · 4/5  
MBZUAI researchers introduced AutoCV-Bench, a suite of 46 application-level computer vision problems with human expert references and compute budgets, to evaluate whether frontier models can act as autonomous CV engineers. Matters if you build vision systems and want a benchmark for end-to-end agentic development. [GitHub](https://github.com/mbzuai-oryx/autocv-bench) · [Project](https://mbzuai-oryx.github.io/autocv-bench/)

[WorldAtlas: A Unified Large-Scale Benchmark for World Generation toward World Intelligence](https://arxiv.org/abs/2612.29238) · 4/5  
OpenEnvision released WorldAtlas, a unified benchmark with 5,000 core world specifications and 4,961 evaluator-side tests across video synthesis, 3D/4D generation, and interactive world models. Matters if you work on world models or need consistent evaluation across generation paradigms. [GitHub](https://github.com/OpenEnvision/WorldAtlas) · [Project](https://openenvision.org/WorldAtlas)

[PEAR-Go: Learning to Use Robots Efficiently](https://arxiv.org/abs/2612.29072) · 4/5  
Researchers proposed PEAR-Go, a post-training method using atomic-task training and process rewards to cut robot-use agent training costs while improving capabilities. Matters if you train robot-control agents and need sample-efficient reinforcement learning. [GitHub](https://github.com/czg1225/PEAR-Go) · [Project](https://czg1225.github.io/PEAR-Go-Project-Page/)

[ESPA: An Efficient and Secure Personal Assistant Powered by Trillion-Parameter Models on Consumer Devices](https://arxiv.org/abs/2612.29160) · 3/5  
PKU researchers presented ESPA, a system that runs trillion-parameter models on consumer laptops and phones by chunking tokens and distributing weights across the full memory hierarchy. Matters if you deploy large models locally and need privacy-preserving inference without cloud calls. [GitHub](https://github.com/DAGroup-PKU/ESPA) · [Project](https://dagroup-pku.github.io/ESPAxLUMI.github.io/)

[Recurva: Explicit Recursive Self-Improvement via Nested Loops](https://arxiv.org/abs/2612.29132) · 3/5  
LARK AI Lab introduced Recurva, an infrastructure for designing and auditing recursive self-improvement algorithms with nested loops that separate task gains from improvement-mechanism gains. Matters if you research self-improving AI systems and need reproducible experimental infrastructure. [GitHub](https://github.com/LARK-AI-Lab/Recurva)

[Agentic Behavioral Perception with SubtleLens: Evolving Harnesses for Nonverbal Shifts in Dyadic Interaction](https://arxiv.org/abs/2612.29005) · 3/5  
Researchers built DyadKit and SubtleLens to frame behavioral perception as active investigation over full dyadic video streams, moving beyond fixed-label clip classification. Matters if you build multimodal agents that must interpret subtle human nonverbal cues in conversation. [GitHub](https://github.com/CoderChen01/agentic-behavioral-perception) · [Project](https://junjie-chen.info/agentic-behavioral-perception/)

[Show HN: 107.9 tok/s on one RTX 3090 with Mistral 5 Nano (95B)](https://github.com/V3sr/chonk.cpp) · 3/5  
A Hacker News submission demonstrated 107.9 tokens/second on a single RTX 3090 running Mistral 5 Nano (95B) via chonk.cpp, a quantized inference engine. Matters if you serve large models on consumer GPUs and need high-throughput local inference. [Discussion](https://news.ycombinator.com/item?id=50956530)

[Anthropic's Rattle Language](https://github.com/anthropics/rattle) · 3/5  
Anthropic open-sourced Rattle, a programming language for AI agents, attracting 740 HN points and 410 comments for its design around tool use and agent control flow. Matters if you build agent frameworks and want a language tailored for LLM-driven control. [Discussion](https://news.ycombinator.com/item?id=50953345)

[Open-sourcing replications of 12 system card alignment evaluations](https://www.alignmentforum.org/posts/rhvmBRHcZNvhxgSQh/open-sourcing-replications-of-12-system-card-alignment) · 2/5  
The Anthropic Fellows Program released open replications of 12 system-card alignment evaluations with an interactive website and GitHub repository. Matters if you run safety evals and need reproducible, open benchmarks for alignment testing. [GitHub](https://github.com/safety-research/open_prosaic_evals) · [Website](https://safety-research-public.github.io/frontier-eval-replications-blog/)

[Self-Sparsifying Representations in Joint-Embedding Predictive Architectures](https://arxiv.org/abs/2612.29447) · 2/5  
Researchers introduced S²-JEPA, a self-sparsifying JEPA that paces sparsification from loss curvature and corrects optimization strength from code density without labels. Matters if you train joint-embedding models and want sparse representations without manual scheduling.

## Still developing

[AV-DuplexBench: Benchmarking Interaction Dynamics in Full-Duplex Audio-Visual Dialogue](https://arxiv.org/abs/2612.11004) · 4/5 — observed 4 days, climbing (traction Δ +1.52), 16 GH stars, 41 HF upvotes. [GitHub](https://github.com/SeerRay-Lab/AV-DuplexBench) · [Project](https://seerray-lab.github.io/AV-DuplexBench/)

[baselabs/nibbling-environments (HF Dataset)](https://huggingface.co/datasets/baselabs/nibbling-environments) · 2/5 — observed 4 days, climbing (traction Δ +1.19), 109 HF likes, 1,502 downloads.

[walidboulanouar/freefall — Voice + screen agent for macOS](https://github.com/walidboulanouar/freefall) · 3/5 — observed 5 days, 32,846 GH stars (observed), momentum +2.0.

[dmoliveira/scikit-learn-in-rust](https://github.com/dmoliveira/scikit-learn-in-rust) · 3/5 — observed 5 days, 106 GH stars, momentum +0.09.

Story arcs (9–11 day streaks): [LoopMax](https://arxiv.org/abs/2612.11533), [Seoul Drive Model](https://arxiv.org/abs/2612.11222), [google/medgemma-2-E4B-it](https://huggingface.co/google/medgemma-2-E4B-it), [harness-hub/UltraTerminal](https://huggingface.co/datasets/harness-hub/UltraTerminal), [ArnieRamesh/CounterStrike-Dataset](https://huggingface.co/datasets/ArnieRamesh/CounterStrike-Dataset), [LumineResearch/Lumine2-data](https://huggingface.co/datasets/LumineResearch/Lumine2-data), [commoncrawl/atlantic-cc-v1.0](https://huggingface.co/datasets/commoncrawl/atlantic-cc-v1.0), [RPGForgeAI/librivox-character-voices](https://huggingface.co/datasets/RPGForgeAI/librivox-character-voices), [liumindmind/Fable-Kawaii-3D-ThreeJS](https://huggingface.co/datasets/liumindmind/Fable-Kawaii-3D-ThreeJS), [51bodila/all-uncensored-ai](https://github.com/51bodila/all-uncensored-ai).

## Action items

- **Read:** [AutoCV-Bench paper](https://arxiv.org/abs/2612.29408) and [GitHub](https://github.com/mbzuai-oryx/autocv-bench) for a new agentic CV benchmark with 46 real problems and compute budgets.  
- **Try:** [chonk.cpp](https://github.com/V3sr/chonk.cpp) to reproduce 107.9 tok/s on an RTX 3090 with Mistral 5 Nano (95B) via quantized inference.  
- **Track:** [AV-DuplexBench](https://arxiv.org/abs/2612.11004) — climbing benchmark for full-duplex audio-visual dialogue with rising traction (Δ+1.52 over 4 days).