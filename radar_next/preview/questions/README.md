# Question Desk: curated frozen reader tracks

An answer-first preview, not live RAG, semantic search, independent semantic judgment, or decision automation. Three questions expose the difference between changed text, recurrence, and missing collection. All 5 source snapshots were partial, so neither global novelty nor real-world absence is inferred.

Reproduce from the five authorized original raw archives:
```sh
python -m radar_next.preview.questions.build_questions --archive "$DEC28" --archive "$DEC29" --archive "$DEC30" --archive "$DEC31" --archive "$JAN1" --out radar_next/preview/questions/questions.json
```
Static files can be copied into a private preview's `dist/questions/` directory and served alongside its existing `trends/` and `replays/` pages. Navigation uses native buttons; selected question is marked with aria-pressed. Proposed actions and capture-only evidence remain visibly distinct. The fixture builder fails closed if recorded trajectories or the manually inspected LoopNPO exact word diff changes. It binds literal excerpt offsets and hashes to the original observation and capture graph. It does not verify source version, adjudicate semantic support, or claim live availability.

Reader tasks to compare against the graph-only view: decide if Jan 1 LoopNPO body change establishes a new result; identify why a Selection Regret recurrence is not novelty; explain what blocks NAVER deployment; locate both dated LoopNPO exact source receipts. Record correct answer, error, time and interactions only after actual testing.
