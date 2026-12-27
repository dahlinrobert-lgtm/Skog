# D2.2d — offline shared-session and bounded streaming transport rehearsal

2026-12-27. Reviewed main `807771fc89ff67721d414aaf165040ab93c6f543`, #2561 verified merged. **PASS disposable POSIX fake transport only; actual source method, transport, data, production and release HOLD.** D2.2c planning model unchanged. Life2Taiga stays paused, diary-first owner priority.

## Design and test boundary

New [module](../scripts/diary_transport_rehearsal.py) and [tests](../tests/test_diary_transport_rehearsal.py) use the D2.2c nontransferable attempt/byte caps (12/48000 per partition, 8000 reserved before each attempted spawn). No URLs, browser, HTTP, input data, private files, outside access, external subprocess commands or collector/workflow integration. The fixed worker uses only Python standard library and invented status/body scenarios. A trace contains at most 24 invented actions. Navigation, county postback, search, pager and asset each charge one slot; retry/redirect/unknown kind or foreign partition refused before dispatch. All allowed actions use the same local gate. 403/429/5xx, unexpected redirect status, malformed/truncated frame, nonzero worker exit, budget or deadline stop the entire synthetic session; no further dispatch/retry/fallback.

- One trusted, disposable local directory shared by all cooperating simulated workflows, stable lock file and nonblocking POSIX flock held for the complete session. A create-only grant marker is fsynced (file and directory) before dispatch; no grant reuse on success, failed attempt or actual owner process exit. Busy contender consumes no grant and dispatches nothing. Never unlink the lock or markers. This is local single-host/inode scope, not a distributed lease or proof of cross-workflow production fencing. The caller must guarantee the same trusted directory, prevent replacement/unlinking and supply an independently authorized identity in any future design. No authenticated grant or durable request accounting across different grants; no automatic recovery or power-loss claim.
- Actual child pipe read through select and bounded os.read (max 256 bytes per operation), fixed 8-byte invented outbound token charged on attempted spawn; inbound bytes charged as actually read by the parent, including four-byte frame and failure/sentinel. At most 7999 counted bytes accepted per attempt, the 8000th reserved byte forces HOLD; never read more than reservation, no borrowed capacity. The maximum example has 7987 payload bytes + 4 header + 8 token = 7999. Unread worker output, kernel buffers, process arguments, OS/network overhead and actual wire bytes are not measured or bounded by these counts. There is deliberately no real HTTP transport, protocol decoder, TLS, compression, redirects, provider pagination, browser asset interception or OS-level network isolation.
- Monotonic session deadline (illustrative max 4 s) and per-attempt deadline (max 1 s) use minimum remaining time, including body and child exit wait. Actual stalled children killed and reaped; no deliberate new dispatch when expired. Process startup, filesystem lock/marker fsync and kill/reap are not independently hard-bounded against an OS stall. Not a real hard end-to-end deadline, network isolation or resource quota.
- Result carries only transport receipt, not body, source coverage, permission, cursor advance, baseline admission, withdrawal or notification. Transport success does not imply D2.2b/B3/B4 receipt or actual completeness. All authority flags false. D2.2c four scope plan and historical revisit semantics remain distinct; D2.2d does not bind source scope or verify coverage, does not call actual admission.

## Outcomes (invented data only)

| Trial | Observed result |
|---|---|
| Five discovery operation kinds + one revisit search | 6 actual fake child processes, 75 + 15 counted bytes; transport-only complete |
| 13 low-byte attempts in discovery | 12 dispatched/180 bytes, 13th refused, no revisit dispatch |
| Seven near-cap attempts in discovery | 6 dispatched/47994 bytes; seventh refused before spawn (nontransferable 48000 cap) |
| Oversized child response | sentinel at 8000 counted bytes, HOLD, no follow-up |
| 403/429/500/503/302 | first attempt charged 12 bytes, stop and no retry |
| Stalled child / stalled body | real local deadline, kill/reap, 8 / 12 counted bytes, no next attempt |
| Competing local process + forced exit | busy contender zero dispatch; original grant consumed after death, unrelated grant can acquire only after release |
| Truncated or nonzero worker | HOLD; accounted 11 / 15 bytes; no coverage claim |

Counts include invented outbound token, not actual network traffic or a potential cost saving. Sample limits are retained D2.2c synthetic policy and new illustrative timing limits; not source permissions or suggested live limits.

## Remaining gates and development order

1. **D2.2e** documentary diary-specific method: prefer supported export/feed or expressly authorized bounded route, establish purpose/rights/privacy/minimization, scope and registration-date semantics, stable pagination and authoritative reconciliation limits. Existing policy and recorded historical reuse clarification are separate from unattended automation authority. Inventory exact current acquisition workflows and route limitations. Keep old workflows unchanged; do not activate date-only, retries, parallel acquisition or guessed modification cursor. If evidence insufficient, document precise unresolved questions and proposed separate owner decision before any contact/real probe.
2. **D2.2f (conditional)** route-specific qualification: trusted authenticated grant and single global acquisition lease across actual workflows (including process/deployment failure and expiry fencing); reliable pre-dispatch interception including all assets, postbacks, navigations, redirects, DNS/TLS/HTTP as appropriate, hard time/byte/attempt enforcement and cancellation, independently durable accounting/receipt, source terms, purpose and explicit bounded owner grant. If route cannot provide a reliable ceiling, HOLD. No actual request authority from this rehearsal.
3. **D2.5b1/b2** separate owner-approved independent synthetic title review, adjudication and reviewed freeze before any scoring on 96 titles. No dispatch/new packet inference here.
4. **P1c diary-only** separate documentary historical identity/custody and later bounded real sample proposal; prior B after A restriction not bypassed by pausing Life2Taiga. D1.4b conditional, no migration/deletion, actual acquisition/C1c/P1d/DERIVATIVE-C/RELEASE-D HOLD.

## Verification

14 new local tests +253 unchanged regression tests = 267 total; Python 3.12.16; compileall PASS. 40 prior source/test Git blob IDs verified against reviewed main. Three main documentation files read; 23 older open PR file sets reviewed, nine older central REVIEW, #1072/#1073/#466 untouched. No actual data, source calls, private storage, workflow or deployment change; no new external review or cost. Source/data overview unchanged, central handover additive, no auto-merge.
