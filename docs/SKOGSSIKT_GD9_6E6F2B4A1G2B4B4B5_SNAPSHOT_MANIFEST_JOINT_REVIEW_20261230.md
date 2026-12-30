# GD9.6e6f.2b.4a.1g2b.4b.4b.5 – joint G0–G3 snapshot manifest evidence review

Reference main `2022c52e7657d5b2e148c16e2489fa121cf4b998`, [#2688](https://github.com/dahlinrobert-lgtm/Skog/pull/2688) verified merged. Common source-acquisition synthetic profile (not actual source/provider qualification). No implementation, policy, workflow, V1 or actual grant change.

## Review result

**14 COVERED / 7 PARTIAL / 1 NOT_RUN** out of 22 V1 cases. COVERED means narrow synthetic fixture case and expected outcome demonstrated, never actual evidence. PARTIAL means meaningful refusal/subset observed but whole case or planned exact reason not established. NOT_RUN means no matching test. 116 passing test methods are not 22/22 planned cases. P01–P03 are synthetic positives only. Actual evidence remains entirely false; G4/G5 and all execution gates remain HOLD.

Exact reviewed V1 case order and expected labels below. G0/G1/G2/G3 method abbreviations refer to `tests/test_source_acquisition_snapshot_manifest_g0.py` through `..._g3.py` and corresponding G0Tests through G3Tests classes. Every listed method reference (61 occurrences) matched successful verbose local output. This maps observed method assertions, not a new independent external reviewer or authentication.

| Case | Disposition | V1 expected | Observed fixture outcome | Passing method references | Scope/gap |
|---|---|---|---|---|---|
| P01 | COVERED | `SYNTHETIC_G3_PASS` | SYNTHETIC_G3_PASS | G3.test_p01_direct_graph_and_root_only | Direct unique closure, root-only and two-entry fixtures. |
| P02 | COVERED | `SYNTHETIC_G3_PASS` | SYNTHETIC_G3_PASS | G3.test_p02_unique_provider_and_direct_version_witness; G3.test_version_table_inclusive_and_strict | Unique unversioned fictional provides and direct finite version witness; not versioned virtual capability or real resolver. |
| P03 | COVERED | `SYNTHETIC_G3_PASS` | SYNTHETIC_G3_PASS | G3.test_p03_cycle_terminates | Closed cycle accepted by visited-set traversal. |
| N01 | COVERED | `HOLD_SCHEMA` | HOLD_SCHEMA | G0.test_duplicate_keys_at_multiple_depths; G0.test_exact_keys_all_record_types; G0.test_strict_integer_types; G2.test_bool_epoch_denied | Exact JSON keys and strict booleans versus integers. |
| N02 | COVERED | `HOLD_LIMIT` | HOLD_LIMIT | G0.test_limit_bytes_depth_string_and_integer; G0.test_record_limit_global; G0.test_package_limit; G0.test_edge_limit; G1.test_total_size_limit; G3.test_schema_and_aggregate_caps | Synthetic input limits only; no physical wire/process limit. |
| N03 | PARTIAL | `HOLD_SNAPSHOT` | HOLD_SNAPSHOT / HOLD_INDEX | G0.test_mixed_snapshot_and_arch; G1.test_mixed_identity_rebound | Wrong snapshot and architecture in claims have expected code; rebound channel/repo/architecture identity rejected at index rather than snapshot. Distinction must be reviewed, not silently equated. |
| N04 | PARTIAL | `HOLD_INDEX` | HOLD_INDEX / HOLD_TRUST | G1.test_index_exact_bytes_bound; G1.test_signature_exact_bytes_bound; G1.test_wrong_signature_subject_even_rebound; G1.test_wrong_signature_digest_even_rebound | Changed bytes and size/digest binding denied; subject/coverage rejected by trust gate. Literal absent-index-byte case not separately established; no full exact-reason equivalence. |
| N05 | COVERED | `HOLD_TRUST` | HOLD_TRUST | G1.test_unknown_signer; G1.test_revocation_unknown_or_revoked; G1.test_fake_anchor; G1.test_stale_anchor_status; G1.test_expired_at_observation | Fictional anchor/signing window and claimed revocation consistency only. |
| N06 | PARTIAL | `HOLD_PACKAGE` | HOLD_PACKAGE / HOLD_TRUST / HOLD_INDEX | G2.test_archive_byte_change; G2.test_signature_byte_change; G2.test_digest_coverage_mismatch_rebound; G1.test_missing_extra_or_mutated_members | Archive/signature bytes denied. Wrong coverage rejected at trust; absent membership at predecessor index. Earliest-gate distinctions, not exact N06 reason for each. |
| N07 | COVERED | `HOLD_PROVIDER` | HOLD_PROVIDER | G3.test_n07_unknown_provider | Unknown fixture-cc-libs-shaped capability. |
| N08 | COVERED | `HOLD_PROVIDER` | HOLD_PROVIDER | G3.test_n08_two_providers_even_if_witness_picks_one; G3.test_direct_and_virtual_competitor | Enumerates all candidates; supplied selection cannot hide competitor. |
| N09 | COVERED | `HOLD_GRAPH` | HOLD_GRAPH | G3.test_n09_missing_duplicate_or_wrong_edge; G3.test_dangling_or_extra_roots; G3.test_unreachable_extra_package_even_if_verified_g2 | Exact runtime edge/root and closure checks. |
| N10 | COVERED | `HOLD_VERSION` | HOLD_VERSION | G3.test_n10_version_unsatisfied; G3.test_n10_unknown_epoch_pkgrel_and_version_no_fallback; G3.test_n10_forged_compare_and_omitted_candidate; G3.test_versioned_virtual_capability_no_package_version_substitution | Finite fictional tuple only; unsupported exact semantics safely denied. |
| N11 | NOT_RUN | `HOLD_IDENTITY` | NOT_RUN | — | Catalog-versus-Git-recipe version alignment not implemented. G2/G3 source-identity claims intentionally not provenance. Separate synthetic source-identity comparison needed. |
| N12 | COVERED | `HOLD_PROVIDER` | HOLD_PROVIDER | G3.test_n12_conflicts_and_replaces | Selected-package conflict/replacement rejected conservatively, not an actual replacement solver. |
| N13 | COVERED | `HOLD_POLICY` | HOLD_POLICY | G3.test_n13_excluded_edge_categories_explicit | Optional/build/source edge IDs separately declared and excluded; attempted promotion denied. |
| N14 | COVERED | `HOLD_EVIDENCE` | HOLD_EVIDENCE | G0.test_witness_or_resolution_not_admitted; G1.test_authority_injection; G2.test_authority_injection_and_source_attestation; G3.test_same_actor_or_assertion_of_actual_authority | Caller-supplied actual verification assertions denied; every result checks actual flags false. |
| N15 | PARTIAL | `HOLD_TRANSPORT` | HOLD_TRANSPORT | G0.test_transport_fields_all_null | Every non-null transport field denied (zero test). Missing actual limits, false/expired grant enforcement and real bound transport not implemented; null explicitly preserves HOLD. |
| N16 | PARTIAL | `HOLD_INDEPENDENCE` | HOLD_INDEPENDENCE | G1.test_same_reviewer; G2.test_witness_actor_not_index_actor; G3.test_same_actor_or_assertion_of_actual_authority | Fictional index/anchor/package/graph actor roles denied on mismatch; actual builder/reviewer and runtime witness independence are G4/G5 and not tested. |
| N17 | PARTIAL | `HOLD_SCOPE` | REJECTED (G0 scope tests do not pin reason) / HOLD_AUTHORITY / HOLD_SCOPE | G0.test_no_real_identity_or_scope; G0.test_authority_escalation; G1.test_g0_predecessor_required | Real-like identity, URL/path and live policy attempts refused. Not every scope mutation asserts expected HOLD_SCOPE; no external I/O performed. |
| N18 | COVERED | `HOLD_TRUST` | HOLD_TRUST | G1.test_wrong_signature_subject_even_rebound; G1.test_wrong_signature_digest_even_rebound; G1.test_wrong_signature_snapshot_even_rebound; G2.test_digest_coverage_mismatch_rebound; G2.test_signer_subject_policy_snapshot_rebound | Rebound fictional wrong subject/digest/snapshot denied; no actual signature authenticity. |
| N19 | PARTIAL | `HOLD_AUTHORITY` | HOLD_AUTHORITY / HOLD_SCHEMA / HOLD_EVIDENCE | G0.test_authority_escalation; G1.test_authority_injection; G2.test_authority_injection_and_source_attestation; G3.test_same_actor_or_assertion_of_actual_authority | Claims-only policy injection has expected code; otherwise complete synthetic inputs with actual flags denied by schema/evidence rather than HOLD_AUTHORITY. All actual flags remain false. |

## Gates and interpretation

| Gate | Fixture evidence | Actual evidence |
|---|---|---|
| G0 | Strict bounded claims-only schema and IDs, literal fixture namespace | HOLD: no actual metadata attestation |
| G1 | Revalidates exact G0 + index/signature/witness bytes; fictional anchor, signer, coverage and membership | HOLD: no real crypto or authenticated anchor/reviewer |
| G2 | Revalidates G1; exact ordered fictional archive/signature pairs, all index membership, distinct role/identity and witness | HOLD: no real archive reader/extraction/authenticity or source-to-binary proof |
| G3 | Revalidates G2; fixed single fixture root, runtime-edge roster, explicit nonruntime exclusions, exhaustive candidate names, finite comparison and bound fictional witness, conflict/refusal and cyclic closure | HOLD: no real resolver/version semantics, source/build dependency closure or permission |
| G4 | Not implemented/qualified by G0–G3 | HOLD: source/build closure, SDK/environment, independent builder/reviewer, security/license/distribution, real source-to-binary and separate grant |
| G5 | Not implemented/qualified by G0–G3 | HOLD: actual loaded modules, OS/AV, independent runtime witness, enforced deadline/egress/cleanup and separate grant |

Finite profile choices: root fixture-entry only, one index/policy, exact ordered package/graph rosters, JSON envelopes not real archives, name-only provides (versioned virtual dependencies denied), finite exact epoch/version/pkgrel table only, duplicate concrete names/replacements rejected rather than solving alternatives. Aggregate parser cap 64 KiB/128 records is not actual wire/archive/disk/process cap. Actual G1–G3 qualification does not follow. No actual source/trust/transport selected or authority granted. B01–B07 remain 5 PARTIAL/2 MISSING, six UNKNOWN/eight NOT_RUN, actual selections and physical-wire/kill-reap/cleanup caps null. N1 historical baseline pins unchanged. G0–G3 synthetic implementation phase complete as a candidate, but **joint evidence closure is PARTIAL**.

## Verification and identity

Local isolated fixture run on exact main contents: `python -m unittest discover -s tests -p 'test_source_acquisition_*.py' -v` → 116/116 PASS (20 common policy, 24 G0, 26 G1, 23 G2, 23 G3; only these five test files materialized). `python -m py_compile` all ten corresponding source/test modules → PASS. 11/11 materialized Git blobs matched connector hashes; 44/44 V1 reference pin responses matched. 22/22 IDs/order/expected outcomes checked against exact V1; all 61 mapped method-reference occurrences located in successful verbose run; totals 14+7+1=22. Documentary assessment, not independently authenticated observations. No hosted dedicated selection or new Actions dispatch.

| Reviewed reference | Git blob |
|---|---|
| `docs/SKOGSSIKT_GD9_6E6F2B4A1G2B4B4A_SNAPSHOT_MANIFEST_CONTRACT_V1.json` | `a973b63d6646a7c3e98aece6c18a7d747f2b8a3a` |
| `docs/SKOGSSIKT_GD9_6E6F2B4A1G2B4B4B1_SNAPSHOT_MANIFEST_G0_20261229.md` | `85f0302f430e7b00b07a87d053a03e816312d383` |
| `docs/SKOGSSIKT_GD9_6E6F2B4A1G2B4B4B2_SNAPSHOT_MANIFEST_G1_20261229.md` | `bd1a94b8d0ef2d1446eba99d4c75abe6c01fe613` |
| `docs/SKOGSSIKT_GD9_6E6F2B4A1G2B4B4B3_SNAPSHOT_MANIFEST_G2_20261229.md` | `bd1ac2f45b902a16f51c0e0a711e4fa33eb933fb` |
| `docs/SKOGSSIKT_GD9_6E6F2B4A1G2B4B4B4_SNAPSHOT_MANIFEST_G3_20261230.md` | `dc6fe8ab21cf5045ac8d95526cb654616dd28c64` |
| `scripts/source_acquisition_snapshot_manifest_g0.py` | `266347d234d9c3dd9c933c633788ed70749a903d` |
| `tests/test_source_acquisition_snapshot_manifest_g0.py` | `e20c468606e7da946b54060de09fb8b5f4737961` |
| `scripts/source_acquisition_snapshot_manifest_g1.py` | `c1c556b78888359d6dd15e5f52dbe1991cf78f4a` |
| `tests/test_source_acquisition_snapshot_manifest_g1.py` | `ae460fc217dd687bcfea6f57e87a7772758e69fe` |
| `scripts/source_acquisition_snapshot_manifest_g2.py` | `2cf9488a6be96c6ffb020c4b748d2544cea94411` |
| `tests/test_source_acquisition_snapshot_manifest_g2.py` | `2d0c795b021d338fafb45d6da4595e6fc6c2ac59` |
| `scripts/source_acquisition_snapshot_manifest_g3.py` | `8a2d1f8d9af3f429dc5834184dc83b5ebdc2bbb6` |
| `tests/test_source_acquisition_snapshot_manifest_g3.py` | `733953621cfe7d7d8c6d50039e877e14ab9beb10` |
| `scripts/source_acquisition_policy_rehearsal.py` | `1d72652215f4d8b14282522f58e25912b6bcfa63` |
| `tests/test_source_acquisition_policy_rehearsal.py` | `37e7e2f37161788e5f8ffc98be79c399a33166e5` |

## Next: one bounded gap decision before actual nomination

1. **4b.4b.6 recommended:** one bounded synthetic/documentary closure slice. N11 is the only entirely unexercised V1 case: separately bind fictional catalog record and recipe identity/version with exact immutable source reference and reject mismatch (HOLD_IDENTITY); do not change source identity claims into source provenance. Determine if exact planned reason taxonomy for N03/N04/N06/N17/N19 should be documented as deliberate earliest-gate outcome mapping or separately changed/tested, never silently redefine contract. Add explicit missing-object/URL/scope fixtures only if needed. N15/N16 remain actual grant/transport/independence prerequisites; do not pretend to close via synthetic or arbitrary caps. No live access.
2. **4b.4c**: after that review, prepare documentary exact authenticated immutable snapshot/source and signature trust policy plus transport constraints (provider-neutral contract). Identify evidence needs and explicit owner gate; no guessing a real publisher, URL, budget, caps, grants or authority. Real metadata/access/download separately scoped and approved. If no credible source/trust path, HOLD rather than repeat unbounded discovery.
3. **G4/G5** only when authenticated snapshot/index/package/graph evidence, real source/build provenance and separately controlled execution are established. Respect paused PM035 actual host qualification; this review does not authorize access to private PC/source. All actual execution HOLD: 4a.1g2c, 4a.2/4a.3, 2b.5/2c/3, GD9.6e5c/d/f GD9.7, 032. No changes to OneDrive, Google Drive, Azure, private data/Library, real provider, actual metadata/download/install/build/runtime/workflow/source/policy or production. No extra paid resource initiated (billing/usage unknown).

Mandatory main status docs, AGENTS, project rules/backlog/roadmap/decisions, PR preflight/storage/inbox fetched. 23 observed open PR sets, nine older central-handover-only REVIEW, no active target overlap at initial review; not atomic or authoritative census. Only new joint review and additive handover. No auto-merge.
