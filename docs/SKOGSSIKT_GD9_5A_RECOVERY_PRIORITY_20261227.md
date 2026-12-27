# GD9.5a – dokumentär återställningsprioritering och mål för dataskydd (2026-12-27)

Task INFRA-ONEDRIVE-ACCESS-001. #2544 verifierad merged, bas `393330fdccc87744c008c084085d6b6f3695957c`. Ägaren senast på jobbdator; ingen aktuell privat OD-10/PC-02-rapport. [GD9.4b](SKOGSSIKT_GD9_4B_DOCUMENTED_STORAGE_REGISTER_20261227.md) och [GD9.4c](SKOGSSIKT_GD9_4C_DOCUMENTED_STORAGE_EXTENSION_20261227.md) exakta register, kod och test oförändrade. [PM-031 i STORAGE_INVENTORY](STORAGE_INVENTORY.md#8-pm-031--backup--och-återställningskontroll-2026-11-30) och dataöversikt 2026-11-30 ger tidigare restore-bevis och kvarstående gap. Detta är ett förslag, inte SLA, aktivering, driftplan, behörighet, migration eller ny sanningskälla.

## 1. Principer

- Oersättlig eller potentiellt oersättlig historik (daterade accepterade observationer, original, versions-/revisionskedjor, käll- och auditmanifest) skyddas före regenererbara derivat. Regenererbarhet måste bevisas med exakt original, kod, schema och pins; publicerad latest-state eller source API är inte historikersättning. Bevara samtliga nuvarande original och observationer; inga remove/larm från partiell frånvaro och inga initiala historiska larm.
- RPO (recovery point objective) = föreslagen högsta tillåtna tidsmässiga dataförlust från **accepterad arkivhistorik**, inte tidsfördröjning i leverantörsfeed eller insamlingsschema. För glesa, versionsbundna källor ska varje accepterad version bevaras; ingen äldre version får försvinna som följd av en tidsgräns. RTO (recovery time objective) = föreslagen tid från deklarerad återställningsstart till verifierad återställd definierad datamängd i separat miljö; inte återstart av kundtjänst. Modellen förutsätter verifierad återställningskälla och tillgänglig behörig operatör; faktiska tider/underlag ännu okända. Inga påståenden om ändrade backupintervall, exekvering eller leverantörskapacitet.
- Separera scope R (historisk avgränsad restore), B (byte-match/pin), M (metadata), Q (QA), S (syntetiskt) och dagens tillgång. Ingen bekräftad återkommande oberoende backup härledd från historiska R/B. Versioning/soft-delete/branch rules skyddar vissa fel, inte oberoende backup; administration, retention, recovery credentials, bedrägeri-/rollback-skydd och faktisk restore måste separat bedömas. Skydda även kod, konfiguration, manifests och projektledarhistorik enligt PM-031; de är separata från detta datasetregister, ingen ny alias- eller repo-backup påstås.

## 2. Föreslagna nivåer (ägaren måste senare besluta)

| Prioritet | Antal alias | Förslag RPO / RTO | Motivering |
|---|---:|---|---|
| P1 | 10 | 24 h / 48–72 h | Oersättlig/potentiellt oersättlig historik, originalkedja eller kritiskt underlag; 72 h för särskilt komplexa/stora historiska scopes, tills uppmätt. |
| P2 | 7 | 168 h / 168 h | Versionsbundna referenser, pilotunderlag och analysutdata; varje accepterad version måste bevaras, derivat återskapas först vid bevisad input tillgänglig. |
| HOLD | 3 | Ej satt | Real scope, custody, rättigheter eller genomförbarhet saknas; metadata/planering endast. |
| TEST_ONLY | 1 | Ej satt | Syntetisk testmiljö, inte realdata. |

Prioriteringen är en föreslagen **granskningsordning**, inte turordning för verkställighet eller numerisk riskmodell. All faktisk RPO/RTO, independent_backup, current_availability och nuvarande approvals unknown/false. Alla operationer HOLD. 21 unika alias, 20 source/analysis + 1 synthetic, NVR supplement räknas inte dubbelt. Ej fullständig data-/systeminventering.

| Scope/alias | Prioritet och föreslagen RTO | Nästa dokumentära kontroll |
|---|---|---|
| national-harvest | P1 / 48 h | R fem Git-snapshots/133809 poster; B separat daterad Azure-analyskopia. Verifiera kedja och oberoende kopia; historiska pins separata från latest. |
| completed-harvest | P1 / 72 h | B ägarrapporterad historisk ZIP-readback 2690834814 byte, 1385498 objekt; samordna separat regional REST-scope, ingen likställning eller full restore. |
| lansstyrelsen-diary, life2taiga | P1 / 72 h vardera | M 47 historiska output commits, 141 entries, 139 blobs, 712819169 unika metadata-bytes i just delmängd. D1.3 syntetisk kompaktering bevisar inte real restore eller kostnad. C1c/C1d och rights HOLD. |
| samrad, algdata | P1 / 48 h vardera | M/Q daterade regionala/separata repo-observationer; bevara källnycklar, coverage och historiescope, inte retrorekonstruktion. |
| nvr | P1 / 48 h | R USB 44 filer/909928362 byte; äldre Drive B 22 filer, ej aktuell backupkadens eller real Drive-mandat. Återställningsscope/date separata från backupdag. |
| police-events-raw-archive | P1 / 48 h | R 4 objekt/2026-11-11; granska befintlig PM-031-kvartalsreceipt, inte ny dispatch. |
| rovbase-four-species | P1 / 72 h | M/Q original och geografisk QA; känslig artdata, rättighets-/scopegrind före varje faktisk åtgärd. |
| skogsstyrelsen-burned-areas | P1 / 48 h | M/Q historiska snapshots, ingen restore. Bevara daterad historik och källobservation. |
| scb-municipality, lm-municipality-county-country | P2 / 168 h | Verifiera versionsbundna original och QA (B/Q inte full restore). |
| trafikverket-miljowebb, trafikverket-nvdb-wildlife-frequency | P2 / 168 h | Verifiera pilotversioner separat, aggregerad frekvens inte NVR. |
| trafikverket-nvdb-lastkajen | P2 / 168 h | 21 ZIP/10677114317 metadata-byte; stickprov inte full QA eller restore, kontrollera exakt läns-/versionsscope. |
| lm-ortnamn | P2 / 168 h | Separera nationellt original och index från Luleå B/Q; inga slutsatser om full backup eller release. |
| satmosaik | P2 / 168 h | B/Q tidigare lokal pin, bevara original/inputs och kontrollera rebuildförutsättningar före eventuell ersättning. |
| lm-property, sentinel-laser, viltdata-kill-statistics | HOLD | Avgränsa rättigheter/real scope och custody, inga föreslagna timmar ännu; syntetiska receipts inte realdata. |
| ai-workspace-synthetic | TEST_ONLY | Endast skilda tidigare syntetiska prov; inga verkliga filer, ingen tidsmålsättning. |

PM-031:s redan dokumenterade första restore-kandidat (polisens befintliga read-only workflow) kvarstår villkorad; dokumenterat nästa schematillfälle 2027-01-01 05:17 UTC (06:17 CET), inte verifierad ny körning, ingen uppgift att trigga eller ändra. GD9.5b isolerade syntetiska scenarier ska först studera förlorad senaste pekare, korrupt payload, fel version/kopia, partiell data, äldre backup, saknad återställningsdomän, och återuppbyggnad utan skrivning eller radering av original. Mäta recoverytid/logisk datalucka i fixture, ej real RPO/RTO eller löfte. Ingen verklig backup/restore före separat exakt owner-go, verifierad scope/rätt/pin/medieoberoende/retention/kapacitet, faktisk miljö och kostnadsbeslut. GD9.6 möjlig projektledarprojektion senare; OD-10/PC-02 fortsatt operativ källa. GD9.3b real transport HOLD, Google Drive syntetisk-only idag, OneDrive originalroller kvar, ingen migrering. GD9.2b/032B/032 pausad, 0/20.

## 3. Maskinläsbart och verifiering

[Fast prioriteringsförslag](SKOGSSIKT_GD9_5_RECOVERY_PRIORITY_V1.json), 10322 byte, SHA-256 `f9dbfd72e0c4f973ef53234e9f7a82561b3943fd534b065bb2747cdcee13476e`. Bindning till bägge exakta GD9.4 pins, inga privata paths/IDs, inga authority- eller readiness-koder. Ren `scripts/skogssikt_recovery_priority.py` komponerar exakt paired inspector, ≤16 KiB caller-provided plan bytes (inte wire control), strikt JSON/type/duplicate/alias/profile/target/restore scope/unknown/approval plus exakt pin. Always HOLD, all authority false, inga aktuella tider/backup/availability slutsatser eller inputecho; ingen I/O, network, schedule, recovery eller kundkoppling. Ändrade mål kräver ny granskad version/pin; inte runtime policy.

Python 3.12.16: `python -m unittest discover -s tests -q` i avgränsad temporär katalog med tre avsedda moduler och exakta två register/code/test från huvudrepo: 25/25 PASS (7 nya + 18 oförändrade), 26 semantiska mutationsfall, independent priority/restore/time oracle, invalid pair/pin/framing. `python -m compileall -q scripts tests` PASS. Inte full repo-suite/hosted dedicated selection, ingen ny workflow. Tre huvuddocs, AGENTS, STORAGE_INVENTORY, projektregler och preflight, GD9.4a/b/c, exakta register/code/test genomgångna. AI-review open title match 0, incoming namn/isolated PR rubriker observerade, inga reviewrapporter lästa. 23 gamla öppna PR sets, nio handover-only REVIEW, senaste 11 dec; oberoende äldre scopes, inga aktiva target-overlapp observerade. Ingen atomär reservation/auto-merge. Inga privata rapporter, source/provider anrop, faktisk backup/restore/transfer, kostnad eller produktionsåtgärder.

Publiceringspreflight: ny aktiv #2545 träffar AI_HANDOVER.md (24 öppna PR sets). GD9.5a kandidatbranch kan bevaras efter exakta readbacks, PR-öppnande HOLD tills #2545 mergad och ny preflight; inga ändringar i den andra PR:n eller main.

Publicerings-HOLD löst: #2545 verifierad merged `04d941b746e6f56f32da8f7f14e4e1a6b127b82e`. Jämförelse från föregående bas `393330fdccc87744c008c084085d6b6f3695957c`: fyra D2.4/LST-P1-filer plus central handover. Tre huvuddokument återlästa; de båda GD9.4-registerpinsen, koden och tidigare tests oförändrade. Hela nyaste main-handover bevarad, tidigare GD9.5a text och tre exakta prioriteringsregister/kod/testblobbar oförändrade. Ny lokal riktad körning 25/25 PASS, compileall PASS; alla tre registerpins matchar. 23 öppna PR sets, nio äldre handover-only REVIEW, inga aktiva target-overlapp observerade. Ny fast-forward tvåförälders merge i kandidatbranch, ingen auto-merge eller privat åtkomst.
