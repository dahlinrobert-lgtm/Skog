# GD9.3b – connector control review and next decision (2026-12-27)

#2537 and #2538 verified merged; exact main `79ad985f3bac10c4edf03927bbd5ae8466f59cd8`. Owner previously confirmed work computer, no private access. Review only repository receipts, current exposed Google Drive connector signatures/descriptions and Drive skill, no invocation of any Drive/OneDrive/Azure/account/private data action, no public API claim, no support request sent, no new subscriptions or cost. Current callable contract is not Google's underlying API contract, documentation is not empirical enforcement, and availability of a tool is not scope approval. GD9.3a and existing 792-byte inventory preflight unchanged.

## Exposed contract review

* `google_drive_get_file_metadata`: explicit fileId and fields, normalized named metadata incl. parent, size, SHA-256/MD5, modified time and conditional permissions; no raw bytes. Historical GD8 receipts requested version/headRevisionId but normalized result did not expose them. No conditional binding of later read to the metadata.
* `google_drive_fetch`: URL, download_raw_file, include_base64, raw_export_mime_type. Reference mode exposed, five prior exact tiny functional receipts; no expected revision, conditional validator, hard wire byte limit, total deadline/cancel, retry policy or cleanup parameter. Local maximum-reader or timeout after reference generation is not a connector wire/deadline cap. No assertion that provider retries actually occur. Text/export/fallback are not proof of original raw bytes. Reference artifact ID distinct from Drive item ID; verify outer and nested identity separately.
* `google_drive_upload_file`: file reference/path, optional name/MIME, optional destination folder ID; creates new item, not update. Explicit parent is required by our review (no default root); no atomic uniqueness/expected parent revision, hard byte/deadline/cancel or retry knob. Name collision check + create is not atomic uniqueness; duplicate name is distinct from overwrite. No claims about provider storage limit.
* `google_drive_list_file_revisions`: file ID, page controls, revision IDs and historical metadata. `google_drive_fetch_file_revision` returns text/author metadata, not authenticated byte reference bound to exact current revision. Do not equate historical revision text with raw-byte roundtrip.
* `google_drive_search`: filters and scoped metadata query; accessible drives by default, explicit item type is metadata-only one provider page, legacy best-effort content hydration when requested. A folder filter is a selection constraint, not technical OAuth isolation. No broad search or any private metadata in this step.
* `google_drive_update_file` can replace bytes; share/remove-public-link/trash/delete tools also exposed. They are outside candidate scope and cannot be invoked in GD9. Their availability does not prove technical denial of other operations; narrow authorization must be enforced independently. No dedicated quota/cost or retention guarantee inferred from exposed routing; no account inspection. Destructive cleanup is not an implicit permission.
* Drive skill specifies raw references rather than inline reconstructed text and requires appropriate metadata grounding, preserve sharing, and verification after write; this is workflow guidance, not a hard runtime guard. Native export and stored-file raw access are distinct routes. No current external provider/API documentation or support inquiry used in this repo-only step.

## All sixteen controls mapped

Legend: historical/contract partial = useful evidence for a specific capability or sample, not current independent enforcement. Procedural = proposed local policy, not connector guard. Unresolved = absent from exposed caller contract or evidence insufficient, not claim provider cannot ever support.

| Control (GD9.3a exact key) | Evidence class | Remaining condition |
|---|---|---|
| exact_private_scope | Partial | Historical owner-only folder/item metadata; current exact folder binding and independently enforced private scope not proven |
| synthetic_only | Procedural | Local fixed s16k binary generated; any future dispatch separately bind exact pin/scope, no real file |
| create_only_no_overwrite | Partial | Tool explicitly creates new item; race/uniqueness, independent create-only permission not independently enforced |
| exact_item_binding | Partial | File ID/URL outer + historical prior/fresh metadata and reference identity; fresh future binding required |
| atomic_version_binding | Unresolved | No version/conditional raw fetch parameter; historical revision text is not exact raw revision binding |
| hard_wire_byte_cap | Unresolved | No hard caller wire bound on upload/fetch; local cap after request insufficient |
| hard_total_deadline_cleanup | Unresolved | No hard total operation deadline/cancel/cleanup including reference; local timeout insufficient |
| no_automatic_retry | Unresolved | No explicit retry knob/guarantee; past caller no retry cannot prove internal retries |
| no_fallback | Procedural | No alternative operation or retry at caller; no independently verified connector fallback guard |
| independent_byte_verification | Partial | Five exact prior raw samples verified; new stage actual bytes not verified |
| least_privilege_verified | Unresolved | Historical owner-only metadata not scoped connector grant proof; write/share/delete tools exposed |
| retention_cleanup_reviewed | Unresolved | Cloud object, artifact, logs and intermediate retention/deletion policy/verification missing |
| cost_budget_reviewed | Unresolved | No current quota/cost check or hard aggregate budget; prior no extra cost not a new budget |
| rights_and_purpose_reviewed | Unresolved | Synthetic intended purpose only; no real source rights/privacy/release or future operation decision |
| independent_enforcement_review | Unresolved | No end-to-end hard-control evidence; contract/fixture cannot substitute |
| separate_owner_approval_per_operation | Procedural | Prior approvals consumed; no new s16k upload or read consent |

4 partial / 3 procedural / 9 unresolved. For the actual **offline declaration** only `synthetic_only=True` (fixed local sample design), `separate_owner_approval_per_operation=False`, all 14 other values None; no claim that a prospective dispatch is synthetic-bound or any other control enforced. Existing checker replay for one logical s16k stage (16384 upload/16384 read, 32768 roundtrip, 120s proposed) returns HOLD/incomplete_declaration/unmet_controls; 15 unmet, all authority/enforcement/transport/capacity flags false. Fresh existing 13/13 unit methods PASS, no new code, no dedicated hosted CI selection claim. No new synthetic transfer authorized, no repeat of prior ones.

## Decision and path forward

A controlled connector could in principle expose exact allowed item/folder binding, immutable version or verified atomic snapshot, hard aggregate wire bytes (incl. headers/retries), total deadline/cancel/cleanup, retry/fallback behavior, independent enforcement and scope-specific least privilege; no such route established by the current exposed contract. Do not attempt to bypass with direct provider credentials or bearer artifacts, do not disable policies, do not upgrade subscription as workaround, no bigger synthetic-only exception in this plan. Keep existing private test folder as synthetic-only, no real or larger cloud files, no migration.

**Draft support questions (not sent):** for this specific connector, is there a documented callable raw-blob read bound to one exact revision with enforced item/folder/version condition, hard upload/download and aggregate wire cap, absolute total deadline/cancel and cleanup of intermediate artifacts, explicit retry/fallback guarantees? Is there a technical folder-scoped read/create-only grant with independently verifiable denial of overwrite/delete/share and known retention, audit and current quota/cost boundary? Can these controls be independently tested on an isolated synthetic scope? No account details, private IDs, bearer links, actual data or support submission included. Generic Drive API feature descriptions do not answer what the actual connector exposes.

Do not block separate already-local private 032B route on these connector requirements; owner at work computer still HOLD, 0/20 real rows. Next GD9.4 repo-only inventory of **documented** source-specific custody, copy/backup/restore evidence and unknowns, no private listing, files or user device, then independent protocol for one verified low-risk workspace task only when controls satisfied. Separate support submission or future real/synthetic read/upload requires owner decision. Customer flow with testdata can proceed independently, no actual source data/customer publication or rights escalation.

## Verification

Three required main docs, GD9.1/2a/3a and exact checker reviewed; exposed tool signatures and skill read only. 13 existing unit tests passed, explicit current-declaration replay above; documentation-only, no new test/code/workflow changes. 23 observed open PR file sets, nine older handover-only REVIEW, no active target overlap observed. Source/data overview unchanged, original custody preserved, no auto-merge.
