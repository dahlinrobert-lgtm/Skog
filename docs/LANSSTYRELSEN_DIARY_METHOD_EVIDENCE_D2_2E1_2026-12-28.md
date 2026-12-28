# D2.2e.1 — existing diary method correspondence and trigger disposition

2026-12-28 (Europe/Stockholm). Reviewed main `075cc6427442cc0df67104eb01a0e45af3357d30`; #2564 verified merged. **Existing evidence reviewed; recurring automation, actual source collection, customer release HOLD.** Owner asked to continue and add geographic coding of nature actions. [D2.2e](LANSSTYRELSEN_DIARY_INCREMENTAL_D2_2E_2026-12-28.md) and its fixed workflow census remain intact. No new source request, authority contact, Gmail write/send, artifact/raw diary read, schedule change or cost.

## Bounded existing correspondence review

Read-only owner mailbox, two targeted searches (subject webbdiariet and Länsstyrelsen sender/recipient + diary terms, after 1 Nov, excluding spam/trash, at most 12 results each). One and eight results respectively, no next page; eight distinct messages across three exact relevant threads, read 1+6+1 messages. No attachment reads, other mailbox searches, raw quotes, names, email addresses, thread/message IDs or headers published. Existing correspondence is historical evidence, not a new provider answer or proof no other correspondence exists.

| Historical date | Evidence (paraphrased) | Scope and limitation |
|---|---|---|
| 6 Nov | Initial inquiry about regular machine-readable export/API, historical lists and automated collection; original focus wildlife-related public metadata | Owner inquiry, not authority statement; six-month availability assumption was not a provider-confirmed universal rule |
| 16 Nov | Authority replied that no official API/structured export service had been developed and no near-term development was planned. Historical lists were not automatically obtainable from their system; a specially developed function or manual compilation could require hourly-paid work. Technical capacity for automation limited. | Direct negative historical answer to API/CSV/Excel/export and historical-list questions in that inquiry. Not evidence of current existence/nonexistence, universal feature scope, exact pricing or legal assessment. No paid request authorized. |
| 17 Nov | Separate owner request for narrowly scoped manually initiated public-interface diagnostics, few phrases/counties/dates; no internal API, attachments, bypass, write-back or recurring unattended access before clarification | Requested scope, not approval |
| 18/20 Nov | Owner asked about automatic access; authority asked whether a formal data-reuse request was intended; owner clarified they were not requesting new export/API development, but automated access and historical/reuse conditions | No formal grant or automated method established |
| 1 Dec | Authority indicated consultation with shared IT needed and intent to return | Not method approval |
| 7 Dec | Central handling-support reply confirms restrained ordinary human use, local saving/comparison and reuse of openly displayed information without special contractual terms, including commercial; no exact rate threshold; warns of automation/load and no commercial SLA | Cross-checked original with [existing clarification](LANSSTYRELSEN_DIARY_REUSE_CLARIFICATION_2026-12-07.md); no grant for unattended collection, other fields/documents, privacy or customer release |

**Decision:** no need to re-ask the same API/export or blanket commercial-reuse questions. Supported export/feed is not established by the older response; a future method-specific question is useful only if scope/capability has changed, or to clarify an expressly accepted low-load solution. Keep D2.2f conditional; no guessed endpoint, scraping workaround, automatic retries, expanded date-only or automated collection. No new legal opinion. No external web/provider calls; prior official documentation references were not freshly retrieved. Scope of review is the existing correspondence and repo.

## Existing configured routes — owner disposition required

[D2.2e fixed census](LANSSTYRELSEN_DIARY_WORKFLOW_CENSUS_D2_2E_V1.json) records 20 observed active workflow states on 28 Dec, 14 direct paths. Relevant two configured schedules (UTC) and three matching push paths (one overlapping):
- Daily diary 04:17 UTC plus main path-push; all county/two phrases default schedule/push.
- Case handling 05:43 UTC; manual restore-only default true but schedule collection path fallback 50; separate concurrency; 0 means all eligible.
- All-county validation path-push invokes actual search; form debug path-push invokes live form GET. These are not purely offline CI.
- Existing monthly/manual and other diagnostics are separate; current active state neither authorizes them nor confirms actual activity.

Recommend separately reviewed **guarded acquisition pause candidate** for automatic diary routes, preserving existing stored data, offline validations and restore-only operation. No automatic route change in this step. Owner must decide whether to prepare/activate a scoped configuration change, including manual routes and transition timing; do not silently disable other workflows, delete runs, merge data PRs, or affect other sources. Changes to source collectors and workflow YAML may themselves trigger live paths; review trigger isolation before publishing any such candidate. Current actual execution/request volume remains unknown; earlier run-list connector refusal remains, no new run queries. A future acquisition route needs independent method acceptance, exact scope and finite authenticated grant/transport controls; not the synthetic D2.2c/d values.

## Next steps

1. **D2.2e.2** owner decision on guarded automatic-route pause/CI isolation candidate, no activation without explicit approval; no new inquiry yet. If later useful, a short method-specific follow-up in the existing relevant thread, separately approved; do not duplicate answered questions.
2. **G0 / G1** [geocoding readiness and next offline method](LANSSTYRELSEN_DIARY_GEOCODING_G0_2026-12-28.md), user requested. Existing code found, historic map points, newly reproduced clue-extraction failure and export safety concerns. Next isolated synthetic fix candidate and independent ambiguity oracle; no live routes, raw titles or map publication.
3. D2.5b1/b2 independent review; P1c diary-only separately approved identity/data quality, original prior A-before-B scope not bypassed. P1d/production remains HOLD. Life2Taiga stays paused.

No runnable code or workflow changes in this PR. Repository evidence pin and mailbox scope checked; separate G0 has targeted local tests, not a new live test; source status/data overview only additive historical/evidence notes. #1072/#1073/#466/#947/#949 untouched.
