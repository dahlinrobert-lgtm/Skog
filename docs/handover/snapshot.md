# Gemensam snapshot-arkitektur — överlämning

**Migrerat startankare (historisk evidens, inte en ny statusattest).** Bas: `99d28211aae879877dfbdbeeef397acf33be962a`. Läs aktuell main, berörda PR och runbook; äldre eller ofullständigt ankare ersätter inte färsk verifiering.

## Startankare — Dagliga snapshots

Kungjort stoppbeslut och övriga dagliga källor; separat fullständighet, återhämtning och transportgrind per källa. Älgdata och Skogsstyrelsen har egna filer.

- [Exakt befintligt handoveravsnitt (bascommit)](https://github.com/dahlinrobert-lgtm/Skog/blob/99d28211aae879877dfbdbeeef397acf33be962a/docs/AI_HANDOVER.md#L55-L60): Daily snapshot priority — Kungjort avslut och driftcensus (2026-12-30).
- [Källstatus](../SKOGSKOLL_SOURCE_STATUS.md), [dataöversikt](../SKOGSKOLL_DATA_OVERVIEW.md), [backlog](../PROJECT_BACKLOG.md).

## Fortsatt dokumentation

Lägg en kort daterad revision här med work-ID, faktisk base/head/PR, verifierad evidens, begränsningar/HOLD och nästa konkreta steg. Länka detaljerad runbook; bevara tidigare revisioner. Ändra inte andra arbetsområdens filer eller det centrala indexet rutinmässigt.


## 2026-12-31 — SNAPSHOT-CI-ATTRS-001 dependency drift HOLD / narrow correction

- [SGU #2785](https://github.com/dahlinrobert-lgtm/Skog/pull/2785), head `18b4162234e074c4d0ced090f69640a0f7a7f4f0`: [Snapshot storage tests 53010906920](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/53010906920) failed. Worker 3 job 164140282016 logs all 11 new SGU synthetic host tests ok; worker 2 job 164140282019 failed only `test_installed_runtime_observation_is_not_execution_approval` in existing Samrad GIS test (runtime observation HOLD, exit 1), summary test job 164141712539 consequently failed. No actual source activity. SGU PR stays unmerged; do not bypass required CI.
- Failure log installed attrs 26.2.0; earlier successful [#2783 CI 52993664168](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52993664168) installed attrs 26.1.0. Existing `scripts/samrad_combined_runtime.py` requires exactly 26.1.0 and verifies full installed file fingerprints; test and runtime/host/audit source blobs identical on #2785 head and its original main base. All other listed expected package versions match the failed job's installation line. Proven incompatible attrs version, not proof this is the only possible runtime mismatch. No weakening of Samrad checks or identity hash.
- Candidate: add `attrs==26.1.0` to existing shared Snapshot CI requirements only, retaining the already-qualified version. No changes to test skip/required checks, workflows, runtime pins or source ingestion. Static exact version check against the runtime constant PASS on local Python 3.12.16; local full runtime observation HOLD (shapely and pyproj absent, numpy/rpds-py/certifi mismatched), no dependency installation or live run. Hosted CI must prove actual installation/fingerprint parity, compatibility with other snapshot tests, and green required checks. Not a complete transitive lock; future unrelated version drift remains possible.
- Refreshed base `711486bc86523d6dc8552da0e2b1f29ddae36d5b`, unrelated Samrad and algdata merges; no candidate-path changes. Separate shared-CI review PR (not part of SGU feature or ongoing Samrad development). After correction passes CI and merges, refresh #2785 against corrected main with ordinary merge/update, no force push, then verify its own full required CI. No real SGU or Samrad data access, no operational approval. MRR-004c remains HOLD.
