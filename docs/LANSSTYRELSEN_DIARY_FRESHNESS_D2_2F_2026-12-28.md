# D2.2f — synthetic diary freshness, gaps and recovery projection

2026-12-28. **PASS for bounded offline fixture only; real pause, acquisition and customer release HOLD.** [#2592](https://github.com/dahlinrobert-lgtm/Skog/pull/2592) verified merged at `4be1ce9996b1f2314a5f02023a669da67bbc8339`. [D2.2b](LANSSTYRELSEN_DIARY_INCREMENTAL_D2_2B_2026-12-27.md) already protects history and cursor on incomplete observations. [D2.2e.4](LANSSTYRELSEN_DIARY_PAUSE_TRIGGER_CENSUS_D2_2E4_2026-12-28.md) prepared a separate inactive pause; current operational state is not inferred by this fixture.

## New isolated seam

New [module](../scripts/diary_freshness_rehearsal.py) and [tests](../tests/test_diary_freshness_rehearsal.py). Pure in-memory projection replays the existing D2.2b evidence reducer, including its B3/B4 receipt binding and scoped version/cursor projection; it never opens the D2.2b database or calls collector, network, clock, subprocess, storage or UI. Tests generate only artificial rows in disposable D2.2b stores and retain actual synthetic receipt SHA-256 from the durable append path before projection. Separate exact scope hash, ordered stream hash and as-of tick; event pins bind exact scope, tick, marker/plan/page digests and expected D2.2b receipt pin. Replay checks actual evidence and receipt bytes against pins; rejects stale/duplicate event/run order, future events, scope/clock mismatch, malformed inputs, changed receipt/plan/page, unauthorized fixture attempt while paused and invalid pause/resume sequence. Pins are caller-supplied fixture anchors, not signatures or authenticated external custody; coordinated replacement/truncation of evidence and trusted pins cannot be detected by the projector alone.

Invented UTC hour ticks from 2000-01-01, recent threshold inclusive at 2 ticks, max tick 10000, 48 events, 32 attempts, existing D2.2b 64 KiB/page or plan / 16 pages, aggregate input plan/page bytes 16 MiB. No real cadence, timezone conversion policy, delay distribution or SLA recommended. These bounds are not hard process quotas. Wall-clock observation ticks are bound to plan's exact synthetic observed timestamp; source cursor/fence ticks remain distinct. The requested scope is the same D2.2b source/county/query/registration-or-modification/contract identity. No aggregate all-county claim.

## Semantics

| Display candidate (internal synthetic status) | Meaning |
| --- | --- |
| NO_BASELINE | no complete baseline/window receipt, no implied zero |
| RECENT_SCOPE_ONLY | complete receipt within fixture threshold, no unresolved synthetic gap; not proof of provider current truth |
| INCOMPLETE | latest attempt quarantined, still within age threshold; last complete receipt unchanged |
| STALE | latest complete baseline/window older than fixture threshold; unknown changes during interval |
| PAUSED | explicit hypothetical pause marker, no new observation; historical receipt preserved |
| RECOVERY_PENDING | resumed or recent complete window, but gap not reconciled |

Separate latest attempt/code, last complete baseline/window tick and receipt, last reconcile tick and receipt/fence, derived-map tick, age, paused flag, sequence/revision, source cursors, case/version/candidate counts and case-history digest. Complete zero is distinct from missing/failed page; it can advance scoped cursor but never deletes old cases. Missed/failed/paused or excessive interval marks a gap and cannot advance case state; partial evidence may advance diagnostic sequence only as in D2.2b. A derived rebuild is **not** a new source receipt. A resume marker does not itself refresh. Freshness follows observation time, never source case date, derived timestamp, successful CI or mere clock passage. No fabricated missing-run count, backdated event reconstruction or implied complete historical coverage. First baseline has no historical candidates; all four acquisition/notification/deletion/customer-release flags permanently false. Internal candidate status is not a customer-facing UI change.

Recent post-gap WINDOW followed by complete synthetic RECONCILE at the existing cursor (while window still recent, with no intervening gap/failure) can clear **only this synthetic** gap flag. Reconcile itself records distinct observed time/fence and cannot refresh the baseline/window timestamp; a gap before first baseline remains until later recovery. D2.2b reconciles full artificial version history; a real diary query may not expose overwritten versions, so this must not be used to claim real backfill or closure. Pause/restore/source method rights, independent geometry or production release not inferred.

## Verification

Python 3.12.16; 10 existing source/test Git blob IDs verified from exact reviewed main, isolated local copy. **24 new + 87 targeted regression = 111/111 PASS**, compileall PASS. Tests cover inclusive threshold and overdue, no baseline, zero baseline, passive derived rebuild, pause/resume, implicit and explicit gap, zero window, missing/failed pages, preserved history/cursors, recent vs late or interrupted reconcile, scope/time/receipt/page substitution and outer pin rehash, control order, bounds, registration mode, distinct as-of/scope/stream and guarded projection (socket/DNS/SQLite/subprocess mocks plus durable fixture snapshot unchanged). Existing D2.2b and B continuity/coverage/admission/durable tests also passed. Fixture oracle is same-author, not independent source truth. No real diary data, provider calls, hosted execution, private storage or production actions in this step.

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest tests.test_diary_freshness_rehearsal tests.test_diary_incremental_cursor_rehearsal tests.test_nature_snapshot_continuity_rehearsal tests.test_nature_snapshot_coverage_rehearsal tests.test_nature_snapshot_admission_rehearsal tests.test_nature_snapshot_durable_rehearsal -q
python -m compileall -q scripts/diary_freshness_rehearsal.py tests/test_diary_freshness_rehearsal.py
```

Source SHA-256 `ec76b4c02fee0f44290ef8880d8ab3e75af9d83a3a4917e018cb1ef6d6e26031`, test SHA-256 `735b04e510046aa8373420d89cdb9114d9cc2e3050dcc889ec01a41e24180924`. Existing snapshot storage workflow blob `0f19ccacf1db627df7ad634a69946dce7ab3dbe2` has tests/** paths; workflow unchanged, ordinary hosted CI pending.

## Next development order

1. D2.2f.1: stage offline multi-scope freshness summary / derived map receipt boundary (separate geography timestamps, exact source receipt scope/age, unknown/mixed coverage; no promotion via fresh derived build). Consider internal stale labels and quarantine of new derived customer output while retaining existing history. No production UI or actual source data.
2. D2.2e.5 remains HOLD until owner read-only main branch protection/required checks and separate derived route decision, fresh queue/main/manifest/PR preflight and explicit approval for atomic activation PR staging only. No historic branch push/rerun or manual source acquisition. No new method authorization.
3. Supported automated diary access clarification, D2.5 title review, AIV G2a.1 permitted private route/original custody, G3/G4 and Life2Taiga remain separate. Use work-computer-compatible independent synthetic work only.

Preflight: #2592 merged, three required main docs read; concurrent independent GD9.6e6f.1d documentation advance to `e1034b0323fab5a282aacde2f5546977dc89e892` compared (only additive central handover and new infrastructure receipt), all three docs reread. 23 older open PR results match prior observed census identities/update times and unchanged on fresh query; bounded previous changed-path evidence, not fresh exhaustive PR files. No known target overlap; nine older central-only REVIEW. New isolated source/test/doc plus append-only AI_HANDOVER on latest main; no source status/overview changes because no live data or configuration. Owner review, fresh preflight, no auto-merge.

PR #2596 reconciliation: main advanced to `dc1a3281cd9493c4ca97c4e3ce8e4dae18af1a17` by independent GD9.6e6f.1e handover/receipt and PM-035 docs only; no tested code/workflow changed. All three required main docs reread. Preserve complete latest main and all four reviewed D2.2f files; merge main into work branch only, no force push or auto-merge.
