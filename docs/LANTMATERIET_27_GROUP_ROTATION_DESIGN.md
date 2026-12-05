# Lantmäteriet – 27-gruppsmodell för roterande kommunuppdatering

**Status:** Arkitekturförslag för granskning. Inte produktionsimplementation, rättighetsbeslut eller aktiverad schemaläggning.  
**Datum:** 2026-12-05  
**Källa:** Fastighetsindelning Nedladdning, vektor  
**Rättighetsreferens:** LM2026/171968

## 1. Syfte

Utreda en jämnt fördelad uppdateringsmodell där Sveriges 290 kommunpaket delas i 27 fasta grupper. Grupp 1 planeras till den första kalenderdagen varje månad, grupp 2 till den andra och så vidare till grupp 27 den tjugosjunde.

Modellen är avsedd att begränsa hur länge en viss kommunversion behöver ligga kvar innan den ersätts, samtidigt som hämtning, validering och import fördelas över månaden.

**Viktig juridisk begränsning:** en rotationsplan garanterar inte i sig att lagringen följer Lantmäteriets villkor. Det måste separat klarläggas om och hur länge både råpaket, extraherade data i PostGIS, temporära kopior, säkerhetskopior, repliker, WAL/PITR och loggar får lagras. Beslut LM2026/171968 ger inte uttryckligt stöd för obegränsad rådatahistorik. Ingen retentionstid eller kundrättighet fastställs av detta dokument.

## 2. Gruppindelning och kalender

- 290 kommuner fördelas i 27 grupper.
- En jämn fördelning ger 20 grupper med 11 kommuner och 7 grupper med 10 kommuner.
- Grupp N har planerad kördag N varje kalendermånad.
- Dag 28–31 används som reservfönster för omkörning, felhantering, kontroll och kapacitetsutjämning. Reservdagar får inte automatiskt flytta en misslyckad grupp till radering eller ofullständig publicering.
- Februari följer samma dagnummerprincip; grupp 27 körs den 27 februari. Ingen grupp är planerad till dag 28–31.

Detta är en **månatlig kalenderrotation**, inte ett exakt 27-dagarsintervall. Tiden mellan två körningar för samma grupp varierar med månadslängd och kalender. Systemet ska därför mäta faktisk ålder per kommunversion och inte anta ett fast antal timmar eller dagar.

## 3. Hur kommunerna ska fördelas

Gruppindelningen ska vara deterministisk och versionshanterad. Fördelningen ska balansera beräknad arbetsbelastning, inte bara antalet kommuner.

Föreslagen metod:
1. Använd den auktoritativa STAC-inventeringen för att hämta kommunkod och paketstorlek.
2. Sortera kommunerna fallande efter paketstorlek.
3. Fördela med en deterministisk greedy/bin-packing-metod till den grupp som för tillfället har lägst summerad paketstorlek, med gruppnummer som stabil skiljeregel.
4. Kontrollera samtidigt att grupperna innehåller 10 eller 11 kommuner.
5. Spara resultatet som en versionshanterad gruppmanifestfil med källinventeringens SHA-256, algoritmversion, genereringstid, kommunkoder och beräknad bytesumma per grupp.
6. Ändra inte gruppindelningen tyst. En ny fördelning kräver ny manifestversion och konsekvenskontroll.

Om faktisk importtid senare visar sig avvika väsentligt från ZIP-storlek kan modellen uppdateras med uppmätt bearbetningstid och antal features, men endast genom en ny dokumenterad gruppversion.

## 4. Körflöde per grupp

För varje schemalagd grupp:

1. Läs gruppmanifestet och aktuell STAC-metadata.
2. Hämta senaste kompletta kommunpaket för varje kommun i gruppen.
3. Verifiera förväntad storlek, SHA-256, ZIP CRC, GeoPackage-integritet, sju lager, schema, CRS och explicita relationer.
4. Kör kompletterande geometri- och identitetskontroller enligt godkända valideringsregler.
5. Bygg ny kommunversion isolerat. Bevara samtliga källfeatures och proveniens; slå inte ihop originalgeometrier destruktivt.
6. Kontrollera att gruppens samtliga kommuner är kompletta. En enskild kommuns fel får inte skapa falska borttagningar.
7. Skapa en nationell release-kandidat som refererar till de nya godkända kommunversionerna för gruppen och senast godkända versioner för övriga kommuner.
8. Aktivera nationell release först när hela den förväntade kommunmängden är representerad och alla pekare/hashar är giltiga.
9. Gallra tidigare råpaket och temporära arbetskopior endast efter lyckad publicering och enligt separat godkänd retentionpolicy.

Om någon kommun i gruppen misslyckas ska dess senast godkända version förbli aktiv. Policyn för gruppens övriga kommuner måste vara explicit: de kan publiceras individuellt om hela nationella release-manifestet förblir komplett, eller hållas tillbaka tills gruppen är komplett. Rekommenderad initial policy är att hålla tillbaka hela gruppen för enklare revisionsspårbarhet.

## 5. Ersättning av PostGIS-data

Den nationella logiska modellen och release-manifestet ska behållas. Rotation innebär att aktuell kommunrepresentation ersätts, inte att den nationella datamodellen ersätts.

Produktionsdesignen måste välja en säker publiceringsmekanism, exempelvis kommunvisa partitioner eller separata versionsbundna tabeller med atomisk växling. Den befintliga lokala referensmodellen bevisar inte Azure/PostgreSQL-atomik.

En ny version kan behöva byggas innan den gamla kan tas bort. Därmed kan det uppstå en kort överlappning mellan gammal och ny data. Om sådan överlappning inte är tillåten måste Lantmäteriets villkor klargöra hur staging och atomisk ersättning får genomföras. Man får inte lösa detta genom att radera den fungerande versionen före validering och publicering.

## 6. Gallring omfattar mer än ZIP-filen

En framtida gallringsspecifikation måste inventera och styra:
- nedladdad ZIP och extraherad GeoPackage,
- stagingtabeller och tillfälliga objekt,
- föregående PostGIS-version och eventuella materialiserade vyer,
- blobversioner, soft delete och snapshots,
- databasbackup, point-in-time recovery, WAL och repliker,
- felsökningsfiler, körloggar och exportfiler.

Kontrollsummor, källreferenser, körstatus och begränsade revisionsmetadata kan ha ett separat bevarandebehov, men även dessa uppgifter måste bedömas utifrån villkor och dataskydd. Att radera en ZIP i en container betyder inte automatiskt att alla kopior har gallrats.

## 7. Felhantering och skydd

- Ofullständig eller felaktig hämtning får aldrig ersätta en godkänd kommunversion.
- Frånvaro av en feature i en ofullständig körning får aldrig tolkas som borttagning.
- Första baslinjen får inte skapa historiska larm.
- Aktiv nationell release ska alltid innehålla exakt en godkänd kommunversion per förväntad kommun.
- Fel i en ny release-kandidat ska lämna föregående nationella release aktiv.
- Schemat ska vara idempotent och kunna återuppta misslyckade körningar utan att skapa dubbla versioner.
- Maximal datålder ska övervakas. Om en kommun inte kan uppdateras ska systemet flagga föråldrad data i stället för att radera senast godkända data.

## 8. Dimensionering

Den verifierade nationella ZIP-summan är cirka 4,08 GB för 290 kommuner. En jämn kommunfördelning motsvarar i genomsnitt cirka 10–11 kommuner per kördag, men gruppstorlek i bytes måste balanseras med inventeringsdata. PostGIS-volym, indexstorlek, stagingbehov och faktisk importtid är ännu inte uppmätta nationellt.

En pilot ska mäta:
- ZIP- och GeoPackage-storlek per grupp,
- importtid och resursbelastning,
- PostGIS-tabell- och indexstorlek,
- stagingens maximala extra lagringsbehov,
- tid för validering, publicering och gallring,
- återställningsbeteende vid avbruten körning.

## 9. Rättighetsgrind före implementation

Före aktivering krävs dokumenterad bedömning av:
1. tillåten lagringstid för råpaket och extraherad PostGIS-data,
2. om temporär staging och kort överlappning vid ersättning är tillåten,
3. backup/PITR/WAL/replikretention och hur radering ska slå igenom där,
4. om bearbetade/normaliserade data får finnas kvar mellan uttag,
5. tillåtna kundvyer och användningsändamål,
6. personuppgiftsminimering, GDPR-roller och gallringsansvar.

Ingen Azure-write, databasimport, schemaläggning eller automatisk gallring aktiveras av detta designförslag.

## 10. Föreslaget nästa steg

1. Bygg ett versionshanterat, deterministiskt gruppmanifest från den auktoritativa 290-kommuninventeringen.
2. Simulera gruppbalansen på paketstorlek och, när tillgängligt, feature count.
3. Ta fram en rättighetsfrågelista om aktiv PostGIS-lagring, staging och backupretention.
4. Genomför en lokal/syntetisk test av gruppscheduler och fail-closed ersättning utan att skriva fastighetsdata till Azure eller PostGIS.
5. Först efter rättighetsbesked och mätresultat ta ställning till produktionsadapter och drift.

