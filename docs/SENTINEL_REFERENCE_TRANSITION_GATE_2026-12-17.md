# Sentinel V2 – övergång från syntetisk referenskedja till verklig källpilot

**Datum:** 2026-12-17. **Beslut:** syntetisk testkedja verifierad inom fixture-modellen; verklig referensinsamling, rasteråtkomst och modellutvärdering kvar på HOLD.

## Verifieringsgrund

- PR [#1658](https://github.com/dahlinrobert-lgtm/Skog/pull/1658) mergad, commit `7ec467eb65b7749713186104de89cfe78d77fbe7`. [GitHub-fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50168280438), jobb 154709204680: logg kontrollerad, 158/158 OK. Kund-UI och snapshot CI gröna.
- Alla 25 berörda befintliga Python-filer och workflow verifierade mot blobhashar i main.
- [Integrerat acceptanstest](../tests/test_sentinel_reference_end_to_end.py): 3 nya tester, 161/161 lokalt i Python 3.12 utan nya paket; PR CI återstår. Fryst kandidatram → granskning/avstämning → privat avsikt → ogenomskinligt scope → skapa reservation → först därefter konstruera dummy-resultat → exakt bindning och engångskvitto → återläsning. Sex syntetiska rader/fem grupper ger två binära testgrupper, den tredje testgruppen är annan förändring. Ofullständig granskning blockerar före databasfil; förfalskad upstream-pin, uteblivet dummyvärde och utebliven syntetisk bekräftelse blockerar utan konsumtion. Inga verkliga modeller, observationsdatum eller källposter. Ordning i testprogrammet är inte ett betrott tidsbevis.

## Acceptans- och gapmatris

| Område | Verifierat inom syntetisk modell | Kvar före verklig användning |
|---|---|---|
| Källklass och etikett | Strikt fixture-etikettspärr; negativ stabilitet kräver evidens | Verklig oberoende produkt, proveniens, rättigheter, observationer och faktisk stabilitet |
| Kandidatram och urval | Fryst manifest med seed, gruppkvoter och ledger; exakt pin/rebuild | Faktiska geometrier, representativitet, urvalssannolikhet, bortfall, ingen läcka |
| Rum/tid och beroenden | Transitiv gruppering med hypotetiska nycklar, split- och tidskontroll | GIS-överlapp/närhet, ursprungliga observationsfootprints/seams och faktiskt acquisition-samband |
| Blind granskning | Två fixture-röster, avstämning av paket/utfall; exakta pins | Oberoende verkliga granskare, identitet, åtkomstisolering och adjudikering |
| Gruppredovisning | Frysta grupper, full redovisning och spärr vid konflikter; annan förändring separat | Faktiskt observationsunderlag, fysisk identitet, osäkerhet; ingen verklig statistisk stickprovsstorlek härledd |
| Utvärderingsavsikt | Exakt bindning till privat rapport, modell/protokolldigests och binärt testscope | Verifierade modell-/protokollbytes, oberoende låsning före prediktion, autentiserad tid |
| Resultatsida | Ogenomskinliga tokens, inga referensklasser i scope, fullständigt dummyresultat | Faktisk sekretess/blindning, säkra nycklar, verkliga prediktioner och isolerad exekvering |
| Engångskvitto | En reservation i en separat betrodd lokal SQLite-fil, CAS, parallella anrop, processavslut och återhämtning | Gemensam auktoritativ körjournal, extern ankare/identitet/tid, skydd mot radering/återställning och fler körningar; ingen faktisk exekveringsspärr |
| Utvärdering/kalibrering | Ingen verklig mätning | Godkända positiva och negativa oberoende referenser, låst protokoll, mått med osäkerhetsintervall och separat godkännande |
| Produktion/kund | Inte ändrad | F03/F04, käll- och lagringsrättigheter, publiceringsgranskning och separat driftbeslut |

## Källbeslut baserat på befintlig dokumentation (ingen ny källkontakt)

Underlag: [referensdesign](SENTINEL_INDEPENDENT_REFERENCE_DESIGN_2026-12-09.md), [ortofoto-förstudie](SENTINEL_ORTHOPHOTO_SOURCE_FEASIBILITY_2026-12-17.md) och de tidigare Geotorget-observationerna dokumenterade där. Ny genomgång av befintlig evidens, inte en ny legal bedömning eller livekontroll.

| Kandidat | Status | Användning nu |
|---|---|---|
| Skogsstyrelsen utförda avverkningar | Kandidatram: 1 631, varav 1 565 satellithärledda svaga etiketter, 64 källa ospecificerad, 2 potentiella icke-satellitetiketter ej verifierade | Enbart kandidaturval, inte oberoende facit eller negativa kontroller |
| Lantmäteriet Ortofoto Nedladdning | Föredragen källa; publik STAC-bildrot tidigare observerad; kontoentitlement och tillämpliga villkor/review ej verifierade | HOLD före autentiserad capability-probe |
| Lantmäteriet Flygbilder Nedladdning | Annan separat betald produkt, ej beställd | Reservspår, separat beslut |
| SLU Riksskogstaxeringen | Potentiell fältkälla; objektvis åtkomst och lämpliga observationer ej verifierade | Reserv/komplettering; ingen förfrågan eller datahämtning gjord här |
| Sentinel/Satmosaik och Topografi 50 | Satellitmetadata respektive geografisk referens | Inte oberoende avverkningsfacit; Topografi 50 pilot löser annan uppgift |

**Verifierat oberoende referensinventarium: 0 positiva referenser och 0 negativa kontroller.** Ingen extrapolering av fixture-rader till verklig tillgänglighet. Geotorgets tidigare skärmbild visade STAC-vektor/Geotorget-behörigheter, inte Ortofoto Nedladdning/STAC-bild. Det visar inte att annan behörighet omöjligt finns. Tillämpliga produktvillkor, eventuell rättslig prövning, behandling/lagring/överföring, härledda etiketter och kundvisning måste bekräftas separat. Topografi 50 CC0 får inte användas som bevis för Ortofoto-villkor.

## Nästa faktiska beslut, inte ytterligare generell syntetisk utbyggnad

1. Ägare bekräftar via Geotorget den **specifika** produkten Ortofoto Nedladdning och gällande villkor (utan lösenord, order-ID eller kontouppgifter i repo). Om inte synlig eller oklart: välj att separat godkänna en avgränsad leverantörsfråga eller fortsätt avvakta. Ingen beställning och inget meddelande skickat.
2. Förslag till leverantörsfrågor: vilken exakt produkt/behörighet ger tillgång till STAC-bild? Krävs rättslig prövning för den tänkta interna valideringen? Vilken villkorsversion gäller, inklusive lagring/bearbetning/överföring och härledda referensetiketter? Finns faktiska fotograferingsdatum och bidragande footprint/seam-metadata per AOI utan bildhämtning, även för historiska tillfällen? Finns kostnader eller andra begränsningar för metadata-only? Bekräfta tillämplig attribution och separat kundanvändningsfråga. Inget löfte om leverantörens svar.
3. Först efter klarlagd produkt/behörighet/villkor och separat ägargodkännande: förbered bounded read-only capability-probe enligt ortofoto-förstudien, max en sida per operation, inga assetanrop, ingen AOI-sökning, inga externa omdirigeringar/nya paket; detaljerad allowlist, tids-, byte- och anropsbudget samt sanerad logg innan körning. Metadata-only datum/coverage kan inte verifiera etikett.
4. Nästa separata beslut: upp till 5 potentiella positiva + 5 möjliga kontroller i ett litet kustnära Norrbottenområde (Luleå/Boden kandidat, ej valt), endast metadata-täckning. Först senare godkänd begränsad bildgranskning med två blinda granskare och dokumenterat bortfall. 20–30 kandidater per klass är en senare metodpilot, inte prestandabevis.
5. Ingen real modellkörning eller publicering utan separata verifierade käll-, utvärderings-, miljö- och rättighetsgrindar. Expat/native HOLD, Norrbotten-topologi, nationell land/vattenreferens, 3 747 Satmosaik-poster och F03/F04 oförändrade.

**Stoppläge:** Vänta på specifik produkt-/villkorsevidens eller ett separat godkännande för en leverantörsfråga. Under tiden kan andra redan godkända utvecklingsspår fortgå; bygg inte ytterligare generiska syntetiska säkerhetsprototyper enbart för att öka testantalet. Inga nya källanrop, bilder, beställningar, installationer, Azure-ändringar eller kundpublicering i denna PR.


### 2026-12-17 – Owner confirms Ortofoto entitlement; annual/seasonal coverage archives inventoried

PR [#1660](https://github.com/dahlinrobert-lgtm/Skog/pull/1660) merged; [fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50169297443), job 154712718428 log verified 161/161 OK; customer UI and snapshot checks also succeeded. New owner screenshot explicitly lists Ortofoto Nedladdning / STAC-bild, superseding previous vector-only account observation; authenticated API usability not verified. [Owner evidence, product/terms and offline coverage inventory](SENTINEL_ORTHOPHOTO_OWNER_EVIDENCE_2026-12-17.md): supplied product PDF 2025.02 links the personal-data terms (supplied v1.2, 2026-12-04, CC BY 4.0 with attribution and applicable data-protection obligations); current public product overview reports fee-free/no legal review, not an account-specific legal determination. Actual processing/storage/transfer and customer use remain separately gated. Product describes datetime as dominant contributing image acquisition, start/end as oldest/newest contributing captures; actual image footprint/seam dates are essential, metadata GeoJSON is a separate asset, no actual item/asset access verified. Local standard-library inventory: annual ZIP 2006–2026, 21 polygon shapefile groups with 806 DBF/index-matched records; 2026 seasonal ZIP one group, 21 records; both CRC OK, declared EPSG:3006, SHP/SHX framing verified, no deleted DBF rows. These are aggregate coverage polygons, not independent observations, exact dates or distinct image counts; overlap possible; coordinates/topology/actual AOI coverage and supplier identity not established. No raw files/account identifiers/credentials in repo, no new authenticated source requests or asset fetching. Next: separately authorize preparation of tightly bounded local read-only capability probe (root/conformance/collections only; proposed budget and stop rules in evidence doc), confirm intended metadata processing environment/terms; run only after separate authorization. AOI pilot and asset metadata/image access separate. Verified independent references/negative controls remain zero; F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No new packages, Azure, production or customer publication.
