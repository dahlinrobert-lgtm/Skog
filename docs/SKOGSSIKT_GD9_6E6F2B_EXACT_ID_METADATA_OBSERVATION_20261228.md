# GD9.6e6f.2b – exact artifact-ID metadata observation HOLD

2026-12-28 · INFRA-ONEDRIVE-ACCESS-001. [#2599](https://github.com/dahlinrobert-lgtm/Skog/pull/2599) verified merged; [GD9.6e6f.2a plan](SKOGSSIKT_GD9_6E6F2A_ORIGINAL_RETRIEVAL_PLAN_20261228.md) and [prior observation](SKOGSSIKT_GD9_6E6F1F_ARTIFACT_METADATA_OBSERVATION_20261228.md) read on main. Owner specifically approved option A of 2b: maximum four metadata-only requests for exact historical run 50869305174, attempt 1, plus new owner-private JSON receipt <=4 KiB only on PASS, no sharing, overwrite, original retrieval, logs or rerun. Earlier connector limits accepted. This is not authorization for route A/B original acquisition in 2a.

| Call | Sanitized result |
|---|---|
| 1: exact run GET | 15/15 checks PASS: reported identity, run number, repository/head repository, workflow name/path/numeric ID, branch/event, terminal success, attempt 1, source SHA, historical start and parseable updated_at |
| 2: exact-name run artifact list | 13/13 checks PASS: reported total and returned count one, exact name/positive ID, 58,152 bytes, expired=false, reported future expiry unchanged, valid SHA-256 metadata, nested run/repository/head/branch/SHA |
| 3: exact artifact-ID GET | Connector returned error, no usable individual artifact metadata; no field equivalence established. Cause/status not retained; do not infer disappearance, access denial, provider outage or digest mismatch. |
| 4: final exact run GET | NOT_RUN; fail closed at call 3 |
| Decision | **HOLD_EXACT_ID_METADATA**; 3/4 authorized calls, zero retries/fallback; one-shot consumed |

Prior historical observed run identity/source/start and artifact reported size/expiry agree; prior redacted ID/digest not independently comparable. List metadata does not establish exact-ID readback, attempt-to-upload binding, atomic observation or archive bytes. Final stability not observed. Reported expiry remains 2027-01-04T18:28:35Z (19:28:35 Swedish time), no availability guarantee. Neither raw metadata nor IDs/digests/download URLs retained in public record. No private pin/custody file saved; conditional approval not triggered, no logs/ZIP/download, additional API call, rerun or storage mutation. No source, production, Azure/Drive/OneDrive or private PC access; PM main unchanged at c022a4fe2b569bf0fa7597499e4bb864da4c2724. The connector error is not proof of provider-side failure. No runtime tests or code changes.

## Next decision

Prioritize inert native-method qualification in 2a route A (including exact-ID metadata route and bounded transport) as a distinct preparation step; no actual native GET, credential, installation, network probe, new resource, fallback or second attempt under consumed approval. Existing connector capability review may identify a different documented exact-ID metadata-only route; any actual new observation requires a new owner decision and unchanged strict checks. Do not waive exact-ID binding or save a list-only pin as PASS. If prerequisites cannot be qualified before reported expiry, mark historic evidence unavailable/unknown as appropriate; no rerun or retention change. GD9.6e6f.2c and 3, GD9.6e5c/d/f, GD9.7 and 032 remain HOLD; no current publication or 24h freshness bypass.

Central handover update deferred because active #2600 touches docs/AI_HANDOVER.md. Previously prepared unapplied handover branch preserved; new independent receipt only, 24 observed open PR file sets, nine older central-only REVIEW, no observed receipt path overlap; census not authoritative. AI review inbox zero matching open issues, incoming directory observed, no observed review PR paths. Fresh main verified; no auto-merge.
