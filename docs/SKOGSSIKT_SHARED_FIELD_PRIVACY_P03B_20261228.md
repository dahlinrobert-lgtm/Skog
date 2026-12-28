# P0.3b – kopie- och härledningskarta, syntetisk beständig livscykelspärr (2026-12-28)

**Lokal fixture PASS; verklig behandling, gallring, rättelse, återställning och release HOLD.** [P0.3a #2628](https://github.com/dahlinrobert-lgtm/Skog/pull/2628) verifierad mergad vid `a8a66498a517256bce0a5057ae5b5edc4ccc4ba7`. Hosted [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52399059604) och [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52399059499) success på löst PR-head. [P0.3a](SKOGSSIKT_SHARED_FIELD_PRIVACY_P03A_20261228.md), [P0.2c](SKOGSSIKT_SHARED_FIELD_PRIVACY_P02C_20261228.md) och [D2.2f.3](LANSSTYRELSEN_DIARY_INTEGRATION_READINESS_D2_2F3_2026-12-28.md) fortsatt styrande.

## 1. Faktisk kod-/konfigurationsinventering – diarium som första exempel

19 exakta kod-/konfigurationsblobbar lästa på nytt; inga innehållsfiler, faktiska artefakter, loggar, historiska Git-data, privata lagringsplatser, källanrop eller webbvisningar lästa. Tabellen beskriver **vägar som koden kan skapa**, inte bevis att varje kopia finns, är exponerad, innehåller personuppgifter eller har viss faktisk retention. Ingen generell fältklassning eller rättslig slutsats ändras.

| Ursprung → mottagare / kopia | Belagd kodväg och särskild risk | Framtida kontrollpunkt (ej implementerad) |
| --- | --- | --- |
| Browser → diary-search.json | search_lansstyrelsen_diary_browser.py 885; workflow skickar resultat, eventuella diagnostikfält och skriver sample_results (10) / table_diagnostics (12) till logg. | Minimera före lagring/logg där möjligt; M/C separat prövning, raw/log som default ej antagna i denna kandidat. |
| diary-search.json → state.json / events.jsonl / last-run-summary.json | persist_lansstyrelsen_diary.py 53–250; county + diarienummer som nyckel, raw columns/links, before/after title/status/date, baseline_only, append; flera skrivningar ej atomär privacytransaktion. Saknad träff inte borttagning. | Scope/alias/field-lineage för både historiska och nya events; ingen false delete, ingen historisk baselineavisering, kvalificerat bevarande separat. |
| monthly-snapshot-runs/*.json → snapshots/YYYY/MM/*.jsonl + snapshot-runs.jsonl | monthly collector + persist_lansstyrelsen_snapshots.py 41–103; rå columns/identitet/title/status/URL i snapshot, separat manifest; workflow PR + rå diagnostikartefakt. | Oberoende lineage även för immutabla snapshots, inte skriva om historik automatiskt; suppression före read/restore/export. |
| state → case-details.json + handling-events.jsonl + case-handling-run.json | collect_lansstyrelsen_case_handlings.py 226–376; case/handling metadata, merge, events. Delad identitet med state; nya och äldre värden kan samsas. | Separat detaljändamål, undvik okvalificerad join; mappa fält och handlingar, inklusive korrigering av tidigare projektioner. |
| Historisk Git-baseline → case-details.json → analys/PR | restore_lansstyrelsen_case_history.py 43–97: git show, saknat case kopieras, gamla fält/handlingar kan återinföras via merge_case_record. Workflow kör restore före ev. collector, även restore-only. | **Särskilt återuppståndelsehinder:** kontroll före restore och före publicering mot oberoende aktuellt beslut; okänt huvud HOLD. Historiskt bevarande och faktisk rättelse/gallring prövas separat. |
| case-details → quality-report / classified-handlings / priority-review JSON + CSV, action-leads.json | analyze_lansstyrelsen_handlings.py 105–161; classify_lansstyrelsen_action_leads.py 97–123. Coverage report byggs separat från eligible/current identity membership; historisk medlemskap inte aktuell täckning. | Härledningsinventering per fält och join; vid spärr invalider berörda derivat/aggregat, kontrollera små grupper och separat coverage-semantik. |
| state → geocoding-candidates → geocoding-matches → docs/data/lansstyrelsen-geocoding.json | extractor 135–141, matcher 336–366, exporter 95–104; geokodade ledtrådar/diarienummer/title och feature_id, ingen P0.3-gate; geocoding workflow publikation via PR och artefakter. | Ny gemensam generation/receipt, actual geometry/quality/rights separat; intern export aldrig liktydig med kundbehörighet. |
| Export + coverage-report → karta.html / lansstyrelsen-tackning.html | map load no-store men tidigare lager kan kvarstå; popup har diarienummer, separata coverage-siffror; D2.2f.3 verifierade hazard. Ingen faktisk webbcache- eller distribuerad cacheinventering. | Rensa/spärra tidigare projektion, sen response får ej återinföra; D2.2f.8b faktisk browseracceptans HOLD. |
| Workflow-artifact / log / Git history / PR-branch → nya kopior/restores | daily, monthly, handling har konfigurerade 30 artifact-retention-days, geocoding uploads match/candidate/export; daily loggar samples. Konfigurerat antal är inte en vald personuppgiftsfrist; log-retention, CDN, kloner, faktiska artefakter, backups och externa mottagare ej verifierade. | Kartlägg ägarskap, kopior, faktisk retention, återställningspolicy och spärr före varje ny användning; inga automatiska Git-rewrites eller artifact deletes. |

Detta är en **bounded dependency map**, inte komplett process-/lagringsinventering och inte bevis för Azure, OneDrive, DB, backup, privata arkiv eller andra källors totala kopieantal. P0.1 gemensamt scope och P0.2c M=0 / C=6 dokumentära kandidater kvar; 11 bevisluckor kvar. Varje ny källa behöver egen faktisk fält-/kopiekarta i samma modell.

## 2. Gemensam beständig syntetisk head

[Modul](../scripts/shared_privacy_durable_head_rehearsal.py) återanvänder P0.3a:s exakta policy, Fence, Action, Copy, propose/check_copy. Mönster från befintlig [Sentinel SQLite store](../scripts/sentinel_reference_lock_store.py) (explicit create-only, mode=rw, BEGIN IMMEDIATE, DELETE journal, FULL sync, caller-held expected checkpoint) och [property generation switch](../scripts/property_snapshot_match.py) (oberoende predecessor pins, HOLD vid drift, ingen automatisk fallback), men de domänspecifika lagren ändras/anropas inte. En enda syntetisk target per privat disposable fixture-DB; endast canonical metadata, aldrig källbytes eller faktiska projektioner.

- Varje läsning, admission och advance öppnar befintlig DB; explicit confirm_synthetic, independent full expected Fence, byte-likhet och shape/marker bounds inom samma write reservation. OBS: ett separat betrott head lämnas av caller, inte härledd från DB. Ingen öppning skapar ny DB utom uttrycklig genesis.
- Advance återanvänder exakt P0.3a action-prövning och villkorad UPDATE med föregående head; raderar enbart de sex möjliga syntetiska admission-markörerna i samma transaktion. Metadata-marker admission återvalideras under samma lås; gammal konkurrerande marker kan aldrig överleva en ny generation i modellen. Raw/log avvisas, expiry döljer markers utan att automatiskt radera. Erasure/restriction kan inte återöppnas genom correction.
- Samtidiga writers med samma expected head: en commit, en stale HOLD. Sen admission: antingen sker före advance och invalidéras, eller efter advance och avvisas. Läsresultat gäller vid transaktionen, inte en framtida extern leverans. Ingen external publish/actual restore, fysisk radering, authority, verklig kundvisning eller nätkontakt.
- Fel före commit rullar tillbaka; fel efter commit kräver oberoende beräknad successor-head. Local reopen och kopia av stängd fixture-DB testade. Ingen process-kill/power-loss-certifiering, adversarial path/schema, full historisk journal, multi-target atomär dependency graph, autentiserad extern monotont head/custody eller klockevidens. **Om både DB och oberoende expected head återställs till samma gamla version kan testet inte upptäcka detta; negativt begränsningstest visar det uttryckligen.** Inget generellt löfte om anti-rollback eller distributed transaction.

## 3. Verifiering

Python 3.12.16; **14 nya testmetoder +128 ärvda =142/142 lokalt PASS**, compileall PASS. 15 exakta ärvda Git-blobbar kontrollerade mot main (tre docs, sex moduler, sex tester), två oberoende anslutningar från två trådar; create-only/no implicit create, explicit confirm, restart/reopen, stale/relabelled copy/backup, old DB, expiry, restriction/erase, marker corruption, pre/postcommit exception och race. Tidigare continuity-test skyddar baseline/ofullständig observation; ingen verklig radering eller restore körd. SHA-256 modul `eaae1d10a0d34b6d2fb6e02ba6db587efbe0df63f16d1e654dff127f6dc816a7`; test `aa49f7ab8e82911df1cca120e2aef39c1f2a6e1927a609e41830dc11682f2898`.

Kod-/konfigurationspins:
- `scripts/search_lansstyrelsen_diary_browser.py`: `2fe8c67642b619668ded1bc3c9c68e85ebc4d48d`
- `scripts/persist_lansstyrelsen_diary.py`: `641287a8fbb70ac8854c905a2c32bc7a6ac119b3`
- `scripts/collect_lansstyrelsen_monthly_snapshot.py`: `47a6c430e3a15a43f4020ccf7c5dc6835187a385`
- `scripts/persist_lansstyrelsen_snapshots.py`: `a65cb3bfd6deeb365d38864f1913ba8bb5698f95`
- `scripts/collect_lansstyrelsen_case_handlings.py`: `63aeeee2c12f77efc1dfe712a311b6ea4d219d7f`
- `scripts/restore_lansstyrelsen_case_history.py`: `1d394f1a914e60252d7575ccad7656d4a6166345`
- `scripts/analyze_lansstyrelsen_handlings.py`: `4510afaae48cb2366619db0738fc755dd0f91a68`
- `scripts/classify_lansstyrelsen_action_leads.py`: `6f8d717f555afcf9be924adeee04fe99ed1a2915`
- `scripts/lansstyrelsen_diary_geocoding.py`: `4e626fdd47d8d4016b4e52ddf2daaf0ae25dd8c1`
- `scripts/lansstyrelsen_diary_protected_area_match.py`: `4c54104fb277e399b9f224c91aa3f0c0d7ad4a96`
- `scripts/lansstyrelsen_diary_web_export.py`: `10cfcd44bdde0c3ccf72370e5d105ea4e90fc5c9`
- `docs/karta.html`: `231fd7ef938072650309fb336326d4ebdcd6e946`
- `docs/lansstyrelsen-tackning.html`: `9350ed0b6bde6043acebb99adbf0249355030142`
- `.github/workflows/lansstyrelsen-diary-search.yml`: `f79c553b2b0a7efa7f2b15eba39cb084e85320a9`
- `.github/workflows/lansstyrelsen-monthly-snapshots.yml`: `8ab508a34f9118171d6e5eba3c1d102a191f7398`
- `.github/workflows/lansstyrelsen-case-handling-history.yml`: `26a7e95c56300273ae058d5d459d855eb6346e15`
- `.github/workflows/lansstyrelsen-diary-geocoding-integration.yml`: `2fd67694b4cdcd4a23f762a41b71a7fde3767264`
- `scripts/sentinel_reference_lock_store.py`: `44b94321dde0a081462ef42aa5fb3c20750a339d`
- `scripts/property_snapshot_match.py`: `818bfd17cb2d7c3b2aaa0823dfb9ef0f69e9d648`

## 4. Nästa steg och preflight

P0.3c: separat syntetiskt oberoende checkpoint/custody samt multi-target dependency fan-out med scope/alias och current-head recheck nära external publication; kvalificera separat varje verklig kopia/restore/roll och gallringsbeslut, ingen ny retentionfrist. Därefter P0.4 kombinationsrisk, P0.5 minimerad kundprojektion, P0.6 verklig pilot efter explicit grant. D2.2f.8b route census HOLD, actual browser/adapter separat; D2.2e.5d A/B unselected / inget mejl, D2.2e.5 pause activation/realdata/P1c/D2.5b1/G3/G4/private AIV/custody/production/customer release HOLD, Life2Taiga pausad.

Main `33200291fe6c552c7595f36e802d081d967eab56`: efter #2628 tillkom endast oberoende D2.2f.8b runtime-dokument/JSON och additiv handover, hela main behållen. Tre centrala dokument reread, 19/19 map pins reread unchanged, 29 selected workflow trigger prefixes unchanged (no selected direct diary/path trigger; generic snapshot tests/** and customer UI handover PR/push may trigger ordinary checks). 23 observerade öppna PR sets, 9 äldre central-only REVIEW; ingen ny aktiv target overlap observerad, inte atomär reservation. Ingen ny workflow, dispatch, faktisk dataåtkomst, global pausgaranti, source/data status eller runtimeändring. Hosted CI för denna PR ej verifierad, ingen auto-merge.
