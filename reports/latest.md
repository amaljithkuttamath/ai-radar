<!-- radar:nav -->
`radar`  ·  [← 2026-11-28](2026-11-28-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-11-29

The strongest signal is a cluster of transformer architecture research pushing efficiency frontiers — Mixture-of-Loops Transformer (129 ★, 80 HF upvotes) and a video editing transfer method that works without paired video data (52 ★, 49 upvotes) — alongside Anthropic’s completed IPO. Practical tools include a Windows-native waifu2x upscaler (1.1k ★) and a local-first voice assistant with private RAG (210 ★ in two days). Coverage is limited to a 48-hour window; several frontier-lab announcements lack published dates or technical detail.

## What changed

**New to radar** (12 items):  
- [Haruhi764/OmniCAD-Skill — Evidence-driven 2D CAD drafting and QA for editable DXF, AutoCAD DWG, and PDF](https://github.com/Haruhi764/OmniCAD-Skill) · 3/5  
- [bookleme/bookleme — 把一本书编译成 Agent Skill](https://github.com/bookleme/bookleme) · 3/5  
- [SAOS-3624/dsh-see-now — 让 AI 实时看见你的屏幕](https://github.com/SAOS-3624/dsh-see-now) · 3/5  
- [common-pile/youtube (HF Dataset)](https://huggingface.co/datasets/common-pile/youtube) · 3/5  
- [ccore/CCORE-Web-Designs (HF Dataset)](https://huggingface.co/datasets/ccore/CCORE-Web-Designs) · 2/5  
- [nari-labs/Qwen3.8-27B-NariQ-GGUF (HF Model)](https://huggingface.co/nari-labs/Qwen3.8-27B-NariQ-GGUF) · 2/5  
- [Nvidia Seeded Pirated Books and Shared Them with Adobe, Authors Allege](https://torrentfreak.com/nvidia-seeded-pirated-books-and-shared-them-with-adobe-authors-allege/) · 1/5  
- [liumindmind/Fable-Kawaii-3D-ThreeJS (HF Dataset)](https://huggingface.co/datasets/liumindmind/Fable-Kawaii-3D-ThreeJS) · 1/5  
- [facedev0/cs2-chat-toxicity-5m (HF Dataset)](https://huggingface.co/datasets/facedev0/cs2-chat-toxicity-5m) · 1/5  
- [datasette-charts-pie 0.1a0](https://simonwillison.net/2026/Nov/28/datasette-charts-pie/) · 1/5  

**Climbing** (1 item):  
- [inclusionAI/LingSante-MedGuard (HF Dataset)](https://huggingface.co/datasets/inclusionAI/LingSante-MedGuard) · 3/5 (score +1, magnitude +0.13)

## Main list

### Research: Transformer efficiency & multimodal scaling
**[Mixture-of-Loops Transformer](https://arxiv.org/abs/2611.34923) · 3/5**  
HUST researchers introduced MoLT, a looped Transformer variant whose Mixture-of-Loops Attention passes keys and values as memory between loops to improve the expressivity–efficiency trade-off. The repo has 129 GitHub stars and 80 HF upvotes observed today.  
Matters if you train or serve long-context models and need fewer layers for equivalent capacity. [GitHub](https://github.com/hustvl/MoLT)

**[Sage-Med: Scaling Medical Multimodal Intelligence](https://arxiv.org/abs/2611.34575) · 3/5**  
The Sage-Med team reports that current medical MLLMs underperform general-purpose peers, and scaling model size mainly helps text, not multimodal perception. Their preview repo has 29 stars and 85 HF upvotes.  
Matters if you evaluate or deploy multimodal models in clinical settings. [GitHub](https://github.com/Sage-Med/Sage-Med-Preview) · [Project](https://sage-med-preview.github.io/)

**[Improving and Expanding Video Editing Capabilities Without Videos](https://arxiv.org/abs/2611.34941) · 3/5**  
HorizonWind2004 et al. present Image-to-Video Transfer (I2VT), which lifts pretrained video editors to new instruction types without collecting paired video data. The repo shows 52 stars and 49 HF upvotes.  
Matters if you build video editing pipelines and lack paired training data. [GitHub](https://github.com/HorizonWind2004/i2v-transfer) · [Project](https://i2v-transfer.github.io/)

### Tools & Applications
**[Red2076-arch/waifu2x-image-upscaler-windows — Free AI image upscaler and photo denoiser for Windows powered by Vulkan GPU acceleration and ncnn neural networks](https://github.com/Red2076-arch/waifu2x-image-upscaler-windows) · 3/5**  
A Windows-native upscaler using Vulkan and ncnn, now at 1,136 GitHub stars (observed). Published 2026-11-28.  
Matters if you need a local, dependency-light image upscaler for Windows deployment.

**[Niruthiya04/echomind-voice-assistant — EchoMind: Local-First Voice Memory Assistant with Live Transcription and Private RAG](https://github.com/Niruthiya04/echomind-voice-assistant) · 3/5**  
A local-first voice assistant with live transcription and private RAG, gaining 210 stars in two days.  
Matters if you prototype on-device voice agents with privacy constraints.

### Quantization & Efficient Inference
**[ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF (HF Model)](https://huggingface.co/ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF) · 2/5**  
A GGUF quantized model tagged for mixed-precision (GSQ, RCO) with 395 HF likes and 139,677 downloads observed.  
Matters if you benchmark mixed-precision quantization on small models.

**[prism-ml/Ternary-Bonsai-2.5-27B-GGUF (HF Model)](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF) · 2/5**  
A 2-bit ternary 27B GGUF model with 820 HF likes and 554,366 downloads observed.  
Matters if you evaluate extreme quantization (2-bit) for large-model deployment.

### Frontier Lab Announcements
**[Anthropic announces closing of initial public offering](https://www.anthropic.com/news/ipo-close) · 1/5**  
Anthropic closed its IPO at $83/share for 1.127B Class A shares (including underwriters’ option). No technical details provided.  
Matters if you track compute procurement or talent moves post-IPO.

**[Anthropic prices initial public offering](https://www.anthropic.com/news/anthropic-prices-initial-public-offering) · 1/5**  
Pricing announcement preceding the close. Observed on radar for 11 days.  
Matters if you follow frontier-lab capitalization events.

**[Voxtral 3](https://mistral.ai/news/voxtral-3/) · 1/5**  
Mistral AI research announcement; no technical spec or release date in the post. On radar 18 days.  
Matters if you monitor Mistral’s audio/model roadmap.

## Watch-list

- [Nvidia Seeded Pirated Books and Shared Them with Adobe, Authors Allege](https://torrentfreak.com/nvidia-seeded-pirated-books-and-shared-them-with-adobe-authors-allege/) · 1/5 (122 HN points)
- [liumindmind/Fable-Kawaii-3D-ThreeJS (HF Dataset)](https://huggingface.co/datasets/liumindmind/Fable-Kawaii-3D-ThreeJS) · 1/5 (516 downloads, 13 likes)
- [facedev0/cs2-chat-toxicity-5m (HF Dataset)](https://huggingface.co/datasets/facedev0/cs2-chat-toxicity-5m) · 1/5 (11 likes)
- [datasette-charts-pie 0.1a0](https://simonwillison.net/2026/Nov/28/datasette-charts-pie/) · 1/5

## Still developing

- [Mixture-of-Loops Transformer](https://arxiv.org/abs/2611.34923) — 4 runs, traction Δ +2.77  
- [Red2076-arch/waifu2x-image-upscaler-windows](https://github.com/Red2076-arch/waifu2x-image-upscaler-windows) — 3 runs, traction Δ +0.01  
- [Sage-Med: Scaling Medical Multimodal Intelligence](https://arxiv.org/abs/2611.34575) — 4 runs, traction Δ +1.71  
- [Improving and Expanding Video Editing Capabilities Without Videos](https://arxiv.org/abs/2611.34941) — 4 runs, traction Δ +2.14  
- [ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF) — 3 runs, traction Δ +0.40  
- [prism-ml/Ternary-Bonsai-2.5-27B-GGUF](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF) — 5 runs, traction Δ +0.69  
- [Anthropic IPO close](https://www.anthropic.com/news/ipo-close) — 10 runs  
- [Anthropic IPO pricing](https://www.anthropic.com/news/anthropic-prices-initial-public-offering) — 11 runs  
- [Voxtral 3](https://mistral.ai/news/voxtral-3/) — 18 runs  
- [Introducing Timestral](https://mistral.ai/news/timestral/) — 18 runs  
- [Introducing Muse Spark Meta Model API](https://ai.meta.com/blog/introducing-muse-spark-meta-model-api/) — 18 runs  
- [How Meta’s AI Models Are Powering the First Wave of Genesis Mission Projects](https://ai.meta.com/blog/genesis-mission-lawrence-berkeley-national-laboratory-segment-anything-dino/) — 18 runs

## Story arcs (rising traction ≥3 consecutive runs)

- [3AGameFactory-Motion: Agentic Rigging and Reliable Complex Motion Generation](https://arxiv.org/abs/2611.30013) — 6 days, magnitude +91.6%  
- [Mixture-of-Loops Transformer](https://arxiv.org/abs/2611.34923) — 4 days, magnitude +68.2%  
- [Jeveration: System One Models Now Generate](https://arxiv.org/abs/2611.24738) — 11 days, magnitude +62.7%  
- [WeMM-Ecom: Advancing Multimodal Content Understanding for WeChat E-Commerce](https://arxiv.org/abs/2611.30662) — 6 days, magnitude +58.4%  
- [Improving and Expanding Video Editing Capabilities Without Videos](https://arxiv.org/abs/2611.34941) — 4 days, magnitude +56.8%  
- [PartAgent: Agentic 3D Part Segmentation](https://arxiv.org/abs/2611.32554) — 5 days, magnitude +54.7%  
- [Embo-Harness: Frontier-Model-as-Policy Harness](https://arxiv.org/abs/2611.31201) — 6 days, magnitude +52.3%  
- [Sage S2.1 Flash Technical Report](https://arxiv.org/abs/2611.21072) — 13 days, magnitude +46.2%  
- [Embodied AI Fails the Mirror Test](https://arxiv.org/abs/2611.33010) — 5 days, magnitude +46.0%  
- [ThinkMorph-SSL: Scaling Interleaved Multimodal Reasoning](https://arxiv.org/abs/2611.32183) — 5 days, magnitude +43.8%

## Action items

- **Read** the [Mixture-of-Loops Transformer paper](https://arxiv.org/abs/2611.34923) and [repo](https://github.com/hustvl/MoLT) if you optimize Transformer depth/width trade-offs.  
- **Try** the [I2VT video editing transfer repo](https://github.com/HorizonWind2004/i2v-transfer) to extend image-editing models to video without new paired data.  
- **Track** the [inclusionAI/LingSante-MedGuard dataset](https://huggingface.co/datasets/inclusionAI/LingSante-MedGuard) — climbing in traction and tagged for medical safety evaluation.

---

Collection was incomplete: lab_blogs.
