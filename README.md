# AI Radar

What changed in AI, in plain words. A new edition every morning, ranked by what is new and
what matters, with every link checked against its source.

[Read on the web](https://amaljithkuttamath.github.io/radar/) · [Every edition](reports/README.md)

<!-- frontpage:start -->

**Yesterday** · [This week](reports/week.md) · [This month](reports/month.md)

### New in the last two days · Wed 16 Dec

> Frontier labs published a wave of agentic tooling and enterprise analyses today, while researchers released a cluster of new benchmarks for surgical vision-language models, RL expert merging, and document faithfulness. The strongest signal is the convergence on dynamic evaluation: OpenAI, NVIDIA, and academic groups all framed the next bottleneck as continuous, gaming-resistant assessment rather than static leaderboards.

- **[AI use is accelerating. So is the gap between companies.](https://openai.com/index/enterprise-ai-in-2027)** OpenAI published a report showing enterprise AI use more than doubled in 2026, with agents spreading across industries.
- **[NVIDIA Nemotron 3.5 Decision Brings Fast, Accurate Decisions to AI Agents](https://developer.nvidia.com/blog/nvidia-nemotron-3-5-decision-brings-fast-accurate-decisions-to-ai-agents/)** NVIDIA released Nemotron 3.5 Decision, a model tuned for the rapid judgment calls agents make at each step.
- **[SEA: Stateful Execution Environment for Conversational Big Data Analytics](https://arxiv.org/abs/2612.24641)** Researchers introduced SEA, a stateful environment that encodes the predictable workflow of conversational data analytics.
- **[Repair or Recall? Measuring Document Faithfulness with Counterfactual PDF Perturbations](https://arxiv.org/abs/2612.24622)** A new benchmark, WikiPDF-VQA, perturbs answer-bearing cells in rendered PDFs to separate reading from recall in vision-language models.
- **[Sage Evolve: A Self-Evolving Framework Driven by Blackbox Dynamic Observation](https://arxiv.org/abs/2612.24800)** InternLM researchers released Sage Evolve, a dual-loop framework where a dynamic evaluator (Sage Atlas) continuously steers training priorities without leaking into the optimizati…
- **[VisualReasoningGym: Adaptive and Verifiable RLVR Datasets for Compositional Reasoning](https://arxiv.org/abs/2612.24740)** The paper argues visual datasets should be generative processes, with questions generated at the policy’s learning frontier during training and evaluation.

### Still unfolding

- **[FEATURED — Muse Spark Meta Model API](https://ai.meta.com/blog/introducing-muse-spark-meta-model-api/)** · day 33
- **[How Meta’s AI Models Are Powering the First Wave of Genesis Mission Projects](https://ai.meta.com/blog/genesis-mission-lawrence-berkeley-national-laboratory-segment-anything-dino/)** · day 33
- **[Sage-Interaction, an Omni Interaction Model with Agentic Task Delegation](https://arxiv.org/abs/2612.02084)** · day 15
- **[Keyrings and TextOrca: a diversity-preserving, distortion-free watermark](https://mistral.ai/news/keyrings-textorca-watermark/)** · day 14

[Read the full briefing](reports/2026-12-16-digest.md) · [Every edition](reports/README.md)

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
| [Daily digest](https://github.com/amaljithkuttamath/ai-radar/blob/main/reports/latest.md) | 🟢 ok | last digest committed 4h ago |
| [Model synthesis](https://github.com/amaljithkuttamath/ai-radar/blob/main/reports/latest.md) | 🟢 ok | latest digest carries model synthesis |
| [Eval loop](https://github.com/amaljithkuttamath/ai-radar/blob/main/evals/latest.json) | 🟡 warn | grader last committed 4h ago · tier 0 only, no model judgement |
| [Self-healing loop](https://github.com/amaljithkuttamath/ai-radar/issues?q=is%3Aissue+is%3Aopen+label%3Awatchdog) | 🟢 ok | no unanswered alarms |
| [Collect corpus](https://github.com/amaljithkuttamath/ai-radar/actions/runs/49494600857) | 🟢 ok | last run success |
| [Distill digest](https://github.com/amaljithkuttamath/ai-radar/actions/runs/49494682337) | 🟢 ok | last run success |
| [Watchdog](https://github.com/amaljithkuttamath/ai-radar/actions/runs/49532873737) | 🟢 ok | last run success |

Generated 2026-12-15 12:16 UTC by `scripts/health.py`.

<!-- health:end -->

</details>

**For developers:** [run it, configure it, change it](docs/developing.md) ·
[architecture and failure behavior](docs/architecture.md) ·
[independent evaluation](evals/latest.json)
