# Skogsstyrelsens källor — överlämning

**Migrerat startankare.** Bas: `99d28211aae879877dfbdbeeef397acf33be962a`. [#2716](https://github.com/dahlinrobert-lgtm/Skog/pull/2716) verifierat mergad. Läs färsk main/relevanta PR före nästa ändring.

## S3c3a — 2026-12-30

Create-only archive (temp/fsync/hardlink), identisk replay OK, annan fil fail closed före latest/manifest write. Isolerad single-writer receipt med last_attempt/last_success/last_complete_archive; ej kopplad till live/readers, ingen cross-run CAS. 11 + 6 lokala testmetoder, YAML PASS enligt arkiverad evidens. Nästa: S3c3b consumer audit, auktoritativ receipt, migration/recovery/freshness och concurrency; därefter separat godkänd real archive compatibility audit, S4 transport, S5 live recovery. HOLD kvar. Hosted teststatus måste läsas separat.

- [Exakt befintligt handoveravsnitt](https://github.com/dahlinrobert-lgtm/Skog/blob/99d28211aae879877dfbdbeeef397acf33be962a/docs/AI_HANDOVER.md#L1-L5)
- [S3c3a runbook](../SKOGSSTYRELSEN_DAILY_SNAPSHOT_TRIAGE_20261230.md)

## Fortsatt dokumentation

Lägg en kort daterad revision med work-ID, faktisk base/head/PR, verifierad evidens, begränsningar/HOLD och nästa konkreta steg. Länka detaljerad runbook; bevara tidigare revisioner.

## S3c3b1 committed reader (2026-12-30)

#2716 verifierat merged, fyra PR-runs success; daily/monthly PR live skipped, [daily push](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52836266686) success/live skipped. [S3c3b1](../SKOGSSTYRELSEN_DAILY_SNAPSHOT_TRIAGE_20261230.md): riktad consumer audit visar builder archive glob + latest fallback, daily/monthly skilda concurrency groups; befintlig PM-033 protected custody/receipt/SQLite ledger ska återanvändas. Kandidatläsare endast explicit committed archive, strict payload/size/SHA/scope/age/attempt, ingen orphan eller legacy fallback. Explicit pinned legacy pair preflight read-only utan uppfunnen attempt. Isolerad publish_complete använder samma befintliga validate_payload innan archive write; live create_archive oförändrad. 12+11+18=41 lokala syntetiska testmetoder PASS; hosted PR kvar. Ingen faktisk archive/source access, dispatch eller aktivering. Nästa S3c3b2 integrera explicit committed membership, baseline migration och cross-run head/tail CAS med producer/reader; S3d actual compatibility separat godkännande, S4 transport HOLD, S5 live recovery.

#2718 resolution after #2717 cutover: original PR head `78099eb8e74144b9f58a448df5015746bccb3abc` (base `99d28211aae879877dfbdbeeef397acf33be962a`), current main `d24a5b4b36eaa04d723a9b5b810180c6dbf0c05b`. Original PR opened 20:49:16 UTC; #2717 merged 20:51:22 UTC. Only intended handover delta transferred to this file; stable index and exact archived original remain unchanged. Four original-head PR workflows success (daily 52837207712, monthly 52837207865, UI 52837207882, storage 52837207840); fresh-head checks pending. No new source or data operation. 23 other observed open PRs; eight old source-status overlaps remain REVIEW, none recent and none in this workstream file. No disposition of those PRs.


## S3c3b2 — anchored history and shared local producer CAS (2026-12-30)

#2718 merged at `acb28f0cf6eeb7e0c2dfb29fa35945c513908fbb`, three fresh-head PR runs and [daily push](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52839059132) success/live skipped. [S3c3b2](../SKOGSSTYRELSEN_DAILY_SNAPSHOT_TRIAGE_20261230.md): exact committed Git membership through existing protected chain + anchored SQLite receipt ledger, pinned legacy seed tip; no orphan glob/fallback, invalid historical member HOLD not deletion. Explicit candidate event-builder adapter, current main/live paths unchanged. Shared local daily/monthly stage interface + synthetic local Git ref CAS; 54/54 local tests and 3 AST wrapper branch checks PASS, actual geospatial hosted tests pending. Cross-run durable ledger/independent tail and remote authenticated CAS NOT qualified; no actual archive/source/dispatch. Next S3d nominate read-only archive compatibility/seed audit with separate approval; S4 bounded transport plan offline in parallel; host/CAS proof before activation and S5 controlled recovery. Upstream timeout HOLD.

## S3d / S4 — pinned compatibility audit nomination and transport decision (2026-12-30)

#2720 merged at `4012f13b0d3d8b98825f4f920db50ed1fc3c4b7d`; five PR runs success, live/inventory skipped; daily push success/live skipped. Fresh metadata only: main/protected history 45/45 exact path/blob/size, 18,038,753 compressed bytes; prior latest/manifest identities unchanged; small manifest checked, no archive payload. [S3d/S4 runbook](../SAMRAD_S3D_S4_RECOVERY_20261230.md): new separately owner-gated manual audit on main, exact approved commit + SHA256 of pinned 47 blobs (45 archive + 2 legacy, 21,250,240 raw bytes cap), aggregate only, 5+10 min job ceilings, contents:read; PR synthetic only. 10/10 local tests and YAML gate PASS, hosted PR pending. Actual audit not dispatched; existing inventory exposes IDs and is not qualified for this scope. S4 reuses exact #2418 owner-local script digest and nominates Samråd-only two metadata GETs/100 s; no private PC presumed, no source requests, no new model/provisioning/contact. Next after merge: separate owner approval for S3d one-shot, S4 private host if available/approved or owner-selected provider-contact route. Source timeout, actual event parity and durable shared host/remote CAS remain HOLD before S5. Stable index and central source/data docs unchanged.

## S3d.2 — skipped manual audit / immutable execution candidate (2026-12-30)

Runs [#2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52844376039) and [#3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52845054016) skipped both jobs; no compatibility evidence. #3 main `1f94d97a37196d411ca1a71bb559fcebc23108b8` differs from previous approved nomination `7f2cd586b69884caf078862aadbb8d99432e0ca3` only by #2724 Älgdata handover; actual submitted inputs unknown. [Runbook](../SAMRAD_S3D_S4_RECOVERY_20261230.md) records diagnosis and candidate: dispatch from main with explicit confirmation, exact literal reviewed execution SHA and unchanged pin digest; check both checkout HEADs; pre-check diagnostic booleans and fail closed before checkout. 21 local guard cases + YAML/bound checks PASS; hosted check pending. One-shot 47 blobs, read-only caps unchanged; no new archive/source request or dispatch. After merge/green checks, separately approve one identified retry; S4/S5 HOLD. Stable central index and source/data docs unchanged.
