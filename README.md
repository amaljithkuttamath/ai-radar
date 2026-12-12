# AI Radar

What changed in AI, in plain words. A new edition every morning, ranked by what is new and
what matters, with every link checked against its source.

[Read on the web](https://amaljithkuttamath.github.io/radar/) · [Every edition](reports/README.md)

<!-- frontpage:start -->

**Yesterday** · [This week](reports/week.md) · [This month](reports/month.md)

### New in the last two days · Sat 12 Dec

> OpenAI’s GPT-6.3 Astra launch dominates discussion with two Hacker News threads exceeding 1,400 combined points, while NVIDIA, Google, and DeepMind each published frontier-lab updates on retail assistants, eye-screening deployment, and grid optimization. A batch of 10 new arXiv papers arrives together, covering metric geometry estimation, streaming 3D Gaussian splatting, document forgery twins, historical document restoration, SystemVerilog testbench checking, forecast auditing, Chinese medical benchmarks, and recursive self-improvement regressions.

- **[Serve More Shoppers at Once: Scale Your Retail AI Assistant with NVIDIA Nemotron](https://developer.nvidia.com/blog/serve-more-shoppers-at-once-scale-your-retail-ai-assistant-with-nvidia-nemotron/)** NVIDIA published a technical guide for scaling retail AI assistants using Nemotron models, targeting third-party agent traffic.
- **[GPT-6.3 Astra](https://openai.com/index/introducing-gpt-6-3-astra/)** OpenAI announced GPT-6.3 Astra; the Hacker News thread drew 1,205 points and 686 comments.
- **[GPT-6.3 Astra is 1 point behind Claude Fable 5.2 at ~4x lower cost per task](https://artificialanalysis.ai/articles/gpt-6-3-astra-new-number-two-intelligence)** Artificial Analysis benchmarks Astra one point below Claude Fable 5.2 at roughly one-quarter the cost per task.
- **[Ambitious mechanistic estimation](https://www.alignmentforum.org/posts/eG9usfcFGtC8okkrS/ambitious-mechanistic-estimation)** ARC published a detailed framework for indefinitely scalable alignment via mechanistic estimation of model intentions.
- **[MAGE: Metric Agentic Geometry Estimation using Accidental Rulers](https://arxiv.org/abs/2612.17342)** A method that unlocks in-the-wild metric scale estimation by detecting “accidental rulers” of known size in images, avoiding synthetic data reliance.
- **[Feed-Forward Long Sequence Streaming 3D Gaussian Splatting with Token Memory Retrieval](https://arxiv.org/abs/2612.17335)** ReMemSplat introduces token-memory retrieval to streaming 3D Gaussian splatting, reducing redundant Gaussians and misalignment in long sequences.

### Still unfolding

- **[Sage-Interaction](https://arxiv.org/abs/2612.02084)** · day 11
- **[EmbodiVerse](https://arxiv.org/abs/2612.04362)** · day 10
- **[DiffusionPOND](https://arxiv.org/abs/2612.03900)** · day 10
- **[Beers](https://arxiv.org/abs/2612.03216)** · day 10

[Read the full briefing](reports/2026-12-12-digest.md) · [Every edition](reports/README.md)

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
| [Collect corpus](https://github.com/amaljithkuttamath/ai-radar/actions/runs/48710089625) | 🟢 ok | last run success |
| [Distill digest](https://github.com/amaljithkuttamath/ai-radar/actions/runs/48710172042) | 🟢 ok | last run success |
| [Watchdog](https://github.com/amaljithkuttamath/ai-radar/actions/runs/48736199714) | 🟢 ok | last run success |

Generated 2026-12-11 07:49 UTC by `scripts/health.py`.

<!-- health:end -->

</details>

**For developers:** [run it, configure it, change it](docs/developing.md) ·
[architecture and failure behavior](docs/architecture.md) ·
[independent evaluation](evals/latest.json)
