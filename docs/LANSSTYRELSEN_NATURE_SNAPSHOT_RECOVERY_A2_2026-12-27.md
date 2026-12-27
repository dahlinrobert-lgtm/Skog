# NATURE-SNAPSHOT-RECOVERY-A2 – first report archive custody canary HOLD (2026-12-27)

Status: **HOLD – archive-to-historical-report identity mismatch; no archive files stored.** Follow-up to [#2510](https://github.com/dahlinrobert-lgtm/Skog/pull/2510), merged `b2d931b15c6ae144cedc27db858b7debaef38454`, and [recovery census](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_A_2026-12-27.md). Three central status documents read from main before work; unchanged central overlap.

## Owner-approved boundary and preflight

Owner explicitly approved one bounded trial to preserve the 27 existing Life2Taiga report ZIPs (23,814 advertised bytes) in a new private, unshared Google Drive folder; one canary first, remaining 26 only after successful verification. No diary records, raw polygon snapshots, additional supplier requests, sharing changes or intentional additional costs. This is custody of already existing evidence only, not rights clearance/customer publication. No new dataset collection or data PR merge.

- Parsed 27 Life2Taiga pins from the merged census; 27/27 fresh GitHub artifact metadata responses exactly match artifact ID/name, advertised 882 bytes each, SHA-256, expiry, unexpired status, run/input SHA. Oldest first; earliest expiry remains 2026-12-30 19:45:56 UTC.
- Created a new separate folder under the owner's private Google Drive root only after approval and exact-name absence check. Readback: correct parent, non-shared-drive, shared=false, exactly one owner-user permission. No private account, folder ID, access link or authorization details published in this repository.

## Canary pin and observed results

| Field | Value |
|---|---|
| Run | [46498673318](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46498673318) |
| Artifact | 15416550045 |
| Input commit | `4a74ced7f94b76da3fb2e1850a97afe9e4d68eb9` |
| Expected historical output commit | [21eee9bcdf66349c93efbe74cced819d019959ae](https://github.com/dahlinrobert-lgtm/Skog/tree/21eee9bcdf66349c93efbe74cced819d019959ae) |
| Expected Git report blob | `3055cae1652c9a3ff188ae6de911d77bf6a00b34` |
| Expected observation time (UTC) | `2026-11-30T19:45:51.474346+00:00` |
| Expected ZIP bytes | 882 |
| Expected ZIP SHA-256 | `sha256:e0528deb1f4fd20e739c6b34fc754f59f5526f1461bbee1deaa5a54375fe832f` |
| Expiry (UTC) | 2026-12-30T19:45:56Z |

1. Single GitHub workflow artifact download call for the oldest ID succeeded and produced a reusable connector ZIP file reference; no other artefact requested. Direct Drive upload of that reference returned an error; subsequent folder listing showed zero items. No retry of that upload.
2. Used the **same already materialized connector file reference**, not a second GitHub artifact call or provider request, for a bounded local validation (read at most 883 bytes, timeout 20 s). Original ZIP size and SHA-256 matched the advertised metadata; ZIP member identity/contents gate failed. The temporary file was not written. A separate bounded diagnostic read of the same reference clarified which condition failed; it was not another archive acquisition or upload.
3. Diagnostic result: exactly one unencrypted regular member named `latest-report.json`, 1,640 uncompressed bytes, parsed JSON object, reported and expected counts both 339. **Member's recomputed Git blob SHA-1 does NOT equal the expected historical report blob; member's observed_at does NOT equal the historical report timestamp.** Actual differing value not retained/output by the diagnostic; no cause inferred. Archive SHA-256 did equal the exact advertised SHA-256 in both local observations. Therefore this is not evidence that ZIP transport bytes were corrupted; archive contents and historically expected report identity do not reconcile. A successful workflow conclusion, archive digest and record count do not establish chronological identity.
4. Hard stop before local validated ZIP creation, second Drive upload or reading any remaining artifact. Final folder listing: zero files, no next page. Folder remained non-shared, owner-only. Temporary empty staging directory removed; verified absent. No raw payload retained on local disk, no changes to collection workflows, data files or permissions. No source requests, deletion of user data or auto-merge.

## Updated order

1. **NATURE-SNAPSHOT-RECOVERY-A2B (requires distinct owner decision):** urgently preserve separately the already verified historical Git report versions, not as purported original workflow ZIPs. Proposed maximum 27 small JSON reports, pinned exact commit/output blob/time, byte-identity and schema checks, private owner-only folder, one-file canary and exact Drive SHA-256/size readback before remainder; no raw geometry, diary documents or source calls. This preserves report-level history even if ZIP expires, but does not restore original ZIPs or prove full original snapshots. Do not silently substitute this source under the ZIP-only approval. If owner wishes, separately authorize investigation/preservation of the unmatched original ZIP as quarantined evidence clearly labelled unverified, never as the expected report.
2. **NATURE-SNAPSHOT-CONTINUITY-B:** synthetic append-only observation/transition rehearsal, include receipt-vs-payload provenance mismatch as fail-closed case. Do not treat run success or an archive checksum alone as sufficient identity.
3. **NATURE-SNAPSHOT-DERIVATIVE-C**, then **RELEASE-D** remain down-stream and independently gated. Rights/method/privacy/custody and customer-display decisions unchanged.

The remaining 26 ZIP downloads are not authorized after failed canary. Earliest expiry Dec 30 remains time-sensitive; decide A2B separately. No new supplier requests or schedule changes. The 47 historical report pins in #2510 remain useful, but immutable custody has not yet been secured.

Preflight: 24 open PR file lists, no target-file overlap. #2508 still overlaps central AI_HANDOVER.md alongside nine older central changes including #1072. Stage uniquely named evidence-only document; do not overwrite central handover/status/overview until #2508 terminal and fresh conflict preflight. This records observed failure and next owner decision, not a successful recovery.
