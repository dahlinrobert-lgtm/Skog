# Skogssikt – föreslagen lagringsroll och custody per datamängd (2026-12-27)

GD9.2a, dokumentärt förslag för ägargranskning efter #2535 (verifierad merged). Bas `18aab4220e8a7becda41e2bf59250ca13a8f652d`. Ägaren efterfrågar Google Drive/OneDrive/privat dator och eventuell migrering. Ingen migrering, synkronisering, ny lagring, uppgradering, åtkomstförändring eller realdataåtkomst godkänns här. GD9.1 och samtliga tidigare källa/custody/rättighets-/säkerhetsgrindar kvarstår. Detta är en föreslagen rollkarta och inte ny driftarkitektur eller ägarbeslut om att flytta filer.

## 1. Rollfördelning

| Miljö | Roll nu | Rekommenderad roll framåt | Uttryckligen inte |
|---|---|---|---|
| OneDrive privat | Befintlig manuell lagring/arkiv och analyskopior med källspecifik custody; tidigare privata råconnectorförsök 403 | Bevara allt befintligt; manuella/lågfrekventa leveranser, historiska original där så registrerat, privata dokument och reservkopior enligt datamängdens beslut | Inte generell masstransport till AI, inte radera/flytta original eller påstå att OneDrive är auktoritativt för varje källa |
| Google Drive privat | Befintlig avgränsad syntetisk testmapp; fem individuella funktionella byteexakta roundtrips | Efter separat kvalificering: liten AI-samarbetsyta för godkända minimerade arbetsunderlag, sanerade manifest/rapporter, syntetiska testfixturer och kontrollerade härledda kopior; separata rättighets- och retentionbeslut | Inte nytt råarkiv, backup, automatisk ingest, produktionslagring, arbetsgivardata, känsliga/personuppgifter eller hela OneDrive |
| Privat dator | Befintliga lokala data/verktyg, faktisk aktuell filresidency okänd | Offline bearbetning, validering och tunga GIS-uppgifter av godkända redan lokalt tillgängliga filer; lokala temporära arbetskopior i privat icke-synkad katalog; lokal-only data kartläggs innan backup | Inte enda oersättliga kopia, ingen automatisk upphämtning/synk, inte jobbdator/arbetsgivar-VPN |
| GitHub Skog | Kod, konfiguration, handover, versionshistorik och dokumenterade redan publika datamängder | Fortsatt auktoritativ kod/dokumentation och där redan beslutat auktoritativ källhistorik (nationella data/national/), testdata, sanerade receipts; endast publiceringsgodkänt innehåll | Inga nya privata råfiler, credentials eller identifierande metadata i publikt repo/artifacts |
| Azure | Befintliga källspecifika privata resurser och analyskopior enligt tidigare beslut, automatiserad nationell läsning ej driftsatt | Kandidat för större maskinläsbara arkiv, automatiserade pipelines och serviceåtkomst där källvillkor/region/identitet/kostnad verifieras; kontrollerad versions-/retention-/backupdesign | Inte fritt flyttmål för alla filer, inte ny tjänst eller överföring utan separat beslut |
| Kundtjänstens datalager/API | PostGIS/release- och åtkomstdesign/prövning, inte generell live publicering | Endast granskad härledd kundprojektion efter releasegrindar, inte råarkiv eller AI-arbetsyta | Inga direktlänkar till privat Drive/OneDrive, råa fastighets-ID/persondata eller automatiska larm från första baslinjen |
| ChatGPT Library | Arbetsleveranser där godkänt | Sanerade dokument/rapporter/mockups, inte extra primär geodata-backup | Inga privata råarkiv eller bred cross-AI delning |

Källspecifik nyans: [AI_HANDOVER](AI_HANDOVER.md) och [dataöversikt](SKOGSKOLL_DATA_OVERVIEW.md) beskriver nationella originalarkivet `data/national/` som auktoritativt samt separata historiska OneDrive- och Azure-analyskopior. GD9.1:s "OneDrive original custody" betyder **bevara original som redan finns där**, inte omklassificera nationella originalet eller andra källors custody. För nationell Azure-analyskopia finns tidigare dokumenterad byteverifiering och separat reader/writer; runtimeåtkomst och produktionsrätt inte aktiverade. För fastighetsindelning finns dokumenterat LM-beslut med specifik Azure/region/ändamål; detta är en historisk projektobservation, inte ny juridisk bedömning eller tillstånd att placera i Google Drive. Produkt/licens/personuppgift och behandling per källa ska styrkas separat. Inga nya källor ändras.

## 2. Ingen migration nu

OneDrive behålls och befintlig privat dator behålls. Ingen dubblering av hela arkiv, ingen automatisk synk mellan tjänster. Google Drive ska göra AI-arbete enklare med minimerat material, inte ersätta lagringsarkitekturen. Inte ens verkliga små rapporter är godkända för Drive ännu: först specifikt innehåll/ändamål, privat accessgräns, verkställd storleks-/tids-/versionsgräns, integritet/kostnad/retention och separat owner-go. Fem syntetiska småfiler är inte kapacitets-, säkerhets- eller rättighetsgodkännande.

Förslag till framtida inventeringsschema (endast sanerad metadata, inga kontoanrop i detta steg): stabil dataset-alias, source/scope, auktoritativ miljö enligt tidigare beslut, ändamål, original/kopia/härledning, historisk observerad storlek/tid med provenance och freshness, känslighetsklass, rättighetsstatus, backup/restore-bevis, aktuell tillgänglighet unknown tills verifierad, ansvarig, föreslagen disposition keep/copy-review/hold. Privata paths, owner/item-ID, länkar, tokens och råattribut hålls privat. Unknown är ej saknad fil. Ingen inventering av privata arkiv utan separat scope/medgivande.

För varje eventuell framtida flytt: dokumentera källa och destination, exakt rättighets-/kostnads-/kapacitetsbedömning, läs/skrivbudget och tekniskt verkställda kontroller, separat ägarbeslut, kopiera först (create-only), oberoende byte/hash och restore/replay, säkra att destinationen är separat och rollback möjligt; först därefter separat cutover-beslut. Radering av original kräver eget uttryckligt beslut och retention/backup-bevis. Inga falska borttagningar, historiska larm eller ersättning av original med feature-delta utan förlustfrihet. Synkronisering är inte oberoende backup; kopior och återställning behöver faktiskt verifieras.

## 3. Prioriterad utvecklingsordning

| Steg | Åtgärd | Status/avgränsning |
|---|---|---|
| GD9.1 | Fem syntetiska roundtrips + kapacitetsgap | #2535 merged, verklig transport HOLD |
| GD9.2a | Föreslagen rollfördelning och migrationsprincip | Dokumentär kandidat; ägargranskning |
| GD9.2b | Privat owner-local 032B preflight enligt [befintliga instruktioner](PM_035_LOCAL_HARVEST_OWNER_PREFLIGHT_20261226.md) | Bekräfta privat dator, redan resident exact ZIP utanför sync utan öppning/hash/hydration/hämtning, Python 3.12/script-pin, 8 GiB fri RAM/1 GiB disk/offline möjlig. Ingen faktisk körning. Vid jobbdator eller okänt HOLD. Tidigare relevanta [main Snapshot CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52020868453) PASS enligt GD9.1 |
| 032 | En exakt lokal historisk ZIP, 1 försök/10 min/max20 Boden | Separat owner-go först efter komplett preflight, 0/20 nu; ingen ny molnåtkomst eller kostnad |
| 033 | Minimerad output- och privat previewgranskning | Separat beslut, ingen kundvisning/larm per automatik |
| GD9.3 | Offline kontrollkontrakt och syntetiskt kapacitetsprotokoll för begränsad AI-arbetsyta/transport | Parallellt, efter review; ingen ny Drive-körning utan separat godkännande |
| GD9.4 | Datasetbaserad custody/backup-/restore-inventering (repo-only först; privata metadata separat) | Föreslagen, inte inventering eller migration genomförd |
| Senare | Azure/API produktionskoppling per källa | Separata rättighets-/F03-/kostnads-/releasebeslut |

GD9.2b behöver ägarens aktuella enhetsläge och status, inte personlig plats. Ägaren kan svara privat dator/jobb/annan; om privat och exakt tidigare kopia redan tillgänglig utanför sync, ja/nej/vet ej. Inga sökvägar eller filer skickas. Lokal förberedelse och faktisk 032-läsning hålls isär; tidigare 403-mandat förbrukat. Om fil saknas utanför sync ingen automatisk kopiering eller hydration, separat ägarbeslut först.

## 4. Granskning och scope

#2535 verifierad merged, aktuell main inklusive övriga projektändringar läst; tre obligatoriska projektdokument, GD9.1, befintlig transportplan och 032B ägarpreflight lästa. Tidigare arkitektur/rights-beslut bibehållna, SOURCE_STATUS/DATA_OVERVIEW oförändrade. 23 observerade öppna PR sets, nio äldre handover-only REVIEW, inget aktivt målöverlapp observerat. Dokumentation-only, inga programtester, inga Drive/OneDrive/Azure/privat dator-filanrop, ingen inventory av privat data, inga nya kostnader, inga permissions/CI/produktionsändringar. Inget auto-merge.
