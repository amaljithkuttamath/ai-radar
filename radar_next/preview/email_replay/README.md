# Historical email preview (not sent)

Static preview for the Dec 30 development rewrite, not an edition or delivery system.
No external resources are loaded; the only network actions are ordinary HTTPS links a
reader may choose to click. The optional private diagnostic URL was supplied and
verified by the parent agent; omit it to produce a standalone email.

Input was the public repository's identical rewrite file from local snapshot 28dd90f,
radar_next/evals/reader-post-diagnostic-2026-12-30/rewrite.json.
Its SHA-256 is embedded in the formatter, as is its linked archive SHA-256
793b483eb9d48b904521aa14f03e0129ac6c6a9830bb1324e587aba9da1c2d1a.
The historical source-health metadata was verified by the parent from the
Dec30 manifest, SHA-256 fc7a76d94951aafb376944c1f31d43c3c972d029946b61e1b128d201b73f3009,
capture finished 2026-12-30T18:12:13.336793+00:00.
The numbers, words, and source URLs in each answer are unchanged. The rewritten
answers are targeted development examples, not scored improvement or held-out
results. No private corpus file was consulted.

Reproduce:

    python -m unittest -v
    python format_preview.py --rewrite ../../evals/reader-post-diagnostic-2026-12-30/rewrite.json --output preview
    # For a private recipient only, optionally supply --web-url <authorized HTTPS URL>.

Tests check six exact answer bodies/445 words, exact ordered source URLs and
optional web view, escaping, secure link validation, absence of automatic network
resources and single-column fluid mobile layout properties. No email client
delivery test performed; nothing was sent, scheduled or connected to production.
