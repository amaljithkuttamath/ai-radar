# AI Radar

What changed in AI, in plain words. A new edition every morning, ranked by what is new and
what matters, with every link checked against its source.

[Read on the web](https://amaljithkuttamath.github.io/radar/) · [Every edition](reports/README.md)

<!-- frontpage:start -->

**Yesterday** · [This week](reports/week.md) · [This month](reports/month.md)

### New in the last two days · Sat 5 Dec

> The strongest signal today is the EmbodiVerse benchmark, a 1,000-task suite across 143 embodiments for evaluating physical AI in open-world conditions, backed by 215 HF upvotes and 107 GitHub stars. Parallel verification efforts appear in BAIR’s FantasticML platform for expert-validated ML progress and the joint Anthropic–OpenAI disclosure of mathematical weaknesses in deployed cryptography. Agentic tooling also surfaced: OpenAI released mcpfs (MCP filesystem servers), a Blender MCP addon hit 781 stars in one day, and Seoul World Model 2 advances city-scale simulation with agentic viewpoint selection.

- **[Fantastic ML Discoveries and Where to Find Them](https://bair.berkeley.edu/blog/2026/12/05/fantasticml/)** BAIR launched FantasticML, an expert-verified leaderboard and platform for tracking reproducible ML progress, addressing the verification gap that lets LLM claims go unchecked.
- **[BAIR at NeurIPS 2026](https://bair.berkeley.edu/blog/2026/12/04/bair-at-neurips-2026/)** BAIR published its NeurIPS 2026 paper index with categories for interpretability, sparse autoencoders, and probing.
- **[Seoul World Model 2: Agentic Simulation of a Real City from Ground to Sky](https://arxiv.org/abs/2612.05086)** NAVER AI extended its city-scale world model with agentic viewpoint selection—choosing aerial or ground perspectives based on scenario semantics (floods vs.
- **[OpenAI mcpfs: MCP Filesystem Tools](https://github.com/openai/mcpfs)** OpenAI released MCP filesystem servers (read, write, list, glob) as a reference implementation for the Model Context Protocol.
- **[okimesem1983/blender-ai-mcp-addon](https://github.com/okimesem1983/blender-ai-mcp-addon)** A Blender addon exposing an MCP server for visual chat, scene manipulation, and multi-agent workflows, compatible with ChatGPT, Claude, Gemini, Ollama, and OpenCode.
- **[Joint statement from Anthropic and OpenAI on recent advances in cryptography](https://www.anthropic.com/news/joint-statement-cryptography)** Both labs independently found mathematical weaknesses in widely deployed cryptography during unreleased model testing; the flaws are not in NIST post-quantum standards and pose no…

### Still unfolding

- **[EmbodiVerse: Benchmarking General Physical Intelligence for Open-World Embodiments](https://arxiv.org/abs/2612.04362)** · day 3
- **[DiffusionPOND: Scalable and Online Reinforcement Learning for Few-step Diffusion Models](https://arxiv.org/abs/2612.03900)** · day 3
- **[LiquidAI/audio-fc](https://huggingface.co/datasets/LiquidAI/audio-fc)** · day 3
- **[Mistral Keyrings & TextOrca watermark](https://mistral.ai/news/keyrings-textorca-watermark/)** · day 3

[Read the full briefing](reports/2026-12-05-digest.md) · [Every edition](reports/README.md)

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
| [Collect corpus](https://github.com/amaljithkuttamath/ai-radar/actions/runs/47409209605) | 🟢 ok | last run success |
| [Distill digest](https://github.com/amaljithkuttamath/ai-radar/actions/runs/47409344223) | 🟢 ok | last run success |
| [Watchdog](https://github.com/amaljithkuttamath/ai-radar/actions/runs/47436733581) | 🟢 ok | last run success |

Generated 2026-12-04 22:48 UTC by `scripts/health.py`.

<!-- health:end -->

</details>

**For developers:** [run it, configure it, change it](docs/developing.md) ·
[architecture and failure behavior](docs/architecture.md) ·
[independent evaluation](evals/latest.json)
