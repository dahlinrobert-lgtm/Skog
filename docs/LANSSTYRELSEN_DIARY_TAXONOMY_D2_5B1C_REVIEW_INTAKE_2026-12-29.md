# D2.5b1c — manual synthetic review receipt structural intake (2026-12-29)

## Scope and evidence
#2637 verified merged at `a3d7df88b908cba38f47c22bfc219ed98005bfe8`. Three main status documents read; pinned main `2a3ae39e5da966d522131a80cae3e161c1b512c1`. Owner B remains offline/no new authority contact. Owner supplied the complete pasted JSON as a private attachment and relayed the reviewer's statements about the two verified file hashes, title/rubric-only review and lack of prior development material. Owner reported the displayed model as **GLM 5.3 high**. This is a reported model label, not a verified backend identity or a Mistral-authored model; exact backend/service/version and independent isolation settings were not established by this intake. No new reviewer call or transfer.

Received attachment (as supplied, not a provider-signed original):
- 22,598 bytes, SHA-256 `5ed56f7799ad8c5d4ff144dee080f1b681830c12e15925220835fccc5cc0eda7`.
- Complete UTF-8 JSON with 96 rows. No raw reply, reviewer alias, private account details, title-by-title labels, rationales, or reviewer distributions in Git. Original attachment is retained by the owner; no copy to Git, provider, or other storage. No claim of independently verified original provider bytes.

## Structural validation
Five exact pinned Git blobs (packet, rubric, intake, preregistration module, intake tests) materialized in a disposable local directory. Existing intake tests **12/12 PASS**. Used unchanged intake `_packet()` and `validate_review()` on exact received bytes; no provisional labels or classification code loaded, no reconciliation. Actual packet and rubric SHA-256 checked locally using the pin checks and match the claimed values. This verifies project inputs and receipt binding, not that remote file bytes were verified beyond reviewer's statement.

- Exact schema, all 96 ordered unique IDs J001–J096, admissible dispositions/strata/topics and rationale bounds passed; all five required attestations structurally true.
- Every REVIEW row marked uncertain and no other disposition marked uncertain. All fixed strata and topic denominators appear in the received labels; not a quality or gold claim.
- Recomputed headline totals match the relayed summary. Four subcategory totals differ between raw JSON and natural-language summary. Owner sees exact differences in the intake response; original raw bytes unchanged and no attempt to adjust labels or summary. For downstream intake, use the actual JSON rows, not generated prose; preserve this discrepancy as a provenance limitation.
- No raw response publication. This record itself is owner/development-side only, not an input for any reviewer.

## Disposition and next gate
Structural receipt **PASS**; 96/96 received, independent acceptance 0/96. Provider identity, actual model/runtime, separation from shared context/history/memory, connectors, retrieval, browser, previous exposure, and original reply provenance are not established by JSON attestation alone. Confirm owner session conditions and preserve separately the reported model and limitations. If independence cannot be established, retain as advisory only. No surrogate qualification by model name.

Proceed to D2.5b1d only after explicit disposition on evidence lane; a bounded offline reconciliation may compare admissible review with same-author provisional labels, stage disagreements/uncertainty without scoring, and require distinctly qualified adjudication. Never disclose provisional labels or results to a blind reviewer before its review. Gold freeze, D2.5b2 inference/scoring and any customer release remain HOLD; no external authority or additional reviewer contact, real data, private-storage change, workflow or production changes. No code change. Full CI not claimed. Publication base refreshed to `d2154ce5dae2524bc4c54cbb4a286c76ba1e47fc` after concurrent additive infrastructure documentation; none of the five tested inputs or source/data status files changed. 
