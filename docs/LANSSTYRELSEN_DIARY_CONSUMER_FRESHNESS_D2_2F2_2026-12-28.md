# D2.2f.2 — synthetic internal diary freshness consumer boundary

2026-12-28. **Offline synthetic PASS; actual collection and publication HOLD.** [#2600](https://github.com/dahlinrobert-lgtm/Skog/pull/2600) verified merged at `be3db2326c494f413b5f36a9f21b9b27ab8f34a8`. Builds on [D2.2f.1](LANSSTYRELSEN_DIARY_MULTISCOPE_FRESHNESS_D2_2F1_2026-12-28.md), not a runtime UI/API change.

## Internal view contract

- Generate bounded canonical JSON (16 KiB, at most eight scope rows) by fresh D2.2f.1 replay of independently pinned roster, manifest, exact streams, as-of tick and optional map receipt. No caller-supplied precomputed summary. Internal synthetic audience and clock explicitly identified.
- Scope rows contain county, query, mode, exact scope hash, status and fixed vocabulary label, stream availability, gap/paused flags, last complete receipt/time and age, latest attempt status/time, reconcile and derived time. An unavailable stream has null observation and gap/paused evidence, never manufactured zero/false. An explicit empty stream has no baseline, and a complete zero can be recent. Neither case counts, latest-window result counts, global freshness timestamp nor national coverage is projected. Scope counts reflect only the declared roster; overlapping queries are not a case census.
- Recent is explicitly scoped. Incomplete/paused/stale/recovery-pending/no-baseline/unavailable retain separate labels. A later derived build or attempt does not advance the last complete observation. Recovery status is inherited from D2.2f (not proof of no missing real historical events).
- Map diagnostic status, build time, separate geography time/age, exact receipt pins, declared/verified binding counts and quarantine reasons are separate from source freshness. Not provided means null binding counts, not a 0-result map. Map render_allowed and payload_verified remain false even with SYNTHETIC_BOUND_ONLY; no geometry payload or feature list in this contract. All acquisition, deletion, notification and customer-release flags false.

| Example (synthetic only) | Internal presentation |
| --- | --- |
| North last complete at tick 0, west at tick 4, as of 4 | Mixed declared coverage, north stale (age 4), west recent (age 0) |
| Missing stream / empty stream / committed zero search | Unavailable / no verified baseline / scoped recent, respectively; no result count |
| Complete diary receipt but geography too old | Diary recent; map receipt quarantined |
| Map with correct historical source bindings but new complete zero window | New source receipt; old map quarantined |
| Valid complete synthetic lineage | Diagnostic only; no rendering or publication |

## Cache acceptance and limitations

Accept only exact canonical byte equality against a fresh replay for current caller-provided context and matching candidate SHA-256. A changed evidence pin, map packet, scope roster or evaluation tick invalidates an older nonidentical view even when aggregate status has not changed. Rehashed edited labels, false global freshness, altered counts, omitted/reordered scope rows, embedded map features and elevated authority are rejected. HOLD raises an exception and returns no accepted view; no fallback to previous view in this contract. A real consumer must clear/suppress old state on HOLD; no actual cache/UI lifecycle, concurrent delivery or browser behavior is certified here. Tick and source pins require external trusted current context; a self-consistent replay with stale supplied context is not detected by a trusted clock, signature or external monotonic store. Fixture ages (2/3 ticks) remain artificial, not actual SLA. No real geometry, geocoding correctness, source authenticity, production schema, delivery cadence or rights are proven.

## Verified local evidence

20 new +133 earlier targeted tests = **153/153 PASS** (5.978 s), compileall PASS; 14 prior exact Git blob identities checked in a disposable directory. Tests build actual synthetic committed D2.2b fixture receipts only. Coverage includes 8-scope bound/determinism, missing/empty/zero, county/query/mode separation, incomplete attempt, pause/resume, old geography, partial or unavailable map binding, ageing, omitted/reordered/edited/rehashed cache, new zero receipt, invalid source replay and changed/removed map receipt. No hosted CI result claimed at preparation.

- `scripts/diary_freshness_consumer_rehearsal.py` SHA-256 `f4da8a59e373a27f7e047f4aab5b58e8242524a4caf4be63f5f02b9c18aadb05`
- `tests/test_diary_freshness_consumer_rehearsal.py` SHA-256 `42a3529f3382da2fabe99f851869e95a31bb01533a0a1ceaa6ad86b01dbee409`

## Updated order

1. D2.2f.3 read-only integration-readiness review of actual diary map/export/read paths and existing metadata contracts; identify safe internal seam, stale response/clearing behavior, legacy data without receipts, and minimal change/test plan. Do not wire into production or assume old artifacts are eligible. Prefer this review to indefinite additional isolated rehearsal.
2. D2.2e.5 activation remains HOLD pending owner read-only main settings evidence, derived route decision, fresh preflight and separate staging approval. Actual supported diary acquisition method/coverage remains unresolved; separately authorize any bounded method inquiry.
3. D2.5b1 independent taxonomy review, then separate diary P1c sample protocol (prior A-before-B remains). G3/G4 actual geocoding/qualified output require independent source/rights/location evidence; AIV actual route and private custody HOLD, Life2Taiga stays separate/paused.

Source register/data overview unchanged (no actual source or production state change). Three authoritative docs read again at `95b2ebe4ecf2b39d1106843813304594042df15b`; independent GD9.6e6f.2b document only since initial pin. 23 older open PRs remain outside scope; prior census not repeated for their whole file lists. No authority calls, real diary reads, private storage, active workflow or runtime changes; no auto-merge.
