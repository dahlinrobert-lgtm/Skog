# Lantmäteriet 2026.12 – 21-pakets cross-package-identitetskontroll

**Datum:** 2026-12-05  
**Paket:** 21 verifierade kommunpaket i OneDrive `Skogskoll/lantmateriet/validation-sample`.

## Syfte och metod

Denna kontroll jämför `objektidentitet` inom samma lager mellan paket. Varje observation behåller paketkod och FID. För identiteter som återkommer mellan paket jämförs geometrier med Shapely `equals` och `intersects`. Inga features tas bort eller slås ihop.

Kontrollen omfattar `granspunkt`, `registerenhetsomradesgrans`, `registerenhetsomradeslinje`, `registerenhetsomradespunkt`, `registerenhetsomradesyta` och `traktyta`.

## Resultat

| Lager | Delade identiteter | Paketöverskridande jämförelser | Geometriutfall |
|---|---:|---:|---|
| granspunkt | 512 | 514 | 514 lika geometrier som skär |
| registerenhetsomradesgrans | 2 419 | 2 419 | 2 419 lika geometrier som skär |
| registerenhetsomradeslinje | 0 | 0 | Inga identitetsmatchningar |
| registerenhetsomradespunkt | 0 | 0 | Inga identitetsmatchningar |
| registerenhetsomradesyta | 0 | 0 | Inga identitetsmatchningar |
| traktyta | 30 | 30 | 30 olika geometrier som inte skär |

### Ny observation: granspunkt

Det finns 512 identitetsgrupper i `granspunkt`, med totalt 514 jämförelser över tio paketpar. En identitet förekommer i tre paket (0461, 0480 och 0488), vilket förklarar skillnaden mellan antal identiteter och jämförelser. Samtliga 514 jämförelser har exakt lika geometri.

Paketpar:

| Paketpar | Jämförelser |
|---|---:|
| 0461–0480 | 60 |
| 0461–0488 | 4 |
| 0480–0488 | 80 |
| 1472–1473 | 14 |
| 2029–2080 | 264 |
| 2080–2082 | 13 |
| 2326–2380 | 7 |
| 2514–2580 | 2 |
| 2580–2581 | 31 |
| 2580–2582 | 39 |
| **Totalt** | **514** |

Detta är en ny komplettering till föregående rapport: `granspunkt` är ett separat lager från `registerenhetsomradespunkt`. Den tidigare slutsatsen om noll delade identiteter för registerenhetsområdespunkter gäller fortfarande, men den omfattade inte denna gränspunktsklass.

### Registerenhetsområdesgräns

De 2 419 tidigare identifierade delade gränsidentiteterna bekräftas. Alla jämförelser har lika geometri. Fördelningen mellan elva paketpar är:

| Paketpar | Jämförelser |
|---|---:|
| 0461–0480 | 111 |
| 0461–0488 | 13 |
| 0480–0488 | 100 |
| 0584–0586 | 87 |
| 1472–1473 | 73 |
| 2029–2080 | 612 |
| 2080–2082 | 310 |
| 2326–2380 | 150 |
| 2514–2580 | 173 |
| 2580–2581 | 258 |
| 2580–2582 | 532 |
| **Totalt** | **2 419** |

### Traktyta

30 identiteter återkommer mellan åtta paketpar. Samtliga geometrier är olika och icke-skärande. Identitet ensam får därför inte användas som dedupliceringsnyckel.

## Konsekvens för nationell datamodell

- Behåll varje rå observation med paketkod, lager, FID och ursprunglig identitet.
- Gränspunkter och gränslinjer kan förekomma i flera kommunpaket med samma geometri. En nationell logisk representation kan senare länka observationerna, men ska inte radera källpaketens proveniens.
- Traktyta-identiteter måste fortsatt vara paketkontextuella tills Lantmäteriet har bekräftat identiteternas semantik.
- Ingen global deduplicering eller strikt kommunkodskontroll införs på grundval av dessa resultat.

## Reproducerbarhetsbegränsning

Den faktiska 21-paketskörningen genomfördes lokalt med Shapely 2.1.2 och NumPy 2.3.5. Den lokala arbetskatalogens kopior av strukturvalidatorn och geometriavkodaren hade Git-blob-SHA som inte matchade aktuella `main`-blobbar. Resultatet är därför en read-only undersökning av de 21 faktiska ZIP-filerna, men ännu inte en byte-identisk körning av aktuell `main`-kod.

Den nya cross-package-modulen och dess syntetiska tester läggs till i repot. QA-beroendena pin:as till Shapely 2.2.0 och NumPy 2.3.5 för att undvika den tidigare öppna versionsupplösningen. Dessa är explicita direktberoendeversioner, inte en fullständigt hash-låst transitive lockfil. GitHub Actions verifierar de syntetiska testerna; det kör inte de privata OneDrive-paketen.

Ingen källdata eller OneDrive-originalfil ändrades. Ingen geometri reparerades, deduplicerades eller importerades. Ingen Azure-write, gallring eller kundpublicering utfördes.
