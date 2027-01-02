# Separate-context blind synthetic recovery challenge

Before the compatible fixture was opened by the predictor, the original literal verifier and bounded recovery code were frozen. A fresh-context agent authored 12 distinct paired base clusters (24 variants) of fictional, nonclinical literal field evidence without reading either candidate. The separate predictor ran all three arms from cases alone and froze 72 predictions before gold was opened. Another context-isolated reviewer independently reconstructed all 24 labels and reproduced the scores. All hashes are preserved.

The first independently authored 24-case schema was incompatible (lowercase fields and absent field metadata). Preflight refused all cases before opening gold; there were zero predictions or scores, and the candidate was not changed. The later fixture conforms to the already declared grammar. The refusal is preserved here; it does not get dropped from the protocol history.

| arm | strict | answerable correct | wrong/unsupported | false abstain | correct abstain | both variants strict |
|---|---:|---:|---:|---:|---:|---:|
| Pass-through | 12/24 | 12/16 | 12/24 | 0/16 | 0/8 | 0/12 |
| Reject-only | 20/24 | 12/16 | 0/24 | 4/16 | 8/8 | 8/12 |
| Verify then recover | 24/24 | 16/16 | 0/24 | 0/16 | 8/8 | 12/12 |

The prediction receipt verified exact source bytes; the coordinator-reported candidate commit was not locally verified by the predictor. The coordinator verified the branch commit separately. This is a same-family, context-isolated, authored synthetic challenge within a narrow exact integer grammar. The clusters are not independent population samples. No model inference, live retrieval, free-text semantics, clinical workflow, clinical safety or generalization score was evaluated. Do not tune or select further changes on these scored cases.

Recompute exact scores only: `python score_frozen.py | cmp - scores.json`. The script reads existing frozen predictions and gold and does not execute or change either candidate.
