# Skogssikt – produktkatalog, behörigheter och publiceringsgrindar

**Dokumentdatum:** 2026-12-01  
**Status:** Föreslagen målarkitektur – dokumenterad och redo för teknisk granskning, inte implementerad.  
**Omfattning:** Produktidentitet, moduler, funktioner, abonnemang, entitlements och separat kontroll av datakällors kundpublicering.

## 1. Syfte och beslutade designprinciper

Skogssikt ska kunna utvecklas från en första skogsbevakningstjänst till en modulär plattform. Kunden ska kunna köpa en gemensam grundtjänst och lägga till eller avsluta moduler utan separata konton eller separata behörighetssystem.

Arkitekturen ska därför skilja mellan:

1. **Identitet:** vad en modul, funktion, sida eller datakälla är.
2. **Produktutbud:** vad Skogssikt erbjuder och säljer.
3. **Kundens rättighet:** vilka funktioner kunden har tillgång till genom abonnemang, tillägg, provperiod, kompensation eller organisationsavtal.
4. **Datapublicering:** om ett exakt dataset/lager får användas i den aktuella kundprodukten och för den aktuella visningen.
5. **Teknisk åtkomst:** om backend faktiskt kan hämta och leverera datan på ett säkert och tillförlitligt sätt.

Dessa dimensioner får inte slås ihop. Ett stabilt ID är inte en licens, en plan är inte en rättighet i sig och ett aktivt abonnemang ger inte automatiskt rätt att visa varje datakälla.

### Grundprinciper

- En datakälla registreras en gång och kan stödja flera moduler.
- Produktmoduler uttrycker kundvärde och användningsfall, inte bara kartlager.
- Funktioner är den primära nivån för åtkomstkontroll. En hel sida ska inte låsas om den innehåller både fria och betalda funktioner.
- Sidor och sektioner kan ha egna UI-ID:n för navigation, analys, support och konfiguration. Dessa ID:n ska normalt inte vara betalbehörigheter.
- Backend är auktoritativ för åtkomst. UI-gömning är endast presentation och får aldrig vara säkerhetskontroll.
- Datakällors publiceringsstatus kontrolleras separat från kundens entitlement.
- Behörighet ska nekas som standard när konfiguration, identitet eller policy saknas eller inte kan verifieras.
- Priser, planpaket och betalningsleverantör ska kunna ändras utan att stabila produkt- och funktions-ID:n byts.
- Befintliga käll-ID:n, observationsidentiteter, historik och datakontrakt ska bevaras.

## 2. ID-taxonomi – olika ID:n för olika saker

ID:n ska vara stabila, maskinläsbara och namespacade. De ska inte återanvändas för flera betydelser.

| Identitetstyp | Exempel | Betydelse | Kopplas direkt till betalning? |
|---|---|---|---|
| Produktmodul | `module.forest` | Ett kundorienterat användningsområde | Ja, normalt |
| Funktion/capability | `feature.forest.alerts` | En konkret funktion eller kapacitet | Ja – primär kontrollnivå |
| UI-sida | `page.activity_feed` | En route eller skärmbild | Normalt nej |
| UI-sektion | `section.activity_feed.filters` | Ett avgränsat gränssnittsområde | Normalt nej |
| Datakälla | `skogsstyrelsen.harvest_notifications` | En registrerad producent/tjänst/källa enligt källregistret | Nej |
| Dataset/lager | Exempelvis ett exakt namngivet produktlager med egen stabil identitet | Den specifika datamängd eller det lager som faktiskt konsumeras/publiceras | Nej; kopplas till publiceringspolicy |
| Händelsetyp | Exempelvis `event.forest.harvest_notification` | En normaliserad händelsekategori i kundflödet | Inte i sig |
| Källobjekt | Befintlig kombination `source + source_id` | En enskild observation hos en källa | Nej |

### ID-regler

- ID:n är tekniska kontrakt och ska inte baseras på visningsnamn, pris, releaseversion eller sidans URL.
- Byt inte ett ID enbart för att produktnamn eller menytext ändras.
- Om en funktion delas upp eller får ny semantik ska en kontrollerad migration/aliasstrategi användas; återanvänd inte ett gammalt ID för något annat.
- Ett UI-ID kan ändras vid en större omstrukturering om inga externa kontrakt är beroende av det. Funktions- och datakälle-ID:n kräver starkare stabilitet.
- Skapa inte ID:n för varje enskilt HTML-element. ID-taxonomin gäller meningsfulla produkt- och UI-enheter.
- Befintliga värden i `data-platform/config/sources.yml` och befintliga observationsnycklar ska återanvändas där de har rätt semantik. Skapa inte parallella källposter bara för att en källa används i flera moduler.

Viktigt: `source_id` förekommer redan i observationsmodellen som identitet för ett objekt inom en källa. Det är inte samma sak som källregistrets `source_id`/källnyckel. Nya kontrakt bör använda tydliga fältnamn som `source_key`, `source_record_id`, `dataset_id`, `feature_key` och `entitlement_key` där det minskar risken för sammanblandning.

## 3. Relation mellan produkt, modul, funktion och källa

En möjlig relation ser ut så här:

```text
Produktkatalog
  └── Modul: module.forest
        ├── Funktion: feature.forest.feed
        ├── Funktion: feature.forest.watch_areas
        ├── Funktion: feature.forest.alerts
        └── Funktion: feature.forest.history

Datakällor och dataset
  ├── skogsstyrelsen.harvest_notifications
  │     └── kan stödja flera funktioner/moduler
  └── skogsstyrelsen.samrad
        └── kan stödja flera funktioner/moduler

Abonnemang / tillägg / provperiod / organisationsavtal
  └── ger kunden en eller flera entitlements
        └── entitlements ger åtkomst till funktioner

Kundens begäran om data
  └── kräver både funktionstillgång och godkänd publiceringspolicy för datasetet
```

En källa kan stödja flera moduler och en modul kan använda flera källor. Relationen är därför många-till-många. Produktplanens befintliga `product_modules`-fält är en planeringsklassificering och ska inte ensamt användas som runtime-behörighet eller rättighetsbeslut.

## 4. Entitlements – vad kunden faktiskt har rätt till

En entitlement är en maskinläsbar rättighet till en funktion eller kapacitet. Exempel:

| Entitlement-ID | Vad den kan styra |
|---|---|
| `module.forest` | Tillgång till skogsmodulen |
| `feature.forest.feed` | Personligt skogligt händelseflöde |
| `feature.forest.watch_areas` | Skapa och hantera bevakningsområden |
| `feature.forest.alerts` | Aktivera e-post-/pushaviseringar |
| `feature.forest.extended_history` | Utökad historik |
| `module.wildlife` | Jakt- och viltmodulen |
| `module.nature` | Natur- och miljömodulen |
| `feature.analysis.exports` | Export av analysresultat |

Detta är exempel på namn och granularitet, inte ett fastställt slutligt funktionsutbud. Entitlement-ID:n ska vara oberoende av planens namn och pris.

### Tilldelningskällor

Kundens effektiva behörigheter kan komma från flera källor:

- aktivt abonnemang,
- köpt modultillägg,
- tidsbegränsad provperiod,
- uttryckligen beviljad support-/kompensationsbehörighet,
- organisations- eller företagsavtal.

Systemet ska kunna visa varför en entitlement finns, när den börjar och slutar gälla och vilken källa som beviljade den. En manuell tilldelning får inte skriva över eller förstöra abonnemangshistoriken.

### Beräkning och lagring

- Abonnemang och tilldelningar är underlag; effektiva entitlements är resultatet av en kontrollerad beräkning.
- En eventuell cache/materialiserad tabell för effektiva entitlements är en optimering, inte en separat sanningskälla.
- Ändringar från betalningsleverantör, uppsägning, återbetalning, utgången provperiod eller administrativ tilldelning ska uppdatera behörighetsresultatet på ett idempotent och spårbart sätt.
- Utgången, okänd eller inkonsekvent behörighet ska inte ge åtkomst.
- Planer ska mappa till entitlements via konfiguration/relationer; kod ska inte innehålla hårdkodade prisnivåer som behörighetslogik.
- Behörighetsregler ska uttryckligen ange om en funktion kräver alla angivna entitlements eller något av alternativen. Oavsiktlig implicit arvning mellan moduler ska undvikas.

## 5. Sidor och sektioner – inte samma sak som behörigheter

En sida kan innehålla flera funktioner med olika åtkomstnivåer. Exempelvis kan händelseflödet visa en fri introduktion eller allmän information, medan personlig geografisk matchning, full historik och avancerade filter kräver olika entitlements.

Därför rekommenderas:

- `page.activity_feed` identifierar sidan.
- `section.activity_feed.overview` identifierar en UI-sektion.
- `feature.forest.personal_feed` skyddar den personliga flödesfunktionen.
- `feature.forest.extended_history` skyddar utökad historik.

UI:t kan använda metadata för att visa låsmarkering, förklaring och uppgraderingsväg. Backend ska dock kontrollera motsvarande funktion varje gång skyddad data eller åtgärd begärs. En direkt URL, ett manipulerat klientanrop eller en synlig komponent får inte kringgå kontrollen.

En hel sida kan kräva en entitlement endast om hela sidans innehåll och alla dess funktioner verkligen är exklusiva för den behörigheten.

## 6. Separat publiceringsgrind för datakällor och dataset

Kundåtkomst ska bara ges när samtliga relevanta villkor är uppfyllda. Minst följande måste bedömas separat:

1. Kundens identitet och åtkomst till den aktuella funktionen.
2. Att det exakta datasetet/lagret är identifierat och omfattas av en aktuell publiceringsbedömning.
3. Rätt att använda kommersiellt i den aktuella tjänsten.
4. Rätt att lagra historik och bearbeta/kombinera data, när detta behövs.
5. Rätt att visa den aktuella datan eller härledda resultatet för kunder.
6. Attribution, geografiskt scope, begränsningar och eventuella avtalsvillkor.
7. Tekniskt verifierad datakvalitet, aktualitet, täckning och säker leverans.
8. Eventuell sekretess-, personuppgifts- och tredje mans-granskning.

Publiceringsbeslutet måste gälla den exakta produkt-/dataset-/lagernivån, inte bara myndighetens namn eller API-domän. Ett dataset kan tillåtas för intern analys men inte för direkt kundvisning eller rådataexport. Dessa användningssätt ska kunna representeras separat.

### Fail-closed

- Saknad, okänd, utgången eller motsägelsefull publiceringsstatus innebär att kundvisning stoppas.
- En aktiv entitlement får aldrig upphäva en publiceringsspärr.
- Ett tekniskt fel i rättighets-/publiceringskontrollen får inte tolkas som godkännande.
- Om ett dataset inte är godkänt ska systemet inte läcka dess poster via karta, sök, API, export, notifiering, cache eller annan alternativ väg.
- Historiska observationer och originaldata ska bevaras enligt gällande arkiv-/lagringsregler även om kundvisning senare stängs av. Publiceringsspärr innebär inte automatisk radering.

Källstatusrapportens operativa fält och källregistrets rättighets-/compliancefält ska fortsatt vara auktoritativa för respektive dimension. Produktplaneringsfält som `product_modules`, `target_release` och `release_status` är inte publiceringstillstånd.

## 7. Föreslagen logisk datamodell

Följande är en logisk målmodell, inte ett färdigt SQL-schema eller migrationsbeslut.

| Entitet | Centrala fält/egenskaper | Syfte |
|---|---|---|
| `product_modules` | `module_key`, namn, beskrivning, status | Produktens modulkatalog |
| `product_features` | `feature_key`, `module_key`, beskrivning, status | Funktioner och capabilities |
| `feature_entitlement_rules` | `feature_key`, `entitlement_key`, regeltyp | Vilka entitlements som krävs |
| `plans` | `plan_key`, namn, status, kommersiella villkor | Säljbara abonnemangspaket |
| `plan_entitlements` | `plan_key`, `entitlement_key`, parametrar | Vilka behörigheter en plan ger |
| `subscriptions` | kund/användare/organisation, extern referens, status, perioder | Betalnings-/abonnemangshistorik |
| `entitlement_grants` | mottagare, entitlement, källa, giltighet, metadata | Spårbara tilldelningar från abonnemang, tillägg, provperiod eller admin |
| `dataset_catalog` | `dataset_id`, `source_key`, produkt-/lagernamn, version/scope | Exakt dataset som konsumeras |
| `dataset_publication_policies` | `dataset_id`, användningsändamål, status, giltighet, evidens, villkor | Separat publicerings-/rättighetsgrind |
| `feature_dataset_requirements` | `feature_key`, `dataset_id`, användningsändamål | Vilka dataset en funktion behöver |
| `access_audit_events` | aktör, mål, beslut, orsak, tidpunkt | Spårbarhet för åtkomstbeslut |

Tabellerna är begreppsliga. Namn och normalisering ska fastställas efter granskning av befintlig Supabase-arkitektur, auth-modell, RLS, Edge Functions och eventuell betalningsleverantör. Lägg inte till alla tabeller i databasen innan den implementationen är designad och testad.

### Kund kontra organisation

Modellen bör kunna stödja både enskilda användare och framtida företags-/organisationskonton. Behörigheter ska därför på sikt kunna tilldelas en principal (användare eller organisation) och inte låsas till enbart ett enskilt användar-ID. Detta ska inte framtvinga ett organisationssystem i första MVP:n.

## 8. Exempel på åtkomstbeslut

En begäran om att visa avverkningsanmälningar i kundens personliga flöde ska tillåtas först när:

- användaren är autentiserad,
- användaren har entitlement för det personliga skogsflödet,
- den exakta datamängden är godkänd för den aktuella kundvisningen,
- rätt geografiskt scope och attribution kan upprätthållas,
- dataflödet har tillräcklig verifierad status för den funktion som exponeras.

Om kunden har betalat men källan inte är godkänd ska resultatet nekas eller ersättas med ett tydligt, icke-dataläckande statusmeddelande. Om källan är godkänd men kunden saknar entitlement ska den skyddade funktionen nekas.

## 9. Reklam och sponsring

Reklam-/sponsringsinställningar ska vara separata från datakällor, händelseklassificering och kundens tillgång till sakinformation.

- Sponsrat innehåll ska vara tydligt märkt och visuellt åtskilt från verifierade händelser.
- Annonsörer ska inte få tillgång till kunders fastighetsgeometrier, bevakningsområden eller personliga händelseflöden genom annonsmodellen.
- Betalplanernas reklamfria eller reklamfinansierade villkor ska vara ett uttryckligt produktval, inte en bieffekt av modulbehörigheter.
- Sponsring får aldrig påverka datakvalitet, händelseprioritet eller klassificering.

## 10. Säkerhets- och kvalitetskrav

- Backend-kontroll för varje skyddad dataåtkomst och skyddad åtgärd.
- RLS ska begränsa kunddata till rätt användare/organisation; service-role-nycklar får aldrig exponeras i klienten.
- Edge Functions ska autentisera anropare och kontrollera både funktionstillgång och publiceringspolicy.
- Nekad åtkomst ska vara standard vid saknad konfiguration, okänd entitlement, policyfel eller verifieringsfel.
- Behörighetscache ska ha definierad invalidation och får inte leva längre än tillåten behörighet.
- Webhooks från betalningsleverantör ska verifieras, vara idempotenta och tåla omleverans/felordning.
- Åtkomstbeslut ska kunna felsökas utan att logga hemligheter eller onödiga person-/fastighetsuppgifter.
- Testa direkt API-anrop, manipulering av klienten, utgångna abonnemang, återbetalning, saknade policyer och avstängd datakälla.
- Behörighetstest får inte skriva eller radera produktionsdata.

## 11. Implementeringsordning

1. **Inventera befintligt:** kund-UI, Supabase-tabeller, RLS, Edge Functions, auth, datakälleregister och käll-/datasetrelationer.
2. **Fastställ katalogen:** välj första modul- och funktions-ID:n för v1.0 utan att ändra befintliga käll-ID:n.
3. **Fastställ publiceringsgrinden:** definiera exakt vilka statusar/evidens som krävs per dataset och användningsändamål.
4. **Designa datamodellen:** relationer, principal-modell, statusövergångar, cache och audit.
5. **Implementera minsta säkra entitlement-tjänst:** server-side kontroll, deny-by-default och tester – ännu utan att aktivera riktiga betalningar.
6. **Koppla UI:** låsta funktioner, tydliga förklaringar och uppgraderingsvägar, utan att förlita sig på UI för säkerhet.
7. **Integrera betalning:** först när produktkatalog, behörighetsmodell, återbetalnings-/uppsägningsflöden och rättighetsgrindar är testade.
8. **Pilotera:** syntetiska testkonton och uttryckligen godkända dataset; verifiera hela kedjan innan kundlansering.

## 12. Första v1.0-katalog – arbetsförslag

Detta är ett startförslag för identifierare, inte ett slutligt pris- eller funktionslöfte.

| Modul | Föreslagna funktioner |
|---|---|
| `module.core` | Konto, profil, bevakningsområden, gemensamt flöde och inställningar |
| `module.forest` | Skogsrelaterade händelser och bevakning |
| `feature.forest.personal_feed` | Personligt geografiskt matchat skogsflöde |
| `feature.forest.watch_areas` | Hantering av egna bevakningsområden |
| `feature.forest.alerts` | Valbara aviseringar |
| `feature.forest.history` | Historik och händelseförlopp |

Modulgränsen mellan `core` och `forest` ska avgöras utifrån vad som behöver vara tillgängligt för alla kunder för att tjänsten ska fungera. Det är inte nödvändigt att sälja varje teknisk funktion separat. En enkel och begriplig grundprodukt prioriteras framför överdriven mikroprissättning.

## 13. Vad som inte beslutas här

- Slutliga priser, gratisnivåer, årsbetalning eller antal abonnemang.
- Betalningsleverantör.
- Exakt vilka funktioner som ingår i respektive plan.
- Exakta tabellnamn, SQL-migrationer och RLS-policyer.
- Att någon viss datakälla är godkänd för kundvisning.
- Att annonser ska visas för alla eller endast vissa kundsegment.

Dessa beslut kräver separat produkt-, rättighets-, kostnads- och teknisk analys.

## 14. Nästa konkreta arbetssteg

Read-only-inventeringen är genomförd och dokumenterad i [SKOGSSIKT_PRODUCT_SURFACE_INVENTORY.md](SKOGSSIKT_PRODUCT_SURFACE_INVENTORY.md). Den mer detaljerade databas-/API-designen finns i [SKOGSSIKT_ENTITLEMENT_API_DESIGN.md](SKOGSSIKT_ENTITLEMENT_API_DESIGN.md). Nästa steg är att granska hotmodell, RLS-matris och kund-API-väg samt fastställa första datasetets publiceringspolicy. Ingen databasändring eller betalningsintegration ska påbörjas innan designen har granskats och godkänts.
