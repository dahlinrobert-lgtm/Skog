# Lantmäteriet 2026.12 – 21 kommunpaket: grannpaket, identiteter och gränsgeometrier

**Kontrolldatum:** 2026-12-05  
**Underlag:** 21 ZIP-filer i OneDrive `Skogskoll/lantmateriet/validation-sample`: 0114, 0187, 0461, 0480, 0488, 0584, 0586, 1284, 1421, 1472, 1473, 1480, 2029, 2080, 2082, 2326, 2380, 2514, 2580, 2581 och 2582.  
**Källmanifest:** `download_manifest.csv`.  
**Syfte:** utöka den tidigare 12-paketsanalysen med de nio saknade grannpaketen och kontrollera paketintegritet, struktur, geometri och identitetsöverlapp mellan paket.

## 1. Fil- och arkivverifiering

Samtliga 21 filer var synliga i den angivna OneDrive-mappen när den listades via Microsoft Graph. För alla 21:
- filstorleken matchade `ExpectedBytes` i manifestet,
- nyberäknad SHA-256 matchade manifestets SHA-256,
- ZIP CRC-testet passerade,
- arkivet innehöll exakt ett GeoPackage i arkivroten.

**Resultat: 21/21 verifierade.** De nio nya filerna är alltså inte bara registrerade som nedladdade; deras faktiska bytes har nu hämtats och verifierats i arbetsytan. OneDrive-originalen har inte ändrats.

## 2. Strukturell och geometrisk QA – 21 paket

Det fullständiga lokala auditflödet kördes mot samtliga 21 ZIP-filer i en isolerad arbetskatalog. Samtliga 21 strukturella valideringar rapporterade `complete`.

| Mått | Totalt |
|---|---:|
| Lager-rader | 2 754 014 |
| Spatiala objekt | 2 745 750 |
| Ogiltiga geometrier | 0 |
| Geometritypsavvikelser | 0 |
| Icke-enkla linjegeometrier | 7 |
| Outrett-informationsrader | 8 264 |
| Polygonöverlapp över 0,01 m² | 7 800 |
| Traktytaöverlapp över 0,01 m² | 5 |

Överlappssiffrorna är summerade per paket och är inte en nationell, global overlay mellan alla 21 paket. Gränsen 0,01 m² är en analysparameter, inte en officiell tolerans. Överlapp är diagnostik, inte automatiskt datakvalitetsfel.

### 2.1 Icke-enkla linjer

Sju icke-enkla linjegeometrier hittades:

| Paket | Lager | FID |
|---|---|---:|
| 0480 | registerenhetsomradeslinje | 36000182 |
| 1480 | registerenhetsomradesgrans | 164183504 |
| 1480 | registerenhetsomradesgrans | 164186294 |
| 2080 | registerenhetsomradeslinje | 230000240 |
| 2082 | registerenhetsomradeslinje | 232000381 |
| 2580 | registerenhetsomradeslinje | 285000148 |
| 2582 | registerenhetsomradeslinje | 287000104 |

Ny observation jämfört med det tidigare 12-paketsurvalet: paket 2082 innehåller en icke-enkel linje. Den ska rapporteras och inte automatiskt repareras.

## 3. Identitetsjämförelse mellan paket

Samtliga objektidentiteter i de 21 paketen jämfördes inom respektive lager.

### 3.1 Gränslager: 2 419 identiska gränsfeatures delas mellan paket

I `registerenhetsomradesgrans` hittades **2 419 par** med samma `objektidentitet` i två kommunpaket, fördelade på elva paketpar. I samtliga 2 419 fall var geometrierna exakt lika (`Shapely.equals = true`).

| Paketpar | Delade gränsfeatures |
|---|---:|
| 2029–2080 | 612 |
| 2580–2582 | 532 |
| 2080–2082 | 310 |
| 2580–2581 | 258 |
| 2514–2580 | 173 |
| 2326–2380 | 150 |
| 0461–0480 | 111 |
| 0480–0488 | 100 |
| 0584–0586 | 87 |
| 1472–1473 | 73 |
| 0461–0488 | 13 |
| **Totalt** | **2 419** |

Detta är stark evidens för att samma gränsobjekt återges i mer än ett kommunpaket. Det ska inte behandlas som felaktiga dubbletter. Vid nationell sammanställning behöver gränsfeatures kunna representeras som en gemensam logisk feature med flera källpaketsprovenienser, samtidigt som de ursprungliga paketkopiorna bevaras.

### 3.2 Traktyta: 30 delade identiteter, men olika geometrier

I `traktyta` hittades 30 par med samma `objektidentitet` mellan paket, fördelade på åtta paketpar. **Ingen av de 30 geometrierna var lika och ingen av parens geometrier skar varandra.**

| Paketpar | Delade traktidentiteter |
|---|---:|
| 2029–2080 | 15 |
| 2326–2380 | 8 |
| 2580–2582 | 2 |
| 0461–0480 | 1 |
| 1472–1473 | 1 |
| 2080–2082 | 1 |
| 2514–2580 | 1 |
| 2580–2581 | 1 |
| **Totalt** | **30** |

Det bekräftar att `objektidentitet` inte ensamt är en global geometri- eller dedupliceringsnyckel för `traktyta`.

### 3.3 Övriga lager

I detta 21-paketsurval hittades inga identiteter som återkom mellan paket i:
- `registerenhetsomradesyta`,
- `registerenhetsomradespunkt`,
- `registerenhetsomradeslinje`.

Det utesluter inte andra former av överlapp eller referensdelning; resultatet gäller identitetsmatchning inom dessa lager.

## 4. Konsekvenser för nationell samling

1. Bevara varje rå feature med källpaket, produktversion, lager och ursprunglig `objektidentitet`.
2. Behandla `registerenhetsomradesgrans` separat: 2 419 identiska gränsfeatures delas mellan paket. En framtida nationell logisk gränstabell kan länka dessa paketkopior till en gemensam feature, men får inte radera rå provenance.
3. Behandla delade `traktyta`-identiteter som separata paketkontextuella observationer tills Lantmäteriet har förklarat identitetssemantiken. De 30 paren har olika geometri och är inte dedupliceringskandidater baserat på identitet ensam.
4. Inför inte `kommunkod == paketkod` som hårt valideringskrav. Tidigare dokumenterade 25 främmande kommunkodsrader i 12-paketsurvalet ska fortsatt bedömas separat.
5. Ingen automatisk reparation, union, förenkling eller deduplicering ska göras på dessa data.

## 5. Reproducerbarhetsbegränsning

ZIP-storlek och SHA-256 är nyberäknade mot manifestet för alla 21 filer. Strukturell/geometrisk QA kördes i den lokala isolerade arbetskatalog som användes i föregående tolvpaktetsarbete. Den katalogens Python-moduler är inte verifierade som byte-identiska med de allra senaste GitHub `main`-blobbarna, och containern har inte en vanlig byte-identisk git-checkout. Schemafilen `fastighetsindelning_schema_v1.json` matchar däremot aktuell `main`-blob. Resultaten ska därför betraktas som en reproducerad lokal QA-körning med dokumenterad källkodsmiljöbegränsning, inte som en CI-verifierad körning från exakt aktuell checkout.

GitHub Actions customer UI tests efter dokumentations-PR #973 avslutades med `success`; det testet verifierar inte dessa GeoPackage-filer.

## 6. Avgränsningar och nästa steg

- Urvalet omfattar 21 av 290 kommunpaket och är inte nationellt komplett.
- Gränsidentiteterna visar delning mellan de 21 paketen men vi har inte ännu jämfört dem mot samtliga 290 paket eller en auktoritativ nationell gränsmodell.
- Lantmäteriets exakta regel för global identitet i `traktyta` och hantering av gränsfeatures bör bekräftas innan nationell deduplicering utformas.
- Nästa tekniska steg: kör samma QA i en byte-identisk checkout med låsta beroenden och lägg till ett automatiserat cross-package-test för delade gränsidentiteter. Därefter utöka till nästa grupp av paket och mät import-/indexkostnad.
- Ingen källdata eller OneDrive-originalfil ändrades. Ingen geometri reparerades. Ingen import, Azure-write, retention/gallring eller kundpublicering utfördes.
