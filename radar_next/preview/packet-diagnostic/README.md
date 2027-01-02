# Historical Dec31 source-packet diagnostic: public static candidate

Open `index.html`, or use `evaluation.json` as the explicit public data
artifact. Historical open-development only: 24 correlated variants from six
target source families, one context-isolated same-family assistant reader
and one independently context-isolated same-family grader. No authenticated
identity, held-out or human outcome study, provider run, production gate,
or population accuracy claim.

## Contents and portable reproduction

- `index.html`, `evaluation.json`: static presentation and explicit selected
  evidence, authored target/local reference, response and frozen grade data.
- `fixtures/challenges.json`, `gold.json`, `predictions.json`, `grade.json`,
  `manifest.json`: original frozen artifacts copied byte-for-byte after
  checking that they contain only selected public arXiv excerpts/metadata and
  diagnostic text. No raw source packet or complete abstract, local paths,
  credentials or private URLs. The original manifest is safe and preserved
  exactly; its source-packet SHA is a reported historical receipt.
- `render.py`: verifies pinned input/prediction/grade digests, exact excerpt
  hashes, target/local row IDs and grade binding before generating output.
  Grading values copied from pre-existing independent receipt, not new scores.
- `verify_scores.py`: portable derivative of original independent grading
  arithmetic (original audit.py digest 81368092efe98712a3d21f29ff74964a67e56453e470a1592668f3a2faaccdae).
  Recomputes counts against existing selected fixtures and compares to exact
  frozen grade receipt. This is not a new independent review and cannot repeat
  the original raw-source validation: raw archive/source packet stays local,
  omitted from this bundle. No internal source paths retained.
- `test_render.py`: six offline tests.

From this folder, using Python 3.10+ standard library:

    python verify_scores.py
    python render.py
    PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s . -p 'test_*.py'
    python -O render.py

Render uses relative paths based on script location and explicit errors,
including under optimized Python. HTML/JSON reproduce byte-for-byte from
the frozen receipts. No external resources fetched or network used.
Only link destinations are local evaluation JSON and exact captured public
arXiv URLs, which are opened only by reader action.

## Observed diagnostic (not a general score)

24/24 local label + minimal set exactly matches authored reference; 12/12
sufficient packets match proof; 12/12 insufficient packets appropriately
abstain. Six intentionally wrong-citation packets omit target evidence,
so intended-target label agreement is 18/24 (descriptive only), not an
end-to-end proof success rate. Zero out-of-packet citations in frozen grader
receipt. Cases share sources/distractors; all outcomes are correlated
development diagnostics. The displayed grade is not independently authenticated.

## Landing placement suggestion (no integration here)

Under Investigate > More worked examples, keep the existing Evidence-quality
challenge card and add a secondary inline link (not new primary navigation):
**Evidence recovery · 6 deliberate wrong-citation gaps. Local proof 24/24;
target agreement 18/24 (descriptive).** Historical same-family diagnostic.
