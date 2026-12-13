# AI Radar

What changed in AI, in plain words. A new edition every morning, ranked by what is new and
what matters, with every link checked against its source.

[Read on the web](https://amaljithkuttamath.github.io/radar/) · [Every edition](reports/README.md)

<!-- frontpage:start -->

**Yesterday** · [This week](reports/week.md) · [This month](reports/month.md)

### New in the last two days · Sun 13 Dec

> OpenAI's GPT-6.3 Astra launch dominates the window: the model claims stronger Terminal-Bench scores than Gemini 4 Neon and Claude Fable 5.2 at one-tenth the cost per task, and it already powers a new AI trading-agent framework. Separately, a Hacker News post asserts an OpenAI proof of the Extended Riemann Hypothesis has passed Lean verification. NVIDIA published a Nemotron-based retail assistant reference, and several open datasets and models gained traction.

- **[OpenAI's proof of the Extended Riemann Hypothesis passes lean checks](https://math.mit.edu/~drew/erh/)** A Hacker News post (167 points, 99 comments) links to an MIT page claiming OpenAI has produced a Lean-verified proof of the Extended Riemann Hypothesis.
- **[Serve More Shoppers at Once: Scale Your Retail AI Assistant with NVIDIA Nemotron](https://developer.nvidia.com/blog/serve-more-shoppers-at-once-scale-your-retail-ai-assistant-with-nvidia-nemotron/)** NVIDIA published a reference architecture using Nemotron models for retail shopping assistants that sit between retailers and third-party AI agents.
- **[sous-labs/songe — A training engine for your local model, using your idle compute](https://github.com/sous-labs/songe)** A local training engine that leverages idle GPU/CPU cycles to fine-tune or continue training models on-device.
- **[GPT-6.3 Astra](https://simonwillison.net/2026/Dec/11/gpt-63-astra/)** Simon Willison summarizes OpenAI's self-reported benchmarks: GPT-6.3 Astra beats Gemini 4 Neon and Claude Fable 5.2 on Terminal-Bench 4.1 at one-tenth Fable's cost per task, with…
- **[Ambitious mechanistic estimation](https://www.alignmentforum.org/posts/eG9usfcFGtC8okkrS/ambitious-mechanistic-estimation)** ARC publishes a detailed framework for indefinitely scalable alignment via mechanistic estimation — constraining intentions of arbitrarily intelligent systems.
- **[10 years: From a landmark paper to one million AI eye screenings](https://research.google/blog/10-years-from-a-landmark-paper-to-one-million-ai-eye-screenings/)** Google Research recounts the deployment path from a 2016 diabetic retinopathy paper to over one million clinical screenings.

[Read the full briefing](reports/2026-12-13-digest.md) · [Every edition](reports/README.md)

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
| [Collect corpus](https://github.com/amaljithkuttamath/ai-radar/actions/runs/48927683163) | 🟢 ok | last run success |
| [Distill digest](https://github.com/amaljithkuttamath/ai-radar/actions/runs/48927742052) | 🟢 ok | last run success |
| [Watchdog](https://github.com/amaljithkuttamath/ai-radar/actions/runs/48946500925) | 🟢 ok | last run success |

Generated 2026-12-12 07:53 UTC by `scripts/health.py`.

<!-- health:end -->

</details>

**For developers:** [run it, configure it, change it](docs/developing.md) ·
[architecture and failure behavior](docs/architecture.md) ·
[independent evaluation](evals/latest.json)
