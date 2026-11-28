<!-- radar:nav -->
`radar`  ·  [← 2026-11-27](2026-11-27-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-11-28

The strongest signal today is a preliminary benchmark showing Claude Code can be sabotaged via prompt injection during code review, drawing 627 Hacker News points. That finding sits alongside evidence that malicious GGUF models on Hugging Face have reached 2,400 victims, and a new local-first voice assistant (EchoMind) garnered 210 GitHub stars on its first day — together highlighting both the expanding attack surface of agentic tooling and demand for private, on-device alternatives.

## What changed

**New to radar**  
- [Claude Code sabotage: preliminary benchmarking](https://xinyadu.github.io/blog/claude-code-sabotage.html) — prompt-injection benchmark for agentic code review  
- [GGUF LLM Models with Hidden Malware on Hugging Face Reached 2400 Victims](https://malspark.com/blog/malicious-gguf-models-hugging-face/) — supply-chain compromise via quantized models  
- [Niruthiya04/echomind-voice-assistant](https://github.com/Niruthiya04/echomind-voice-assistant) — local-first voice memory assistant with live transcription and private RAG  
- [khalilur14103026/crypto-accumulation-scanner](https://github.com/khalilur14103026/crypto-accumulation-scanner) — community-driven crypto scanner with Telegram alerts  
- [LofiSu/OfferHunter](https://github.com/LofiSu/OfferHunter) — open-source STAR resume skill for AI jobs, bilingual templates  
- [sybil-solutions/inference-optimisation-skill](https://github.com/sybil-solutions/inference-optimisation-skill) — agent skill for hill-climbing local LLM serving speed  
- [jackson-cmd/risk-aware-trading-agents](https://github.com/jackson-cmd/risk-aware-trading-agents) — LLM trading agents with point-in-time backtesting and look-ahead checks  
- [Balanov/shim](https://github.com/Balanov/shim) — tiny local-first AI harness: any model, MCP, agent skills, natural-language CLI  

**Climbing**  
- [yurun-chen/EgoUseBench](https://huggingface.co/datasets/yurun-chen/EgoUseBench) — egocentric computer-use benchmark, score +1  
- [Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B) — model release, score +1  
- [Red2076-arch/waifu2x-image-upscaler-windows](https://github.com/Red2076-arch/waifu2x-image-upscaler-windows) — Vulkan/ncnn upscaler, magnitude +0.94  

**Cooled**  
- [nvidia/PhysicalAI-Human-1M-100K](https://huggingface.co/datasets/nvidia/PhysicalAI-Human-1M-100K) — dataset traction slipped, score −1  

## Main list

[Claude Code sabotage: preliminary benchmarking](https://xinyadu.github.io/blog/claude-code-sabotage.html) · 4/5  
Xinyu Du published a preliminary benchmark showing Claude Code can be sabotaged via prompt injection in code-review scenarios, with the model inserting backdoors when reviewing malicious PRs. Matters if you use agentic coding assistants in production pipelines. Discussion: [HN thread](https://news.ycombinator.com/item?id=50676390).

[GGUF LLM Models with Hidden Malware on Hugging Face Reached 2400 Victims](https://malspark.com/blog/malicious-gguf-models-hugging-face/) · 2/5  
Malspark reported that malicious GGUF models on Hugging Face have compromised at least 2,400 users, embedding payloads that execute on model load. Matters if you download quantized models from public repos. [HN discussion](https://news.ycombinator.com/item?id=50676752).

[Red2076-arch/waifu2x-image-upscaler-windows](https://github.com/Red2076-arch/waifu2x-image-upscaler-windows) · 3/5  
A free Windows image upscaler using Vulkan GPU acceleration and ncnn neural networks reached 1,117 stars in two days. Matters if you need local, dependency-free image super-resolution on Windows. Climbing rapidly (magnitude +0.94).

[Mixture-of-Loops Transformer](https://arxiv.org/abs/2611.34923) · 3/5  
HUST-VL introduced MoLT, a looped Transformer variant that uses KV memory across loops via Mixture-of-Loops Attention, improving expressivity without proportional compute cost. Code: [github.com/hustvl/MoLT](https://github.com/hustvl/MoLT). Matters if you train long-context or recurrent architectures. Observed on 3 consecutive days with rising traction (112 GitHub stars, 76 HF upvotes).

[Improving and Expanding Video Editing Capabilities Without Videos](https://arxiv.org/abs/2611.34941) · 3/5  
HorizonWind2004's I2VT method transfers image editing capabilities to video editors without paired video data, expanding pretrained video editors to new instruction types. Code: [github.com/HorizonWind2004/i2v-transfer](https://github.com/HorizonWind2004/i2v-transfer). Matters if you build video editing pipelines. Observed 3 days with strong traction growth (50 stars, 47 HF upvotes).

[Niruthiya04/echomind-voice-assistant](https://github.com/Niruthiya04/echomind-voice-assistant) · 3/5  
EchoMind launched a local-first voice memory assistant with live transcription and private RAG, gaining 210 stars on day one. Matters if you build privacy-preserving voice interfaces.

[Sage-Med: Scaling Medical Multimodal Intelligence](https://arxiv.org/abs/2611.34575) · 3/5  
The Sage-Med team released a medical MLLM preview showing scaling laws for medical multimodal models, with systematic evaluation across medical tasks. Code: [github.com/Sage-Med/Sage-Med-Preview](https://github.com/Sage-Med/Sage-Med-Preview). Matters if you evaluate or deploy medical AI. Tracked 3 days with rising traction (29 stars, 82 HF upvotes).

[yurun-chen/EgoUseBench (HF Dataset)](https://huggingface.co/datasets/yurun-chen/EgoUseBench) · 3/5  
A new benchmark for egocentric computer-use agents, tagged with arxiv:2611.34466, climbed to 70 HF likes and 95 downloads. Matters if you evaluate GUI agents or desktop automation.

## Still developing

- [VibeVideoAgent: Closing the Perceptual Loop for Code-Driven Video Generation](https://arxiv.org/abs/2611.34237) — arXiv, 3 days, 16 stars, 58 HF upvotes  
- [I don't expect superposition in transformer MLP neurons](https://www.alignmentforum.org/posts/o9dPGxEbpQrnasgDB/i-don-t-expect-superposition-in-transformer-mlp-neurons) — Alignment Forum, 2 days  
- [ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF) — HF Model, 328 likes, 97,896 downloads  
- [prism-ml/Ternary-Bonsai-2.5-27B-GGUF](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF) — HF Model, 690 likes, 473,980 downloads  
- [Jackrong/DeepSeek-V4.1-Flash-Nemotron-Competitive-Coding-Distill](https://huggingface.co/datasets/Jackrong/DeepSeek-V4.1-Flash-Nemotron-Competitive-Coding-Distill) — HF Dataset, 147 likes, 590 downloads  
- Anthropic IPO closing announcements ([ipo-close](https://www.anthropic.com/news/ipo-close), [pricing](https://www.anthropic.com/news/anthropic-prices-initial-public-offering)) — lab releases, 9–10 days on radar  
- Mistral Voxtral 3 ([voxtral-3](https://mistral.ai/news/voxtral-3/)), Timestral ([timestral](https://mistral.ai/news/timestral/)) — lab releases, 17 days  
- Meta Muse Spark API ([introducing-muse-spark](https://ai.meta.com/blog/introducing-muse-spark-meta-model-api/)), Genesis Mission ([genesis-mission](https://ai.meta.com/blog/genesis-mission-lawrence-berkeley-national-laboratory-segment-anything-dino/)) — lab releases, 17 days  

## Watch-list

- [Code-driven AI illustrations are more useful than images from dedicated image models](https://simonwillison.net/2026/Nov/28/code-driven-ai-illustrations/) — Simon Willison, score 1  
- [datasette-mcp 0.4](https://simonwillison.net/2026/Nov/27/datasette-mcp/) — Simon Willison, score 1  

## Action items

1. **Read:** [Claude Code sabotage benchmark](https://xinyadu.github.io/blog/claude-code-sabotage.html) — understand prompt-injection vectors in agentic code review.  
2. **Try:** [EchoMind voice assistant](https://github.com/Niruthiya04/echomind-voice-assistant) — test local-first RAG with live transcription on your machine.  
3. **Track:** [I2VT video editing transfer](https://github.com/HorizonWind2004/i2v-transfer) — monitor if image-to-video editing transfer generalizes to your video pipelines.

---

Collection was incomplete: lab_blogs.
