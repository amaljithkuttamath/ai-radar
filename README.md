# AI Radar

What changed in AI, in plain words. A new edition every morning, ranked by what is new and
what matters, with every link checked against its source.

[Read on the web](https://amaljithkuttamath.github.io/radar/) · [Every edition](reports/README.md)

<!-- frontpage:start -->

**Yesterday** · [This week](reports/week.md) · [This month](reports/month.md)

### New in the last two days · Fri 11 Dec

> Three frontier labs shipped benchmark and tooling updates: Apple released ASTRA-bench, a 2,413-scenario agent benchmark grounded in longitudinal personal context; Amazon found ~40% of AutomationBench's 600 public tasks have verifier or instruction defects; NVIDIA published MockOptix to let AI coding agents refactor OptiX applications without GPU hardware. Meanwhile, Qwen-SVG hit the Hacker News front page (675 points) and a wave of new agent infrastructure papers appeared — PicoVMs for deterministic VM snapshots, PyRUA-Coder's code-based robot actions, and C³-Edit's systematic image-editing benchmark.

- **[Shoring up the AutomationBench benchmark](https://www.amazon.science/blog/shoring-up-the-automationbench-benchmark)** Amazon Science published an audit showing roughly 40% of AutomationBench's 600 public tasks contain verifier or instruction defects requiring modification.
- **[ASTRA-bench: Evaluating Tool-Use Agent Reasoning and Action Planning with Personal User Context](https://machinelearning.apple.com/research/astra-bench)** Apple introduced a 2,413-scenario benchmark that unifies time-evolving personal context, an interactive toolbox, and multi-step reasoning across four longitudinal personas.
- **[C³-Edit: Rethinking Complex Instruction-Guided Image Editing across Scenes, Constraints, and Compositions](https://arxiv.org/abs/2612.16893)** VisionXLab released C³-Edit Bench, 1,300 tasks across four difficulty tiers evaluating scene complexity, fine-grained constraints, and operation compositions with atomic checklist…
- **[Current Data and Evaluation Practice Fail to Show Whether Content-Based Detection of LLM-Era Bots Works](https://arxiv.org/abs/2612.16595)** Study demonstrates that AI detectors reliable on long text collapse on short social-media posts, and that multimodal bot detectors lack validated evaluation protocols.
- **[Develop NVIDIA OptiX Applications Faster with MockOptix](https://developer.nvidia.com/blog/develop-nvidia-optix-applications-faster-with-mockoptix/)** NVIDIA released MockOptix, a CPU-only shim that lets AI coding agents refactor OptiX ray-tracing code without GPU hardware.
- **[PyRUA-Coder 1.0: Towards a Real-Time Open-World Robot-Use Agent](https://arxiv.org/abs/2612.17172)** Proposes Residual Contextual Reasoning (RCR) using code-based action representations instead of end-effector poses, arguing executable code inherently captures spatial-temporal lo…

[Read the full briefing](reports/2026-12-11-digest.md) · [Every edition](reports/README.md)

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
| [Collect corpus](https://github.com/amaljithkuttamath/ai-radar/actions/runs/48446502394) | 🟢 ok | last run success |
| [Distill digest](https://github.com/amaljithkuttamath/ai-radar/actions/runs/48446608336) | 🟢 ok | last run success |
| [Watchdog](https://github.com/amaljithkuttamath/ai-radar/actions/runs/48479525801) | 🟢 ok | last run success |

Generated 2026-12-10 05:59 UTC by `scripts/health.py`.

<!-- health:end -->

</details>

**For developers:** [run it, configure it, change it](docs/developing.md) ·
[architecture and failure behavior](docs/architecture.md) ·
[independent evaluation](evals/latest.json)
