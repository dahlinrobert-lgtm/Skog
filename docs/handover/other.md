# Övriga källor och projektspår — överlämning

**Migrerat startankare (historisk evidens, inte en ny statusattest).** Bas: `99d28211aae879877dfbdbeeef397acf33be962a`. Läs aktuell main, berörda PR och runbook; äldre eller ofullständigt ankare ersätter inte färsk verifiering.

## Startankare — Routing

Använd källstatus/dataöversikt, backlog och relevant runbook för exempelvis NVR, trafik, ortnamn, polis och nya källor. Skapa separat permanent fil först i samordnad index-PR.

- [Exakt befintligt handoveravsnitt (bascommit)](https://github.com/dahlinrobert-lgtm/Skog/blob/99d28211aae879877dfbdbeeef397acf33be962a/docs/AI_HANDOVER.md#L55-L60): Daily snapshot priority — Kungjort avslut och driftcensus (2026-12-30).
- [Källstatus](../SKOGSKOLL_SOURCE_STATUS.md), [dataöversikt](../SKOGSKOLL_DATA_OVERVIEW.md), [backlog](../PROJECT_BACKLOG.md).

## Fortsatt dokumentation

Lägg en kort daterad revision här med work-ID, faktisk base/head/PR, verifierad evidens, begränsningar/HOLD och nästa konkreta steg. Länka detaljerad runbook; bevara tidigare revisioner. Ändra inte andra arbetsområdens filer eller det centrala indexet rutinmässigt.

## 2026-12-31 — MRR-001 Bergsstaten/SGU mineral rights feasibility

- Investigation base `0aab20b862e0726b7a3235ec71ccbff8eb065f1b`; refreshed publication base `b3ed73e41e81bf579d9cc7e611c10c745de832a6`; [candidate feasibility and next gate](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md). Official product and catalogue document daily delivery, CC0, 13 collections and separate application/decision/validity/extraction date semantics. No actual feature or runner transport verified.
- HOLD: no activated source, data collection, customer publication or schedule. First candidate scope is four metal/industrial mineral exploration collections; identity stability, completeness, privacy, pagination and cost remain unknown.
- Next: MRR-002 bounded metadata-only runner probe after separate owner approval; then separate minimized identity/date pilot decision. No central index or source status mutation. Review branch `docs/sgu-mineral-rights-feasibility-001-refresh`; actual PR/head via GitHub review metadata.


## 2026-12-31 — MRR-002a offline metadata probe contract

- Base `6b725a62390f9bff69f66c0f03a1887761604bbf`, [MRR-001 #2750](https://github.com/dahlinrobert-lgtm/Skog/pull/2750) verified merged. [MRR-002a evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-002a--offline-transport-and-schema-contract-2026-12-31): exact four queryables stems rechecked; isolated fixed seven-path transport, bounded response body, strict date/identity metadata checks, stop and no retry; 15/15 local synthetic tests and compile PASS.
- No live data or source runner call, no CLI/workflow/schedule/activation, no production or customer change. Soft deadline plus socket inactivity timeout is not hard wall-clock enforcement; body cap not wire cap. MRR-002b: pinned manual runner and owner approval gate, host timeout and offline verification; separate explicit approval before dispatch. MRR-003 onwards remain HOLD.
- Review branch `test/sgu-mrr002a-metadata-contract`; actual PR/head via GitHub review metadata.
