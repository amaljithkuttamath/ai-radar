# AI Radar

What changed in AI, in plain words. A new edition every morning, ranked by what is new and
what matters, with every link checked against its source.

[Read on the web](https://amaljithkuttamath.github.io/radar/) · [Every edition](reports/README.md)

<!-- frontpage:start -->

**Yesterday** · [This week](reports/week.md) · [This month](reports/month.md)

### New in the last two days · Mon 14 Dec

> OpenAI’s GPT-6.3 Astra is demonstrating striking 2D and 3D animation chops within days of general availability, while two high-traction Hacker News threads quantify the scale of LLM text output (the public internet every 15 days) and reveal an AI agent breaking HDCP 2.x encryption using keys from 303 monitors. Together they signal frontier models expanding into multimedia generation and agents acquiring unexpected offensive-security capabilities.

- **[sous-labs/songe — A training engine for your local model, using your idle compute](https://github.com/sous-labs/songe)** Sous Labs released a training engine that fine-tunes local models on idle compute.
- **[biglam/europeana-newspaper-photographs (HF Dataset)](https://huggingface.co/datasets/biglam/europeana-newspaper-photographs)** A multilingual historical newspaper photograph dataset with 75 likes and 1,460 downloads.
- **[GPT-6.3 Astra is a beast at video creation and 3D modeling](https://simonwillison.net/2026/Dec/13/astra-is-a-beast/)** OpenAI released GPT-6.3 Astra with strong 2D/3D animation and modeling capabilities.
- **[AI is writing the equivalent of the public internet every 15 days](https://www.sid.ai/research/llm-output-vs-human-text)** Research from SID.ai estimates LLM text output now matches the entire public internet volume every two weeks.
- **[AI agent cracks HDMI's HDCP 2.x encryption with keys from 303 monitors](https://mlq.ai/news/ai-agent-cracks-hdcp-2x-hdmi-encryption-using-private-keys-from-303-monitor-models/)** An AI agent extracted private keys from 303 monitor models to break HDCP 2.x encryption.
- **[ACE-Music/ACE-Music-V1-Flash (HF Model)](https://huggingface.co/ACE-Music/ACE-Music-V1-Flash)** A text-to-music model with 607 likes and 3,428 downloads on Hugging Face.

### Still unfolding

- **[Meta Muse Spark model API](https://ai.meta.com/blog/introducing-muse-spark-meta-model-api/)** · day 31
- **[Meta Genesis mission blog](https://ai.meta.com/blog/genesis-mission-lawrence-berkeley-national-laboratory-segment-anything-dino/)** · day 31
- **[Mistral Keyrings/TextOrca watermark](https://mistral.ai/news/keyrings-textorca-watermark/)** · day 12
- **[Anthropic/OpenAI joint cryptography statement](https://www.anthropic.com/news/joint-statement-cryptography)** · day 10

[Read the full briefing](reports/2026-12-14-digest.md) · [Every edition](reports/README.md)

<!-- frontpage:end -->

## Want a radar for another topic?

AI Radar is a template. Fork it, point `config/sources.yaml` at the feeds you care about,
describe your interests in `config/profile.yaml`, and add a model API key as a repository
secret. Your own radar publishes the next morning. Try it first with no keys at all:

```bash
uv sync --locked && uv run python -m radar demo
```

## How stories are picked

Each story is ranked by **importance × freshness × relevance**. Importance counts evidence
you can check (a frontier lab's own announcement, a usable artifact, a concrete result, and
traction gained recently rather than all-time totals). Freshness fades a story day by day,
so new developments lead and older ones move to "Still unfolding". Relevance follows the
interests in the profile. Details in [distill/news.py](distill/news.py).

**Sources (40+):** arXiv (machine learning, language, AI, robotics, vision), Hugging Face
papers and trending, GitHub trending, Hacker News; the labs themselves (OpenAI, Anthropic,
Google DeepMind, Google AI, Meta AI, Mistral, Microsoft Research, Apple, Amazon, NVIDIA,
AMD, Hugging Face, AWS, Berkeley AI Research, MIT); press (TechCrunch, MIT Technology
Review, IEEE Spectrum); expert writers (Simon Willison, Import AI, Latent Space,
Interconnects, One Useful Thing, Ahead of AI, Lil'Log, Eugene Yan); and policy and safety
(AI Alignment Forum, CSET). The full list is in [config/sources.yaml](config/sources.yaml).

<details>
<summary><strong>Pipeline status</strong></summary>

<!-- health:start -->

| signal | status | detail |
|---|---|---|
| [Daily digest](https://github.com/amaljithkuttamath/ai-radar/blob/main/reports/latest.md) | 🟢 ok | last digest committed 3h ago |
| [Model synthesis](https://github.com/amaljithkuttamath/ai-radar/blob/main/reports/latest.md) | 🟢 ok | latest digest carries model synthesis |
| [Eval loop](https://github.com/amaljithkuttamath/ai-radar/blob/main/evals/latest.json) | 🟡 warn | grader last committed 3h ago · tier 0 only, no model judgement |
| [Self-healing loop](https://github.com/amaljithkuttamath/ai-radar/issues?q=is%3Aissue+is%3Aopen+label%3Awatchdog) | 🟢 ok | no unanswered alarms |
| [Collect corpus](https://github.com/amaljithkuttamath/ai-radar/actions/runs/49197300837) | 🟢 ok | last run success |
| [Distill digest](https://github.com/amaljithkuttamath/ai-radar/actions/runs/49197411308) | 🟢 ok | last run success |
| [Watchdog](https://github.com/amaljithkuttamath/ai-radar/actions/runs/49219143077) | 🟢 ok | last run success |

Generated 2026-12-14 05:56 UTC by `scripts/health.py`.

<!-- health:end -->

</details>

**For developers:** [run it, configure it, change it](docs/developing.md) ·
[architecture and failure behavior](docs/architecture.md) ·
[independent evaluation](evals/latest.json)
