# AI Radar

What changed in AI, in plain words. A new edition every morning, ranked by what is new and
what matters, with every link checked against its source.

[Read on the web](https://amaljithkuttamath.github.io/radar/) · [Every edition](reports/README.md)

<!-- frontpage:start -->

**Yesterday** · [This week](reports/week.md) · [This month](reports/month.md)

### New in the last two days · Fri 4 Dec

> A wave of new agentic benchmarks and long-horizon world-model evaluations dominates the last 48 hours: six papers introduce testbeds that measure tool use, protein folding, navigation over hours, and city-scale simulation. In parallel, video diffusion distillation advances with AnyFlow 2.0, and an embodied-agent post-training harness (EviPilot) demonstrates evidence-grounded control. Two carryovers — EmbodiVerse and DiffusionPOND — are climbing sharply on traction.

- **[Agentic Geometric Perception](https://arxiv.org/abs/2612.06322)** Researchers introduce a paradigm where agents dynamically compose perception tools, inspect intermediate results, and adapt strategies for 3D structure-from-motion tasks instead o…
- **[Dream-Folding-Bench: Can Coding Agents Fold Proteins on Their Own?](https://arxiv.org/abs/2612.05675)** A new benchmark asks coding agents to predict all-atom protein structures under fixed time budgets across standardized targets, measuring reliability of general-purpose agents on…
- **[WBench-Long: Benchmarking Interactive World Models from Minute to Hour](https://arxiv.org/abs/2612.05396)** 840 first-person navigation sessions across 120 environments, durations 1–60 minutes, with metrics for pose drift and revisit verification.
- **[Seoul World Model 2: Agentic Simulation of a Real City from Ground to Sky](https://arxiv.org/abs/2612.05086)** An agentic world model that decides viewpoint and altitude for city-scale scenarios (floods, fallen trees) rather than relying on user-specified camera paths.
- **[EmbodiVerse: Benchmarking General Physical Intelligence for Open-World Embodiments](https://arxiv.org/abs/2612.04362)** Carryover climbing hard: 1,000 tasks spanning 143 embodiments derived from real-world scenarios, now at 215 HF upvotes and 98 GitHub stars (traction delta +3.04).
- **[Toward a Science of RL Dynamics: Introducing Trait Selection Decomposition](https://www.alignmentforum.org/posts/E9autEXtf8kfaGhg8/toward-a-science-of-rl-dynamics-introducing-trait-selection)** Apollo Research releases a framework decomposing RL dynamics into interpretable traits, with data and code on Hugging Face and GitHub.

[Read the full briefing](reports/2026-12-04-digest.md) · [Every edition](reports/README.md)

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
| [Collect corpus](https://github.com/amaljithkuttamath/ai-radar/actions/runs/47111385703) | 🟢 ok | last run success |
| [Distill digest](https://github.com/amaljithkuttamath/ai-radar/actions/runs/47111536757) | 🟢 ok | last run success |
| [Watchdog](https://github.com/amaljithkuttamath/ai-radar/actions/runs/47157146558) | 🟢 ok | last run success |

Generated 2026-12-03 17:33 UTC by `scripts/health.py`.

<!-- health:end -->

</details>

**For developers:** [run it, configure it, change it](docs/developing.md) ·
[architecture and failure behavior](docs/architecture.md) ·
[independent evaluation](evals/latest.json)
