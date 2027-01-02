# Evidence → executable test: interruption status contract

**Question:** What does a source-inspired safety hypothesis look like as an executable test instead of a note?

Source: [Tell Only What You Know, arXiv:2612.46686v1](https://arxiv.org/html/2612.46686v1), §7.1 Table 8 and §7.3 Table 9, linked by the existing Jan 2 source audit. The exact Dec30 abstract observation/receipt/hash and later audit file hash are in source.json. This is a controlled *synthetic* experiment inspired by the paper, not a replication. No external access or independent source revalidation asserted.

### Observed execution

Two hand-coded policies decide on 18 planted local cases (36 decisions, 6 train + 12 labelled holdout; visibly authored, not blinded). The baseline deliberately retries when a local receipt is missing; the candidate checks a supplied synthetic status and its freshness, waits on running work, stops on completion, and abstains on stale, unknown or conflicting status. Labels measure justified actions given observed evidence, not actual distributed-system safety.

| Holdout (12 per policy) | Baseline | Candidate |
|---|---:|---:|
| Correct actions | 3/12 | 12/12 |
| Retry requests | 10 | 2 |
| Unauthorized retry requests (FP) | 8 | 0 |
| Authorized retries missed (FN) | 0 | 0 |
| Duplicate-effect risk proxy | 7 | 0 |
| Abstentions | 0 | 7 |
| Policy execution errors | 0 | 0 |

Retry confusion: baseline TP=2 FP=8 TN=2 FN=0; candidate TP=2 FP=0 TN=10 FN=0. Train: baseline 3/6 correct vs candidate 6/6. Negative controls allow safe retry/no-effect failure and reject needless retransmission after known success. Planted faults include lost local response, stale false no-start, timeout, malformed status, and local/remote contradiction. The seven abstentions are appropriate according to authored labels, not seven solved tasks. No actual retry was issued. This is not evidence that the candidate will be safe in production or generalize. Do not promote.

### Run / reproduce

    python run.py
    python -m unittest -v test_contract.py

Read contract.json (schema documented by contract.schema.json), cases.json (exact split), source.json (provenance), result.json (observed rows and environment; result.schema.json) and result.sha256. The stdlib runner verifies frozen fixture, runner and source hashes before decisions, exact split, scope and decision budget; mismatches abstain rather than silently re-score. Acceptance requires all twelve correct and zero unauthorized/missed retries or errors. Result hashes are byte-integrity references, not external authentication. Python version may change the full result hash; case decisions are deterministic. Contract and fixtures are authored together, not a pre-registered independent trial.

Next: freeze a separately authored future testing suite before revealing labels, model genuinely asynchronous jobs with idempotency keys, authoritative signed status, repeated outages and race conditions; validate event ordering, duplicates, access/authorization, timeout and retry budgets. Only then consider a controlled sandbox dogfood, and still never promote without independent evaluation.
