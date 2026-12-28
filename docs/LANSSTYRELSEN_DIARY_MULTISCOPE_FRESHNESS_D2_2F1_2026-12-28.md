# D2.2f.1 — synthetic diary multiscope freshness and derived map receipts

Date: 2026-12-28. **Offline synthetic PASS; actual acquisition, map publication and production HOLD.**
[#2596](https://github.com/dahlinrobert-lgtm/Skog/pull/2596) verified merged at `e82e82dee6065d9297928156a68e005465be812d`. Builds on [D2.2f](LANSSTYRELSEN_DIARY_FRESHNESS_D2_2F_2026-12-28.md), not a new collecting or real geocoding route.

## Contract

- Independently pinned canonical ordered roster (1–8 exact D2.2b scopes: county, query, mode and other scope fields), and independently pinned ordered evidence manifest with every expected scope exactly once. A missing manifest entry, extra/duplicate/swapped stream or invalid pin is HOLD (exception); never infer expected coverage from arrivals. Null pins explicitly mean unavailable; empty pins mean no baseline. The caller must actually obtain trustworthy independent pins: hashing locally fabricated input alone is not authentication.
- Reuse D2.2f replay of synthetic committed coverage receipts and markers per exact scope; no projector DB or network. Bounds: at most 96 total events, 16 MiB aggregate inherited plan/page envelope bytes; inherited 48 events and 32 attempts per scope and individual canonical document/receipt bounds. This is not a measured total process-memory or production capacity cap.
- Keep scope status, last complete receipt/time, history, latest attempt, gap and derived time separate. Artificial D2.2f two-hour ticks and separate geography three-hour age threshold are fixture parameters, not SLA or operational policy.

| Evidence | Status/meaning |
| --- | --- |
| Explicitly unavailable stream | MISSING_SCOPE; no new evidence |
| Empty verified stream | NO_BASELINE; not a zero-result search |
| Verified complete zero-result window | RECENT_SCOPE_ONLY, if otherwise eligible; not a deletion |
| Stale, incomplete, paused or unreconciled gap | Existing D2.2f status retained; uncertainty never borrowed from another scope |
| All roster scopes recent | ALL_PLANNED_RECENT_ONLY, not national coverage |
| Some / no roster scopes recent | MIXED_COVERAGE / NO_RECENT_SCOPE |

Return counts of planned, recent and unavailable scopes, not a global age, unique-case count or loss-free claim; queries may overlap. No history deletion, candidate notification or release authority.

## Derived map receipt boundary

The synthetic map packet has its own pin, roster hash, build tick, independent synthetic geography receipt pin and ordered source bindings. Each binding includes the exact scope, D2.2f stream digest, last complete receipt, observation tick and history digest. Replay the exact current verified stream prefix at the build tick and compare binding fields; malformed/swapped/future identities HOLD. Missing source streams are not verified; count declared and verified bindings separately. Quarantine partial roster, unavailable stream, diary not recent at build or now, changed complete receipt/history, geography old at build or now. A later complete zero-result window changes the source receipt and invalidates the older map even if case history is unchanged; a derived marker alone cannot refresh the underlying source or invalidate an otherwise unchanged receipt/history. Geography observed tick <= map build <= evaluation tick. Neither fresh geography nor a newly built map overrides a stale diary scope. No map packet: NOT_PROVIDED.

Positive result SYNTHETIC_BOUND_ONLY still has all four authority flags false (acquisition, notification, deletion, customer release). The geography receipt contains an opaque payload digest, not actual verified bytes, CRS, quality, geographic scope, case linkage or action-site geometry. No real geography/source bytes or authentication are proven, no map export or customer UI is changed. Existing G1/G2b/G2c gates remain independent.

## Evidence

Local disposable, exact pinned dependency/test blobs (12 Git blob identities checked). 22 new + 111 targeted earlier tests = **133/133 PASS**, 5.661 s on this harness; compileall PASS. Includes distinct counties, queries and modes, missing/empty/zero, independent pin/manifest/scope/ordering failures, event bounds, stale diary/fresh map, stale geography, partial map, unavailable source, later complete zero, derived marker, pause/gap, altered/future binding, output flags and time ageing. Synthetic D2.2b receipt generation uses disposable stores only. No hosted CI result claimed at preparation.

- `scripts/diary_multiscope_freshness_rehearsal.py` SHA-256 `7526c21b0265ee4dfffe7e10a0e155a48351344629b925eec630d71267025e22`
- `tests/test_diary_multiscope_freshness_rehearsal.py` SHA-256 `6dabfd096ccf852ffdd14468fb4481cee03858dcc219e5f627058cba7da6f33d`

## Next order

1. D2.2f.2 isolated synthetic internal consumer projection: preserve scoped freshness, reveal gaps and quarantine unqualified derived outputs; negative tests for misleading global freshness and old map publication. No existing runtime UI/export wiring yet.
2. D2.2e.5 remains HOLD pending owner read-only main branch/ruleset settings evidence, derived route decision, fresh preflight and separate atomic staging approval; no activation or recurring acquisition endorsed. Actual supported diary method/coverage remains unresolved; separately approve any bounded method inquiry.
3. D2.5b1 independent taxonomy review, then separate diary P1c sample protocol (prior A-before-B remains). G3/G4 actual geocoding/qualified output require independent source/rights/location evidence; AIV actual route and private custody HOLD, owner on work computer. Life2Taiga stays separate/paused.

Source register and data overview unchanged because no actual source state or production architecture changes. No provider calls, historical diary data read, private storage, new release or active workflow changes. Main refreshed to `1ec7c6e667f6c7c93ea030399e8d125588ef6633` (independent PM-035 and GD9.6e6f.1f documentation/test files only; no tested inputs changed); all three authoritative docs reread. 23 older open PRs remain outside scope; #2599 has a separate infrastructure document path. Preserve full latest handover; no auto-merge.
