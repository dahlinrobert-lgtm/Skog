# Skogsstyrelsen — gemensam daglig snapshot-triage (2026-12-30)

## S1: verifierad read-only drift- och kodrevision

Main vid revision: `c374611ca9688bb762d992c9eec379ab7def512c`. #2705 verifierad mergad: båda Kungjort-workflows saknar cron och sync-jobben är PR-only. Ingen återaktivering. SKOGSKOLL_SOURCE_STATUS.md och SKOGSKOLL_DATA_OVERVIEW.md lästa tillsammans med AI_HANDOVER.md.

| Källa | Schemalagda körningar 28–30 dec (UTC-datum), alla failure | Senaste kontrollerade jobblogg | Befintlig klient |
|---|---|---|---|
| Samråd (prioriterad) | #100–102 | [#102](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52770896731): requests ConnectTimeout, port 443 | GET 90 s, tre lager |
| Återvätningsavtal | #60–62 | [#62](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52756161126): urlopen timeout efter fyra försök | urllib GET/POST 90 s, normalt fyra försök |
| Brända ytor | #69–71 | [#71](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52753930855): urlopen timeout efter fyra försök | urllib GET/POST 90 s, normalt fyra försök |
| Laserskanningsmetadata | #57–59 | [#59](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52753134088): ConnectTimeout 30 s, port 443 | requests GET/POST timeout (30,180) s |

12/12 senaste schemalagda körningar failed; endast fyra senaste jobbloggar granskade för felorsak, inte samtliga tolv loggar. Samtliga fyra befintliga Python-insamlare pekar på `geodpags.skogsstyrelsen.se`. Samråd och laserskanning visar explicit samma värd/anslutningstimeout. Timeout i de andra två är förenlig med samma transportproblem men bevisar inte exakt samma nätverksfel. Ingen ny kontakt med källan; ingen bekräftad leverantörsblockering.

Tidigare oberoende evidens i källstatus: [nätverksprobe #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48861086219) den 11 dec och lokal Windows-probe samma datum gav samma DNS/IP men GitHub TCP/TLS timeout och Windows TLS/REST HTTP 200 samt ZIP Range HTTP 206. Den 12 dec lokala create-only officiella planerad/utförd ZIP gav HTTP 200 och complete manifest. Detta är historisk åtkomstevidens, inte verifierad nutida åtkomst för de fyra lagren eller alternativ transport. Både REST och dessa ZIP-kandidater använder samma värd.

## Exekveringsgränser

- Jobbdator: använd GitHub-webb/ansluten integration för kod, loggar, syntetiska tester och PR-granskning, förutsatt arbetsgivarens IT-regler. Ingen installation, credential-hantering, rådatahämtning, privat arkivåtkomst, arbetsgivar-VPN som alternativ datahämtare, eller nätverkskringgående.
- Samråd-workflow testar på PR men gör livehämtning vid push/schedule/dispatch. Återvätnings-workflow kör insamlaren även på PR med matchande paths (publicering endast main). Brända ytor har PR-skydd för insamling; laserskanningsworkflow schedule/dispatch. Regional monitor har dokumenterad bred push-trigger scripts/**. Ändra inte dessa filer eller kör workflows i S1; isolering och triggerkontroll före kod-PR.
- Statisk kodrevision: samråd avbryter vid kastat insamlingsfel, men kan skriva resultat med partial/unknown manifest om insamlaren returnerar normalt; verifiera konsumentens completeness-gate separat. Återvätning och brända ytor avvisar tom ID-lista och ofullständigt exportantal; laserskanning avvisar tom ID-lista och kontrollerar exporterad mängd. Ingen end-to-end-verifiering av senaste giltiga baslinje, inga nya tester i S1. Ingen observation av faktisk borttagning infereras från failures.
- Inga ändringar på schema, workflow, scripts, originaldata, credentials, Azure, kostnad eller kundvisning. Ingen omkörning eller ny nätverksprobe. Tidigare regional monitor/avverknings- och privacy-HOLD samt GBIF-HOLD består.

## Nästa utvecklingsordning

1. **S2 (jobbdator):** isolerad repo-only revision av samråds completeness-gate, senast giltiga manifest/arkividentitet (endast metadata) och publicerings-/triggergränser för alla fyra; åtgärdsförslag mot PR-livehämtning och stale/failed status. Föreslå sedan specifikt offline-test i väg utan live trigger; kontrollera breda workflow-paths innan ändring. Behåll befintlig drift oförändrad tills avgränsad ändring godkänts/verifierats.
2. **S3 (jobbdator):** syntetisk test av transportfailure, ofullständigt innehåll och första baslinje; bevara senaste giltiga data, fullständig scope och inga falska borttagningar/historiska larm. Separat metadata för daglig observation vs faktisk källpublicering.
3. **S4 (separat godkännande):** nominera en begränsad, tillåten jämförelse av åtkomst från godkänd privat miljö eller officiell leveransväg; ingen live probe från jobbdator, ingen bypass, ingen rådataproduktion. Utred källans drift/åtkomstvillkor innan alternativ används. Privat värd/auktoriserad infrastruktur behöver separat rättighets-, kostnads- och integritetsbedömning.
4. **S5:** efter verifierad transport och fullständighetskontrakt, ett avgränsat samrådsprov först, därefter planerade avverkningsanmälningar enligt tidigare vinterprioritet och explicit privacy-gate; återvätningsavtal, brända ytor och laser därefter. Utförda avverkningar fortsatt lägre vinterprioritet. Ingen automatisk backfill eller kundpublicering.

S1 status: read-only revision PASS, transport/recovery HOLD. S2 kan börja utan privat dator. 
