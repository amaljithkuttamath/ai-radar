# AI Radar

What changed in AI, in plain words. A new edition every morning, ranked by what is new and
what matters, with every link checked against its source.

[Read on the web](https://amaljithkuttamath.github.io/radar/) · [Every edition](reports/README.md)

<!-- frontpage:start -->

**Yesterday** · [This week](reports/week.md) · [This month](reports/month.md)

### New in the last two days · Tue 15 Dec

> OpenAI and Anthropic published joint guidance on AI liability insurance and cryptography standards, while NVIDIA outlined infrastructure investment priorities as models improve. A wave of new agent benchmarks (AS1Bench, RuleReveal, SWE-Quant) and robotics papers (Bayesian-RUA, MARCS, ScaleMore) signals a shift toward evaluating decision-making over raw capability. Meanwhile, open-source tools like freefall (551★) and keytremor (264★) demonstrate macOS voice/screen agents and hardware side-channel attacks respectively.

- **[What Should Companies Invest in When AI Models Keep Getting Better?](https://blogs.nvidia.com/blog/investing-when-models-keep-getting-better/)** NVIDIA’s Nemotron Labs series argues that as model quality rises, competitive advantage shifts to data flywheels, evaluation infrastructure, and hardware-aware optimization rather…
- **[Is insurance the answer?](https://openai.com/index/is-insurance-the-answer)** Dean Ball explores how insurers could use independent assessments to price the risk of losing control of frontier AI agents inside research labs.
- **[Ollive AI keeps agents in check with the Decisions API and Codex](https://openai.com/business/customer-stories/ollive-ai-decisions-api)** Ollive AI builds an insurance layer for AI liability using OpenAI’s Decisions API to flag potential violations and Codex to test fixes automatically.
- **[Discover Reusable MIP Algorithms with Coding Agents and NVIDIA cuOpt](https://developer.nvidia.com/blog/discover-reusable-mip-algorithms-with-coding-agents-and-nvidia-cuopt/)** NVIDIA shows coding agents discovering mixed-integer programming formulations and tuning cuOpt solver parameters, producing reusable algorithm components.
- **[walidboulanouar/freefall — The #1 open-source alternative to OpenAI Skydive. Talk, it clicks. Voice + screen agent for macOS that works with any model.](https://github.com/walidboulanouar/freefall)** A macOS voice-and-screen agent that clicks, types, and navigates any application using local or remote models, positioned as an open alternative to OpenAI’s Skydive.
- **[Wait till AI turns its attention to papers in the humanities and social sciences](https://news.ycombinator.com/item?id=50894420)** Hacker News discussion (166 points, 217 comments) on Paul Graham’s tweet about LLMs transforming humanities research, surfacing workflow ideas and tooling gaps.

### Still unfolding

- **[FEATURED](https://ai.meta.com/blog/introducing-muse-spark-meta-model-api/)** · day 32
- **[How Meta’s AI Models Are Powering the First Wave of Genesis Mission Projects](https://ai.meta.com/blog/genesis-mission-lawrence-berkeley-national-laboratory-segment-anything-dino/)** · day 32
- **[Keyrings and TextOrca: a diversity-preserving, distortion-free watermark](https://mistral.ai/news/keyrings-textorca-watermark/)** · day 13
- **[Joint statement from Anthropic and OpenAI on recent advances in cryptography](https://www.anthropic.com/news/joint-statement-cryptography)** · day 11

[Read the full briefing](reports/2026-12-15-digest.md) · [Every edition](reports/README.md)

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
| [Collect corpus](https://github.com/amaljithkuttamath/ai-radar/actions/runs/49197300837) | 🟢 ok | last run success |
| [Distill digest](https://github.com/amaljithkuttamath/ai-radar/actions/runs/49197411308) | 🟢 ok | last run success |
| [Watchdog](https://github.com/amaljithkuttamath/ai-radar/actions/runs/49219143077) | 🟢 ok | last run success |

Generated 2026-12-14 05:56 UTC by `scripts/health.py`.

<!-- health:end -->

</details>

**For developers:** [run it, configure it, change it](docs/developing.md) ·
[architecture and failure behavior](docs/architecture.md) ·
[independent evaluation](evals/latest.json)
