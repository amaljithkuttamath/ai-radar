# Synthetic-only predeclared fixture encoding

This supplementary encoding is for manufactured test data only. Commit the exact
bytes of this document to the disposable synthetic Git repository before any
source receipt, roster or label is generated. It is not a real protocol lock,
timestamp authentication or actual labeler approval. Use the draft scorer's
gold envelope v1 {schema_version,date,protocol_sha256,labels,blocked_roster_ids}.
Each label includes query_id, roster_id, query, as_of, stratum, answerability,
required_answer_parts, prohibited_assertions, required_observation_ids,
forbidden_observation_ids, source_anchors, membership_evidence, adjudication_notes.
No alternatives or optional distractors in this fixture. Anchors use exact locked
MD field names, source_field=raw_summary, full synthetic field literal,
Unicode code-point offsets, SHA256 UTF8, and exact observation/snapshot/record/
body hashes. Membership triples match the anchor. Positive queries ask for
synthetic body fact and scope; negative queries ask for unavailable future or
live-access outcome and prohibit asserting it. No replacement; shortfall
preserved. Queries and gold sealed separately with date-specific paths.

History-signal fixtures use a literal string signals.label, not a numeric-only
field. History facts anchor the exact raw_summary on both dated references.
Artifact and unknown-live cases anchor each captured links.github/project
string as available, future negatives anchor exact id and fetched timestamp.
Membership triples may repeat when multiple exact field anchors share a source.
Fixture labels are structural synthetic labels, not adjudicated research truth.
