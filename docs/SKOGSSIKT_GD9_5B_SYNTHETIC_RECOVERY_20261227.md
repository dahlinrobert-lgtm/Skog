# GD9.5b – syntetisk isolerad återställningsrepetition (2026-12-27)

Task INFRA-ONEDRIVE-ACCESS-001. #2546 verifierad merged, bas `079f80c65a28e2696c316cc77cf510a87849e1d7`. [GD9.5a](SKOGSSIKT_GD9_5A_RECOVERY_PRIORITY_20261227.md) och de tre exakta register-/proposalpinsen, inspektorerna och testerna oförändrade. Ägaren senast på jobbdator; ingen aktuell OD-10/PC-02-rapport och ingen privat/provider/source-åtkomst. Detta är en fristående syntetisk repetition, inte fysisk backup eller faktisk återställning.

## Kontrakt och scenarier

- `scripts/skogssikt_synthetic_recovery_rehearsal.py` tar endast caller-provided exakt dokumentärt trio och en av 11 fixa syntetiska scenarionamn; inga sökvägar, provider-API, shell, filskrivning eller godtycklig payload genom det publika gränssnittet. Nytt fixture-anchor med tre förpinnade bytes (43/46/48, totalt 137 byte; SHA-256 i kod/test), tre accepterade logiska timmar 0/24/48. Två logiska domänetiketter (primary/backup) är **inte** bevisad oberoende administration, autentiserad anchor, retention eller olika medie-/kontodomäner. Ingen generell nyckel-/payload-/restore-engine.
- Återskapa exakt ordnad full historik med alla tre SHA-/storlekspins, aldrig gissa från latest-pekare; trasig/stale/saknad pekare markeras men får inte skriva om historiken. Beräkna senaste verifierade timme, senaste obrutna prefix och skillnad mellan prefix och syntetisk accepterad head; om ingen baslinje kan verifieras är skillnaden null, inte noll. Detta är en logisk **fixture-prefixlucka**, inte faktisk förlorad data eller real RPO. 
- Full rekonstruktion kräver samtliga tre versioner, även om enstaka senaste version är exakt. Vid ofullständighet karantän, tom returnerad materialisering; även 24 h fixture-lucka som matchar föreslaget P1 RPO får inte bli full historik. Materialiserade exakta fixturebytes hålls i separat minne. Två kompletta logiska domäner, en komplett logisk domän eller union-only skiljs explicit; alla återlämnade beslut HOLD, authority/owner/operation false, faktisk RPO/RTO/current availability/independent backup unknown.
- Separat unittest skapar endast tre syntetiska original och en ny restore-katalog i TemporaryDirectory, skriver rekonstruerade fixturebytes create-only (xb), jämför readback SHA mot originalen, nekar andra create av samma mål och verifierar oförändrade original. Detta är verklig lokal fil-I/O endast på självskapade fixtures i testet; reduceraren läser inte originalkatalogen, den bygger från fasta scenario-bytes. Ingen atomisk real commit, extern ankareattest, autentiserad versionsbindning, oberoende backup, distribuerad restore, hårda wire/CPU/minnesgränser eller kund-/produktionsvisning påstås.

| Scenario | Resultat | Verifierade versioner | Fixture-prefixlucka h | Materialiserat byte | Median ms |
|---|---|---|---:|---:|---:|
| clean | complete two logical domains | v1, v2, v3 | 0 | 137 | 0.413 |
| lost_pointer | complete two logical domains | v1, v2, v3 | 0 | 137 | 0.417 |
| stale_pointer | complete two logical domains | v1, v2, v3 | 0 | 137 | 0.404 |
| corrupt_pointer | complete two logical domains | v1, v2, v3 | 0 | 137 | 0.436 |
| corrupt_payload | complete one logical domain | v1, v2, v3 | 0 | 137 | 0.406 |
| wrong_version | complete one logical domain | v1, v2, v3 | 0 | 137 | 0.418 |
| stale_backup | quarantine | v1, v2 | 24 | 0 | 0.410 |
| interior_gap | quarantine | v1, v3 | 48 | 0 | 0.410 |
| both_unavailable | quarantine | — | unknown | 0 | 0.422 |
| backup_unavailable | complete one logical domain | v1, v2, v3 | 0 | 137 | 0.417 |
| mixed_copies | complete union only | v1, v2, v3 | 0 | 137 | 0.427 |

8 helt rekonstruerade scopes (4 båda logiska domäner, 3 en komplett logisk domän, 1 union-only), 3 karantän; inga partiella materialiseringar. 31 upprepningar/scenario i samma lokala Pythonprocess, median inklusive exakt trio-inspektion + in-memory fixture, före/utan lokal fil-I/O; mätningar ej pin, ej SLA eller extrapolering till verkliga data/provider. Felaktig samma-längd payload och fel version godtas inte; fallback endast mellan explicit syntetiska domänetiketter, aldrig live provider. Ingen ny data- eller backupkadens.

## Verifiering

Python 3.12.16: `python -m unittest discover -s tests -q` i avgränsad tempkatalog med de tre exakta föregående modulerna/register/testerna och ny repetition: 34/34 PASS (9 nya + 25 oförändrade). Fristående scenario-oracle med 11 outcome-rader, SHA-oracle, no-partial, same-length mutation i båda domäner, one/union-only, create-only temp readback och originalparitet, bad trio/scenario/domain, deterministic repeat. `python -m compileall -q scripts tests` PASS. Inte full repo-suite/hosted dedicated selection, ingen ny workflow. Tre huvuddocs, AGENTS, STORAGE_INVENTORY, projektregler och preflight, GD9.4c/5a exakta register/code/test genomgångna. AI-review open title match 0, incoming namn/isolated PR rubriker observerade, inga reviewrapporter lästa. 23 gamla öppna PR sets, nio handover-only REVIEW, senaste 11 dec; oberoende äldre scopes, inga aktiva target-overlapp observerade vid start. Ingen atomär reservation/auto-merge.

## Nästa steg

GD9.5c föreslagen separat dokumentär gate-review: autentiserad anchor/version, oberoende domän/administration, immutable/retention, freshness, signerad/engångsdisposition, isolerad write/readback/restore och faktiska resursbudgetar; därefter eventuellt GD9.6 inert projektledarprojektion av register + prioritet + explicit scope/unknown, inte ny operativ källa. PM-031 police read-only prior candidate kvar utan dispatch. Real backup/restore och GD9.7 kräver separat ägarbeslut efter relevanta tekniska/rättighets-/custodygrindar. OD-10/PC-02 fortsatt operativ källa; Google Drive syntetisk-only, OneDrive originalroller kvar, ingen migrering. GD9.3b hard controls HOLD; GD9.2b/032B/032 pausad, 0/20. Ingen verklig fil/source/provider/backup/restore/transfer, kostnad eller produktionsåtgärd.

Publiceringspreflight: ny aktiv #2547 träffar AI_HANDOVER.md (24 öppna PR sets). GD9.5b kandidatbranch bevaras efter exakta readbacks; PR-öppnande HOLD tills #2547 mergad och ny preflight; inga ändringar i den andra PR:n eller main.

Publicerings-HOLD löst: #2547 verifierad merged `f3155fd3dbdba67a3f4aa1f519abab34b9d95d21`. Jämförelse från föregående bas `079f80c65a28e2696c316cc77cf510a87849e1d7`: fyra LST-P1b-filer plus central handover. Tre huvuddokument återlästa; de tre GD9.4/5a-pinsen, inspektorerna och tidigare tests oförändrade. Hela nyaste main-handover bevarad, tidigare GD9.5b text och två exakta kod/testblobbar oförändrade. Ny lokal riktad körning 34/34 PASS, compileall PASS; alla tre registerpins matchar. 23 öppna PR sets, nio äldre handover-only REVIEW, inga aktiva target-overlapp observerade. Ny fast-forward tvåförälders merge i kandidatbranch, ingen auto-merge eller privat åtkomst.
