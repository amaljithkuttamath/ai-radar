<!-- radar:nav -->
`radar`  ·  [← 2026-12-12](2026-12-12-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-13

OpenAI's GPT-6.3 Astra launch dominates the window: the model claims stronger Terminal-Bench scores than Gemini 4 Neon and Claude Fable 5.2 at one-tenth the cost per task, and it already powers a new AI trading-agent framework. Separately, a Hacker News post asserts an OpenAI proof of the Extended Riemann Hypothesis has passed Lean verification. NVIDIA published a Nemotron-based retail assistant reference, and several open datasets and models gained traction.

## What changed

**New to radar (24 items)**  
- [51bodila/awesome-chatgpt-trading — Two paths in one repo: learn quant trading from zero, or trade now with a team of AI trading agents (Vibe-Trading, TradingAgents, OpenAI Agents SDK) and GPT-6.3 Astra as the brain. Backtests, a bull vs bear committee, paper and live trading on Alpaca. Works with ChatGPT and Codex.](https://github.com/51bodila/awesome-chatgpt-trading) · 3/5  
- [google/magenta-realtime-3 (HF Model)](https://huggingface.co/google/magenta-realtime-3) · 3/5  
- [capture0x/redwitness — AI penetration testing platform: find prompt injection, jailbreaks, data leaks and poisoned MCP tools in LLM apps, RAG and agents. Signed scopes, replay-verified evidence, client-ready reports.](https://github.com/capture0x/redwitness) · 3/5  
- [titisseptian-SS/omniroute-explorer — OmniRoute Explorer: Lightweight, Open-Access Routing Tool](https://github.com/titisseptian-SS/omniroute-explorer) · 3/5  
- [thebodytheory01-commits/final-round-ai-desktop — Final Round AI Desktop: Real-Time Interview Coaching, Speech Transcription, and Response Suggestions](https://github.com/thebodytheory01-commits/final-round-ai-desktop) · 3/5  

**Climbing (1 item)**  
- [gogoymh/ontology-anything — Turn any data (text, PDF, Office, HWP, images, audio, video) into a verified, schema-grounded ontology with provenance — stateless Rust CLI, HTTP & gRPC engine.](https://github.com/gogoymh/ontology-anything) · 3/5  

## Main list

### Agents
**[OpenAI's proof of the Extended Riemann Hypothesis passes lean checks](https://math.mit.edu/~drew/erh/) · 2/5**  
A Hacker News post (167 points, 99 comments) links to an MIT page claiming OpenAI has produced a Lean-verified proof of the Extended Riemann Hypothesis. The artifact is a Lean repository; the claim has not been independently confirmed by the mathematical community. Matters if you track AI-assisted theorem proving or formal verification pipelines.  
[Discussion](https://news.ycombinator.com/item?id=50870672)

**[Serve More Shoppers at Once: Scale Your Retail AI Assistant with NVIDIA Nemotron](https://developer.nvidia.com/blog/serve-more-shoppers-at-once-scale-your-retail-ai-assistant-with-nvidia-nemotron/) · 1/5**  
NVIDIA published a reference architecture using Nemotron models for retail shopping assistants that sit between retailers and third-party AI agents. The post describes scaling patterns for multi-tenant agent workloads. Matters if you serve LLM agents at scale or build retail-facing AI.  
[Blog](https://developer.nvidia.com/blog/?p=126519)

**[sous-labs/songe — A training engine for your local model, using your idle compute](https://github.com/sous-labs/songe) · 3/5**  
A local training engine that leverages idle GPU/CPU cycles to fine-tune or continue training models on-device. The repo has 1,319 GitHub stars (observed). Matters if you experiment with personal model adaptation without cloud costs.  
[Repo](https://github.com/sous-labs/songe)

**[GPT-6.3 Astra](https://simonwillison.net/2026/Dec/11/gpt-63-astra/) · 2/5**  
Simon Willison summarizes OpenAI's self-reported benchmarks: GPT-6.3 Astra beats Gemini 4 Neon and Claude Fable 5.2 on Terminal-Bench 4.1 at one-tenth Fable's cost per task, with native audio/video and persistent mode. Artificial Analysis rates Fable 5.2 Max slightly higher. Matters if you evaluate frontier model trade-offs for coding agents or cost-sensitive deployments.  
[OpenAI announcement](https://openai.com/index/introducing-gpt-6-3-astra/)

**[Ambitious mechanistic estimation](https://www.alignmentforum.org/posts/eG9usfcFGtC8okkrS/ambitious-mechanistic-estimation) · 2/5**  
ARC publishes a detailed framework for indefinitely scalable alignment via mechanistic estimation — constraining intentions of arbitrarily intelligent systems. The document synthesizes years of interpretability and mechanistic interpretability research into a single architecture. Matters if you work on alignment theory, interpretability tooling, or safety evals.  
[Alignment Forum post](https://www.alignmentforum.org/posts/eG9usfcFGtC8okkrS/ambitious-mechanistic-estimation)

**[10 years: From a landmark paper to one million AI eye screenings](https://research.google/blog/10-years-from-a-landmark-paper-to-one-million-ai-eye-screenings/) · 1/5**  
Google Research recounts the deployment path from a 2016 diabetic retinopathy paper to over one million clinical screenings. The piece emphasizes regulatory, hardware, and workflow integration steps. Matters if you translate research models into regulated production systems.  
[Google Research blog](https://research.google/blog/10-years-from-a-landmark-paper-to-one-million-ai-eye-screenings/)

**[Easing power grid congestion](https://deepmind.google/blog/canos-pst-and-canos-switch-easing-power-grid-congestion/) · 1/5**  
DeepMind describes CANOS-PST and CANOS-Switch, AI systems that help grid operators relieve congestion in milliseconds. The blog frames it as a real-time control application. Matters if you apply RL or optimization to critical infrastructure.  
[DeepMind blog](https://deepmind.google/blog/canos-pst-and-canos-switch-easing-power-grid-congestion/)

**[51bodila/awesome-chatgpt-trading — Two paths in one repo: learn quant trading from zero, or trade now with a team of AI trading agents (Vibe-Trading, TradingAgents, OpenAI Agents SDK) and GPT-6.3 Astra as the brain. Backtests, a bull vs bear committee, paper and live trading on Alpaca. Works with ChatGPT and Codex.](https://github.com/51bodila/awesome-chatgpt-trading) · 3/5**  
A comprehensive repo combining quant-trading education with a runnable multi-agent trading system that uses GPT-6.3 Astra via OpenAI Agents SDK. Includes backtests, a bull/bear committee, and Alpaca paper/live trading. 877 stars (observed). Matters if you prototype financial agents or study multi-agent orchestration patterns.  
[Repo](https://github.com/51bodila/awesome-chatgpt-trading)

**[cfahlgren1/oneshot-3d-bench (HF Dataset)](https://huggingface.co/datasets/cfahlgren1/oneshot-3d-bench) · 3/5**  
A benchmark dataset for single-image 3D reconstruction (text-to-3D, CC-BY-4.0, ~1K samples). 258 likes, 2,825 downloads (observed). Matters if you evaluate or train 3D generation models.  
[Dataset](https://huggingface.co/datasets/cfahlgren1/oneshot-3d-bench)

**[ACE-Music/ACE-Music-V1-Flash (HF Model)](https://huggingface.co/ACE-Music/ACE-Music-V1-Flash) · 2/5**  
A text-to-music generation model (safetensors). 447 likes, 1,251 downloads (observed). Matters if you need a lightweight music-generation checkpoint for prototyping.  
[Model](https://huggingface.co/ACE-Music/ACE-Music-V1-Flash)

## Still developing

- **[r3nzsec/air-ds-2026-001-artex-mizan-chain (HF Dataset)](https://huggingface.co/datasets/r3nzsec/air-ds-2026-001-artex-mizan-chain) · 3/5** — Cybersecurity/DFIR dataset, 343 likes, 7,767 downloads (observed), 6 days on radar, momentum 1.04.
- **[Nanbeige/Nanbeige4.3-3B (HF Model)](https://huggingface.co/Nanbeige/Nanbeige4.3-3B) · 2/5** — 3B LLM tagged for agents, 1,196 likes, 8,899 downloads (observed), 4 days on radar, momentum 0.67.
- **[Scheming Assessments: Apollo Research's Embedded Evaluations Program](https://www.alignmentforum.org/posts/LFJMw7cH446fdpHpW/scheming-assessments-apollo-research-s-embedded-evaluations) · 1/5** — New Apollo Research program for embedded scheming evaluations; first seen today.
- **[AINews] GPT-6.3 Astra: OpenAI's 11th Birthday gift...](https://latent.space/p/ainews-template-substack-style-c0d3c3f9f64c1b07/) · 1/5** — Latent Space coverage of the Astra launch; first seen today.
- **[Sign in with Bluesky for Datasette...](https://simonwillison.net/2026/Dec/12/sign-in-with-bluesky/) · 1/5** — Datasette AT Protocol auth plugin; first seen today.
- **[Forensic Analysis Reveals Chip Origins of Open-Weight AI Models](https://spectrum.ieee.org/ai-model-forensics-chip-origins) · 1/5** — IEEE Spectrum piece on chip-level model forensics; first seen today.

## Action items

**Read** — [GPT-6.3 Astra benchmarks and cost claims](https://simonwillison.net/2026/Dec/11/gpt-63-astra/) to compare against your current coding-agent model spend.  
**Try** — [51bodila/awesome-chatgpt-trading](https://github.com/51bodila/awesome-chatgpt-trading) repo's paper-trading mode to see how GPT-6.3 Astra performs in a multi-agent financial workflow.  
**Track** — [cfahlgren1/oneshot-3d-bench](https://huggingface.co/datasets/cfahlgren1/oneshot-3d-bench) if you evaluate 3D reconstruction; downloads are rising (2,825 observed).

---

Collection was incomplete: hf_papers, lab_blogs.
