# Blood shadow kernel: candidate, not a production dependency

Status: original Blood sketch only; not compiled, executed, installed, or benchmarked. The Python reference executed successfully: 60,073 exhaustive synthetic comparisons (59,049 small cases + 1,024 combination cases at unsigned boundaries). The one-million-record synthetic workload prints `2000476`. The input type is already normalized u64 numbers: source length, start and end byte offsets, prior budget usage and budget cap. The classifier rejects invalid prior budget, empty/reversed/out-of-bounds spans, and oversize additions, in that order. Subtraction keeps the real decision safe against unsigned addition overflow. The property test uses only small values so the independent additive reference cannot overflow. Byte allocation is not LLM token estimation, UTF-8 boundary check, content verification, receipt auth, hash validation or complete Radar gating.

## Run the Python-only checks

From this directory, run `python3 -B -m unittest discover -s . -p 'test_reference.py' -v` or `python3 -B test_reference.py`. Three tests exercise the fixed statuses, exhaustive independent Python oracle (60,073 cases) and one-million-record checksum. These tests use only the Python standard library and make no network calls. They do not run Blood or assert parity with it. `main.blood` is an original, uncompiled candidate, not copied compiler or upstream code. The source and tests are standalone; there is no dependency on Radar data or project installation.

## Pinned external evidence

- [Release v0.0.30](https://github.com/anomalyco/blood/releases/tag/v0.0.30): Jan 1, 2027, immutable release, source commit `c28f09053cb2fdabfd3bd6ee6aa8222ad3614309`. [Asset metadata](https://github.com/anomalyco/blood/releases/expanded_assets/v0.0.30) independently displays the matching release-page digests and 130 MB x86_64 archive size; attestation listed but not fetched or validated. One producer, not an independent security audit.
- Linux archive URL: `https://github.com/anomalyco/blood/releases/download/v0.0.30/blood-0.0.30-linux-x86_64.tar.gz` SHA-256 `634709a5df3dcea0b6922ad6d48c426cfe92987f1457c4a13e678ab4915cf1ab`.
- Checksums URL `https://github.com/anomalyco/blood/releases/download/v0.0.30/SHA256SUMS.txt`, file SHA-256 `7746e7df2d132303e6f170b25d3f9be24db274abfa9dc05f87a4b2a19cd5f71f`.
- [Pinned README](https://github.com/anomalyco/blood/blob/c28f09053cb2fdabfd3bd6ee6aa8222ad3614309/README.md), [pinned skill](https://github.com/anomalyco/blood/blob/c28f09053cb2fdabfd3bd6ee6aa8222ad3614309/skills/blood/SKILL.md), [CLI workflow](https://github.com/anomalyco/blood/blob/c28f09053cb2fdabfd3bd6ee6aa8222ad3614309/docs/compiler-workflow.md), [security limitations](https://github.com/anomalyco/blood/blob/c28f09053cb2fdabfd3bd6ee6aa8222ad3614309/.github/SECURITY.md). Skill at the release commit says its syntax examples were matched to 0.0.29; this is why compiler smoke test matters.

## Approval-gated future smoke test, no installer

Only in a separately approved disposable VM/container (nonroot, no network at runtime, no host mounts except synthetic input copied in, no credentials/tokens/private corpus, no Docker socket). Use x86_64 with AVX2/BMI etc, glibc≥2.27 and Clang≥16; current scratch has glibc 2.41 and those CPU flags but no `clang`, `ld.lld` or `blood` on PATH. Use a trusted pre-provisioned image; do not install into the user's system. For macOS native UI the requirement is Apple Silicon macOS 15+ with Apple Clang17+/Clang18+; Linux UI adds Clang19+, Vulkan, wgpu-native and OS graphics libraries. The first test avoids all UI/network/native extension packages.

Separate retrieval stage: fetch named immutable assets through approved public download, constrain redirect targets to official GitHub release storage, cap bytes and time. Compare both files independently to the exact publisher digests above with trusted `sha256sum -c` (pinned literal expected value, not just whatever appeared in downloaded checksum). Check exact archive record in the checksums file and, if feasible, verify GitHub release attestation against repo identity/tag/digest with a trusted verifier. No archive bytes downloaded here; no authenticity or signature claim. Inspect members before extraction; reject absolute, traversal and unsafe link/device entries, bound compressed/uncompressed size and file count, extract to new nonroot VM path without ownership/privilege preservation. Official archive contains executable `blood` and adjacent `std-store/sysroot.k2`. Avoid downloaded build cache, third-party packages, FFI, auto-update and all untrusted repo commands.

Once approved and isolated, set fresh HOME/XDG_CACHE_HOME/BLOOD_CACHE_DIR (absolute outside project), explicit isolated `BLOOD_DB`, `BLOOD_TOOLCHAIN=local`, `BLOOD_CC` absolute trusted Clang, no inherited credentials, no toolchain auto-download. Network denied externally: compiler settings are not security boundaries. Resource/time limits, no privileges, no real source data. Then, proposed smoke sequence, **not run**:

```
/isolated/toolchain/blood --version  # require exact 0.0.30
/isolated/toolchain/blood new /isolated/project
# replace generated main.blood with the original candidate; inspect manifest for no external deps
cd /isolated/project
/isolated/toolchain/blood --frozen check
/isolated/toolchain/blood --frozen lint
/isolated/toolchain/blood --frozen test --engine vm --seeds 0:64
/isolated/toolchain/blood --frozen test --engine native --seeds 0:64
/isolated/toolchain/blood --frozen build --release -o /isolated/bin/kernel
/isolated/bin/kernel  # expect exactly 2000476 + newline
python3 reference.py --test
python3 reference.py  # expected same workload output
```

Inspect actual CLI help and generated layout before execution. Fix compiler diagnostics only after review and rerun. If blocked on a package download, stop; do not open network or add fallback. Exact output is a coarse smoke checksum, not proof of per-record equality. Before measuring, add a differential interface for all same Python edge cases and fresh fixed-seed/random boundary values; compare each status byte and fail on any mismatch. Require native and VM tests both pass, no ignored/zero-reached tests, retained failure counterexamples. Review all arithmetic and outer input validation; no claim of security from compiler effects.

## Benchmark protocol (proposal only)

Same pinned CPU, VM image, limits, build release, Python version and input workload. Record full toolchain/host metadata. Compare both whole process timings (startup included) and repeated in-process kernels with preloaded variable input to prevent constant-folding. Randomly interleave 50 warm runs after 5 warmups for each; also 10 cold-cache project builds and warm one-line-change checks/test feedback (verify that edited path is reached; a skipped test is not a win). Collect median/p95 wall time, max RSS, binary size, compile/tool setup time, runtime correctness, agent interventions/diagnostic repair count. Report failures, avoid direct interpretation of pure Python vs native microbenchmark as end-to-end improvement. Add fair Rust optimized kernel as an existing-production-language comparator if worthwhile. Don't use benchmark on private input or production; use synthetic corpus-size distribution. Keep Python the source of truth and require 100% per-case parity and a measurable project-level payoff (e.g. 20% lower p95 of the actual evidence-processing stage on synthetic replay or substantially faster verified edit/test feedback) before expanding. Neither result has been demonstrated.

## Product rationale

Radar: experiment with pure bounded ranking/budget/ledger transition policies as optional shadow workers, leveraging test injection, state models and incremental verification. Existing Python remains authority for canonical receipt hashes, schemas, storage, producer identity, network, auth and publication. Blood currently advertises ownership checking with known gaps, dynamic contracts rather than proofs, unaudited cryptography/TLS and capabilities that are not OS isolation. Do not move trusted gates or cryptographic custody. Glasscode: a small detached markdown-outline/diff kernel might be explored; do not replace Rust/GPUI shell or grant filesystem/agent command capabilities. The native graphics stack adds dependency/platform risk. Developer benchmarks from the official site concern their workloads, not ours; no evidence of Radar/Glasscode wins or autonomous agent capability yet.
