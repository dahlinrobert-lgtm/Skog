# NATURE-SNAPSHOT-CONTINUITY-B — synthetic observation/transition rehearsal

Status: **synthetic in-memory contract PASS; durable storage, actual atomic CAS,
real-run replay, source-method/rights and customer release HOLD** (2026-12-27).
Follow [#2513](https://github.com/dahlinrobert-lgtm/Skog/pull/2513), merged
`b1ebe29fd1dfb3cbd4f5cfc1cdbc3144ddce7f37`, and the
[report custody checkpoint](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_A2B_2026-12-27.md).
The 27 historical reports are separately privately held, not full source
snapshots; A2 original ZIP mismatch and UTC coverage gaps remain open.

## What changed (synthetic only)

- [Pure rehearsal](../scripts/nature_snapshot_continuity_rehearsal.py) and
  [tests](../tests/test_nature_snapshot_continuity_rehearsal.py). No collector,
  production persistence or workflow was changed. No real data, private files,
  provider requests, GitHub Actions dispatch, or customer/rights changes.
- Immutable in-memory ledger separates exact raw observations (including
  source/run/time/digest/revision receipt) from derived transitions and
  current state. Strict bounded UTF-8/JSON, exact fields, duplicate-key
  rejection, 64 KiB/256 synthetic-record limits, canonical UTC timestamps,
  synthetic-only identifiers/values, actual content SHA-256 and exact
  envelope-to-body source/run/time binding. This is not a trusted signature
  or attestation, and a declared complete/count match is NOT proof of live
  county/page/layer completeness.
- First complete baseline yields zero transitions. Later complete
  observations compare to the last accepted state, not the original merged
  baseline. Repeated equivalent state (including different row order)
  creates a new observation receipt but not another transition.
- Missing/incomplete/count-mismatched/empty project response is quarantined
  without altering the established state or emitting transitions. Complete
  nonempty synthetic project layer can emit removed_from_source, which is
  source presence only; never physical deletion/cancellation. Synthetic
  diary search never removes absent records, including a complete empty
  search. No actual burn inferred. The first complete result following
  quarantined partial input is still baseline, not a historical alarm.
- Exact receipt replay returns the same immutable ledger without new events;
  conflicting reuse of the run ID fails closed. New run must target current
  modeled revision; late/equal timestamp is held for separately ordered
  recovery. No missing-day fabrication. Two proposed commits from the same
  revision are deterministic; applying the second to the accepted successor
  yields HOLD_STALE_REVISION. Discarding an uncommitted proposal and replay
  after a modeled commit are tested; real concurrent workers, physical
  storage CAS, transaction durability and crash/restart are NOT proven.

## Test evidence

Local Python 3.12.16, no live interactions:

| Test group | Result |
|---|---:|
| New synthetic continuity tests | 19/19 |
| Existing exact pinned Life2Taiga archive tests | 7/7 |
| Existing exact pinned diary persistence/search tests | 10/10 |
| Total | 36/36 |

The existing tests ran in a disposable isolated directory from exact
Git-blob-verified main bytes, with no change to the original collector code.
Life2Taiga script `801b423bf456e0176f9d617ba8498717ae305368`, tests
`64eb092de25d8199d808c3d7119f0cb93a85874b`; diary script
`641287a8fbb70ac8854c905a2c32bc7a6ac119b3`, tests
`180155f8637625ad2e90828e09317ed1edf7b701`. Current workflow blobs
`0f349c6ebde87d3b12c67bcbda90e687d0d66677` and
`f79c553b2b0a7efa7f2b15eba39cb084e85320a9` unchanged.

New source SHA-256
`272eb965349a232ce8ac936f1a82eae4e4a862e00e268920301efbf86e3b7a0e`;
new tests SHA-256
`1c351341a7f46eeb95bec553c091d2144434b19ee3e58be4bfc5b9ae7e835586`.

The 25-observation test uses an invented 20-record baseline and 25 complete
equivalent follow-up snapshots. It produces 26 receipts including baseline,
17 transitions once (3 added, 11 updated, 3 removed_from_source), not 425
transitions. No actual record or geometry from the earlier archives is used.
The synthetic date gap test leaves a missing day missing. No hosted CI execution
is asserted; this standalone test is run by the documented local command:

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p test_nature_snapshot_continuity_rehearsal.py -v
```

## Next order

1. **NATURE-SNAPSHOT-CONTINUITY-B2:** synthetic-only durable append/commit
   protocol in disposable storage. Define immutable run journal and state
   materialization transaction, exact expected revision/CAS, atomic
   observation+transition envelope, restart/rebuild, write failure, crash
   points, competing processes, replay after uncertain commit, and quarantine.
   No live writes or architecture change until results reviewed. Separate
   explicit completeness evidence and source identity must eventually be
   bound before actual removal/alert eligibility.
2. **RECOVERY-C:** separately authorized full historical raw snapshot custody,
   rights/method/privacy review and exact provenance; no reconstruction of
   missing observations from reports; independent A2 ZIP investigation.
3. **DERIVATIVE-C / RELEASE-D:** source commit/digest and coverage binding,
   verified interpretation/abstention, customer and deployment gates.

The preflight base was `7fceeb611deff5486241db33a00467a11f9d586d`
(#2514 merged). 23 observed open PRs, full file lists checked; no active
new-source/test/doc overlap. Nine older central-file overlaps are review
items, not permission to overwrite other changes. Central updates, if
staged, are additive checkpoints over exact fresh main bytes.
