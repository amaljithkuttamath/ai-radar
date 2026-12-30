# AI Radar

What changed in AI, in plain words. A new edition every morning, ranked by what is new and
what matters, with every link checked against its source.

[Read on the web](https://amaljithkuttamath.github.io/radar/) · [Every edition](reports/README.md)

<!-- frontpage:start -->

**Yesterday** · [This week](reports/week.md) · [This month](reports/month.md)

### New in the last two days · Wed 30 Dec

> NAVER's HyperCLOVA X OMNI demonstrates a multimodal agent that completes 88% of web tasks on live Korean sites at under half a cent per task. The model mixes experts to handle text, images, video, and audio while calling tools.

- **[NAVER releases HyperCLOVA X OMNI multimodal agent for real-world services](https://arxiv.org/abs/2612.43893)** NAVER's Clova AI team built HyperCLOVA X OMNI, a multimodal model that acts as an agent on live services.
- **[Developer shows code beating neural networks on benchmark tasks](https://trinkle23897.github.io/beating-neural-nets/)** A developer published an interactive demo showing hand-written code outperforming neural networks on several benchmark tasks.
- **[Sphere AI Lab introduces PixelWorld for code-driven video generation](https://arxiv.org/abs/2612.47147)** Sphere AI Lab created PixelWorld, a training-free system where a language model writes code that directly outputs video frames.
- **[AI accelerates semiconductor fab investigations but engineers still diagnose root causes](https://spectrum.ieee.org/spotlight-ai-semiconductor-fab-investigations)** IEEE Spectrum reports that AI tools now speed up root-cause analysis in chip fabrication plants, though human engineers remain essential for final diagnosis.
- **[Researchers propose selection regret audit for robot policy evaluators](https://arxiv.org/abs/2612.47170)** Researchers introduced a decision-level audit for automatic evaluators that choose robot policies.

[Read the full briefing](reports/2026-12-30-digest.md) · [Every edition](reports/README.md)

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
| [Model synthesis](https://github.com/amaljithkuttamath/ai-radar/blob/main/reports/latest.md) | 🟡 warn | latest digest was assembled without a model (no key, or the backend failed) |
| [Eval loop](https://github.com/amaljithkuttamath/ai-radar/blob/main/evals/latest.json) | 🟡 warn | grader last committed 3h ago · tier 0 only, no model judgement |
| [Self-healing loop](https://github.com/amaljithkuttamath/ai-radar/issues?q=is%3Aissue+is%3Aopen+label%3Awatchdog) | 🟢 ok | no unanswered alarms |
| [Collect corpus](https://github.com/amaljithkuttamath/ai-radar/actions/runs/52585494625) | 🟢 ok | last run success |
| [Distill digest](https://github.com/amaljithkuttamath/ai-radar/actions/runs/52585620594) | 🟢 ok | last run success |
| [Watchdog](https://github.com/amaljithkuttamath/ai-radar/actions/runs/52619817081) | 🟢 ok | last run success |

Generated 2026-12-29 21:56 UTC by `scripts/health.py`.

<!-- health:end -->

</details>

**For developers:** [run it, configure it, change it](docs/developing.md) ·
[architecture and failure behavior](docs/architecture.md) ·
[independent evaluation](evals/latest.json)
