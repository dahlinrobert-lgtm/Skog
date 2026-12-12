# Fastighetscentrerad MVP – prioriteringsbeslut 2026-12-12

Projektägaren har godkänt att prioritera fastighetssökning, geografisk analys och bevakning framför fortsatt avancerad automatiserad provisionering.

## Produktmål
Användaren söker en egen eller annan fastighet, identifierar samtliga tillhörande fastighetsområden och får relevanta geodatarelationer. Samma analyskontrakt används för aktiv sökning och sparad bevakning, inklusive angränsande fastigheter och separat avståndsbaserad närhet. Ingen ägaruppgift krävs för MVP; åtkomst och kundvisning följer respektive källas rättigheter. Geometrisk relation är inte juridisk fastighetsbestämning.

## Befintlig grund och luckor
Följ CADASTRE_PROPERTY_GEOMETRY_SEARCH_RULES.md och befintliga specialfallsregler. Luleå/Boden-piloten omfattade 53 324 fastighetsområdesfeatures och 1 631 händelser; den verifierar inte komplett identitetssökning eller kundflöde. Nationell serving-benchmark är blockerad av åtta ogiltiga geometrier i den tidigare snapshoten och ej verifierad CRS/metrik. Ingen partitionering vald. Kundrättigheter och kundsvarsprofil är separata grindar. Regional monitor förblir stoppad på grund av nätverksfelet.

## Prioriterad arbetsordning
1. Inventera faktisk kod, API, UI, tester och datakontrakt för fastighetsuppslag, geometrier, relationer och bevakningar; skilj dokumenterad design från körbar implementation.
2. Bygg isolerat end-to-end-test med syntetiska fastigheter och planerade/utförda avverkningsobjekt, utan nya molnresurser. Testa flerdelad fastighet, identitetsambigüitet, positiv area, gränskontakt, närhet, partiell källa och rättighetsblockering. Återanvänd befintlig kod där verifierat lämpligt.
3. Utvidga samma analyskontrakt till grannfastigheter och sparade bevakningar. Gränskontakt och avstånd hålls separata; definition av hörnkontakt granskas före produktbeslut.
4. Testa förändringsaviseringar med komplett baslinje utan historiska larm, nya händelser, deduplicering, partiell körning utan falska borttagningar och isolerade kundkonton.
5. Verifiera privata pilotdata och serving-kvalitet samt rättigheter före kundvisning; utvidga lager stegvis. Behåll tidigare Azure Functions/curated serving- och Supabase-identitetsarkitektur som dokumenterad målbild, utan nytt deploymentbeslut.

## Säkerhetsgräns
WebAuthn-spåret pausas efter Control PR #92. F-03 (3/8), F-04, F-05 och F-06 kvarstår öppna; ingen privilegierad automatiserad provisionering tillåts. Kundautentisering, RLS, minsta läsbehörighet, rättigheter och dataskydd prioriteras fortsatt. Befintliga källpiloter och arkivgrindar ändras inte. Ingen ny molnresurs, behörighet, licens eller kundpublicering godkänns här.

Nästa konkreta steg: kodbaserad inventering och gapmatris före val av första E2E-testets integrationspunkter. Detta dokument är ett prioriteringsbeslut, inte bevis för implementerad funktion.
