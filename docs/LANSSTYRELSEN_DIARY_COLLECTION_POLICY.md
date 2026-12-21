# Länsstyrelsens webbdiarium – föreslagen avgränsad insamlingspolicy

**Version:** 0.2 – moderniserat designförslag 2026-12-21. **Historisk version:** [PR #1072](https://github.com/dahlinrobert-lgtm/Skog/pull/1072), 2026-12-07.  
**Bas för konfigurationsgranskning:** `d6410373696b286ea5a57f2dd628914a88f48177`.  
**Status:** policyförslag, inte driftkonfiguration, arbetsorder, tillstånd eller godkänd automatisering. **Beskedsunderlag:** [myndighetens svar 2026-12-07](LANSSTYRELSEN_DIARY_REUSE_CLARIFICATION_2026-12-07.md).

## 1. Mål och villkor

Skogssikt behöver skilja en första historisk inventering från senare observationer av nya eller förändrade ärenden. Det förutsätter en separat klarerad insamlingsmetod. Myndighetens besked betonar återhållsam åtkomst och varnar för automatisering/skrapning och belastande anrop. Ingen frekvensnivå, SLA eller sökbar historiklängd bekräftas.

Cirka sex månader kommer från tidigare användarens planeringspremiss i #1072, inte från myndighetens svar. Det är ingen bekräftad källgräns och får inte omvandlas till retention, garanti eller automatisk historikgallring. Återanvänd befintlig snapshot-/eventarkitektur i stället för en parallell sanningskälla.

## 2. Föreslagen tvåfasig modell – endast efter separat metodklarering

| Fas | Avgränsning | Fullständighetsgrind |
|---|---|---|
| A: första historiska inventering | Ett definierat län, kategori/sökfras och registreringsintervall i taget. Små icke överlappande intervall där tjänsten och kvaliteten medger det. Ingen parallell nationell körning. | Granska varje del innan nästa; spara sökparametrar, observationsdatum, scope, råresultat, källtal, sidantal, dubbletter och kompletthetsstatus. |
| B: löpande observation | Begränsade aktuella fönster, roterande län-/sökfraskö; återbesök endast efter definierat behov. Separat budget för eventuell detaljmetadata, inte automatisk öppning av varje detaljsida. | Skilj senaste försök från senaste kompletta observation; behåll tidigare kompletta baseline och historik om en del misslyckas. |

Ingen genomförandeauktorisation, tidsplan, numerisk retry-/anropsbudget eller minsta väntetid bestäms här. Målet en aktiv session åt gången är en föreslagen begränsning, inte ett bevis om nuvarande concurrency. Spridning av belastning får aldrig användas för att dölja automation eller kringgå skydd.

## 3. Skydds- och historikprinciper

- Inga försök att kringgå CAPTCHA, spärrar, sessioner, åtkomstkontroller eller andra skydd. Vid 403, 429, 5xx, oväntad omdirigering, ändrat gränssnitt, skyddssignal, tydligt försämrad tjänst eller invändning från myndigheten: föreslagen fail-closed stopp/paus; ingen aggressiv automatisk retry. Återupptag separat granskat. Detta är inte implementerad stoppmekanism.
- Skilj verifierat nollresultat från fel, saknad sida, okänt källtal eller ofullständigt intervall. Partial/failed/scoped observation får inte representeras som komplett.
- Bevara råa observationer, stabil identitet enligt källkontrakt (case-ID och verifierad läns-/diarieidentitet där lämpligt), sökparametrar, provenance och observationshistorik. Skilj first_seen, observed_again, source_changed, not_returned och collection_incomplete; termerna är begrepp, inte nytt fastställt schema.
- Utebliven träff kan bero på sökperiod, filter, sidöverlapp, källändring eller ofullständig observation. Tolka inte som borttagning, avslut eller noll.
- Inga bilagor eller andra data utanför separat rättighets- och integritetsgranskning. Ingen automatisk kundvisning eller avisering.

## 4. Granskad GitHub-konfiguration 2026-12-21

Avläst från de faktiska YAML-filerna på bascommit ovan; detta är statisk konfigurering, inte en ny livekörning eller mätning av faktisk anropsvolym.

| Workflow | Konfigurerat beteende | Kvarstående kontroll |
|---|---|---|
| [Diary search](../.github/workflows/lansstyrelsen-diary-search.yml) | 04:17 UTC dagligen; även vissa push- och manuella vägar. Schedule/push väljer alla län och som standard naturvårdsbränning samt vattenverksamhet. | Faktisk requestvolym, fullständighet, rättighets-/åtkomstgrind och lämplighet. |
| [Case handling history](../.github/workflows/lansstyrelsen-case-handling-history.yml) | 05:43 UTC dagligen; manuell restore-only default true; collection har fallback limit 50 när input saknas och en separat concurrency group. | Lopp mellan sök- och detaljflöden är inte uteslutet genom gemensam sessiongrind. Case-limit är inte ett requesttak. |
| [Monthly snapshots](../.github/workflows/lansstyrelsen-monthly-snapshots.yml) | Manuell dispatch och PR-validering; inget cron. Delar archive-concurrency med diary search utanför PR-rutten. | Separat scope, kompletthet och åtkomst för varje manuell körning. |

Konfigurationen är bredare än policyförslaget och är inte automatiseringsgodkännande. Granskningen visar inte om varje schedule faktiskt körts, vilka anrop som skickats eller om en extern metod accepterats. Inga ändringar av workflow, avbrott, dispatch eller nya källanrop görs här.

## 5. Besluts- och verifieringsordning

1. Bevara myndighetens dokumenterade besked och detta designförslag; behåll drift-/rättighetsfrågorna öppna.
2. Inventera befintlig kod, triggers, sessionsgrupper och historiska loggar read-only; räkna faktiska requests inklusive sidbyten, detaljer och fel/retries per scope. Saknad mätning är okänd, inte noll.
3. Föreslå explicit gemensam sessiongrind, begränsad kö och stoppolicy; syntetiska tester för rate-limits, dubbletter, scope, partial/failed, avbrott och historikbevarande. Inga nya liveanrop för att mäta utan separat godkännande.
4. Utred ändamålsenligt godkänt datauttag eller uttrycklig metodklarering och rättighets-/integritetsfrågor. Ingen belastningsökning.
5. Presentera mätunderlag, konsekvenser för befintligt schema och eventuell paus-/schemaändring för ägaren; genomför först efter separat beslut och PR-granskning. Gällande säkerhets- och kundreleasegrindar kvarstår.

Källstatus, dataöversikt, AI_HANDOVER och arbetsuppgifter är oförändrade i denna avgränsade ersättningskandidat. Den ursprungliga #1072 hålls öppen tills ersättningen mergats och dess historik kan avslutas med separat ägarbeslut. Eventuell central dokumentlänk samordnas senare; ingen ny automatisk uppgift eller bevakning.

Publiceringsavstämning: ursprunglig granskning på `487d3f081334a771c9d667cefa1a563c499b62fc`; jämförelse till ny bas visade sju mellanliggande commits, enbart separat inventory-/handoverarbete, inga ändringar av diarieworkflows eller kandidatsökvägar. Central handover lämnas oförändrad enligt ägarens avgränsning.
