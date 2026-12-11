<!-- radar:nav -->
`radar`  ·  [← 2026-12-10](2026-12-10-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-11

Three frontier labs shipped benchmark and tooling updates: Apple released ASTRA-bench, a 2,413-scenario agent benchmark grounded in longitudinal personal context; Amazon found ~40% of AutomationBench's 600 public tasks have verifier or instruction defects; NVIDIA published MockOptix to let AI coding agents refactor OptiX applications without GPU hardware. Meanwhile, Qwen-SVG hit the Hacker News front page (675 points) and a wave of new agent infrastructure papers appeared — PicoVMs for deterministic VM snapshots, PyRUA-Coder's code-based robot actions, and C³-Edit's systematic image-editing benchmark.

## What changed

**New to radar** (top 5 of 553): [d3xvn/pawn](https://github.com/d3xvn/pawn) — 0.94M-parameter chess transformer, 74.6% on DeepMind puzzles without search · [Qwen-SVG](https://github.com/QwenLM/Qwen-SVG) · [51bodila/all-uncensored-ai](https://github.com/51bodila/all-uncensored-ai) — one-command local uncensored model installer for Ollama · [AmphionLive/EmiliaDuplex](https://huggingface.co/datasets/AmphionLive/EmiliaDuplex) (HF Dataset) · [liebridunin1973/meshmuse](https://github.com/liebridunin1973/meshmuse) — Blender AI assistant with MCP bridge

**Climbing**: [mirabase/mirabase](https://github.com/mirabase/mirabase) — agentic Dropbox for shared file/memory context (score 3→4, mag +0.11)

**Cooled**: [google/medgemma-2-E4B-it](https://huggingface.co/google/medgemma-2-E4B-it) (HF Model) (score 3→2, mag +0.08)

## Main list

### Benchmark & evaluation

**[Shoring up the AutomationBench benchmark](https://www.amazon.science/blog/shoring-up-the-automationbench-benchmark) · 1/5**  
Amazon Science published an audit showing roughly 40% of AutomationBench's 600 public tasks contain verifier or instruction defects requiring modification.  
Matters if you rely on AutomationBench for agent evaluation — the defect rate undermines reported scores.  
*Lab release; observed 2026-12-10*

**[ASTRA-bench: Evaluating Tool-Use Agent Reasoning and Action Planning with Personal User Context](https://machinelearning.apple.com/research/astra-bench) · 1/5**  
Apple introduced a 2,413-scenario benchmark that unifies time-evolving personal context, an interactive toolbox, and multi-step reasoning across four longitudinal personas.  
Matters if you build personal assistants or evaluate agent planning — it adds context continuity missing from single-turn benchmarks.  
*Lab release; observed 2026-12-10*

**[C³-Edit: Rethinking Complex Instruction-Guided Image Editing across Scenes, Constraints, and Compositions](https://arxiv.org/abs/2612.16893) · 2/5**  
VisionXLab released C³-Edit Bench, 1,300 tasks across four difficulty tiers evaluating scene complexity, fine-grained constraints, and operation compositions with atomic checklist verification.  
Matters if you develop or test instruction-based image editors — it systematizes what "complex editing" means.  
[GitHub](https://github.com/VisionXLab/C3-Edit) · observed 2026-12-10

**[Current Data and Evaluation Practice Fail to Show Whether Content-Based Detection of LLM-Era Bots Works](https://arxiv.org/abs/2612.16595) · 2/5**  
Study demonstrates that AI detectors reliable on long text collapse on short social-media posts, and that multimodal bot detectors lack validated evaluation protocols.  
Matters if you operate content-moderation pipelines — short-form detection remains an open problem.  
Observed 2026-12-10

### Agents & robotics

**[Develop NVIDIA OptiX Applications Faster with MockOptix](https://developer.nvidia.com/blog/develop-nvidia-optix-applications-faster-with-mockoptix/) · 1/5**  
NVIDIA released MockOptix, a CPU-only shim that lets AI coding agents refactor OptiX ray-tracing code without GPU hardware.  
Matters if you integrate AI coding agents into graphics/rendering workflows — removes the GPU dependency for development loops.  
*Lab release; observed 2026-12-10*

**[PyRUA-Coder 1.0: Towards a Real-Time Open-World Robot-Use Agent](https://arxiv.org/abs/2612.17172) · 2/5**  
Proposes Residual Contextual Reasoning (RCR) using code-based action representations instead of end-effector poses, arguing executable code inherently captures spatial-temporal logic and reduces explicit chain-of-thought needs.  
Matters if you build robot agents — code-as-action is a compelling alternative to low-level control tokens.  
Observed 2026-12-10 · 16 HF upvotes

**[PicoVMs: Agent Environments as Deterministic State Machines](https://arxiv.org/abs/2612.16603) · 2/5**  
Introduces picoVMs: lightweight VMs co-designed with a deviceless hypercall interface, deterministic snapshot/branching, and single-kernel VMM for reproducible, branchable agent sandboxes.  
Matters if you run untrusted agent code — deterministic snapshots enable replay debugging and safe rollback.  
Observed 2026-12-10

### Generative models & multimodal

**[Qwen-SVG](https://github.com/QwenLM/Qwen-SVG) · 3/5**  
Qwen team released an SVG generation model; hit 675 points / 94 comments on Hacker News.  
Matters if you need programmatic vector graphics — early community traction suggests usable output quality.  
[HN discussion](https://news.ycombinator.com/item?id=50837516) · observed 2026-12-10

**[Training-Free Agent-Object Interaction Video Generation via Target Grounding and Frequency-Selective Guidance](https://arxiv.org/abs/2612.16660) · 2/5**  
Training-free I2V method grounds a specific target instance from a single image and applies frequency-selective guidance to complete manipulation trajectories without fine-tuning.  
Matters if you generate robot manipulation videos from static images — avoids dataset curation and fine-tuning costs.  
Observed 2026-12-10

**[GeoFocus: Reallocating Visual Tokens to Where MLLMs Look for Training-Free Ultra-High-Resolution Remote Sensing VQA](https://arxiv.org/abs/2612.16608) · 2/5**  
Shows raw attention peaks on evidence for only 1.6% of questions vs 55.5% for relative attention; reallocates tokens to attended regions for training-free UHR remote-sensing VQA.  
Matters if you process gigapixel imagery with token-budgeted MLLMs — attention-guided token allocation recovers fine detail.  
Observed 2026-12-10

## Watch-list / Still developing

**Carryovers (rising traction)**: [ACERobotics/Kairos-Data](https://huggingface.co/datasets/ACERobotics/Kairos-Data) (HF Dataset, 176 likes, 901 downloads, +0.13 traction) · [avbiswas/gta-6-driving-84K](https://huggingface.co/datasets/avbiswas/gta-6-driving-84K) (HF Dataset, 307 likes, 1,751 downloads, +0.09) · [Nanbeige/Nanbeige4.3-3B](https://huggingface.co/Nanbeige/Nanbeige4.3-3B) (HF Model, 650 likes, 2,847 downloads, momentum 0.25)

**Tracked items (multi-day)**: [ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF) (6 days, 1,450 likes, 2.2M downloads, momentum 1.04) · [Anthropic/OpenAI joint cryptography statement](https://www.anthropic.com/news/joint-statement-cryptography) (7 days) · [Mistral Keyrings/TextOrca watermark](https://mistral.ai/news/keyrings-textorca-watermark/) (9 days) · [Mistral Crash Dynamics](https://mistral.ai/news/mistral-crash-dynamics/) (8 days) · [Meta Muse Spark API](https://ai.meta.com/blog/introducing-muse-spark-meta-model-api/) (30 days) · [Meta Genesis Mission](https://ai.meta.com/blog/genesis-mission-lawrence-berkeley-national-laboratory-segment-anything-dino/) (30 days) · [NVIDIA Omniverse frontier agents](https://blogs.nvidia.com/blog/developers-simulation-frontier-ai-agents/) (42 days)

**New this window (score ≥2, not in main list)**: [Unlocking Compositional Visual Generation via RL](https://arxiv.org/abs/2612.16496) · [HeCo: Fast-Slow Hebbian Co-Processors](https://arxiv.org/abs/2612.16354) · [Into the Continuum: Semi-Continuous Diffusion LLMs](https://arxiv.org/abs/2612.16310) · [BAE: MT Evaluation Beyond Semantic Adequacy](https://arxiv.org/abs/2612.15964) · [RobotArena∞ 360](https://arxiv.org/abs/2612.15479) · [Zero-Shot Temporal Action Detection Benchmark](https://arxiv.org/abs/2612.15254) · [Artex: AI Autonomous Penetration Testing](https://github.com/BaaRai/ARTEX) (64 HN pts) · [51bodila/all-uncensored-ai](https://github.com/51bodila/all-uncensored-ai) (1,780 ★) · [Steelman-Labs/dexter](https://github.com/Steelman-Labs/dexter) (56 ★, VLA for computer use)

## Action items

**Read** — [ASTRA-bench](https://machinelearning.apple.com/research/astra-bench): the only agent benchmark with longitudinal personal context; study its event-driven scenario generation if you evaluate planning over time.  
**Try** — [MockOptix](https://developer.nvidia.com/blog/develop-nvidia-optix-applications-faster-with-mockoptix/): drop-in CPU shim for OptiX; lets your coding agent iterate on ray-tracing kernels without GPU cycles.  
**Track** — [PicoVMs](https://arxiv.org/abs/2612.16603): deterministic VM snapshots for agent sandboxes; if the artifact releases, it could replace heavyweight containers for reproducible tool-use environments.

---

Collection was incomplete: lab_blogs.
