# GD9.5c – documentary real-recovery gate review (2026-12-27)

Status: offline candidate / HOLD for every real operation. Based on main `0e240e9f017fc0ce6e68ad7ca62c53a5fe27de90` after #2548 (GD9.5b). No private device, provider call, data access, migration, real backup or restore, new cost or rights determination. The prior 21-alias partial documentary register, proposed priorities (P1 10, P2 7, HOLD 3, TEST_ONLY 1) and historical scoped receipts remain unchanged. Actual present coverage, availability, independent backup, RPO and RTO remain unknown.

## Exact documentary gate matrix

`SKOGSSIKT_GD9_5_RECOVERY_GATES_V1.json`: 9338 UTF-8 bytes, SHA-256 `bb53a41a52e32bb3585b34b87fe7cf8d58bf03a61ab9f35d532bacd26b8514f1`. Six source document Git blob IDs and the exact GD9.5a proposal SHA are recorded as historical provenance, not authenticated operational manifests. Inspector requires exact GD9.4 base + extension + GD9.5a proposal + GD9.5c matrix; invalid input returns HOLD without echoing untrusted content. Partial coverage; six named routes, 16 requirements each, 90 unknown plus six owner dispositions not granted, zero verified current passes. All six operation_allowed=false, owner_approval=false. The fixed inspector is a review-only projection, not a way to enter or grant approvals.

| Route | Documentary permitted role / earlier evidence | What it does not establish |
| --- | --- | --- |
| Private PC | Owner-local offline work; historical owner QA and synthetic create-only readback | Current file presence, independent backup, safe recovery environment |
| OneDrive | Existing source-specific archive; historical NVR USB restore and owner ZIP readback; prior connector 403 | Current access, supported raw transport or recoverability; no migration |
| Google Drive | Synthetic test workspace; five tiny synthetic byte roundtrips; historical NVR Drive copy; partial create contract | Hard wire limits, atomic version binding, independent failure domain or approval for real data |
| Azure | Existing source-specific resources; historical scoped police restore and national analysis match; prior versioning/soft-delete | Current settings, independent resilience, general rights or recoverability |
| GitHub | Code/docs and documented scoped source history; historical national five-snapshot restore and ruleset metadata | Complete data backup, independent repository backup or current recoverability |
| Cross-environment | Possible future source-specific route; synthetic union of logical domains only | Actual independence, selected transport, migration or general recovery path |

## Requirements before a future real restoration

Each current gate must be assessed separately for an exact route, dataset and run. The matrix lists these requirements, not their fulfillment:

1. Exact source and destination scope, single dataset, version, route and purpose.
2. Authenticated immutable reference anchor and complete manifest; independent provenance, not a mutable pointer or an unauthenticated hash.
3. Atomic binding of selected version identity to delivered bytes, including concurrent change handling.
4. Complete intended history and manifest chain; no partial history treated as complete.
5. Demonstrated independent storage failure and administration domains (logical labels alone insufficient).
6. Verified retention/deletion protection and immutable history for the selected scope.
7. Freshness, replay and stale-receipt defense; single-run identity, expiry and fail-closed handling.
8. Least privilege for exact identities and source/destination objects.
9. Create-only isolated destination; no overwrite, original edits, production exposure or shared path.
10. Independent destination readback and original/manifest parity; quarantine discrepancies without generating false deletes.
11. Enforceable hard transfer-byte, deadline, disk and memory limits before execution; no post-hoc check represented as a hard bound.
12. No automatic retry, fallback, cleanup or additional operations; any exception or cleanup needs separate disposition.
13. Source-specific rights, privacy, approved purpose, customer visibility and retention review; technical accessibility not commercial permission.
14. Verified capacity and explicit cost cap, including storage, egress and restore processing.
15. Fresh independent review of the exact source/destination/manifest, control proof and run envelope.
16. Separate explicit, bounded, authenticated single-use owner disposition after the necessary evidence; no prior synthetic authorization transfers.

GD9.3b connector limitations remain controlling for any proposed actual connector transport. GD9.5b's isolated synthetic fixture and logical domains do not demonstrate provider independence, actual RPO/RTO, operational throughput or success of a real restore. Historic source receipts remain useful evidence of past scoped observations only. A future real run requires a separately reviewed design and approval; this module exposes no operational path or authority.

## Verification and next sequence

8 new tests plus 34 unchanged regression tests = 42/42 local PASS, compileall PASS. Exact pins, independent gate cardinality, route ordering, evidence separation, malformed inputs, bad predecessor pins, semantic policy changes and no untrusted echo covered. No workflow changed or dedicated hosted selection claim. Fixed register changes require new version and review, not runtime overrides.

- GD9.6: after this candidate merges, prepare an inert project-manager status projection from the existing pinned documentary register, proposed recovery priorities and gate counts; one underlying source, no private paths, live status or operator buttons. Distinguish proposed objectives from observed performance. Actual PM integration requires separate repository/architecture review.
- GD9.7: HOLD actual source-specific transfer/recovery until hard controls, rights and separate approval exist; no blanket migration from OneDrive/private PC.
- OD-10/PC-02 and PM035 032B/032 remain HOLD; work computer, no private access, 0/20 real Boden rows.
