<!-- radar:nav -->
`radar`  ·  [← 2026-11-30](2026-11-30-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-02

The strongest signal today is the emergence of agent harnesses that strip away hard-coded presets: Microsoft’s Freehand argues that frontier models no longer need prompts, tool suites, or timeout rules baked in, while Berkeley’s FrontierCS 2 shows agents can now recover deleted key contributions from 28 of 48 CS papers. Meanwhile, NVIDIA and Google DeepMind released open infrastructure for physical AI sensing and scientific literature verification respectively, and InternLM’s Sage-Interaction demonstrates full-duplex communication with asynchronous task delegation.

## What changed

**New to radar (103 items)**
- [Sage-Interaction, an Omni Interaction Model with Agentic Task Delegation](https://arxiv.org/abs/2612.02084) · 4/5
- [gaia-benchmark/GAIA (HF Dataset)](https://huggingface.co/datasets/gaia-benchmark/GAIA) · 4/5
- [Freehand: The Bitter Lesson Comes to Agent Harnesses](https://arxiv.org/abs/2612.02442) · 3/5
- [EvalOpt: Evolving Evaluators for Open-Ended Tasks with Human Feedback](https://arxiv.org/abs/2612.02431) · 3/5
- [Video Models as Generative Renderers: Foundations, Interfaces, Systems, and Beyond](https://arxiv.org/abs/2612.02428) · 3/5

**Climbing (2 items)**
- [liumindmind/Fable-Kawaii-3D-ThreeJS (HF Dataset)](https://huggingface.co/datasets/liumindmind/Fable-Kawaii-3D-ThreeJS) · 3/5 — traction rising for 4 days
- [facedev0/cs2-chat-toxicity-5m (HF Dataset)](https://huggingface.co/datasets/facedev0/cs2-chat-toxicity-5m) · 3/5 — traction rising for 4 days

## Main list

### Agents

**[Sage-Interaction, an Omni Interaction Model with Agentic Task Delegation](https://arxiv.org/abs/2612.02084) · 4/5**  
InternLM released an omni interaction model that combines full-duplex communication with agentic task delegation through asynchronous background execution, trained via a role-playing multi-agent system on real-world scenarios. Matters if you build real-time assistants that must handle long-running tasks while staying responsive. [GitHub](https://github.com/InternLM/Sage-Interaction) · [Project](https://internlm.github.io/Sage-Interaction/)

**[Freehand: The Bitter Lesson Comes to Agent Harnesses](https://arxiv.org/abs/2612.02442) · 3/5**  
Microsoft introduced a general-purpose agent harness that removes preset prompts, tool suites, timeout rules, and memory compaction decisions, letting frontier models decide how to approach each task. Matters if you develop agent frameworks and want to avoid hard-coded harness constraints that become a cage for capable models. [GitHub](https://github.com/microsoft/FreeHand) · [Project](https://microsoft.github.io/FreeHand/)

**[Delete the Paper, Beat the Authors: Introducing FrontierCS 2](http://bair.berkeley.edu/blog/2026/12/02/fcs2/) · 2/5**  
Berkeley AI Research benchmarked frontier agents on 48 published CS papers with key contributions deleted; the best agent recovered 28 of them, with the top three within a point of each other. Matters if you evaluate coding agents on real software engineering tasks rather than synthetic benchmarks. [Paper](https://arxiv.org/abs/2610.29932) · [Leaderboard](https://frontier-cs.org/#leaderboard) · [Code](https://github.com/FrontierCS/FrontierCS-2)

**[Scaling Data Processing for Agentic Workloads with NVIDIA Reference Architecture](https://developer.nvidia.com/blog/scaling-data-processing-for-agentic-workloads-with-nvidia-reference-architecture/) · 1/5**  
NVIDIA published a reference architecture for scaling data processing pipelines that feed proprietary enterprise knowledge to agentic workloads. Matters if you design infrastructure for agents that need secure, governed access to distributed company data. (lab release)

**[NVIDIA’s Justin Boitano: Building the Technology Foundation for Safe, Secure Agents](https://blogs.nvidia.com/blog/gtc-washington-dc-justin-boitano-agents-security/) · 1/5**  
NVIDIA’s VP of Enterprise outlined infrastructure controls built specifically for agents, emphasizing that trust requires agent-native security primitives. Matters if you deploy agents in regulated environments and need hardware-rooted trust boundaries. (lab release)

### Infrastructure & Hardware

**[Accurate scientific data curation and citation verification with Google Antigravity](https://deepmind.google/blog/scientific-data-curation-citation-verification-with-google-antigravity/) · 2/5**  
Google DeepMind launched Antigravity, a system that turns scientific papers into curated datasets and verified manuscripts with citation checking. Matters if you work with scientific literature pipelines or need automated fact-checking for research workflows. (lab release)

**[NVIDIA Advances Wireless Networks as Platforms for Physical AI](https://blogs.nvidia.com/blog/wireless-networks-physical-ai/) · 2/5**  
NVIDIA open-sourced Aerial Sense, extracting object detection, tracking, and localization from 5G/6G signals without dedicated radar hardware, including software, developer tools, and datasets. Matters if you build physical AI systems that can leverage existing wireless infrastructure for sensing. (lab release)

### Cost & Efficiency

**[Claude 5-minute prompt cache vs GPT 30-minute cache: the cost of pauses](https://www.requesty.ai/blog/claude-5-minute-prompt-cache) · 2/5**  
Requesty analyzed the cost difference between Claude’s 5-minute and GPT’s 30-minute prompt caches, showing how pause duration materially affects API spend for intermittent workloads. Matters if you optimize LLM API costs for applications with bursty or conversational traffic patterns. [HN discussion](https://news.ycombinator.com/item?id=50717029) (383 points)

### Research & Models

**[Mixture-of-Loops Transformer](https://arxiv.org/abs/2611.34923) · 3/5**  
HUST-VL introduced MoLT with Mixture-of-Loops Attention (MoLA) that uses KV as memory for seamless loop transitions, improving the expressivity-efficiency frontier of looped Transformers. Matters if you research efficient long-context architectures or need reusable layer designs for recurrent depth. [GitHub](https://github.com/hustvl/MoLT) (carryover, traction Δ +2.98, 6-day streak)

**[Code-driven AI illustrations are more useful than images from image models](https://simonwillison.net/2026/Nov/28/code-driven-ai-illustrations/) · 2/5**  
Simon Willison demonstrated that code-driven illustrations (SVG, Canvas, procedural generation) outperform raster image model outputs for technical communication, editing, and version control. Matters if you generate diagrams, charts, or visual explanations programmatically and need editable, resolution-independent assets. [HN discussion](https://news.ycombinator.com/item?id=50724017) (161 points)

**[poseljacob/Inkling-2-Mini-tweet-v5 (HF Model)](https://huggingface.co/poseljacob/Inkling-2-Mini-tweet-v5) · 2/5**  
Jacob Posey released a LoRA fine-tune of Inkling-2-Mini for Twitter AI detection using DeBERTa-v3, observed at 214 HF likes. Matters if you need lightweight social media content classification for platform moderation or analytics.

**[ScienceGradient/shoal — Shoal on your computer](https://github.com/ScienceGradient/shoal) · 2/5**  
ScienceGradient launched Shoal, a local sign-in layer that lets any coding agent work on their platform with one authentication. Matters if you manage multiple coding agents and want unified, portable credentials across tools. (55 ★ observed)

## Still developing

- [facedev0/cs2-chat-toxicity-5m (HF Dataset)](https://huggingface.co/datasets/facedev0/cs2-chat-toxicity-5m) · 3/5 — 124 likes, 199 downloads, climbing 4 days
- [liumindmind/Fable-Kawaii-3D-ThreeJS (HF Dataset)](https://huggingface.co/datasets/liumindmind/Fable-Kawaii-3D-ThreeJS) · 3/5 — 132 likes, 2.6k downloads, climbing 4 days
- [Sage-Med: Scaling Medical Multimodal Intelligence](https://arxiv.org/abs/2611.34575) · 3/5 — 91 HF upvotes, 39 ★, traction Δ +1.92 (7-day streak)
- [Red2076-arch/waifu2x-image-upscaler-windows](https://github.com/Red2076-arch/waifu2x-image-upscaler-windows) · 3/5 — 1.65k ★, Vulkan/ncnn upscaler for Windows
- [ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF (HF Model)](https://huggingface.co/ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF) · 2/5 — 552 likes, 202k downloads, mixed-precision GGUF

**Story arcs (rising traction ≥3 consecutive runs)**  
3AGameFactory-Motion (8 runs, +92%), Mixture-of-Loops Transformer (6 runs, +74%), Jeveration (13 runs, +65%), WeMM-Ecom (8 runs, +60%), Improving Video Editing Without Videos (6 runs, +58%), PartAgent (7 runs, +56%), Embo-Harness (8 runs, +53%), Embodied AI Mirror Test (7 runs, +46%), Motion Mamba 2.0 (8 runs, +45%), ThinkMorph-SSL (7 runs, +44%).

## Action items

- **Read** the [FrontierCS 2 paper](https://arxiv.org/abs/2610.29932) and [leaderboard](https://frontier-cs.org/#leaderboard) — the first agent coding benchmark where frontier models recover real deleted contributions from published CS papers.
- **Try** [Freehand](https://github.com/microsoft/FreeHand) — a harness that removes preset prompts, tool suites, and memory rules, letting the model decide its own approach; useful for testing whether your agent workflows over-constrain capable models.
- **Track** [Mixture-of-Loops Transformer](https://github.com/hustvl/MoLT) — its KV-as-memory loop mechanism shows strong traction (6-day streak, +2.98 traction Δ) and may influence efficient long-context architecture choices.

---

Collection was incomplete: arxiv, lab_blogs.
