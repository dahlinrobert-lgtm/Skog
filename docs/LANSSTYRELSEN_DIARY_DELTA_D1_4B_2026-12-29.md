# D1.4b — cooperative contention and exact catalog-head fence

**Owner decision B (2026-12-29, Europe/Stockholm): continue offline without
new authority contact.** This supersedes the unselected A/B state in
D2.2e.5c ([decision packet](LANSSTYRELSEN_DIARY_FIRST_PROBE_DECISION_D2_2E5C_2026-12-28.md)).
The unsent method question remains unsent. No mail read/send, actual diary
requests, private data, production or acquisition grant. This is a decision
to defer contact, not a legal prohibition on future use or permission to run
existing source jobs. No global acquisition pause is claimed.

Verified #2629, #2630 and #2631 merged; main
00a9015ebf3c54c76e3cfde07f391368c1b4d3a3, three central docs read.
D1.4 had measured smaller compacted generation but growing total retained
footprint, preserved original data, and single cooperative writer assumption.
P0.3b separately addresses privacy lifecycle and restore fences; its planned
P0.3c authenticated custody/dependency fan-out is not implemented here.

## New isolated fixture

- Reuse the unchanged D1.4 durable catalog, anchor, audit, CAS, compaction
  and resource limits, D1.3 archive/format and D1.1 delta semantics. No new
  format, actual retention policy, storage migration or source integration.
- Nonblocking POSIX flock of the trusted generated root directory inode
  spans initial audit, candidate construction, fsync, catalog transaction and
  post-commit audit. No extra lock file in the exact archive roster. A busy
  cooperating contender returns BUSY_HOLD before creating a candidate;
  no waiting, automatic retry or fallback. Observation uses the same lock.
- Independently supplied expected catalog-head SHA-256 binds exact audited
  original manifest, anchor pin and ordered complete catalog rows, not just
  revision or projection. A mismatch returns STALE_HOLD without replacement
  head; only explicit fresh expected head admits a replay of revision 1.
  Observation is not authorization or externally authenticated custody.
- All code uses trusted disposable local directory. Does not defend against
  uncooperative writers, directory replacement, hostile symlink races or
  distributed filesystems. It is not a hard aggregate disk quota or power-loss
  proof. Same-host synthetic expected-head pin can be rolled back together
  with old catalog; no authenticated monotonic external head is established.
  Neither valid archive reconstruction nor this head grants privacy copy,
  restore, deletion, customer publication or real storage authority.

## Actual local verification

Seven new tests on the existing 32 initial cases / 32 attempts fixture:

| Scenario | Observed result |
|---|---|
| Two independent spawned processes, barrier before candidate build | Contender BUSY_HOLD; zero candidates while holder is paused; one committed candidate after holder completes |
| Holder abrupt process exit 74 | Lock released, zero candidate and same old head; explicitly initiated subsequent fixture attempt succeeds |
| Replay against former head | STALE_HOLD; current exact head permits REPLAY, no extra candidate |
| Actual process exit 73 in precommit transaction | Old head preserved, one quarantined candidate retained; separate explicit successful fixture attempt leaves two candidate directories |
| Actual process exit 73 after commit/before reply | Old expected head STALE_HOLD; independently observed new head used explicitly for REPLAY, one candidate |
| Deliberate rollback of disposable catalog only | New external pin rejects old head; no extra candidate |
| Wrong pin/anchor, invalid head and exhausted four-candidate budget | HOLD/STALE_HOLD, no cleanup, original history preserved |

All seven tests preserve full and delta7 archive file identities. Child
attempts use inherited POSIX per-process hard resource limits; test harness
bounded waits/kill are not a production external process-tree deadline.
Direct fixture read/attempt checks are not resource-isolated. No claimed
byte or bill savings: original and old generations remain, and quarantined
artifacts count toward inventory. Avoiding one concurrent candidate is a
synthetic observation, not a projected real diary storage saving.

Local Python 3.12: 7 new +38 existing D1.1/D1.3/D1.4 focused tests =
45/45 PASS, compileall PASS. Six exact inherited Git blobs matched.
Existing tests/code unmodified. Hosted CI not yet verified.

Static preflight: compare to D2.2e.4 census base 99 changed files, zero
workflow changes. Eight selected workflow files read; new test path
selects snapshot storage tests, handover selects customer UI tests; selected
diary live filters do not match these candidate paths. Static check,
not proof scheduled jobs are paused. No workflow edits/dispatch.

## Next steps

1. B remains selected; no repeated method question unless explicitly changed.
   D2.2e.5d actual method/transport remains HOLD pending later new evidence
   and separate owner decision. D2.2f.8b actual browser, D2.2f.9 actual map
   and G3/G4 actual geo-quality remain gated.
2. Coordinate D1.4b with shared P0.3c: independent authenticated monotonic
   head/custody and current privacy fence on all copy/restore lanes before
   any real retention or cleanup design. No second parallel privacy model.
   A source omission or incomplete observation cannot authorize deletion.
3. D2.5b1 frozen synthetic blind review remains an independent owner-approved
   option (not actual source access); no self-labelled independent gold.
   P1c sample and real production remain blocked; Life2Taiga stays paused.
