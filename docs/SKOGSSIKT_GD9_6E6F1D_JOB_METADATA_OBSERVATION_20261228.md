# GD9.6e6f.1d – historical job metadata observation: HOLD

2026-12-28. INFRA-ONEDRIVE-ACCESS-001. Owner approved one historical metadata-only trial, up to four calls, accepting previously stated connector limits. Prior selection and historical review merged in Skog #2590. Exact nominated ordinary inventory #138 (previously identified source SHA e1a43646fe5ecb1b4f0ca763e7ef61e1ccfa0fb1, attempt 1); no new selection. Main project/contract preflight is separate from the trial budget.

| Call | Sanitized observation |
|---|---|
| 1: exact run metadata | 14/14 checks PASS: original selection checks plus run number; source SHA/start/attempt unchanged, completed success |
| 2: latest-attempt first-page jobs metadata | Three reported jobs, all completed success; unique collector, matching run ID, collection and inventory evidence upload steps each reported completed success |
| Job-level source SHA | Not exposed by returned collector job metadata |
| Job-level attempt | Not exposed by returned collector job metadata |
| 3: artifact metadata | Not called |
| 4: final run stability check | Not called |
| Decision | HOLD_JOB_BINDING_UNKNOWN; 2/4 maximum calls; zero retries |

The job-step results are positive evidence of reported success, not authenticated upload identity or raw archive receipt. The approved plan already acknowledged latest-attempt/first-page and unverified hard byte/time/atomic binding limits. In applying the stop rule we additionally required explicit job-level attempt and source SHA, a conservative implementation decision beyond the minimum positive job-step evidence described in the plan; both omitted fields are UNKNOWN, not mismatches or evidence of a failed job. We did not relax that check mid-trial. Therefore artifact availability, size, expiry, provider digest and final run stability remain unknown. No run/job IDs, raw response, log, payload or file bytes persisted. No new run, retry/fallback, artifact call, source/private/storage/Azure/Drive/OneDrive or production change. One-shot approval consumed; no unused calls carry over.

## Next proposed decision (not executed)

Do not repeat latest-attempt wrapper blindly. Review an exact attempt-specific job metadata route against prior documented provider contract and actual connector capability, including response fields and pagination/transport bounds, then separately request narrowly scoped owner approval if compatible. Alternatively owner may approve a revised explicitly observational job/artifact metadata contract accepting the job-field omissions, while retaining HOLD for any inference of actual attempt/archive binding and separate final run stability; no silent relaxation or automatic continuation. No actual provider request in the method review, no ZIP/logs, no current publication or 24h freshness bypass. This historical run may expire; do not extend retention or rerun without distinct permission. GD9.6e6f.2, GD9.6e5c/d/f, GD9.7 and 032 remain HOLD.
