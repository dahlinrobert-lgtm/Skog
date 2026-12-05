# Lantmäteriet – read-only identitetsanalys av 17 kommunpaket (2026-12-05)

## Syfte och avgränsning

Analysen följer upp de kommunöverskridande kommunkoder som upptäcktes i det stratifierade tiopaketurvalet. Sju grannkommunpaket har nu lagts till. Målet är att undersöka om överlapp mellan leveranser består av identiska källobjekt, ändrade versioner eller gemensamma registerenhetsreferenser.

Detta är en read-only analys av 17 kommunpaket. Inga källfiler har ändrats. Ingen import, Azure-write, databaspublicering, gallring, kundvisning eller ändring av produktionslogik har genomförts.

## Underlag

- Tiopaketarkiv: `fastighetsindelning_kn1421(1).zip`, 195 483 738 byte, SHA-256 `3b1c96bb706d093088234f7e44d4043aff3315b36b5887c9f655863e56339afc`. Innehåller kommunerna 0114, 0187, 0480, 0584, 1284, 1421, 1473, 1480, 2080 och 2380.
- Sju nya paket i ett samlingsarkiv: `fastighetsindelning_kn2029.zip`, 79 591 314 byte, SHA-256 `036cba592b82beb08b02891f47395781d07b2fe4f6594e6d22742d03563561bd`. Innehåller sju inre ZIP-filer: 0461, 0488, 0586, 1472, 2029, 2082 och 2326.
- De sju inre ZIP-filerna matchar byteantal och SHA-256 i OneDrive-filen `Skogskoll/lantmateriet/download_manifest.csv`.

| Kommun | Byte | SHA-256 |
|---|---:|---|
| 0461 | 6 679 424 | `325B15351ECCAF1A4397568F80FE20426482B80474E1549ECB6276C0A47D8B3E` |
| 0488 | 6 587 014 | `93C231DA5FDA41A9ECDEC109D5827E2D6431D267A5729FAEED4C5C22B68D239C` |
| 0586 | 10 793 784 | `E788B8D2F7306A45501C56A2D15042DBA49C61AD3D421C73447EAC51A9B19D77` |
| 1472 | 5 329 198 | `ABA388C70F81BCB827E3BC03F3B45B0C02005C65A93909F07C5AD1FD8CADCE77` |
| 2029 | 23 412 698 | `4126B66D04F0B409C7CE949102EC2E5590DCFACD6694B01F5AE19BDCE591767B` |
| 2082 | 11 770 947 | `21D6014938723F8A2B0EF6C2160A71553BFCE1588711AFB51E468D7AE8C93079` |
| 2326 | 15 043 309 | `E1BFABE8F1789F9E4318FB1824915D567EDE9408A6F0A7E09ADC2B522D0E01B0` |

## Paketkontroll

De 17 paketen kontrollerades read-only mot kontraktet i GitHub main:
- Validator: `scripts/validate_lantmateriet_fastighetsindelning_gpkg.py`, blob SHA-1 `673488a1cc2ad0e8804444abf5bb25f28de11492`.
- Schema: `data/lantmateriet/fastighetsindelning_schema_v1.json`, blob SHA-1 `84493dd2fa2054d99127de858975b0c6719b4aea`.

Kontrollerna i denna analys kördes med en separat lokal read-only verifiering mot main-schemats lager, kolumnordning, kolumntyper och relationskrav; repository-validatorns CLI kördes inte som separat process. Resultat:
- 17/17 inre ZIP CRC-kontroller utan fel och exakt en GPKG per ZIP.
- 17/17 SQLite `PRAGMA integrity_check = ok`.
- 17/17 har exakt de sju förväntade lagren och exakt förväntad kolumnordning/-typ.
- De sex spatiala lagren har förväntad geometri-typ och EPSG:3006; attributlagret saknar geometri.
- 5 266/5 266 rader i `outrettomradesinformation` länkar till polygon i `registerenhetsomradesyta`; inga orphan-rader eller olänkade nullreferenspolygoner.

| Kommun | Lagerposter totalt | Outrett-relationer |
|---|---:|---:|
| 0114 | 59 566 | 18 |
| 0187 | 39 697 | 53 |
| 0461 | 44 116 | 191 |
| 0480 | 138 146 | 192 |
| 0488 | 54 103 | 73 |
| 0584 | 23 412 | 79 |
| 0586 | 83 993 | 111 |
| 1284 | 104 031 | 52 |
| 1421 | 131 485 | 1 502 |
| 1472 | 41 229 | 134 |
| 1473 | 45 975 | 251 |
| 1480 | 610 003 | 5 |
| 2029 | 168 935 | 151 |
| 2080 | 238 900 | 569 |
| 2082 | 76 401 | 268 |
| 2326 | 93 982 | 920 |
| 2380 | 202 926 | 697 |
| **Totalt** | **2 156 900** | **5 266** |

## Delade objektidentiteter mellan kommunpaket

Jämförelsen använder `objektidentitet` inom samma lagertyp. Samma ID i två kommunpaket räknas som en delad identitet, men tolkas inte automatiskt som en oföränderlig geometri eller som bevis för leveransregeln.

### Gränspunkter

Sju paketpar hade gemensamma `objektidentitet` i `granspunkt`, totalt 442 parvisa ID-förekomster. För samtliga var geometriinnehåll och `senastandrad` identiska mellan paketen.

| Paketpar | Delade ID |
|---|---:|
| 0461–0480 | 60 |
| 0461–0488 | 4 |
| 0480–0488 | 80 |
| 1472–1473 | 14 |
| 2029–2080 | 264 |
| 2080–2082 | 13 |
| 2326–2380 | 7 |

### Registerenhetsområdesgränser

Åtta paketpar hade gemensamma `objektidentitet` i `registerenhetsomradesgrans`, totalt 1 456 parvisa ID-förekomster. Samtliga hade identisk geometri och `senastandrad`.

| Paketpar | Delade ID |
|---|---:|
| 0461–0480 | 111 |
| 0461–0488 | 13 |
| 0480–0488 | 100 |
| 0584–0586 | 87 |
| 1472–1473 | 73 |
| 2029–2080 | 612 |
| 2080–2082 | 310 |
| 2326–2380 | 150 |

### Traktytor

Fem paketpar hade gemensamma `objektidentitet` i `traktyta`, totalt 26 parvisa ID-förekomster. Ingen av de 26 geometrierna var topologiskt lika mellan paketen. Endast en hade samma `senastandrad`; övriga 25 hade olika datum.

| Paketpar | Delade ID | Geometrier lika |
|---|---:|---:|
| 0461–0480 | 1 | 0 |
| 1472–1473 | 1 | 0 |
| 2029–2080 | 15 | 0 |
| 2080–2082 | 1 | 0 |
| 2326–2380 | 8 | 0 |

Exempel: `traktyta` med objektidentitet `dc757f20-b04d-4ffe-009d-3814dc667407` finns i 2326- och 2380-paketen. I 2326 har den kommunkod 2326 och `senastandrad=2026-08-18T12:03Z`; i 2380 har den kommunkod 2326 och `senastandrad=2010-03-23T07:21Z`. Geometrierna skiljer sig. Detta visar att samma objektidentitet inte räcker som grund för att kasta bort en representation.

Inga gemensamma `objektidentitet` hittades i `registerenhetsomradesyta`, `registerenhetsomradeslinje` eller `registerenhetsomradespunkt` i dessa 17 paket. Det utesluter inte att samma registerenhet representeras av flera objekt.

## Gemensamma registerenhetsreferenser

Samma `registerenhetsreferens` förekom i följande paketpar:

| Lager | Paketpar | Gemensamma referenser |
|---|---|---:|
| registerenhetsomradesyta | 0461–0480 | 1 |
| registerenhetsomradesyta | 1472–1473 | 1 |
| registerenhetsomradesyta | 2029–2080 | 98 |
| registerenhetsomradesyta | 2080–2082 | 1 |
| registerenhetsomradesyta | 2326–2380 | 8 |
| registerenhetsomradeslinje | 0584–0586 | 1 |

Gemensam registerenhetsreferens är en identitets-/relationssignal, inte bevis för att geometrier eller källfeatures är dubbletter. En registerenhet kan ha flera representationer.

## Kommunkoder i de sju nya paketen

De sju nya paketen innehåller också rader med kommunkoder utanför paketets egen kod. Exempel:
- 2029 innehåller 774 polygonrader med kommunkod 2080, samt 17 linjer, 6 punkter, 18 traktytor och 20 outrett-rader med kod 2080. Andra förekommande koder är 2026, 2031 och 2062.
- 2082 innehåller 172 polygoner, 1 linje och 6 traktytor med kod 2081.
- 2326 innehåller 25 polygoner, 1 punkt, 15 traktytor och 19 outrett-rader med kod 2380; även 2260 och 2361 förekommer.
- 0586 innehåller 2 polygoner och 1 traktyta med kod 0509.
- 1472 innehåller 5 polygoner och 3 traktytor med kod 1497.

Detta visar att gränsöverskridande innehåll finns i flera paket. Analysen fastställer inte om det beror på leveransurval, registerindelning, källversion eller annan produktregel.

## Slutsatser och beslut som inte tas

1. Gränspunkter och registerenhetsområdesgränser delas i flera paket med samma objektidentitet, identisk geometri och samma ändringstid. Dessa är starka kandidater för samma källobjekt som förekommer i flera kommunleveranser.
2. Traktytor kan ha samma objektidentitet men olika geometri och ändringstid mellan paket. De får inte dedupliceras med enbart objektidentitet.
3. Gemensam registerenhetsreferens kan förekomma utan gemensam objektidentitet. Den ska bevaras som relation, inte användas som enda geometri-/feature-nyckel.
4. Kommunpaketens leveranskommun, radens `kommunkod`, objektidentitet, registerenhetsreferens och källversion måste hållas isär i en nationell modell.
5. Resultatet bevisar inte Lantmäteriets exakta urvals-/leveransregel. Den behöver verifieras mot produktdokumentation eller genom ytterligare kontrollerade leveranser.

Ingen automatisk deduplicering eller sammanslagning ska införas utifrån dessa resultat.

## Begränsningar och nästa steg

- Geometrivaliditet, topologi, juridisk gränsriktighet och nationell geometrisk konfliktkontroll har inte genomförts.
- Exakt repository-validator-CLI har inte körts i denna session; verifieringen följde main-schemats kontrakt med en separat read-only kontroll.
- Analysen omfattar 17 av 290 kommunpaket och kan inte ensam fastställa nationell täckning eller alla typer av överlapp.
- Nästa steg: kontrollera leverans-/urvalsregeln med Lantmäteriets produktunderlag, och därefter utforma en separat geometrisk/topologisk analys som bevarar källfeature, kommunpaket och versionsproveniens. Fortsätt därefter mot validering av samtliga 290 paket. Ingen import eller kundpublicering före separat rättighets- och lagringsbeslut.
