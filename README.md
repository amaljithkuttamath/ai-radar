# AI Radar

What changed in AI, in plain words. A new edition every morning, ranked by what is new and
what matters, with every link checked against its source.

[Read on the web](https://amaljithkuttamath.github.io/radar/) · [Every edition](reports/README.md)

<!-- frontpage:start -->

**Yesterday** · [This week](reports/week.md) · [This month](reports/month.md)

### New in the last two days · Wed 2 Dec

> The strongest signal today is the emergence of agent harnesses that strip away hard-coded presets: Microsoft’s Freehand argues that frontier models no longer need prompts, tool suites, or timeout rules baked in, while Berkeley’s FrontierCS 2 shows agents can now recover deleted key contributions from 28 of 48 CS papers. Meanwhile, NVIDIA and Google DeepMind released open infrastructure for physical AI sensing and scientific literature verification respectively, and InternLM’s Sage-Interaction demonstrates full-duplex communication with asynchronous task delegation.

- **[Sage-Interaction, an Omni Interaction Model with Agentic Task Delegation](https://arxiv.org/abs/2612.02084)** InternLM released an omni interaction model that combines full-duplex communication with agentic task delegation through asynchronous background execution, trained via a role-play…
- **[Freehand: The Bitter Lesson Comes to Agent Harnesses](https://arxiv.org/abs/2612.02442)** Microsoft introduced a general-purpose agent harness that removes preset prompts, tool suites, timeout rules, and memory compaction decisions, letting frontier models decide how t…
- **[Delete the Paper, Beat the Authors: Introducing FrontierCS 2](http://bair.berkeley.edu/blog/2026/12/02/fcs2/)** Berkeley AI Research benchmarked frontier agents on 48 published CS papers with key contributions deleted; the best agent recovered 28 of them, with the top three within a point o…
- **[Scaling Data Processing for Agentic Workloads with NVIDIA Reference Architecture](https://developer.nvidia.com/blog/scaling-data-processing-for-agentic-workloads-with-nvidia-reference-architecture/)** NVIDIA published a reference architecture for scaling data processing pipelines that feed proprietary enterprise knowledge to agentic workloads.
- **[NVIDIA’s Justin Boitano: Building the Technology Foundation for Safe, Secure Agents](https://blogs.nvidia.com/blog/gtc-washington-dc-justin-boitano-agents-security/)** NVIDIA’s VP of Enterprise outlined infrastructure controls built specifically for agents, emphasizing that trust requires agent-native security primitives.
- **[Accurate scientific data curation and citation verification with Google Antigravity](https://deepmind.google/blog/scientific-data-curation-citation-verification-with-google-antigravity/)** Google DeepMind launched Antigravity, a system that turns scientific papers into curated datasets and verified manuscripts with citation checking.

### Still unfolding

- **[Mixture-of-Loops Transformer](https://arxiv.org/abs/2611.34923)** · day 7
- **[Sage-Med: Scaling Medical Multimodal Intelligence](https://arxiv.org/abs/2611.34575)** · day 7
- **[Red2076-arch/waifu2x-image-upscaler-windows](https://github.com/Red2076-arch/waifu2x-image-upscaler-windows)** · day 6
- **[ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF (HF Model)](https://huggingface.co/ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF)** · day 6

[Read the full briefing](reports/2026-12-02-digest.md) · [Every edition](reports/README.md)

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
| [Daily digest](https://github.com/amaljithkuttamath/ai-radar/blob/main/reports/latest.md) | 🟢 ok | last digest committed 6h ago |
| [Model synthesis](https://github.com/amaljithkuttamath/ai-radar/blob/main/reports/latest.md) | 🟢 ok | latest digest carries model synthesis |
| [Eval loop](https://github.com/amaljithkuttamath/ai-radar/blob/main/evals/latest.json) | 🟡 warn | grader last committed 6h ago · tier 0 only, no model judgement |
| [Self-healing loop](https://github.com/amaljithkuttamath/ai-radar/issues?q=is%3Aissue+is%3Aopen+label%3Awatchdog) | 🟢 ok | no unanswered alarms |
| [Collect corpus](https://github.com/amaljithkuttamath/ai-radar/actions/runs/46540214493) | 🟢 ok | last run success |
| [Distill digest](https://github.com/amaljithkuttamath/ai-radar/actions/runs/46540303966) | 🟢 ok | last run success |
| [Watchdog](https://github.com/amaljithkuttamath/ai-radar/actions/runs/46582874551) | 🟢 ok | last run success |

Generated 2026-12-01 06:13 UTC by `scripts/health.py`.

<!-- health:end -->

</details>

**For developers:** [run it, configure it, change it](docs/developing.md) ·
[architecture and failure behavior](docs/architecture.md) ·
[independent evaluation](evals/latest.json)
