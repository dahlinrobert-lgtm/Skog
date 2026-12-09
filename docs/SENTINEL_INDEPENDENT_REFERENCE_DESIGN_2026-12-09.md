# Sentinel – design för oberoende referensdata och negativa kontroller

**Datum:** 2026-12-09  
**Status:** metoddesign och källinventering; ingen referensinsamling eller prestandavalidering genomförd.  
**Utgångspunkt:** main commit `3e0ee41723acba98ceb25d4fb6f6a0827dc25c9d`; Sentinel audit #9, artifact 16274966098.

## 1. Syfte och beslutspunkt

Ta fram en spårbar referenskohort som kan användas för senare, oberoende utvärdering av Sentinel-baserad skogsförändringsdetektion. Den befintliga kohorten med 1 631 poster är en kandidat-inventering, inte facit. Audit #9 rapporterar 1 565 `weak_satellite_derived_label`, 64 `source_unspecified`, 2 `potential_non_satellite_source_unverified`, 0 verifierade oberoende referensposter och 0 negativa kontroller.

Detta dokument definierar källhierarki, urvalsprinciper, etiketter, kontrollområden och spärrar. Det godkänner inte raster-/assetåtkomst, extern datainsamling, arkivändring, Azure-write, kundpublicering eller modellutvärdering.

## 2. Källinventering och evidensvärdering

### 2.1 Skogsstyrelsens utförda avverkningar – kandidatram, inte oberoende facit

Skogsstyrelsens produktbeskrivning anger att lagret bygger på skillnadsanalys i satellitbilder. Sedan 2022 sker detekteringen helt automatiskt; tidigare granskades en del manuellt. Produkten ska ses som vägledande, inte användas direkt för utvärdering eller statistik. Den kan missa oanmälda avverkningar och ytor under 0,5 ha. Fälten `Avvdatum`, `Kalladatum`, `Forebild` och `Efterbild` ger användbar proveniens men gör inte etiketten oberoende av satellitmetoden.

**Beslut:** använd lagret för att hitta kandidater och skapa urvalsram, men inte som positivt facit för Sentinel-prestanda. `Avvdatum` ska bevaras som rapporterat datum och får inte omtolkas till exakt förändringsstart.

Källa: [Utförda avverkningar – produktbeskrivning, 2026-01-13](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/utforda-avverkningar---produktbeskrivning.pdf).

### 2.2 Lantmäteriets flygbilder och ortofoton – primär kandidat för oberoende bildgranskning

Lantmäteriet anger att flygbilder över skogsmark normalt uppdateras vart fjärde till vart sjätte år och att pixelstorleken i landsbygd/skog är cirka 37 cm. Det är en annan sensortyp och insamlingskedja än Sentinel-2 och kan därför stödja oberoende visuell bedömning av tydliga avverkningar. Men tidsintervallet mellan flygningar är ofta för långt för ett exakt händelsedatum. Flygbildens faktiska fotograferingsdatum, inte ortofotots publiceringsdatum eller referensår, måste registreras.

Historiska ortofoton är inte automatiskt lämpliga för händelser 2015–2026. GeoLex visar vilka historiska flygbilder som finns och hur bildmetadata identifieras. Tillgång, beställning, API-behörighet och rättigheter ska kontrolleras för den specifika bildprodukten och användningen innan material hämtas eller lagras.

**Beslut:** prioritera ett litet piloturval där det finns två oberoende flygbilds-/ortofototillfällen som tydligt ramar in förändringen. Använd dem för referensetikett och ett intervall `last_unchanged_date`–`first_changed_date`, inte ett påhittat exakt datum.

Källor:
- [Lantmäteriet – Flygfotografering i Sverige](https://www.lantmateriet.se/sv/geodata/vara-produkter/produktsupport/Bildforsorjningsprogram/flygfotografering-i-sverige/)
- [Lantmäteriet – GeoLex: hitta flygbilder och ortofoton](https://www.lantmateriet.se/geolextips)
- [Lantmäteriet – Historiska ortofoton, produktbeskrivning](https://www.lantmateriet.se/globalassets/geodata/geodataprodukter/flyg--och-satellitbilder/e_hist_ortofoto.pdf)

### 2.3 SLU Riksskogstaxeringen – fältbaserad oberoende komplettering, åtkomst ej klarlagd

Skogsstyrelsens kvalitetsdeklaration för avverkningsstatistiken beskriver Riksskogstaxeringens avverkningsstatistik som baserad på fältinventering och redovisar en separat kvalitetsdeklaration. SLU erbjuder forskningsstöd och har en särskild policy för datatillgång samt icke-spridningsavtal. Detta är potentiellt den starkaste oberoende fältbaserade kontrollen, men tillgängliga publika källor fastställer inte att georefererade enskilda observationer, exakta händelsedatum eller polygoner kan lämnas ut för denna användning.

**Beslut:** kontakta SLU och utred om lämpliga fältobservationer kan användas i ett godkänt forsknings-/valideringsupplägg. Innan skriftligt klartecken och dokumenterad åtkomst finns ska Riksskogstaxeringen inte räknas som tillgänglig objektvis referensdata. Aggregerad statistik kan endast användas som rimlighetskontroll på populationsnivå, inte som pixel-/polygonfacit.

Källor:
- [Skogsstyrelsen – Kvalitetsdeklaration Avverkning JO0312 (2025)](https://skogstyrelsen.se/globalassets/statistik/kvalitetsdeklarationer/2025-kvalitetsdeklaration-avverkning.pdf)
- [SLU – Forskningsstöd för Riksskogstaxeringens data](https://www.slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/miljoanalys/riksskogstaxeringen/vara-data/forskningsstod/)

### 2.4 Källor som inte får användas som oberoende facit

- Sentinel-1/2-bildpar, `Forebild`/`Efterbild` eller andra etiketter som härletts från samma Sentinel-bildmaterial som modellen utvärderas mot.
- Skogsstyrelsens utförda-avverkningar som positiv facitkälla, eftersom produktens detektion bygger på satellitbildsskillnader.
- Avverkningsanmälan eller samrådsärende som bevis för att avverkning faktiskt genomförts.
- Frånvaro av en post i ett senare snapshot som negativ etikett.
- Skogliga grunddata/andra fjärranalysmodeller som ensam referens; de är modellerade kunskapsunderlag, inte fältverifierade observationer.

## 3. Föreslagen referensmodell

Varje referenshändelse ska vara en separat, versionsbar post och minst innehålla:

| Fält | Betydelse |
|---|---|
| `reference_id` | Stabilt internt ID, aldrig källans OBJECTID som enda identitet |
| `reference_class` | `positive_harvest`, `negative_stable`, `other_change`, `indeterminate` |
| `source_provider` / `source_product` | Producent och exakt produkt/lager |
| `source_version` / `source_observed_at` | Version och hämt-/observationsdatum |
| `source_acquisition_dates` | Faktiska bild-/fältobservationsdatum |
| `geometry_source` / `geometry_sha256` | Geometriproveniens och kontrollhash |
| `event_start_earliest` / `event_start_latest` | Tidsintervall, null om ej möjligt att fastställa |
| `spatial_confidence` | Bedömd geometri-/gränssäkerhet |
| `temporal_confidence` | Bedömd tidsmässig säkerhet |
| `review_method` | Fältobservation, oberoende flygbildsgranskning eller annan metod |
| `reviewer_count` / `adjudication_status` | En/två granskare och eventuell oenighetslösning |
| `evidence_uri` / `rights_status` | Åtkomstskyddad evidensreferens och rättighetsstatus |
| `exclusion_reason` | Varför posten inte får ingå i utvärderingsmängden |

Originalgeometrier, källidentifierare och ursprungliga datum bevaras. Härledda/reparerade geometrier lagras separat och får aldrig ersätta källgeometrin.

### Etikettregler

- `positive_harvest`: avverkning visuellt/fältmässigt styrkt av en källa oberoende av Sentinel-modellen, med avgränsning och tidsintervall dokumenterade.
- `negative_stable`: samma yta observerad vid tillräckligt nära och jämförbara oberoende observationstillfällen utan synlig avverkning eller relevant förändring under utvärderingsfönstret.
- `other_change`: annan förändring (t.ex. brand, storm, väg, exploatering) som inte ska räknas som avverkning.
- `indeterminate`: moln, skugga, snö, otillräcklig upplösning, osäker tid/geometri eller oenighet. Denna klass exkluderas från binär prestandaberäkning men redovisas separat.

En positiv etikett kräver minst en direkt oberoende evidenskälla. En negativ etikett kräver positiv evidens för stabilitet; den får aldrig sättas enbart därför att ingen avverkningspost hittades.

## 4. Negativa kontrollområden

Negativa kontroller ska väljas oberoende av modellens prediktioner och helst före granskning av Sentinel-resultatet.

1. Skapa urvalsram av skogsmark i samma geografiska och tidsmässiga population som positiva kandidater.
2. Exkludera kända positiva referenshändelser, men använd inte enbart frånvaro i Skogsstyrelsens avverkningslager som bevis för stabilitet.
3. Dra slumpmässiga kontrollpolygoner/ytor i stratifierade block: kommun/region, skogstyp, storleksklass, topografi, säsong och observations-/molnförhållanden.
4. Matcha kontroller mot positiva händelser på relevanta förhållanden utan att välja dem efter modellscore.
5. Granska oberoende flygbilder/fältunderlag före och efter samma utvärderingsfönster. Om jämförbara datum saknas blir kontrollen `indeterminate`, inte negativ.
6. Lägg till separata `other_change`-kontroller för brand, stormfällning, hyggesliknande markberedning, avverkning intill väg och annan störning när dessa kan styrkas oberoende.
7. Bevara urvalsseed, urvalsramens version/hash, strata, urvalssannolikhet och skäl till bortfall. Redovisa kontrollurvalets täckning och exkluderingar.

Kontroller bör vara geografiskt separerade från positiva tränings-/kalibreringsområden så att samma händelse, närliggande polygon eller samma flygbilds-/acquisition-grupp inte läcker mellan utveckling och slutlig utvärdering.

## 5. Förslag till pilot och acceptanskriterier

### Pilotomfattning

- Börja med 20–30 positiva kandidater och lika många potentiella kontroller i ett begränsat område där oberoende flygbilder faktiskt finns.
- Fördela kandidater över flera år, storlekar, skogstyper och säsonger. Undvik att alla kommer från samma Sentinel-acquisition eller samma källa.
- Två oberoende granskare bedömer materialet utan att se Sentinel-modellens utfall. Oenighet går till adjudikering; kvarstående osäkerhet blir `indeterminate`.
- Dokumentera tillgänglighet, faktiska bilddatum, tidsintervall, geometri och rättigheter innan piloturvalet låses.

Pilotstorleken är ett metodtest, inte ett statistiskt tillräckligt prestandaurval.

### Godkännandekriterier innan utvärderingskohort

- Källan är oberoende av Sentinel-modellens input/etikettkedja.
- Produktidentitet, datum, proveniens och användningsrättigheter är verifierade.
- Positiva händelser har granskningsbar förändring och användbar geometri.
- Negativa kontroller har observerad stabilitet över definierat tidsfönster.
- Tidsintervall och rumslig osäkerhet är uttryckliga; inga saknade datum fylls med schabloner.
- Granskarnas blindning och adjudikering är dokumenterade.
- Dubbletter och överlappande händelser/acquisitions är grupperade så att oberoende stickprov inte överskattas.
- Utvecklings-/kalibreringsmängd och låst testmängd separeras geografiskt och tidsmässigt.
- Samtliga exkluderingar och `indeterminate`-poster redovisas.

## 6. Spärrar och säkerhet

- Befintlig audit #9 och originalarkiv är oförändrade.
- Den nuvarande byggaren fortsätter att vara read-only; ny referensdatahantering ska vara en separat modul och får inte skriva tillbaka till completed-harvest-arkivet.
- Ingen asset-/rasterhämtning, Lantmäteriet-beställning, extern tjänsteanropning, Azure-write eller kundpublicering ingår i denna design.
- Åtkomst till flygbilder eller SLU-data kräver separat verifiering av produktvillkor, konto/behörighet, lagring och användning.
- Modellprestanda, tröskelkalibrering och träningsdataurval är spärrade tills en oberoende referenskohort och negativa kontroller har godkänts.
- Teknisk åtkomst, lagringsrätt, bearbetningsrätt, kommersiell användning och kundvisning bedöms separat.

## 7. Nästa konkreta arbetssteg

1. Begär/fastställ tillgängliga flygbildsdatum och rättigheter för ett litet pilotområde via Lantmäteriets GeoLex/Geodatasupport; inga bilder hämtas innan villkoren är klara.
2. Kontakta SLU Riksskogstaxeringen om forskningsåtkomst, georeferering, tidsupplösning och spridningsbegränsningar för relevanta fältobservationer.
3. Välj pilotområde och 20–30 positiva kandidater från befintlig kandidatram; dra kontroller separat och blindat.
4. Implementera därefter ett separat referensregister, valideringsschema och syntetiska tester. Börja inte med att ändra befintlig Sentinel-modell eller audit #9.

## 8. Externa källor

- Skogsstyrelsen, *Utförda avverkningar – produktbeskrivning*, 2026-01-13: https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/utforda-avverkningar---produktbeskrivning.pdf
- Lantmäteriet, *Flygfotografering i Sverige*: https://www.lantmateriet.se/sv/geodata/vara-produkter/produktsupport/Bildforsjningsprogram/flygfotografering-i-sverige/
- Lantmäteriet, *GeoLex*: https://www.lantmateriet.se/geolextips
- Lantmäteriet, *Historiska ortofoton – produktbeskrivning*: https://www.lantmateriet.se/globalassets/geodata/geodataprodukter/flyg--och-satellitbilder/e_hist_ortofoto.pdf
- Skogsstyrelsen, *Kvalitetsdeklaration Avverkning JO0312*: https://skogstyrelsen.se/globalassets/statistik/kvalitetsdeklarationer/2025-kvalitetsdeklaration-avverkning.pdf
- SLU, *Forskningsstöd för Riksskogstaxeringens data*: https://www.slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/miljoanalys/riksskogstaxeringen/vara-data/forskningsstod/


---

## 2026-12-09 – Sentinel oberoende referenskällor: extern källkontroll fördjupad

- Lantmäteriets flygfotografering: cirka en tredjedel av Sverige fotograferas årligen; landsbygd/skog uppdateras normalt vart 4–6 år med cirka 37 cm/pixel. Det innebär att bildserier kan ge högupplöst oberoende visuell evidens men ofta bara ett intervall mellan sista oförändrade och första förändrade bild. GeoLex visar historiska bildpunkter, årsintervall, bild-ID och detaljmetadata; beställning av flygbilder sker via Geodatasupport, inte direkt i GeoLex.
- Lantmäteriets produktskillnad: `Ortofoto historiska Visning` innehåller historiska ortofoton från 1949–2005, är uttryckligen avgiftsfri och CC0 enligt Geotorget, men API/WMS-behörighet måste beställas på konto. Den hjälper främst för äldre bakgrund/stabilitetskontroll och inte direkt för Sentinel-2-perioden 2015–2026. `Ortofoto Visning Årsvisa` har enligt Geotorgets produktkatalog avgift och omfattar årsvisa produkter från 2006; detta är en möjlig tidsmässigt relevant källa men dess avgiftsnivå och villkor för kommersiell vidareförädling/kundvisning måste kontrolleras för den valda användningen. CC0 för historisk visning får inte ärvas till andra ortofotoprodukter.
- Lantmäteriets allmänna användningsvillkor skiljer uttryckligen mellan kommersiell slutanvändning och kommersiell vidareförädling/spridning; avgiftsbelagda grunddata kan inte göras tillgängliga för externa användare utan rätt kategori/avtal. Det är produkt- och användningsspecifikt, inte avgjort av enbart teknisk WMS-åtkomst.
- SLU Riksskogstaxeringen har ett offentligt dataset `Ytdata 2007–2025` från tillfälliga provytor, uttryckligen framtaget som valideringsdata för fjärranalys. SLU:s policy 2023-06-14 säger att exakta koordinater för tillfälliga provytor kan lämnas till alla användare och att en stor delmängd är fritt nedladdningsbar; vissa känsliga fält är undantagna. Detta är den mest lovande direkt tillgängliga första fältkällan, men variablernas semantik, observationsår, skogshändelseinformation, koordinatnoggrannhet och datasetvillkor måste granskas innan den blir avverkningsfacit.
- Exakta koordinater för permanenta provytor är sekretesskyddade. Störda koordinater kan avvika upp till 800 meter och är därmed inte tillräckliga för Sentinel-pixel-/polygonetiketter. Exakta permanenta koordinater lämnas normalt inte till privata företag; särskilda forsknings-/miljöövervakningsprojekt kan ansöka och kan kräva avtal som förbjuder vidare spridning.
- **Pilotområde:** föreslå Gräsmyr med ett utvidgat pilotfönster, inte enbart den ursprungliga 10 km-kandidatradien, eftersom befintlig Sentinel-kandidatram kommer från Gräsmyr 10 km. Detta håller datakopplingen praktisk och möjliggör oberoende urval, men urvalet får inte förankras i modellens utfall. Kommun 2401/Nordmaling är en möjlig alternativ avgränsning om SLU:s tillfälliga provytedata eller flygbildstäckningen är bättre där; faktisk täckning är inte kontrollerad ännu. Pilotvalet är preliminärt, ingen geometri eller bildbeställning har gjorts.
- **Nästa genomförande:** först granska metadata för det öppna SLU Ytdata 2007–2025 datasetet (endast datasetbeskrivning/variabellista, utan att sprida eller lagra känsliga koordinater i publik repo); parallellt använd GeoLex visuellt för att inventera exakta bildår/bild-ID över Gräsmyr. Be om skriftlig bekräftelse från Lantmäteriet om Årsvisa ortofoto-produkten och användningen för intern referensanalys kontra kundvisning. Ingen extern bild- eller fältdatahämtning och ingen prestandavalidering innan dessa villkor är dokumenterade.

Källor kontrollerade 2026-12-09:
- Lantmäteriet, Flygfotografering i Sverige: https://www.lantmateriet.se/sv/geodata/vara-produkter/produktsupport/Bildforsorjningsprogram/flygfotografering-i-sverige/
- Lantmäteriet, GeoLex-guide: https://www.lantmateriet.se/sv/geotorget-produktstod/guider/hitta-flygbilder-och-ortofoton-i-geolex/
- Geotorget, Ortofoto historiska Visning: https://geotorget.lantmateriet.se/geodataprodukter/ortofoto-historiska-visning-api
- Geotorget, produktkatalog: https://geotorget.lantmateriet.se/geodataprodukter
- Lantmäteriet, Villkor och avgifter: https://www.lantmateriet.se/sv/geodata/vara-produkter/Villkor-och-avgifter/
- SLU, Våra data – Ytdata 2007–2025: https://www.slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/miljoanalys/riksskogstaxeringen/vara-data/
- SLU, Policy för tillgång till data från Riksskogstaxeringen, 2023-06-14: https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/policy_utlamnande_0621_sve.pdf


### 2.6 SLU Ytdata – faktisk metadata- och variabelgranskning (2026-12-09)

SLU:s separata datasetbeskrivning *NFI data for calibration* har granskats. Den anger:
- CC0 1.0.
- Tillfälliga Riksskogstaxeringsprovytor på skogsmark med fältdata från 2007–2025.
- Plot ID, position i SWEREF 99 TM och inventeringsdatum.
- Navigation till teoretisk position skedde till och med 2023 med handhållen Garmin-GPS; från 2024 används Emlid RS3 RTK GNSS med angiven noggrannhet 2–5 cm.
- Variablerna beskriver bland annat land use class, antal trädskikt, beståndshöjd, beståndsålder, bonitet, mognadsklass, täthet, luckighet, volym per trädslag, grundyta, diameter, stamantal, markfuktighet, jordart/textur/djup och fält-/bottenskiktsvegetation.
- Gränsprovytor (mellan bestånd eller markanvändningsklasser) ingår inte. Datasetet får inte användas för skattning av totaler eller medelvärden för geografiska områden.

**Metodkonsekvens:** datat är relevant och oberoende fältreferens för beståndstillstånd/struktur och kan ge negativa kontroller när en plats inventerats före och efter ett relevant tidsfönster utan indikation på beståndsomvandling. Däremot innehåller den dokumenterade variabellistan ingen direkt avverkningshändelseklass eller avverkningsdatum. Ett enstaka tillståndsvärde är inte facit för utförd avverkning och två besök måste granskas med hänsyn till provytans storlek, inventeringsmetod, positioneringsnoggrannhet och förändring mellan besöksår.

Själva XLSX-filen kunde inte hämtas via webbläsarkällan; variabelgranskningen bygger därför på SLU:s officiella tvåsidiga datasetbeskrivning, inte på en egen data-/radinspektion. Ingen XLSX-rådata har laddats ned eller lagrats i repot.

Källa: https://www.slu.se/globalassets/slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/riksskogstaxeringen/dokument/dokument/info-data-for-calibration.pdf


### 2.7 Lantmäteriets WMS-teknik – metod för exakt flygfototid (2026-12-09)

Lantmäteriets tekniska beskrivning för Ortofoto Visning Årsvisa v1.8.0 specificerar årsvisa lager:
- `Ortofoto_farg_YYYY` och `Ortofoto_IR_YYYY` för ortofotomosaiker per år från 2006 och framåt.
- `Ortofoto_farg_fs_YYYY`, `Ortofoto_IR_fs_YYYY` (2010–2018) och `Ortofoto_fs_YYYY` (2019 och framåt) för flygbildssömmar. Sömlagren redovisar flygfototidpunktens UTC-offset (+01/+02).
- WMS stöder GetCapabilities/GetMap och EPSG:3006. Detta gör en framtida coverage-inventering reproducerbar genom att jämföra sömlinjegeometrier med pilotpolygoner och läsa bild-/fototid från attribut/metadata. Det tekniska dokumentet anger inte att denna avgiftsbelagda tjänst får anropas utan behörighet; Geotorget anger avgift och att API-behörighet måste beställas.

Lantmäteriets tekniska beskrivning för Historiska ortofoton visar även att mosaiker kan innehålla flygbilder från olika flygår. Referensår/filår representerar då huvuddelen av ytan; säkert flygår måste hämtas från flygbildssömmarnas lager. Därför får `ortho_reference_year` inte användas som exakt acquisition date.

**Konsekvens för referensmodellen:** spara `orthophoto_reference_year`, `aerial_photo_year`, `aerial_photo_datetime_local` (om det går att få), `utc_offset_hours`, `seamline_geometry_source` och eventuell `image_id` separat. Använd aldrig mosaikens referensår som ersättning för de faktiska flygbildsdatumen.

Källor:
- Lantmäteriet, *Visning Årsvisa v1.8.0 – teknisk beskrivning*: https://www.lantmateriet.se/globalassets/geodata/geodatatjanster/ortofoto-visning-arsvisa-v1.8.0---teknisk-beskrivning.pdf
- Lantmäteriet, *Historiska ortofoton Visning v1.0 – teknisk beskrivning*: https://www.lantmateriet.se/globalassets/geodata/geodataprodukter/flyg--och-satellitbilder/tb_ortofoto_historiska_visning_v1.0.pdf



### 2.8 Korrigering efter kontroll av SLU:s aktuella datasida och Lantmäteriets regionala uppdateringsintervall (2026-12-09)

Två tidigare slutsatser behöver nyanseras utifrån aktuella officiella webbsidor:

**SLU Ytdata 2007–2025**
- SLU:s aktuella datasida anger att datasetet nu omfattar 2007–2025 och uttryckligen har uppdaterats med antal trädskikt, indikator för full krontäckning, kronslutenhet, luckighet och **harvesting class**. Detta är mer lovande för Sentinel-referensarbetet än den äldre tvåsidiga PDF-beskrivningen, som endast beskriver fältdata 2007–2023 och saknar de nya tilläggen.
- Den aktuella sidan beskriver fortfarande datat som valideringsdata för fjärranalys. Den nedladdningsbara XLSX-filen kunde inte hämtas i denna körning. Vi har därför ännu inte läst Read_me-fliken, variabeldefinitionen för `harvesting class`, eventuella kodvärden, observations-/händelseår eller hur klassen kopplas till inventeringsdatum och provytans geometri.
- **Metodstatus ändras till kandidat för oberoende positiva/negativa fältetiketter, men inte verifierat facit.** Innan klassen används måste Read_me och faktiska poster granskas, inklusive definition, tidsfönster, positionering, klassningsmetod och om den beskriver avverkning på provytan eller en bredare omgivning. Ingen etikett får genereras från fältnamnet ensamt.

**Lantmäteriets uppdateringsfrekvens**
- Den aktuella produktbeskrivningen för Ortofoto Visning Årsvisa anger uppdateringsintervall 2–10 år beroende på plats, inte ett generellt 4–6-årsintervall. Den anger särskilt att ortofoton över områden längs Norrlandskusten tas fram vartannat år, växelvis före respektive efter lövsprickning, med 0,16 m upplösning.
- Gräsmyr/Nordmaling ligger i kustnära Norrland. Detta gör området till en intressant pilotkandidat med potentiellt tätare bildtidsserie, men det är **inte bevis** för att just pilotpolygonen har ortofoton vartannat år. Faktiska bildår, täckning och sömlinjer måste fortfarande verifieras platsvis.
- Ortofoto Visning Årsvisa är avgiftsbelagd, kräver licens och dess produktbeskrivning anger att användaren får titta på bilderna men inte bearbeta eller förändra dem. Det är en potentiell avgörande begränsning för pixel-/bildanalys och vidareförädling. Innan produkten kan användas som modellreferens måste Lantmäteriet skriftligen bekräfta om den tänkta manuella, interna referensgranskningen och eventuell derivation av etiketter/metadata är tillåten. Kundvisning/vidarespridning är en separat fråga.

**Aktuell pilotbedömning:** behåll Gräsmyr/Nordmaling som *förstahandsområde att kontrollera*, inte som slutligt låst pilot. Om årsvisa ortofoton med faktisk täckning och tillåtna granskningsvillkor inte kan bekräftas ska alternativt pilotområde väljas utifrån faktisk flygbilds- och fältdataöverlappning, inte utifrån administrativ närhet.

Källor:
- SLU, Our data – Sample plot data 2007–2025 (aktuellt dataset och nya harvesting class-variabler): https://www.slu.se/en/about-slu/organisation/departments/forest-resource-management/miljoanalys/nfi/our-data/
- SLU, äldre NFI data for calibration-beskrivning (2007–2023, variabellista): https://www.slu.se/globalassets/ew/org/centrb/rt/dokument/info-data-for-calibration.pdf
- Geotorget, Ortofoto Visning Årsvisa v1.8 – produktbeskrivning, upplösning, licens och regional uppdateringsfrekvens: https://geotorget.lantmateriet.se/dokument/projects/ortofoto-visning-aarsvisa/released/1.8/
- Lantmäteriet, GeoLex-guide (bildpunkter, årsintervall, bild-ID och detaljinformation): https://www.lantmateriet.se/sv/geotorget-produktstod/guider/hitta-flygbilder-och-ortofoton-i-geolex/
