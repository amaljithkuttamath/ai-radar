# Reader taste: blinded editorial comparison proposal

## Purpose
A daily research intelligence assistant should help a working AI engineer decide what to investigate, try, discard, or monitor. Accuracy is necessary but not sufficient; an accurate summary that changes no decision may not earn attention.

## Fixed six outcome prompts
1. What changed since my last briefing that affects a production RAG or agent architecture?
2. Which release could realistically lower cost or latency in my stack, and what would I benchmark first?
3. Which evaluation finding challenges an assumption I currently make about reliability or safety?
4. Which popular announcement can I safely ignore, and why?
5. What experiment could I complete in 30 minutes or one afternoon, and what would count as success or failure?
6. Which emerging technique deserves monitoring rather than immediate adoption, and what evidence would trigger reconsideration?

## Taste rubric
Record pass, concern, or fail with specific textual evidence, not an invented numeric score.

| Dimension | Pass evidence | Concern or fail |
|---|---|---|
| Usefulness | Identifies a consequential engineering decision or next action. | Accurate but generic summary, no changed decision. |
| Novelty | Adds a material, substantiated difference relative to the frozen prior-knowledge packet. | Rephrases known material or mistakes freshness for novelty. |
| Opportunity cost | Helps prioritize attention; explains why to try, defer, monitor, or skip. | Treats all stories equally or prescribes expensive work without justification. |
| Calibration | Distinguishes measured results from inference, assumptions, limitations, and unknowns; cites supporting evidence. | Unsupported leap, exaggerated applicability, ambiguous metric, or missing evidence. |
| Readable, actionable output | Front-loads what changed and why it matters; gives a concrete next step and primary source. | Buries the conclusion, repeats itself, or provides a vague action. |

## Blinded protocol
Freeze and version a dated source pool and the prior-knowledge packet, including the hypothetical engineer's stack, constraints, known findings, and active decisions. Run both systems on the exact same frozen inputs for each of the six prompts. Do not refresh sources or change the packet after seeing outputs. Randomize display order independently for each pair and conceal system identity and implementation. Ask independent reviewers to select A, B, tie, or neither, give a concrete reason keyed to the rubric, and identify the decisive passage. Allow abstention rather than force a preference.

Before preferences count, check material factual claims against the frozen primary sources, including metric definitions and applicability. Mark unsupported claims, citations that do not entail claims, and unsupported action recommendations. A material unsupported leap or failed claim check blocks an otherwise attractive output from being treated as a successful recommendation; record the reason rather than hiding it in an aggregate.

Record comparative reasons, claim-check outcomes, repeated known material, concrete next actions, and whether attention was prioritized. For actual engineer participants, observe task-level outcomes such as time to a defensible decision, correct benchmark design, a useful saved experiment, or actual follow-through. Ask them what was useful versus redundant. Preserve raw judgments and disagreements, and report actual sample size and uncertainty before making broader claims.

Simulated agent preferences are an editorial proxy, not evidence that people find the output useful. A human reviewer preference establishes subjective editorial choice, not necessarily improved work; actual task outcomes and explicit real-user feedback are distinct evidence. The proposal makes no claims about current product performance and sets no fabricated numerical targets.
