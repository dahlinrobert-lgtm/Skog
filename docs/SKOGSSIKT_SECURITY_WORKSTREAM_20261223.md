# Skogssikt – samordnat informationssäkerhetsspår inför v1

**Work-ID:** SEC-V1-BASELINE-001. **Datum:** 2026-12-23.
**Inventeringsbas:** `03c7c402ae314ec4429b1c086750d0809bf9e698`. **Ny PR-bas efter #2158/#2145:** `2fb10fe62c87ed188d1a422c6fc7aac53e7c56d0`. **Status:** kandidat/UTKAST, inte godkänd release eller ny driftauktoritet.

## 1. Mandat och ansvar

Ägaren bad fortsätta med ett separat säkerhetsspår i utvecklingschatten. Samordna befintliga kontroller; skapa inte parallell säkerhetsarkitektur, riskmotor, ny PM-uppgift eller duplicerade acceptansgrindar. [Riskregister R-08](PROJECT_RISK_REGISTER.md) används som referens (föreslaget tillägg); PM-015, PM-025-C/D, PM-027-D/F samt respektive tekniskt spår behåller sitt sakansvar. Prioritet och status i den auktoritativa backloggen ändras inte genom denna kandidat. Webb först, skog/core i v1; betalning är parkerad enligt [ägarbeslut](SKOGSSIKT_V1_MEMBERSHIP_PAYMENT_FOUNDATION_2026-12-20.md).

Omfattning nu: GitHub-read-only inventering, dokumentär granskning av befintliga test- och kontrollkontrakt, samordnad utvecklingsordning. Inga nya provideranrop, kunddata, hemligheter, driftkörningar, skanningar, installationer, externa kontakter eller ändringar av behörighet, schema, CI, källstatus eller produktion. Repo är publikt: kandidat innehåller endast sanerade kontrollämnen och hänvisningar till redan existerande styr- och testdokument. Nya känsliga fynd, privata rapporter och exakta verifieringsresultat med identifierare hör till godkänd privat hantering, inte till publik issue/PR.

## 2. Observerad baslinje

Obligatoriska statusdokument hämtade från main via GitHub-integrationen: [AI_HANDOVER](AI_HANDOVER.md), [källstatus](SKOGSKOLL_SOURCE_STATUS.md), [dataöversikt](SKOGSKOLL_DATA_OVERVIEW.md). Dokumentär granskning av [AGENTS](../AGENTS.md), [projektledarregler](PROJECT_MANAGER_RULES.md), [backlogg](PROJECT_BACKLOG.md), [roadmap](PROJECT_ROADMAP.md), [beslutslogg](PROJECT_DECISIONS.md), [riskregister](PROJECT_RISK_REGISTER.md) och [PR-preflight](PR_PUBLICATION_PREFLIGHT.md). F03-grunddokument lästa även i [control-repot](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/tree/bee37df54dc3416d3c6e339ef95f50afb2bef9fa/docs); ingen ny kontrollplansåtgärd.

| Kontrollområde | Befintlig evidens/kontrakt | Återstående verifieringsgrind |
| --- | --- | --- |
| Kodpublicering och leveranskedja | GitHub regler verifierade read-only och tidigare [projektledargranskning](PROJECT_MANAGER_AGENT_V2B_SECURITY_AUDIT.md). Separata PR, CI, historik och ägarmerge. | Inventera valda workflows, beroendepinnar, test- och skyddsregler; dokumentera skillnad mellan teknisk och manuell/oberoende granskning. |
| Kundidentitet och databas | [Säkerhets-/RLS-granskning](SKOGSSIKT_SECURITY_REVIEW.md), migration 007, befintliga SQL-tester och [V1 Auth-miljöplan](SKOGSSIKT_V1_AUTH_TEST_ENVIRONMENT_PLAN_2026-12-20.md). [Main DB-CI 50655715977](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50655715977) observerad completed/success på dåvarande revision, inte verklig Auth. | Håll S1–S9 separata; kodåtgärd, faktisk driftsättning och verifierad effekt är olika. Komplettera isolerad negativ testmatris efter aktuell kod-/testgranskning, därefter verklig tvåkontosacceptans enligt V1-spåret. |
| Kund-API och publiceringspolicy | [V1-readiness](SKOGSSIKT_V1_WEB_LAUNCH_READINESS_2026-12-18.md) och [produktåtkomstmodell](SKOGSSIKT_PRODUCT_ACCESS_MODEL.md); avgränsade syntetiska tester. | Verklig session, ägarskap, serverstyrd policy, deny-before-read, felhantering/resursgräns och verifierad kundresa. Ingen kundexponering här. |
| Privat fastighetssökning och referensdata | [HTTP-granskning](PRIVATE_PROPERTY_HTTP_SECURITY_REVIEW.md) och [auth/runtime-grindar](PRIVATE_PROPERTY_AUTH_RUNTIME_DECISION_GATES.md); syntetiska kontrakt och tidigare avgränsade bevis. | Verifierad serving-identitet, rätt scope, minimerat svar, separat rättighets- och releaseacceptans; ingen ny data- eller lagringsåtkomst. |
| Infrastruktur, godkännanden, återställning | [Riskregister R-04/R-08](PROJECT_RISK_REGISTER.md), PM-027-F och F03-control-spåret. | Verklig auktoritets-/trust-/replay- och custody-evidens enligt befintliga HOLD; ingen upprepad likvärdig fixture som ersättning för saknad verklig evidens. |
| Lansering och löpande förvaltning | [V1-readiness](SKOGSSIKT_V1_WEB_LAUNCH_READINESS_2026-12-18.md) definierar aktuella grindar. | Inventera separat test/produktionsgräns, hosting/TLS, loggminimering, incident-/restoreprov och releasebeslut; integritets- och källrättighetsgrindar separata. |
| Automatiserad säkerhetsgranskning | Defense Factory cloud setup ej tillgänglig i aktuell arbetsyta. | Ingen scan startad, ingen frånvaroslutsats om fynd. Utred endast separat godkänd, berättigad och begränsad scan när scope, kostnad och behandling är klarerade; använd befintlig GitHub CI och dokumentär granskning tills dess. |

Status = observationsklass, inte kontrollgodkännande. Historiskt livebevis får inte förväxlas med aktuell livekonfiguration; syntetiska tester får inte beskrivas som faktisk JWT, nätverksisolering, leverantörsåtkomst eller oberoende attest.

### Första SEC-B-stickprov (definitionsnivå, ingen ny körning)

Fyra namngivna workflowfiler lästa på basrevisionen:
[UI](../.github/workflows/skogskoll-customer-ui-tests.yml),
[DB](../.github/workflows/skogskoll-db-test.yml),
[källprobe](../.github/workflows/skogskoll-source-probe.yml) och
[projektledare](../.github/workflows/project-manager.yml).
Samtliga fyra deklarerar read-only behörigheter på workflow-nivå; faktisk köridentitet/effektiva rättigheter, fullständig beroendeproveniens, alla actions och hela GitHub-organisationens policy är inte verifierade. Kunden och projektledartester har separata kontrollerade checkoutvägar. Källprobe skiljer offline-event från schemalagd/manuell körning; projektledarens inventering har separat manuell grind. DB-testet använder disponibel PostGIS och simulerade roller, inte verklig Auth. Observerade körningar: [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51420705027) success på basrevision, [källprobe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51412315469) success på tidigare revision, DB CI enligt tabellen ovan. Endast 100 senaste main-runs observerade i listan; fullständig aktuell PM-/DB-körhistorik och rålogg/verkliga teststeg ej verifierade. Ingen workflow dispatch.

Nästa kontroll: avgränsa separat inventering av leveranskedjepinnar, checkout- och credential-livscykel samt faktisk job/status/revisionsbindning. Dokumentera observationer privat och välj en låg-risk testförbättring, inte en ogenomtänkt ändring i fyra workflows.

## 3. Föreslagen utvecklingsordning

| Etapp | Leverans | Acceptans före nästa steg |
| --- | --- | --- |
| SEC-A | Baslinje och samordnad kontrollkarta (denna kandidat). | Revisionsbunden evidens, avgränsad status, ingen dubbel uppgift; ägargranskning. |
| SEC-B | Read-only CI-/leveranskedjeinventering. | Vald första grupp (kund-UI, databas, source-probe och projektledarworkflow): aktuella workflow-/jobpermissions, triggers, checkout/persistens, beroende-/actionpinnar, testvägar, definitioner av success/skip; historiska körningar knutna till rätt revision. Inventeringen får inte påstå faktisk secret-/IAM-status. |
| SEC-C | Befintlig RLS- och kund-API-testtäckning. | Samordna PM-015/PM-025; negativa syntetiska fall för två ägare, nekad obehörig mutation/stale session, resurs-/felgrindar, verifiera oförändrade främmande rader. Använd befintlig disponibel CI och B1/B2/B3-plan, inget nytt liveprov utan beslut. |
| SEC-D | Privat data och infrastruktur. | Matcha endast befintliga F03-, fastighets-, FTPS-, custody- och restoregrindar med evidens. Läs inte privata original, begär inte nya provideranrop och öppna inte HOLD. |
| SEC-E | Webbrelease och drift. | Vid faktisk kundrelease verifiera de redan definierade v1-kontrollerna på exakt vald miljö samt datarättigheter, incidentrutin, återställning och ägaracceptans. Ingen automatisk go-live. |
| SEC-F | Förvaltningsrutin. | Föreslå ordinarie ägarstyrd kontroll av relevanta ändringar, drift och beroenden. Ingen recurring scan, notification, workflow eller automation utan nytt beslut. |

## 4. Nästa konkreta arbetssteg

SEC-B: fördjupa det redan genomförda fyrworkflow-stickprovet med aktuell main och senaste relevanta GitHub Actions-jobbevidens; verifiera beroendepinnar/checkout/trigger och för varje kontroll ange observerad/evidensgräns/ej undersökt, ansvarig arbetskoppling och nästa rimliga verifiering. Prioritera en liten offline-testförbättring först efter att befintlig DB-kundreseägare samordnat scope och ägaren har granskat kandidaten. Eventuella nya observationer granskas privat innan sanerad statusdisposition. Ingen ny scanningstjänst, beroendeinstallation, branchskyddsändring eller CI-trigger föreslås i detta steg.

## 5. Publiceringsgrind

Read-only preflight på basen observerade 26 öppna PR och ändrade filnamn för samtliga observerade (auktoritativ census-fullständighet ej bevisad). #2158 och #2145 har aktuellt överlapp med planerad central överlämning; äldre överlapp också observerade. Ingen känd PR berör denna nya kandidatfil. AI-granskningsinkorg: sökning hittade inga öppna ärenden med prefix, #1823 direkt verifierad stängd, incoming innehåller en rapport samt README; #2142 arbetar med separat kommunikationsprov. Sökning/metadata är inte fullständig garanti om inga andra granskningar.

**Historiskt HOLD:** den ursprungliga kandidaten bevarades på separat branch utan PR på grund av aktivt filöverlapp.

**Omkontroll efter #2158/#2145 (2026-12-23):** Robert meddelar att båda är mergade. GitHub bekräftar #2158 på `0a93821caacfd6b24795063da57a7722b52585e6`, #2145 på `2fb10fe62c87ed188d1a422c6fc7aac53e7c56d0` (ny aktuell main). Tre obligatoriska statusdokument hämtade på nytt; källstatus/dataöversikt, riskregister, projektledarregler, roadmap och samtliga fyra tidigare granskade workflowblobbar oförändrade. Ändringar sedan inventeringsbasen avser dokumentation för PM-035 och Sentinel-kalibrering med test, inte kandidatens kontrollkontrakt. Inkorgssökning: inga öppna AI-REVIEW-issues returnerade, incoming oförändrad enligt listning, #2142 separat kommunikationsprov. 

Ny preflight på exakt ny bas: 24 observerade öppna PR, direkta state/head/updated_at och paginerade fillistor för samtliga observerade; nio äldre överlapp endast i AI_HANDOVER, inget aktuellt överlapp eller saknad känd fillista. Auktoritativ census-fullständighet ej bevisad. Befintligt `python scripts/pr_conflict_preflight.py snapshot.json` exekverat offline, exit 2 REVIEW (0 HOLD, 9 äldre överlapp och completeness unverified). Teknisk bedömning: ny avgränsad dokumentfil och en unik kort prepend på färsk main; samtliga befintliga handoverbytes bevaras. Äldre PR lämnas oförändrade; faktisk konflikt med dessa är inte uppmätt. Ägarens fortsättningsbesked efter merge av aktiva överlapp möjliggör separat gransknings-PR, aldrig automatisk merge. Ingen backlogg-/riskstatusändring eller SOURCE_STATUS/DATA_OVERVIEW-ändring. Inga nya kodtester exekverade och ingen live-/scanverifiering.
