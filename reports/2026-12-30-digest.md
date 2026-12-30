<!-- radar:nav -->
`radar`  ·  [← 2026-12-29](2026-12-29-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-30

NAVER's HyperCLOVA X OMNI demonstrates a multimodal agent that completes 88% of web tasks on live Korean sites at under half a cent per task. The model mixes experts to handle text, images, video, and audio while calling tools.

## Main list

### [NAVER releases HyperCLOVA X OMNI multimodal agent for real-world services](https://arxiv.org/abs/2612.43893) · 3/5

NAVER's Clova AI team built HyperCLOVA X OMNI, a multimodal model that acts as an agent on live services. It processes text, images, video, and audio, replies with text and tool calls, and uses a mixture-of-experts architecture to keep costs low.

**Why it matters:** Engineers can now deploy a single model that handles multiple modalities and tool use at a fraction of typical API costs.

[Paper on arXiv](https://arxiv.org/abs/2612.43893) · [Project page](https://clova.ai/en/tech-blog/hyperclova-x-omni-from-ai-that-works-alone-to-ai-that-leads-a-team)

### [Developer shows code beating neural networks on benchmark tasks](https://trinkle23897.github.io/beating-neural-nets/) · 3/5

A developer published an interactive demo showing hand-written code outperforming neural networks on several benchmark tasks. The project gained 261 points on Hacker News.

**Why it matters:** It reminds engineers that structured code can still exceed learned models on well-defined problems, offering a cheaper and more predictable alternative.

[Demo on GitHub](https://trinkle23897.github.io/beating-neural-nets/) · [Hacker News discussion](https://news.ycombinator.com/item?id=51115249)

### [Sphere AI Lab introduces PixelWorld for code-driven video generation](https://arxiv.org/abs/2612.47147) · 3/5

Sphere AI Lab created PixelWorld, a training-free system where a language model writes code that directly outputs video frames. The approach models physics through code instead of learning it from data.

**Why it matters:** Video generation gains physical consistency without additional training, letting developers simulate scenes by describing them in code.

[Paper on arXiv](https://arxiv.org/abs/2612.47147) · [GitHub repo](https://github.com/Sphere-AI-Lab/PixelWorld) · [Project page](https://spherelab.ai/PixelWorld/)

### [AI accelerates semiconductor fab investigations but engineers still diagnose root causes](https://spectrum.ieee.org/spotlight-ai-semiconductor-fab-investigations) · 2/5

IEEE Spectrum reports that AI tools now speed up root-cause analysis in chip fabrication plants, though human engineers remain essential for final diagnosis. Containment is automated but interpretation is not.

**Why it matters:** Fab operators can reduce investigation time with AI assistance while retaining expert judgment for critical decisions.

[Article on IEEE Spectrum](https://spectrum.ieee.org/spotlight-ai-semiconductor-fab-investigations)

### [Researchers propose selection regret audit for robot policy evaluators](https://arxiv.org/abs/2612.47170) · 2/5

Researchers introduced a decision-level audit for automatic evaluators that choose robot policies. The method reports selection regret—how much worse the chosen policy is than the best option—along with uncertainty estimates.

**Why it matters:** Robotics teams can now quantify the cost of trusting an automatic evaluator's top pick instead of relying on rank correlation alone.

[Paper on arXiv](https://arxiv.org/abs/2612.47170)

## What changed

**Cooled**
- [Look Ahead Together, Act Locally: Learning a Shared Predictive Brain for Multi-Robot Manipulation](https://arxiv.org/abs/2612.45387) — multi-robot manipulation framework

## Still developing

- [LLaDA3.0-Live full-duplex speech model](https://arxiv.org/abs/2612.44721) (day 2)
- [OpenFrontier-10K reasoning dataset](https://huggingface.co/datasets/aimar00/OpenFrontier-10K) (day 7)
- [Mistral 5 Nano and Flash models](https://mistral.ai/news/mistral-5/) (day 12)

## Watch-list

- [ZeroLattice runs 95B model on single consumer GPU](https://arxiv.org/abs/2612.47041)
- [Instant-RUA reuses robot skills for 8x speedups](https://arxiv.org/abs/2612.46283)
- [MiniCPM-o-5_5 multimodal model trending on Hugging Face](https://huggingface.co/openbmb/MiniCPM-o-5_5)

---

Collection was incomplete: lab_blogs.
