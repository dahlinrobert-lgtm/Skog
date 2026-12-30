# Älgdata — överlämning

**Migrerat startankare (historisk evidens, inte en ny statusattest).** Bas: `99d28211aae879877dfbdbeeef397acf33be962a`. Läs aktuell main, berörda PR och runbook; äldre eller ofullständigt ankare ersätter inte färsk verifiering.

## Startankare — N4c.2a

#2715/#116: packad nationell syntetisk journal med fenced handoff; 33/33 CI. Nästa: faktisk SDK-semantik i isolerad adapter, strict Report3Adapter med fake transport, oberoende roster och season replay. N4c.2b verklig one-shot kräver separat ägarbeslut; N5 först efter komplett kandidat och atomisk intern baseline. Cross-day pack reuse/checkpoints före återkommande optimerad N5.

- [Exakt befintligt handoveravsnitt (bascommit)](https://github.com/dahlinrobert-lgtm/Skog/blob/99d28211aae879877dfbdbeeef397acf33be962a/docs/AI_HANDOVER.md#L5-L10): Älgdata N4c.2a — packad cloudjournal och nationell fenced handoff, offline (2026-12-30).
- [Källstatus](../SKOGSKOLL_SOURCE_STATUS.md), [dataöversikt](../SKOGSKOLL_DATA_OVERVIEW.md), [backlog](../PROJECT_BACKLOG.md).

## Fortsatt dokumentation

Lägg en kort daterad revision här med work-ID, faktisk base/head/PR, verifierad evidens, begränsningar/HOLD och nästa konkreta steg. Länka detaljerad runbook; bevara tidigare revisioner. Ändra inte andra arbetsområdens filer eller det centrala indexet rutinmässigt.

## 2026-12-30 — Älgdata N4c.2a, isolerad SDK-gräns

#2717 verifierat mergad. [alg-grasmyr #117](https://github.com/dahlinrobert-lgtm/alg-grasmyr/pull/117) öppnad (bas #116 merge `fc3eb28190bba67b13558c6c874ccf100a5f4a95`, head `183f388a66685be3e2bbb84f187b333158d23cf6`); fem nya filer Git-blobverifierade. [Runbook](https://github.com/dahlinrobert-lgtm/alg-grasmyr/blob/183f388a66685be3e2bbb84f187b333158d23cf6/docs/AFO_PACKED_SDK_BOUNDARY_N4C2A_2026-12-30.md): separat SDK-adapter endast anonym fast .invalid-endpoint med injicerad testtransport (ingen real-konto/credential factory), pack hash/create-only, head 4096 B, pack 16 MiB, range +1/chunkgrind, ETag från samma download, fenced CAS med aktiv lease + SDK IfNotModified, 0 alla fyra retry counts/secondary off, 10s connection/read/server, konservativ grant oförändrad. Befintlig packad journal och live-/synthetic N4a.4 workflows orörda. Lokalt 41 PASS + 3 SDK skipped (SDK ej installerat), compile/YAML PASS. [Hosted offline CI](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/52838580785) completed/success på exakt head; logg job 163566120728: azure-storage-blob 12.31.1 / azure-core 1.41.0, samtliga 44/44 OK (27.577s) inkl tre faktiska SDK request/header-tester mot avbrytande HttpTransport (ingen socket/service response), fixture connection error en request. Lokal/hosted SDK-shaped national two-runner fixture 129/3237, 261 packs/793968 bytes, 658+791 logical calls, 4000 reserverade, endast pending återhämtas, 0 false deletes/historical alerts. Ej faktisk SDK response-, Azure IAM-/provider-/RSS-/SEK-kvalificering eller källåtkomst. Ingen ny cloud/resource/rights/schedule/production action. #117 ännu öppen vid dokumentation; invänta ägarmerge.

**Nästa konkret:** strikt Report3Adapter med fake portaltransport, oberoende current roster före första source attempt, season label/value/readback och response replay, persistent source/timebudget samt komplett kandidatgrind. Separat owner-go för bounded faktisk privat synthetic Azure qualification och N4c.2b real-data nationell one-shot; tidigare one-shot täcker inte ny. Cross-day durable pack reuse/checkpoints före återkommande N5; N4c.3 fullständighet och atomisk intern baseline/promotion före N5 separat schemabeslut. Inga false-delete/historiska larm från första baseline.

Publiceringskontroll: Skog main `d24a5b4b36eaa04d723a9b5b810180c6dbf0c05b`, tre obligatoriska filer + arbetsområdesfil lästa, 24 observerade öppna PR, ingen överlapp med docs/handover/algdata.md; #2718 uppdaterar separat skogsstyrelsen.md. Central index, historik, källstatus/dataöversikt orörda. AI-review incoming README + ett befintligt UTKAST, inga observerade öppna AI-REVIEW titelärenden; separat review repo ej omverifierat. Advisory census ej lås, ingen auto-merge.
