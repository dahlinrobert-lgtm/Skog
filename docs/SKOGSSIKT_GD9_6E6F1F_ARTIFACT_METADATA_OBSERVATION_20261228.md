# GD9.6e6f.1f – historical artefact metadata observation PASS

2026-12-28. INFRA-ONEDRIVE-ACCESS-001. Owner explicitly approved exact historical inventory #138, attempt 1, maximum four metadata-only connector GETs per merged #2594, accepting earlier first-page, hard transport/time and atomicity limits. Prior historical code review merged #2590. PM main unchanged at c022a4fe2b569bf0fa7597499e4bb864da4c2724. Mandatory repository/contract preflight is separate from the four-call observation budget.

| Call | Sanitized result |
|---|---|
| 1: exact run GET | 14/14 selection checks PASS; reported original source SHA/start/attempt unchanged; identity, workflow and updated_at observed |
| 2: exact attempt-1 job list | Reported total_count 3, returned 3 unique jobs; all three completed success; every returned run ID/head SHA matched; supplied attempt field(s) agreed; unique collector and collection/upload steps passed, 11/11 planned job checks |
| 3: exact-name run artifact metadata list | Reported total_count 1, returned 1; exact inventory name, positive ID and size, nonexpired, future expiry and SHA-256 digest format present; nested run/repository/head/branch/SHA match, 13/13 checks |
| 4: exact run GET | Same 14 selection checks plus unchanged updated_at, 15/15 PASS |
| Count/decision | 4/4 calls; zero retries/fallback; PASS_METADATA_OBSERVATION_ONLY |

Provider-reported artifact size **58152 bytes**, expired=false at observation; reported expiry **2027-01-04T18:28:35Z** (2027-01-04 19:28:35 Europe/Stockholm). This is metadata observation, not an actual archive size/hash measurement, guarantee of future availability or authenticated upload-to-attempt binding. The attempt-specific job route and name-filtered artifact route worked via generic connector for this scope; reported list counts matched, not atomic pagination/consistency proof. No provider digest value, artifact ID, raw response, download URL, private IDs, or file bytes retained in this public record; no jobs/logs/ZIP/content fetched beyond authorized metadata. No hard transport byte/time/API-header guarantee, content validation, source coverage or independent job-upload proof. Original one-shot grant consumed. No new runtime tests/code, source/private/storage/Azure/Drive/OneDrive or production change. No current publication; 24h freshness gate unchanged.

## Next: GD9.6e6f.2 preparation and separate approval

Prioritize a narrowly reviewed historical original-verification plan while reported retention remains, without claiming guaranteed availability or increasing retention. Review exact artifact-ID-specific raw ZIP retrieval method, provider digest semantics, redirect/auth-forwarding restrictions, pre-buffer byte/time bounds, private destination/capacity and independent custody; current connector raw transfer bounds/atomic identity are not qualified. Because public record intentionally omits artifact ID/digest, later exact private metadata pin/re-observation needs separate authorized scope before original transfer, no name-only download or automatic fallback. If required controls unavailable or expired, HOLD. No artifact call, transfer or run dispatch under this documentation or completed grant. GD9.6e6f.2 actual original retrieval, GD9.6e5c/d/f, GD9.7 and 032 remain HOLD; no current data admission.

Central AI_HANDOVER update deferred because active Skog #2596 overlaps that path. This independent new receipt does not touch shared handover. Link after #2596 terminal and fresh conflict preflight; preserve complete main. No auto-merge.
