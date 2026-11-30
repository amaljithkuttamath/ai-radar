<!-- radar:nav -->
`radar`  ·  [← 2026-11-29](2026-11-29-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-11-30

Three frontier labs shipped agentic announcements today: OpenAI detailed Netomi’s enterprise agent studio, NVIDIA posted a Nemotron 3.5 Super VL post-training guide for computer-use agents, and Google profiled its Antigravity coding agent. At the same time, two high-signal community projects hit the front page — an LLM initialized from Gemini 4 weights expressed as code, and a clean-room Rust kernel driver for Nvidia GPUs — signaling momentum in open model initialization and open GPU software stacks.

## What changed

**New to radar (5 shown of 59)**
- [nvidia/PhysicalAI-Autonomous-Vehicles (HF Dataset)](https://huggingface.co/datasets/nvidia/PhysicalAI-Autonomous-Vehicles) · 4/5
- [I built an LLM where Gemini 4 wrote the initial weights as code](https://weights-as-code.pages.dev/) · 3/5
- [Nvdriver is a clean-room, open-source Rust Linux kernel driver for Nvidia GPUs](https://github.com/QuixiAI/nvdriver) · 3/5
- [mays69426/oobabooga-webui](https://github.com/mays69426/oobabooga-webui) · 3/5
- [Lego-X/UXInteract (HF Dataset)](https://huggingface.co/datasets/Lego-X/UXInteract) · 3/5

**Climbing (7)**
- [yurun-chen/EgoUseBench (HF Dataset)](https://huggingface.co/datasets/yurun-chen/EgoUseBench) · 4/5 (+1)
- [datapointai/multilingual-tts-ad-human-preferences-270k (HF Dataset)](https://huggingface.co/datasets/datapointai/multilingual-tts-ad-human-preferences-270k) · 3/5 (+1)
- [ccore/CCORE-Web-Designs (HF Dataset)](https://huggingface.co/datasets/ccore/CCORE-Web-Designs) · 3/5 (+1)
- [axelered/papyrus](https://github.com/axelered/papyrus) · 3/5 (+1)
- [OneBoxCream/DyLoMo-DiT](https://github.com/OneBoxCream/DyLoMo-DiT) · 3/5 (+1)
- [facedev0/cs2-chat-toxicity-5m (HF Dataset)](https://huggingface.co/datasets/facedev0/cs2-chat-toxicity-5m) · 2/5 (+1)
- [liumindmind/Fable-Kawaii-3D-ThreeJS (HF Dataset)](https://huggingface.co/datasets/liumindmind/Fable-Kawaii-3D-ThreeJS) · 2/5 (+1)

## Main list

### Agentic announcements from frontier labs
[Netomi unlocks the agentic web for the enterprise](https://openai.com/business/customer-stories/netomi-2026) · 1/5  
OpenAI published a customer story describing Netomi’s Agentic Digital Experience Studio, which uses OpenAI models to reshape a brand’s digital surface per visitor. Matters if you build or evaluate enterprise agent platforms. (OpenAI Blog)

[Post-Train NVIDIA Nemotron 3.5 Super VL for Specialized Computer-Use Agents](https://developer.nvidia.com/blog/post-train-nvidia-nemotron-3-5-super-vl-for-specialized-computer-use-agents/) · 1/5  
NVIDIA released a technical walkthrough for post-training Nemotron 3.5 Super VL on browser workflows using NeMo Gym and NeMo RL, with behavior-change measurement. Matters if you fine-tune vision-language models for GUI agents. (NVIDIA Technical Blog)

[How agents are reshaping software engineering](https://blog.google/innovation-and-ai/technology/developers-tools/google-antigravity-varun-mohan/) · 1/5  
Google profiled Varun Mohan and the Antigravity coding agent, describing how agentic workflows are changing internal development. Matters if you track coding-agent adoption at scale. (Google AI Blog)

### High-traction community projects
[I built an LLM where Gemini 4 wrote the initial weights as code](https://weights-as-code.pages.dev/) · 3/5  
A developer published an LLM whose initial weights were generated as source code by Gemini 4, with a live demo and 468 Hacker News points. Matters if you explore programmatic weight initialization or model-authoring workflows. (Hacker News discussion)

[Nvdriver is a clean-room, open-source Rust Linux kernel driver for Nvidia GPUs](https://github.com/QuixiAI/nvdriver) · 3/5  
A clean-room Rust kernel driver for Nvidia GPUs reached 765 Hacker News points and 382 comments, with a GitHub repo under active development. Matters if you need open GPU kernel infrastructure or are evaluating Rust in kernel space. (Hacker News discussion)

[mays69426/oobabooga-webui](https://github.com/mays69426/oobabooga-webui) · 3/5  
A fork of the Oobabooga WebUI added Windows-focused improvements and gathered 502 GitHub stars in its first day. Matters if you maintain local LLM serving stacks and want a Windows-friendly UI. (GitHub)

### Research & policy
[Forgotten, or just hidden? Stress testing how AI models unlearn](https://www.microsoft.com/en-us/research/blog/forgotten-or-just-hidden-stress-testing-how-ai-models-unlearn/) · 1/5  
Microsoft Research showed that standard unlearning benchmarks can be fooled; strategic prompts recover “forgotten” data, revealing a gap between apparent and robust forgetting. Matters if you design data-removal pipelines or compliance tooling. (Microsoft Research)

[Bringing climate risk into focus with GenFocal](https://research.google/blog/bringing-climate-risk-into-focus-with-genfocal/) · 1/5  
Google Research introduced GenFocal, a generative downscaling model for climate-risk assessment, targeting financial and planning use cases. Matters if you apply generative models to geospatial or climate data. (Google Research)

[People must remain in control of the future](https://openai.com/index/people-must-remain-in-control-of-the-future) · 1/5  
OpenAI proposed a starting point for shared AI safety standards aimed at keeping human control as capabilities advance. Matters if you track governance frameworks or safety-standard interoperability. (OpenAI Blog)

[Introducing Mistral Multimodal Embed](https://mistral.ai/news/mistral-multimodal-embed/) · 1/5  
Mistral AI launched a multimodal embedding model supporting text and image inputs for retrieval and clustering. Matters if you need open-weight multimodal embeddings for RAG or search. (Mistral AI News)

## Watch-list / Still developing

**Rising traction (observed 2 days, climbing)**
- [facedev0/cs2-chat-toxicity-5m (HF Dataset)](https://huggingface.co/datasets/facedev0/cs2-chat-toxicity-5m) · 2/5 — 79 likes, 73 downloads; multilingual CS2 chat toxicity labels.
- [liumindmind/Fable-Kawaii-3D-ThreeJS (HF Dataset)](https://huggingface.co/datasets/liumindmind/Fable-Kawaii-3D-ThreeJS) · 2/5 — 77 likes, 1.7k downloads; 3D kawaii assets with Three.js renders.

**Carryover papers & projects (multi-day streaks)**
- [Mixture-of-Loops Transformer](https://arxiv.org/abs/2611.34923) · 3/5 — 5 runs, +2.9 traction; MoLA attention passes KV as memory across loops. [GitHub](https://github.com/hustvl/MoLT)
- [Sage-Med: Scaling Medical Multimodal Intelligence](https://arxiv.org/abs/2611.34575) · 3/5 — 5 runs, +1.8 traction; medical MLLM scaling study with preview repo. [GitHub](https://github.com/Sage-Med/Sage-Med-Preview)
- [Red2076-arch/waifu2x-image-upscaler-windows](https://github.com/Red2076-arch/waifu2x-image-upscaler-windows) · 3/5 — 3 runs, 1.6k stars; Vulkan/ncnn upscaler for Windows.
- [ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF) · 2/5 — 4 days, 171k downloads; mixed-precision quantized mini model.
- [prism-ml/Ternary-Bonsai-2.5-27B-GGUF](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF) · 2/5 — 6 days, 659k downloads; 2-bit ternary 27B GGUF.
- Anthropic IPO filings (2 posts) — closing and pricing announcements.
- Mistral Voxtral 3, Meta Muse Spark API, Meta Genesis Mission posts — lab announcements from prior weeks.

## Action items

1. **Read** the [NVIDIA Nemotron post-training guide](https://developer.nvidia.com/blog/post-train-nvidia-nemotron-3-5-super-vl-for-specialized-computer-use-agents/) if you build computer-use agents; it includes NeMo Gym/RL configs and behavior-diff measurement.
2. **Try** the [weights-as-code demo](https://weights-as-code.pages.dev/) to see Gemini 4-generated weight initialization in action; useful for programmatic model-authoring experiments.
3. **Track** [Nvdriver](https://github.com/QuixiAI/nvdriver) — a clean-room Rust Nvidia kernel driver gaining rapid community review; relevant for open GPU stack work.

---

Collection was incomplete: lab_blogs.
