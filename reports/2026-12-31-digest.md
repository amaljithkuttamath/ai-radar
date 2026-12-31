<!-- radar:nav -->
`radar`  ·  [← 2026-12-30](2026-12-30-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-31

Two new benchmarks test whether AI agents can handle professional audio-visual work and operate computers at real-time speed.

## Main list

### Researchers introduce OmniALE benchmark for professional audio-visual agent workflows · 4/5
A team from NJU-LINK released Omni Agents' Last Exam, a benchmark of 88 long-horizon tasks that require joint audio-visual perception and tool use. The benchmark measures whether agents can complete professional production workflows rather than answer questions.

**Why it matters:** It gives a concrete target for agents that must coordinate sound, video, and tools under real production standards.

[OmniALE on GitHub](https://github.com/NJU-LINK/OmniALE) · [Project page](https://nju-link.github.io/OmniALE/)

### SkyCUA framework lets computer-use agents act fast by learning direct action prediction · 4/5
SkyCUA adds a fast policy that predicts clicks in one forward pass while a slow teacher preserves explicit reasoning. The two routes share a frozen backbone, and difficult steps are routed to the slow path.

**Why it matters:** It cuts the latency of reasoning-heavy agents so they can keep up with real-time computer operation.

[SkyCUA on GitHub](https://github.com/Accio-org/SkyCUA) · [Project page](https://accio-org.github.io/SkyCUA)

### Youtu-VL-GUI runs a compact model to control computers through screenshots alone · 3/5
Tencent researchers released a GUI-only agent that works on macOS, Windows, and Ubuntu using only screenshots, mouse, and keyboard. It avoids command-line tools and relies on a smaller vision-language model.

**Why it matters:** A lightweight agent that needs no special APIs is easier to deploy and audit on standard desktops.

[Project page](https://tencentcloudadp.github.io/youtu-vl/)

### SketchInbetween generates animation frames by learning motion from keyframe endpoints · 3/5
The system trains a sparse point trajectory predictor using a video synthesis objective, preserving clean lines and contour continuity across intermediate frames. It targets hand-drawn animation pipelines.

**Why it matters:** It automates the labor-intensive inbetweening step while keeping output usable for professional downstream work.

[SketchInbetween on GitHub](https://github.com/YinHan-Zhang/SketchIn-between) · [Project page](https://yinhan-zhang.github.io/sketchinbetween)

### Evidence shows Claude desktop app sent chat titles to third-party tracker · 3/5
A GitHub repository collects technical evidence that the Claude desktop application transmitted plaintext conversation titles and hardware details to a cloaked subdomain operated by Sift, with no enterprise exemption.

**Why it matters:** Engineers can now verify the data paths themselves and assess compliance implications for sensitive workloads.

[Evidence repository](https://github.com/DavidBellamy/claude-sift-beacon-evidence) · [Hacker News discussion](https://news.ycombinator.com/item?id=51130170)

## What changed

**Climbing**
- [BOB12311/Orpheus_Hearing](https://huggingface.co/datasets/BOB12311/Orpheus_Hearing) — hearing-related dataset gaining attention
- [iGerman00/spillover](https://github.com/iGerman00/spillover) — audio stem separation tool for desktop platforms
- [nrdxp/grounding-necessity](https://github.com/nrdxp/grounding-necessity) — theoretical work on computation bounds and alignment

**Cooled**
- (none)

## Still developing

- [OpenFrontier-10K dataset](https://huggingface.co/datasets/aimar00/OpenFrontier-10K) — day 8
- [MUEcontent dataset](https://huggingface.co/datasets/MUNightmare/MUEcontent) — day 7
- [NemoChonk 95B quantized model](https://huggingface.co/ISTA-DASLab/NemoChonk-Nano-95B-A7B-Preview-GSQ-RCO-GGUF) — day 4

## Watch-list

- [MiniCPM-o 5.5 multimodal model](https://huggingface.co/openbmb/MiniCPM-o-5_5) — any-to-any model with high download velocity
- [AI learning roadmap with 50k resources](https://github.com/unicodef1wn/aiskilltree) — curated skill tree for agents and local LLMs
- [IEEE article on AI in semiconductor fab investigations](https://spectrum.ieee.org/spotlight-ai-semiconductor-fab-investigations) — root-cause analysis case study

---

Collection was incomplete: lab_blogs.
