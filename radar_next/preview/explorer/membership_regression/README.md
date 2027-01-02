# Explorer membership and chronology: synthetic regression history

Run `node preview/explorer/membership_regression/test_membership_regression.js` from the
radar_next directory (or invoke the test file directly). It loads the current parent
`search.js` and `ranked_search.js`, never a real corpus. These additive fixtures intentionally
exercise fabricated invalid objects and valid capture relationships: no actual data exposure,
source recall, text authenticity, semantic proof or current source availability is inferred.
Lookup/ranked structure checks bind only the supplied capture graph and timestamps, not
cryptographic source authentication. Text labels report locally available captured descriptions,
not publication evidence. A missing or withheld body does not establish paper absence.

Historical baseline results are frozen receipts from the independently tested scratch candidates;
baseline app/module code is deliberately absent and is not replayed by this portable harness.
The live-parent candidate portions are replayed against the exact V2 and original-case-on-V2
receipts. Earlier baseline and first candidate receipts keep their original labels and bytes.
Separate chronology cases establish actual timestamp rather than string ordering, including valid
offsets and microsecond differences. No human timing, live deployment, or accuracy claim.

## Original immutable fixture/receipt SHA-256 pins

52e18d15a1fcf946504e5c9ca6fcdcf398f26a5be41d15702aba301b34ac9918  baseline-receipt-v2.json
0007572ee99cf2eef9e0e605e60e1fceada35fed88598e2b90d345469405403b  candidate-receipt-v2.json
548e2700f502ba25977285c6f9198d76f68f7f5bee85e8215c2b7c18197aed8c  first-baseline-receipt.json
5aaac1a5ebee415100644f71a45757f1a4cf867903ad0375b4879055280e4dc2  first-candidate-receipt.json
1f8817fbafb2e33e53e868f91d324fbd6825dabc0d11ce11baf28b6417b97dd0  first-fixture.json
9f3e17f12256e6a4531007b5e181b78649c486cdda926eb59ba7211d5f35dbac  fixture-order.json
eec4e0eee9df8044a1498f48d8e24f2a1c9eb75a47ac1e4d32e9446b69204023  fixture-v2.json
7d2b02449da3276e3524ae25f850ee237dcb6fa46b19ac003721831f407c8fd0  old-cases-v2-receipt.json
aa66a07930601ecd9a9f091c8358f365cbba508291a0319cde3ea2c970c5cff6  receipt-order.json

The first predeclared 12-case fixture showed lookup 4/12 and ranked 11/12 in the
availability-stage baseline; V1 12/12 each. The next 18-case fixture tested exact
reciprocal snapshot/version relationships: V1 4/18 each; V2 18/18 each. The two
chronology cases are distinct valid selection checks, not additional defect counts.
The live check replays all 30 cases in each engine and the two lookup chronology
cases. Tests retain provenance for synthetic outcomes and refuse altered fixture bytes.
