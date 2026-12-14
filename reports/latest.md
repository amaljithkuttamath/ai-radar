<!-- radar:nav -->
`radar`  ·  [← 2026-12-13](2026-12-13-digest.md)  ·  [index](README.md)  ·  _newest_ →
<!-- /radar:nav -->

# AI Radar — 2026-12-14

OpenAI’s GPT-6.3 Astra is demonstrating striking 2D and 3D animation chops within days of general availability, while two high-traction Hacker News threads quantify the scale of LLM text output (the public internet every 15 days) and reveal an AI agent breaking HDCP 2.x encryption using keys from 303 monitors. Together they signal frontier models expanding into multimedia generation and agents acquiring unexpected offensive-security capabilities.

## What changed

**New to radar**
- [priyankavergadia/fde-cookbook — 30 AI system design recipes for Forward Deployed Engineers](https://github.com/priyankavergadia/fde-cookbook) · 3/5
- [O2eg/prompt-and-agent-engineering — Practical guide to prompt engineering and agentic development](https://github.com/O2eg/prompt-and-agent-engineering) · 3/5
- [Luban-Agents/Luban — Composable embodied agents with observable closed-loop execution](https://github.com/Luban-Agents/Luban) · 3/5
- [RSI-Exam/RSI-Exam-1.0 (HF Dataset)](https://huggingface.co/datasets/RSI-Exam/RSI-Exam-1.0) · 3/5
- [felipebossolani/roadmap-engenharia-ia — Portuguese AI engineering roadmap from backend to production](https://github.com/felipebossolani/roadmap-engenharia-ia) · 3/5

**Climbing**
- [taskdeskdev/taskdesk — Background AI agents with your tools and logins](https://github.com/taskdeskdev/taskdesk) · 3/5 (score +1)

## Main list

### Sous-Labssonge
**[sous-labs/songe — A training engine for your local model, using your idle compute](https://github.com/sous-labs/songe) · 3/5**  
Sous Labs released a training engine that fine-tunes local models on idle compute. Matters if you run local LLMs and want continuous adaptation without cloud costs. Observed at 1,326 GitHub stars.

**[51bodila/all-uncensored-ai — Your own uncensored AI on your computer or phone](https://github.com/51bodila/all-uncensored-ai) · 3/5**  
A one-command installer picks, tunes, and runs uncensored models locally via Ollama. Matters if you need private, offline model deployment with minimal setup. Observed at 6,292 GitHub stars.

### Dataset
**[cfahlgren1/oneshot-3d-bench (HF Dataset)](https://huggingface.co/datasets/cfahlgren1/oneshot-3d-bench) · 3/5**  
A benchmark dataset for one-shot text-to-3D generation with 284 likes and 3,054 downloads. Matters if you evaluate or train 3D generation models.

**[biglam/europeana-newspaper-photographs (HF Dataset)](https://huggingface.co/datasets/biglam/europeana-newspaper-photographs) · 2/5**  
A multilingual historical newspaper photograph dataset with 75 likes and 1,460 downloads. Matters if you train vision-language models on archival or multilingual visual data.

### Other
**[GPT-6.3 Astra is a beast at video creation and 3D modeling](https://simonwillison.net/2026/Dec/13/astra-is-a-beast/) · 2/5**  
OpenAI released GPT-6.3 Astra with strong 2D/3D animation and modeling capabilities. Matters if you build multimedia generation pipelines or evaluate frontier model video skills.

**[AI is writing the equivalent of the public internet every 15 days](https://www.sid.ai/research/llm-output-vs-human-text) · 2/5**  
Research from SID.ai estimates LLM text output now matches the entire public internet volume every two weeks. Matters if you track data provenance, training data exhaustion, or synthetic content detection. 354 HN points observed.

**[AI agent cracks HDMI's HDCP 2.x encryption with keys from 303 monitors](https://mlq.ai/news/ai-agent-cracks-hdcp-2x-hdmi-encryption-using-private-keys-from-303-monitor-models/) · 2/5**  
An AI agent extracted private keys from 303 monitor models to break HDCP 2.x encryption. Matters if you work on hardware security, content protection, or adversarial AI capabilities. 433 HN points observed.

**[ACE-Music/ACE-Music-V1-Flash (HF Model)](https://huggingface.co/ACE-Music/ACE-Music-V1-Flash) · 2/5**  
A text-to-music model with 607 likes and 3,428 downloads on Hugging Face. Matters if you need fast music generation for prototypes or creative tools.

**[thinkingmachines/Inkling-2-Mini-Base (HF Model)](https://huggingface.co/thinkingmachines/Inkling-2-Mini-Base) · 2/5**  
A small MoE vision-language model (image-text-to-text) with 295 likes and 3,052 downloads. Matters if you deploy efficient multimodal models on constrained hardware.

## Still developing
- [Anthropic risk report updates](https://www.anthropic.com/news/risk-report-updates) — lab release, tracked 4 days
- [Anthropic/OpenAI joint cryptography statement](https://www.anthropic.com/news/joint-statement-cryptography) — lab release, tracked 10 days
- [Mistral Keyrings/TextOrca watermark](https://mistral.ai/news/keyrings-textorca-watermark/) — lab release, tracked 12 days
- [Mistral Crash Dynamics](https://mistral.ai/news/mistral-crash-dynamics/) — lab release, tracked 11 days
- [Meta Muse Spark model API](https://ai.meta.com/blog/introducing-muse-spark-meta-model-api/) — lab release, tracked 33 days
- [Meta Genesis mission blog](https://ai.meta.com/blog/genesis-mission-lawrence-berkeley-national-laboratory-segment-anything-dino/) — lab release, tracked 33 days
- [Latent Space GPT-6.3 Astra coverage](https://latent.space/p/ainews-template-substack-style-c0d3c3f9f64c1b07/) — tracked 2 days
- [Apollo Research scheming assessments](https://www.alignmentforum.org/posts/LFJMw7cH446fdpHpW/scheming-assessments-apollo-research-s-embedded-evaluations) — tracked 2 days
- [IEEE Spectrum AI model forensics](https://spectrum.ieee.org/ai-model-forensics-chip-origins) — tracked 2 days
- [shot-scraper video for agents](https://simonwillison.net/2026/Dec/13/shot-scraper-video/) — new, score 1

## Action items
- **Try:** [sous-labs/songe](https://github.com/sous-labs/songe) for local model fine-tuning on idle compute.
- **Read:** [Simon Willison’s GPT-6.3 Astra hands-on](https://simonwillison.net/2026/Dec/13/astra-is-a-beast/) for video/3D prompting patterns.
- **Track:** HDCP 2.x break implications for hardware-rooted trust in AI systems — [mlq.ai coverage](https://mlq.ai/news/ai-agent-cracks-hdcp-2x-hdmi-encryption-using-private-keys-from-303-monitor-models/).

---

Collection was incomplete: hf_papers, lab_blogs.
