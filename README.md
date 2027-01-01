# AI Radar

What changed in AI, in plain words. A new edition every morning, ranked by what is new and
what matters, with every link checked against its source.

[Read on the web](https://amaljithkuttamath.github.io/radar/) · [Every edition](reports/README.md)

<!-- frontpage:start -->

**Yesterday** · [This week](reports/week.md) · [This month](reports/month.md)

### New in the last two days · Fri 1 Jan

> Researchers released a benchmark testing whether AI agents can handle real-world audio-visual professional workflows, not just answer questions. The suite includes code and a project page.

- **[Researchers benchmark AI agents on real-world audio-visual workflows](https://arxiv.org/abs/2612.48994)** Nanjing University researchers introduced OmniALE, a benchmark evaluating whether multimodal agents can independently complete professional audio-visual tasks like video editing a…
- **[SkyCUA speeds up computer-use agents with dual-speed reasoning](https://arxiv.org/abs/2612.48821)** Accio-org released SkyCUA, a framework that lets vision-language models predict clicks in one forward pass while preserving explicit reasoning on a shared backbone.
- **[LEGO SAM segments 3D LEGO models by disassembly](https://arxiv.org/abs/2612.51139)** A new method segments LEGO models into semantic parts by atomizing bricks and iteratively removing well-segmented pieces using a 2D multimodal model and 3D priors.
- **[ARM-FAT defends federated learning against adversarial attacks](https://arxiv.org/abs/2612.51060)** Researchers proposed Adaptive veRtex Mixup Federated Adversarial Training, a defense that mixes clean data representations with adversarial examples to harden distributed models.
- **[SpaceXSI and RiverAI release new frontier models](https://simonwillison.net/2026/Dec/31/grok-5-river-1/)** Simon Willison reports that SpaceXSI announced Grok 5 with internal benchmarks claiming top rankings, while RiverAI released River-1-Base on Hugging Face.

[Read the full briefing](reports/2027-01-01-digest.md) · [Every edition](reports/README.md)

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
| [Collect corpus](https://github.com/amaljithkuttamath/ai-radar/actions/runs/53182085719) | 🟢 ok | last run success |
| [Distill digest](https://github.com/amaljithkuttamath/ai-radar/actions/runs/53182167389) | 🟢 ok | last run success |
| [Watchdog](https://github.com/amaljithkuttamath/ai-radar/actions/runs/53202859781) | 🟢 ok | last run success |
| [Independent model review](https://github.com/amaljithkuttamath/ai-radar/actions/workflows/eval-judged.yml) | ⚪ unknown | no runs observed |

Generated 2027-01-01 21:52 UTC by `scripts/health.py`.

<!-- health:end -->

</details>

**For developers:** [run it, configure it, change it](docs/developing.md) ·
[architecture and failure behavior](docs/architecture.md) ·
[independent evaluation](evals/latest.json)
