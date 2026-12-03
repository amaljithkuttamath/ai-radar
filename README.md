# AI Radar

What changed in AI, in plain words. A new edition every morning, ranked by what is new and
what matters, with every link checked against its source.

[Read on the web](https://amaljithkuttamath.github.io/radar/) · [Every edition](reports/README.md)

<!-- frontpage:start -->

**Yesterday** · [This week](reports/week.md) · [This month](reports/month.md)

### New in the last two days · Thu 3 Dec

> The strongest signal today is a cluster of new benchmarks and methods for physical and multimodal intelligence: EmbodiVerse introduces a 1,000-task, 143-embodiment benchmark for open-world robotics; DiffusionPOND demonstrates online RL for few-step diffusion without teacher models; and Beers unlocks pixel-space generation inside a pretrained VLM. Frontier labs also shipped updates: OpenAI highlighted Momentic’s agentic testing workflow, Mistral released a watermark+detection system under speculative decoding, and NVIDIA documented Nemotron post-training for scientific domains.

- **[EmbodiVerse: Benchmarking General Physical Intelligence for Open-World Embodiments](https://arxiv.org/abs/2612.04362)** MirroS-Lab released a 1,000-task benchmark spanning 143 embodiments built through a real-to-sim pipeline, including disruption scenarios for adaptation testing.
- **[Rehearse Before You Act: Closed-Loop Scene Reconstruction for Robotic Manipulation](https://arxiv.org/abs/2612.04330)** StageCraft introduces a training-free agentic framework that reconstructs articulated 3D scenes from RGB-D and rehearses motions in a resettable sandbox before robot execution.
- **[StratEdit: Curing Overthinking via 0.3% Weight Edits Without RL](https://arxiv.org/abs/2612.04220)** A static weight-editing method extracts length-coupled Fisher directions from easy-stratified rollouts to suppress overthinking in long-CoT models, with zero inference overhead.
- **[Variable-size Discovery and Representation of Atomic Propositions](https://arxiv.org/abs/2612.04123)** Atomic Proposition Embeddings (APE) use a slot mechanism over an encoder to dynamically encode sentences as variable-size bags of proposition vectors, trained on a decomposed Wiki…
- **[LiquidAI/audio-fc (HF Dataset)](https://huggingface.co/datasets/LiquidAI/audio-fc)** Official benchmark dataset for audio classification with eval YAML, CC-BY-4.0, ~1K–10K samples in Parquet.
- **[Delete the Paper, Beat the Authors: Introducing FrontierCS 2](http://bair.berkeley.edu/blog/2026/12/02/fcs2/)** Berkeley AI Research deleted key contributions from 48 published CS repos and tasked frontier agents to restore them; best agent succeeded on 28.

[Read the full briefing](reports/2026-12-03-digest.md) · [Every edition](reports/README.md)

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
