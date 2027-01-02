# Future-study redacted failure observability prototype

This is a separate prototype, not a retry authorization or a replacement for
the frozen failed study receipt. It retains the original algorithm module by
SHA-256 and does not change any ranking, relevance, corpus or query policy.
A future separately predeclared evaluation would need to pin this wrapper,
the runner, all inputs, resource caps and diagnostic policy before execution.

The isolated child sends either a complete private rank result or a failure
frame containing pinned input identities, stage and an allowlisted exception
class only; never exception text, traceback, path, corpus/question text or
partial ranks. Parent accepts only exact frame pins, phase, explicit HOLD and
consistent exit/result state. Child stage names cannot impersonate parent-only
stages. Duplicate JSON keys and nonfinite constants/float overflow are rejected
at any nested depth. Unknown exception classes collapse to
UnknownException. Malformed input pins are represented as null in parent
failure receipts, not echoed. Timeout, missing/crashed child, invalid frame,
launch and preflight failures receive parent-generated bounded diagnostics.
A failing publication emits a bounded stderr diagnostic instead; no existing
output is replaced. OS memory exhaustion, termination, abrupt power loss,
and output failures can preclude child diagnostics. A signal exit is not
identified as OOM absent separate evidence. Rank execution is one coarse
stage; failures inside the frozen runner are not further distinguished.

The child uses a dedicated process, hard 2 GiB address-space limit, bounded
output, minimal environment, temporary working directory, and the original
per-arm timing. The parent applies the 1800-second wall limit and independently
records child process peak RSS when available on Linux. This is not an OS
network sandbox or source/provider authentication. No partial rank is accepted
on failure and all dispositions remain HOLD. Successful private rank outputs
are still sensitive. Only synthetic injected faults were tested here.

Portable scope: the runner referenced by SHA-256 is not shipped in this
prototype directory. The tests exercise fabricated and injected failures, not
an end-to-end historical replay. The original failed private receipt is kept
separate; it cannot be reconstructed or retried from this package. A future
caller must independently verify and supply every authorized input and pin.
