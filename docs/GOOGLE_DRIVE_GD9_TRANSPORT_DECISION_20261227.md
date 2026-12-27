# GD9 – samlad kapacitets-, säkerhets- och rättighetsbedömning (2026-12-27)

Work-ID INFRA-ONEDRIVE-ACCESS-001 / GD9.1. Dokumentär, offline och inert bedömning, ingen ny behörighet. #2534 verifierad merged, bas `68dbdb8cfdb89ec4cf7c44463832661287001ab4`. Tidigare GD8d.3-kvitto återförenas med fullständig main. Ingen ny Google Drive/OneDrive-/leverantörsåtkomst, uppladdning, hämtning, privat data, kostnad eller produktionsåtgärd.

## 1. Verifierade enskilda syntetiska transportprov

Källa: [transportplanens mottagningskvitton](PROPERTY_INVENTORY_ONEDRIVE_TRANSPORT_PLAN_20261221.md) samt respektive sanerade issue-kommentar. Alla prov på separata explicit godkända engångsåtgärder. Storlek och båda digest-värden jämfördes på faktiskt mottagna bytes före respektive formatkontroll. Uppgifterna nedan är observerade, avrundade enskilda wall-clock-tider, inte benchmark eller garanterad deadline.

| Format/kvitto | Byte | Raw-reference (s) | Materialisering (s) | Resultat |
|---|---:|---:|---:|---|
| [JSON GD7b](https://github.com/dahlinrobert-lgtm/Skog/issues/2499#issuecomment-8127338086) | 792 | 0.803 | 0.104 | Exakt syntetisk JSON |
| [ZIP GD8a.3](https://github.com/dahlinrobert-lgtm/Skog/issues/2499#issuecomment-8127859469) | 640 | 0.932 | 0.109 | Exakta två medlemmar/CRC |
| [GML GD8b.3](https://github.com/dahlinrobert-lgtm/Skog/issues/2499#issuecomment-8128307146) | 627 | 1.174 | 0.155 | Exakt syntetisk XML/geometri |
| [GeoPackage GD8c.3](https://github.com/dahlinrobert-lgtm/Skog/issues/2499#issuecomment-8128976194) | 11264 | 1.782 | 0.256 | Exakt syntetisk SQLite/punkt |
| [GeoJSON GD8d.3](https://github.com/dahlinrobert-lgtm/Skog/issues/2499#issuecomment-8129449979) | 373 | 1.483 | 0.555 | Exakt syntetisk punkt/polygon |
| Summa | 13696 | – | – | Fem separata små filer |

Största enskilda observerade fil 11264 byte (11 KiB), total 13696 byte (~13,37 KiB). Ingen uppmätt skalning, upprepningsstatistik, parallellitet eller uthållighet. Metadata före läsning 11/11 per kvitto; uppladdningens providerrapporterade checksum är **inte** i sig råbytesbevis. Råreferensens artifact-ID är inte Drive-item-ID. Testresultatet är funktionell exakt transport för dessa fem fasta prover, inte generic parser-kompatibilitet, formell OGC/GDAL-validering eller produktionsbehörighet. Samtliga existerande fixture-bedömningar har authority flags false / HOLD.

## 2. Kapacitetsgap – konkret PM-035 032

Den [tidigare dokumentära arkivpreflighten](PM_035_REAL_HARVEST_ARCHIVE_PREFLIGHT_20261226.md) anger exakt historiskt ZIP 103771805 byte (~98,96 MiB) och inre JSON 319998857 byte (~305,17 MiB), snapshot 20261202T180727Z, 133809 nationella poster. Detta är dokumenterade historiska värden, inte ny observation av fysisk filresidency, råinnehåll eller aktualitet. Arkivet är cirka 9213 gånger större än största enskilda GD-prov. Att begränsa output till 20 Boden-rader begränsar inte mängden input som måste läsas och valideras. Inga extrapolerade transfer-tider, kvoter, fria utrymmen eller abonnemangslöften.

| Grind | Status | Krav innan uppgradering av status |
|---|---|---|
| Individuell exakt syntetisk roundtrip | PASS i fast scope | Bevara kvitton, inte köra om |
| Hård överföringsgräns, total deadline/cancel, interna retries | HOLD | Dokumenterat och oberoende verifierat faktiskt verkställande på vald väg; lokalt läsbuffer/timeout räcker inte |
| Atomisk item/revision/bytes-bindning | HOLD | Bevisad exakt versionsbunden råbytesmekanism; metadata före/efter räcker inte |
| Storleks-/minnes-/parserkapacitet, felhantering | HOLD | Separat kontrollerat inert representativt syntetiskt test med budget och fail-closed, efter hard-control design; ingen automatisk skala eller verklig fil |
| Lagring, retention, kostnad/kvot | UNKNOWN/HOLD | Aktuell verifierad kapacitets- och kostnadsbudget, ägarbeslut; ingen ny prenumeration eller kostnad |
| Privat custody och minsta behörighet | PARTIAL/HOLD | Owner-only observerat i testmappen; teknisk connectorbegränsning, konto-/AI-åtkomst, retention/deletion och audit ej etablerade. Ingen cross-AI access eller permanent arbetsyta |
| Källrättigheter, personuppgifter, kommersiell visning | HOLD | Produktspecifik källa/licens/ändamål och fält-/länkningsrisk, separat kundpubliceringsbeslut. Tidigare dokumenterad conditional_green/pending_product_layer_check ej generellt klartecken |
| Verklig transport/migration/produktion | HOLD | Samtliga relevanta grindar och oberoende exakt owner-go; aldrig ärvda syntetiska undantag |

Beslut: Google Drive kvar som existerande privat syntetisk testyta, inte godkänd permanent realdata-/produktionsyta. OneDrive förblir original custody; ingen kopiering eller migration. Om en ny kanal senare övervägs ska riktiga filer först kräva tekniskt verkställda budgetar, version, källrätt och avgränsat ägarbeslut. Inga nya verkliga filer, nya behörigheter, settings, rutiner eller provideranrop. Vid okänd/avvikande status HOLD, ingen retry/fallback, ingen falsk borttagning eller larm från första baslinjen.

## 3. Rekommenderad snabbaste väg till första verkliga privatgranskade rader

Välj redan förberedd [PM-035 032B ägarlokal väg](PM_035_LOCAL_HARVEST_OWNER_PREFLIGHT_20261226.md) framför att flytta det stora originalarkivet till Google Drive. Inget nytt körkommando/direktiv i denna bedömning. Relevant tidigare [main Snapshot CI #52020868453](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52020868453) på exakt `748b5817bcf637194dc38dc9f30bc29f2f4e6cd0` observerad completed/success; detta ersätter tidigare in_progress i 032B-doc som historisk observation och bevisar inte faktisk Windows-residency eller lokala resurs-/isoleringsgrindar. Befintlig [projektorkandidat](PM_035_LOCAL_HARVEST_PROJECTION_20261226.md) har tidigare 18 syntetiska testmetoder PASS; inte nya tester nu. Ingen faktisk Windows-körning.

1. GD9.1 dokumentärt beslut: functional synthetic PASS, real transport HOLD; ägaren granskar och mergar.
2. GD9.2, parallellt men utan dataåtkomst: välj privat Windowsdator, bekräfta att den exakta tidigare ZIP-kopian redan är tillgänglig lokalt utanför sync, utan öppning/hash/hydration/hämtning; kontrollera redan installerad Python 3.12 och exakt kodpin, minst 8 GiB ledig RAM, minst 1 GiB ledig lokal disk samt offline-/isoleringsförutsättningar enligt 032B. Inga privata sökvägar i chatten, ingen installation/policyändring/bypass. Status endast ja/nej/unknown. Om saknas HOLD.
3. Separat owner-go först efter komplett preflight: exakt lokal ZIP enligt befintliga pins, ett försök, 10 min, max 20 Boden, ingen ny leverantör/molnrequest, inga råattribut/ID/geometri/larm. Inte auktoriserat av detta dokument. Granskat aktiveringskommando först då. Observerad timeout/minneslast/Windows-isolering inte garanterad av tidigare syntetiska tester.
4. Efter eventuellt PASS separat minimerad output- och länkningsriskgranskning och eget beslut om privat preview. Inga osäkra datum-/arealfält, ingen framställning som livefeed/utförd avverkning, inga kartmarkörer eller kundvisning automatiskt. 0/20 verkliga rader i nuläget.
5. GD9.3 för långsiktig transport: separat offline kontrollkontrakt och syntetiskt testprotokoll för begränsningar, kapacitet, custody/retention och rättigheter; inte prerequisite för redan lokalt resident offline 032B om dess egna grindar är uppfyllda. Inget molnprov före separat godkännande och relevanta tekniska krav.

## 4. Granskning

Tre obligatoriska main docs samt PM-035 031, 032 projektor och 032B ägarpreflight lästa. Tidigare fem kvitton sammanställda; aritmetik från dokumenterade storlekar. Dokumentation-only, inga programtester eller CI workflows ändrade, ingen påstådd ny hosted verifiering. #2534 mergad, tidigare GD8d.3 kvitto och hela aktuella main bevarade. 23 observerade öppna PR sets, nio äldre handover-only REVIEW, inget aktivt målöverlapp observerat. Ingen auto-merge. Källa/dataöversikt oförändrade; kundpublicering, Windows faktisk körning och realdataanrop HOLD.


## 5. GD9.2a – lagringsroller och migrationsprincip (förslag)

#2535 verifierad merged; [GD9.2a storage role and custody proposal](SKOGSSIKT_STORAGE_ROLE_AND_CUSTODY_PLAN_20261227.md). No migration recommended now: retain source-specific originals (OneDrive where recorded, national `data/national/` remains authoritative); keep OneDrive manual archive/reserve, private computer offline processing, Google Drive synthetic-only today and proposed small approved minimized AI work area later, Azure prior source-specific storage/service candidate, customer projection separate release gate. No global custody reclassification, cross-AI data access or public/private movement. Dataset-based metadata/backup/restore inventory proposed repo-only first, private access separate. GD9.2b next: current private-device availability and already resident exact archive outside sync yes/no/unknown before existing 032B metadata/code preflight; no path, open/hash/hydration or actual run. Then separate exact one-shot owner-go (1 attempt/10 min/max20), 0/20 actual rows. GD9.3 offline controls parallel; GD9.4 custody inventory proposal. Three main docs and GD9.1/transport/032B read; 23 observed open PR sets, nine older handover-only REVIEW, no active target overlap observed. Doc-only, no program tests, real data, local device/file access, cloud calls, migration, settings or cost. Source/data overview unchanged, no auto-merge.


## 6. GD9.3a – inert synthetic capacity rehearsal

#2537 verifierad merged, owner at work computer; no private data access, GD9.2b/PM-035 032B and 032 HOLD, 0/20 real rows. [GD9.3a](GOOGLE_DRIVE_GD9_3_CAPACITY_REHEARSAL_20261227.md): new pure `scripts/google_drive_workspace_capacity.py` + tests, four deterministic synthetic binary levels 16/64/256/1024 KiB (exact local pins), exact ordered prefix, max proposed 1 MiB/stage, 1392640 planned bytes one direction/2785280 roundtrip all stages, proposed ceilings 2/4 MiB and 120 s/stage, 1 proposed upload/read each; logical bounds only, not hard connector controls or authority. Sixteen typed controls incl. atomic version/hard wire+deadline, no retry/fallback, least privilege, custody/retention/cost/rights, independent review and separate owner approval per operation. Strict schema/type/budget and any false/unknown/missing control HOLD; complete declaration review only; all authority/enforcement/transport/capacity flags false. Existing exact 792-byte canary raw preflight unchanged. 13 new + 102 existing local tests PASS (115 total), compileall PASS new code/tests, no workflow changes/dedicated hosted selection claim. No private file, cloud call, upload/read, device file access, migration, cost or real data. Next GD9.3b repo-only actual connector/control mapping, HOLD if hard controls absent; GD9.4 repo-only custody inventory separate; 032B only when private device/preflight available. Three main docs reviewed, 23 open PR sets, nine older handover-only REVIEW, no active target overlap observed. Source/data overview unchanged, no auto-merge.


## 7. GD9.3b – connector control review

#2537/#2538 verified merged; [GD9.3b actual exposed connector review](GOOGLE_DRIVE_GD9_3B_CONNECTOR_CONTROL_REVIEW_20261227.md). 16 controls mapped: 4 historical/contract partial, 3 procedural, 9 unresolved. Raw reference and create-new contract exist, but no exposed atomic version-bound raw fetch, hard wire bytes/total deadline/cancel/retry parameters, independent grant/custody/retention/cost/rights evidence; revision fetch returns text, metadata not version-bound. No provider API inference or bypass. Existing checker replay s16k logical 16384/32768 bytes: only synthetic design true, approval false, other 14 unknown, 15 unmet, HOLD all authority flags false; 13 existing tests rerun PASS. Draft connector support questions not submitted. No larger test/real data/read/write, no private access or cost. GD9.4 next repo-only documented custody/copy/restore inventory; customer testdata development independent. GD9.2b/032B and actual 032 HOLD on work computer, 0/20 real rows, original custody and release unchanged. Three main docs reviewed, 23 observed open PR sets, nine older handover-only REVIEW, no active target overlap observed. Documentation-only, no code/workflow/new tests, no auto-merge.


## 8. GD9.4a – dokumenterad lagringsinventering

#2539 verified merged; preserve full latest main `c10c818e66e5820cabaccf2a142f63400f767d76` plus GD9.3b review (former publication HOLD resolved; no larger cloud test). [GD9.4a documented storage inventory](SKOGSSIKT_GD9_4_DOCUMENTED_STORAGE_INVENTORY_20261227.md): first repo-only 11 source/analysis families + 1 synthetic scope, distinguish historical restore R, byte match B, metadata M, QA Q, synthetic S, unknown U. National Git original R five snapshots 133809 rows and dated Azure B 3/3, OneDrive historical analysis ZIP metadata/403; SCB/LM/NVR/Samråd/Älgdata/Satmosaik/laser separate evidence, no current private residency. Life2Taiga + diary 47 successful output commits, 141 entries, 139 distinct blobs, 713180259 logical/712819169 unique metadata-byte; diary 702678205 (~98.6% of this subset unique), not billed storage/restore. No global custody reclassification, actual archive access, backup claim, migration, real/prod rights or cost. Next GD9.4b machine-readable source/evidence inventory offline then expand documented coverage; GD9.3b hard controls HOLD; 032B/032 paused work computer, 0/20. Three main docs and scoped receipts reviewed, 23 open PR sets, nine older handover-only REVIEW, no active target overlap observed. Doc-only, no code/new tests/workflows, source/data overview unchanged, no auto-merge.
