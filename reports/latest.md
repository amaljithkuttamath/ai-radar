<!-- radar:nav -->
`radar`  ·  [← 2026-12-08](2026-12-08-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-10

OpenAI and Mazda published a joint exploration of AI agents for automotive design, using simulation to test crash components and aerodynamics. Theta, a foundation model trained directly on neural-network weights, drew 473 Hacker News points. Meanwhile, a wave of new benchmarks targets multi-image visual agents, inference-time robot steering, and test-time expert reduction in multilingual MoEs.

## What changed

**New to radar**  
• [Theta – A foundation model trained on neural network weights directly](https://weightspacelabs.ai/theta/)  
• [raingracklegive/AI-Engineering-Workshop](https://github.com/raingracklegive/AI-Engineering-Workshop)  
• [QuarkLocksmithDetect/AI-Engineering-Lab](https://github.com/QuarkLocksmithDetect/AI-Engineering-Lab)  
• [swarmbaserecord93/FreqtradeEnhanced](https://github.com/swarmbaserecord93/FreqtradeEnhanced)  
• [fiendpelicanmarch/OllamaDesktop](https://github.com/fiendpelicanmarch/OllamaDesktop)

**Climbing**  
• [actava/verticalexploit (HF Dataset)](https://huggingface.co/datasets/actava/verticalexploit)  
• [r3nzsec/air-ds-2026-001-artex-mizan-chain (HF Dataset)](https://huggingface.co/datasets/r3nzsec/air-ds-2026-001-artex-mizan-chain)  
• [google/medgemma-2-26B-A4B-it (HF Model)](https://huggingface.co/google/medgemma-2-26B-A4B-it)  
• [Seoul Drive Model: Turning Real-World Streets into Programmable Driving Worlds](https://arxiv.org/abs/2612.11222)

**Cooled**  
• [google/cellgemma-e4b (HF Model)](https://huggingface.co/google/cellgemma-e4b)

## Main list

[How Mazda and OpenAI are rethinking automotive design with Astra](https://openai.com/index/mazda-openai-automotive-design-astra) · 1/5  
OpenAI and Mazda released a joint write-up describing AI agents that simulate crash components and aerodynamics to inform automotive design. Matters if you build simulation-driven design pipelines or agent tooling for engineering workflows.

[Theta – A foundation model trained on neural network weights directly](https://weightspacelabs.ai/theta/) · 3/5  
WeightSpace Labs introduced Theta, a model trained on the weight manifolds of other neural networks, and opened a Hugging Face dataset of embeddings. Matters if you research weight-space representations, model merging, or neural-network functional priors. [HF Dataset](https://huggingface.co/datasets/weightspacelabs/theta-embeddings)

[TWMI-Bench: Benchmarking Active Visual Agents across Multiple Images](https://arxiv.org/abs/2612.13699) · 2/5  
Researchers published a 1,349-task benchmark for Think-with-Multiple-Images agents, spanning eight capability categories and three difficulty levels. Matters if you evaluate or build multi-image tool-using agents.

[Controlling Robot Behavior at Inference Time: Weights-based SAE Steering in Vision Language Action Models](https://arxiv.org/abs/2612.13645) · 2/5  
A sparse-autoencoder steering method operates on VLA model weights at inference time to amplify target concepts without retraining. Matters if you deploy vision-language-action models and need runtime behavior control.

[EventPilot: Event Cameras for Dynamic Driving Reasoning and Planning](https://arxiv.org/abs/2612.13599) · 2/5  
A new event-camera dataset and benchmark target microsecond-latency motion reasoning under glare and night conditions where frame cameras degrade. Matters if you work on low-latency perception for autonomous driving.

[OfficeRL: Training Office-Editing Agents via Verified Task Synthesis](https://arxiv.org/abs/2612.13448) · 2/5  
An RL framework synthesizes verifiable editing tasks across documents, spreadsheets, and presentations to train cross-application agents. Matters if you build productivity agents that manipulate office files.

[Overlapotron: Zero-Shot Molecular Transfer for Quantum State Preparation](https://arxiv.org/abs/2612.13434) · 2/5  
An equivariant molecular-orbital encoder predicts initial-state circuits for unseen molecules without per-molecule optimization. Matters if you explore ML for quantum chemistry initialization.

[Watch Your Norms: On Test-Time Expert Reduction in Multilingual MoEs](https://arxiv.org/abs/2612.13386) · 2/5  
The first systematic multilingual study of top-k expert reduction shows graceful degradation to 75% retained experts, then sharp collapse across 100 languages and three MoE models. Matters if you serve MoE models and need multilingual cost-accuracy trade-offs.

[Mathematics as a Search Space: Discovering Algorithms for Visual Token Reduction](https://arxiv.org/abs/2612.13312) · 2/5  
An LLM-driven search pairs mathematical formulations of what to preserve with derived selection rules, outperforming heuristic token selectors. Matters if you optimize vision-language model inference budgets.

[Unlocking Global Latent Workspaces at Scale for Naturalistic Multimodal Datasets](https://arxiv.org/abs/2612.13190) · 2/5  
Global Latent Workspace architectures are evaluated at ImageNet scale with five frozen specialists across vision, language, and symbolic modalities. Matters if you integrate heterogeneous pretrained models into a shared latent space.

## Still developing

[Seoul World Model 2: Agentic Simulation of a Real City from Ground to Sky](https://arxiv.org/abs/2612.05086) · 3/5 — observed 5 consecutive runs, GitHub stars 145, HF upvotes 118, traction rising. [GitHub](https://github.com/naver-ai/seoul-world-model-2) · [Project](https://seoul-world-model-2.github.io/)

[r3nzsec/air-ds-2026-001-artex-mizan-chain (HF Dataset)](https://huggingface.co/datasets/r3nzsec/air-ds-2026-001-artex-mizan-chain) · 3/5 — climbing (score +1, magnitude +0.83), 1.6K downloads, 255 likes.

[ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF (HF Model)](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF) · 2/5 — 1.6M downloads, 1.3K likes, mixed-precision quantization.

[RPGForgeAI/librivox-character-voices (HF Dataset)](https://huggingface.co/datasets/RPGForgeAI/librivox-character-voices) · 3/5 — 3.7K downloads, 308 likes, CC0/CC-BY audio for TTS.

[Scale Coding Agents with Amazon Ergo on NVIDIA Vera Rubin and NVIDIA Blackwell](https://developer.nvidia.com/blog/scale-coding-agents-with-amazon-ergo-on-nvidia-vera-rubin-and-nvidia-blackwell/) · 1/5 — NVIDIA technical blog on long-running coding agents (lab release).

[Perplexity Computer Runs on NVIDIA Accelerated Computing](https://blogs.nvidia.com/blog/perplexity-computer-accelerated-computing-productivity/) · 1/5 — Perplexity’s local agent platform on Nemotron models (lab release).

## Action items

**Read** — [Watch Your Norms: On Test-Time Expert Reduction in Multilingual MoEs](https://arxiv.org/abs/2612.13386) for concrete multilingual degradation curves before cutting experts in production MoE serving.

**Try** — [raingracklegive/AI-Engineering-Workshop](https://github.com/raingracklegive/AI-Engineering-Workshop) (116 stars) or [QuarkLocksmithDetect/AI-Engineering-Lab](https://github.com/QuarkLocksmithDetect/AI-Engineering-Lab) (118 stars) for hands-on LLM, RAG, and agent tutorials updated this week.

**Track** — [Seoul World Model 2](https://arxiv.org/abs/2612.05086) — 5-day radar streak with rising GitHub/HF traction; the agentic city-simulation repo and project page are active.

---

Collection was incomplete: hf_papers, lab_blogs.
