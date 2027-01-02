# Explicit local public checks

Existing production test discovery is intentionally unchanged. Run this separate local entrypoint from the repository with its installed Python test dependencies and Node:

    python radar_next/dev_checks/run_public_checks.py --list
    python radar_next/dev_checks/run_public_checks.py

The planner assigns every discovered radar-next Python test to an explicit group (new unassigned directory fails); groups execute separately to avoid duplicate Python test basenames. It also runs discovered public preview JavaScript checks. Precisely two historical JS tests require owner-private corpus/graph fixtures unavailable in a public checkout; these are listed as excluded and never read by the runner. Their absence is not a pass. No private data acquisition or fallback.

Commands receive a minimal environment rather than inherited provider/API tokens, a transient HOME, disabled bytecode/cache writes, bounded wall-time per subprocess and fail-fast handling. This is not an OS network sandbox; the public tests themselves must be offline/synthetic as documented. Do not run unreviewed code or supply private credentials. A local pass does not establish remote CI, production parity, authenticated semantic review, or a release approval. The runner is separate from production workflows; no existing discovery or delivery configuration changes.
