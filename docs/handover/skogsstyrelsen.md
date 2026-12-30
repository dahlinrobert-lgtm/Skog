# Skogsstyrelsens källor — överlämning

**Migrerat startankare.** Bas: `99d28211aae879877dfbdbeeef397acf33be962a`. [#2716](https://github.com/dahlinrobert-lgtm/Skog/pull/2716) verifierat mergad. Läs färsk main/relevanta PR före nästa ändring.

## S3c3a — 2026-12-30

Create-only archive (temp/fsync/hardlink), identisk replay OK, annan fil fail closed före latest/manifest write. Isolerad single-writer receipt med last_attempt/last_success/last_complete_archive; ej kopplad till live/readers, ingen cross-run CAS. 11 + 6 lokala testmetoder, YAML PASS enligt arkiverad evidens. Nästa: S3c3b consumer audit, auktoritativ receipt, migration/recovery/freshness och concurrency; därefter separat godkänd real archive compatibility audit, S4 transport, S5 live recovery. HOLD kvar. Hosted teststatus måste läsas separat.

- [Exakt befintligt handoveravsnitt](https://github.com/dahlinrobert-lgtm/Skog/blob/99d28211aae879877dfbdbeeef397acf33be962a/docs/AI_HANDOVER.md#L1-L5)
- [S3c3a runbook](../SKOGSSTYRELSEN_DAILY_SNAPSHOT_TRIAGE_20261230.md)

## Fortsatt dokumentation

Lägg en kort daterad revision med work-ID, faktisk base/head/PR, verifierad evidens, begränsningar/HOLD och nästa konkreta steg. Länka detaljerad runbook; bevara tidigare revisioner.
