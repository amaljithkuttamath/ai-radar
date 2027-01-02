# Evidence recovery diagnostic — aggregate-only static view

Suggested deployed route: /research/recovery-diagnostic/ (sibling to the
existing /research/packet-diagnostic/). No new root nav is needed; add a
single link under the packet diagnostic's missing-source lesson:
<a href="../recovery-diagnostic/">Actual retrieval and passage recovery diagnostic</a>.
The new page links back to that diagnostic and the existing workspace.

The static aggregate combines the exact independently reconstructed Dec31
retrieval audit and separately graded passage-only candidate. It preserves
the negative rare/numeric result and paired improvement/cost tradeoff:
rank1 18/18 both rankers, complete boundary 3/18 both; adjacent 18/18 but
12.16% more actual selected characters, all 18 distinct queries cost more
characters, zero boundary-character gains at no greater count. Greedy
same 3/18 with 1.50% more characters. These are exact authored interval
coverage diagnostics, not semantic adequacy, actual reader outcomes or
end-to-end recovery accuracy. No source body, query text, private URL
or per-case record is retained in the generated aggregate. The six
engineered missing-source variants repeat supported queries, not independent
additional queries. Proof-eligible reference subset is not proof achieved.

Open index.html directly together with style.css and aggregate.json. No
script, network or corpus access needed. The downloadable JSON is the
aggregate shown on the page. The source-only receipts/configs remain
outside this route; build.py accepts their explicit local paths and verifies
fixed SHA-256 pins before projecting the allowed aggregate fields:

python build.py --rank-receipt /path/rank/receipt.json --passage-receipt /path/passage/receipt.json --rank-config /path/rank/config.json --passage-config /path/passage/config.json

Use --check to compare generated files against the exact pinned inputs.
python test_render.py tests the portable aggregate and deterministic static
render, privacy fields, exact reported values, route link, chart and
wrong-input rejection. Static source tests only, not actual browser QA.
