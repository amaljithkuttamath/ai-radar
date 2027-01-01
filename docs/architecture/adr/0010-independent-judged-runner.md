# ADR-0010. Restore independent model review with a visible scheduled runner

**Status: proposed; owner review required.** Amends ADR-0003's choice of an external scheduled task.

The Dec 31 2026 eval and thirty latest trend rows are deterministic-only.
The external scheduler no longer produces model judgments. At the same time, the
old judge asks for coverage and runtime/architecture scores from digest prose
without source or runtime evidence. Neither problem is fixed by a green tier-0 run.

## Decision proposed

A separate GitHub Actions workflow, on its own clock at 22:30 UTC and manually
dispatchable, checks a committed publication independently of distill's success.
It shares the existing OpenRouter credential and the same provider, not the
synthesis model family; only catalog-confirmed free routes are eligible. It has
its own run history and minimal repository write permission. This trades some of
ADR-0003's host/credential isolation for observability and reliability. It is not
independence from the GitHub platform itself or proof of editorial accuracy.
If the owner wants a separate credential, a future isolated external runner can
invoke the same entry point.

Publication records provider-reported synthesis identity for the exact hashed
report. The runner verifies that hash against both the dated and latest report,
refuses unknown authors, and checks the judge's reported family. Legacy manual
recovery needs an explicitly verified model and hash; current configuration
cannot prove an old author. Failure to obtain a model review is a visible failed
job, not an invented score. Tier zero remains valid and operational.

The model reviews A1-A4 only, within the evidence supplied (A2 citation presentation
and link status, not verifying the factual contents of every source). A5 and
X1/X2/X4/X5 remain unassessed. X3 is measured from age. No full-rubric total is
published or used to auto-tune. The review is bound to exact input hashes and
verbatim digest evidence. A partial review cannot be overwritten by tier zero.
A source-grounded claim audit, independent coverage benchmark and rendered UI /
fault-isolation checks remain separate next tasks, not simulated by the model.

## Validation

Run the offline suite, test author and receipt mismatches, verify a live free
judge response (provider identity, digest hash, evidence quotes), and confirm
no production state writes during a smoke test. Preserve the genuine warnings
on labeled fallback reports. Do not call the self-evolution loop operational
until a proposed improvement beats a held-out, independent evaluation and its
result is recorded; changes outside the existing automatic approval class
require owner review.

The temporary PR-only read-only smoke test verified control flow with the
existing credential but did not produce a judgment: runs 53155053580 and
53155250020 returned HTTP 429 for all attempted eligible models. The proposed
production workflow therefore has no PR trigger. On a strict-free 429, the
runner logs only allowlisted limit source and retry hints and stops on
unknown/shared/explicit wait limits; it may try another eligible model only
on a confirmed upstream shared-pool limit without a wait hint. No paid route
is selected. See [OpenRouter rate limits](https://openrouter.ai/docs/api_reference/limits).
The next verification must be a separately authorized invocation or a later
scheduled run, not an immediate repeated request. This remains pending.

The first [quality and taste development case](../../quality-and-taste.md)
uses source-checked structured claims and actual reader task observations.
It does not replace the independent model review or prove generalization.
