# AI Radar

What changed in AI, in plain words. A new edition every morning, ranked by what is new and
what matters, with every link checked against its source.

[Read on the web](https://amaljithkuttamath.github.io/radar/) · [Every edition](reports/README.md)

<!-- frontpage:start -->

**Yesterday** · [This week](reports/week.md) · [This month](reports/month.md)

### New in the last two days · Fri 25 Dec

> Today's top 5 stories, in ranked order. No model was available to explain them, so the descriptions are quoted from the sources.

- **[RSIBench: Can AI Agents Improve Their Own Harnesses?](https://arxiv.org/abs/2612.41450)** Recursive self-improvement (RSI) rests on a simple loop: an AI system improves itself, and each updated version repeats the process.
- **[3DGameAgentBench: Evaluating Coding Agents under Changing Game Requirements](https://arxiv.org/abs/2612.41291)** Coding agents can now turn natural language descriptions into playable 3D games.
- **[Organizational AGI: From Autonomous Agents to Self-Evolving Organizations](https://arxiv.org/abs/2612.31967)** Human civilization achieves major breakthroughs in science, engineering, and global commerce not through isolated individuals, but through lasting organizations whose clear roles,…
- **[PixRenderer: VAE-Free Streaming Generative Reference Rendering](https://arxiv.org/abs/2612.41443)** Generative reference renderers turn the rough output of a game engine or simulator into photorealistic video.
- **[RSI-Galaxy: Evolve, Scale and Internalize Harness for General Agents](https://arxiv.org/abs/2612.41368)** Reliable execution of long-horizon LLM agents in complex tool-use environments depends decisively on the surrounding agent harness - the scaffold governing prompts, planning, tool…

[Read the full briefing](reports/2026-12-25-digest.md) · [Every edition](reports/README.md)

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
| [Collect corpus](https://github.com/amaljithkuttamath/ai-radar/actions/runs/51634738353) | 🟢 ok | last run success |
| [Distill digest](https://github.com/amaljithkuttamath/ai-radar/actions/runs/51634879142) | 🟢 ok | last run success |
| [Watchdog](https://github.com/amaljithkuttamath/ai-radar/actions/runs/51661343241) | 🟢 ok | last run success |

Generated 2026-12-24 20:54 UTC by `scripts/health.py`.

<!-- health:end -->

</details>

**For developers:** [run it, configure it, change it](docs/developing.md) ·
[architecture and failure behavior](docs/architecture.md) ·
[independent evaluation](evals/latest.json)
