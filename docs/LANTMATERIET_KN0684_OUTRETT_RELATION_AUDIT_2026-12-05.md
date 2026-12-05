# Lantmäteriet 2026.12 – KN0684 outrett-relation audit

Datum: 2026-12-05

## Underlag

- 50 kommunpaket i `data/lantmateriet/lantmateriet_50_package_stratified_sample_v1.csv`.
- ZIP-filer hämtade från OneDrive `Skogskoll/lantmateriet/validation-sample`.
- Schema v1 och validator från GitHub `main` före ändringen.

## Resultat före validatorändring

- ZIP-integritet: 50/50 storlek och SHA-256 matchade manifestet; ZIP CRC 50/50 OK; ett GeoPackage per ZIP.
- Strukturell QA: 49/50 `complete`; KN0684 stoppades.
- KN0684: 464 rader i `outrettomradesinformation`, samtliga 464 länkade; 0 orphan-rader. Det fanns 465 polygoner med null `registerenhetsreferens`, varav 464 var länkade och en var olänkad.
- Den olänkade polygonen: `fid=65005554`, `objekttyp=fiskesamfällighet`, `kommunkod=NULL`, `registerenhetsreferens=NULL`, `objektidentitet=1b7aa54f-508f-2a0c-dbff-04db42cfe31f`.

## Kontroll över samtliga 50 paket

En read-only SQL-kontroll av alla paket grupperade null-referenspolygoner efter `objekttyp` och kontrollerade relation till `outrettomradesinformation`. I alla 50 paket var samtliga förekomster av `outrett fastighetsområde` och `outrett samfällighetsområde` länkade. Endast KN0684 hade en ytterligare null-referenspolygon av typen `fiskesamfällighet`, utan outrett-relation.

## Bedömning

Produktsemantiken som dokumenterats i projektet beskriver `fiskesamfällighet` som samfällt fiske. Det är inte en av de två objekttyper som representerar outredda områden. Validatorns tidigare regel – att varje polygon med null `registerenhetsreferens` måste ha outrett-relation – var därför för generell.

Föreslagen och implementerad kodregel i PR-branchen: relation krävs för `outrett fastighetsområde` och `outrett samfällighetsområde`; orphan-rader stoppas fortsatt; en-till-en-kontrollen jämför outrett-attributrader med antalet outrett-polygoner. Null-referenspolygoner av andra typer redovisas separat och blir inte automatiskt outrett-fel.

## Ändringar och verifieringsstatus

- Kod och syntetiska tester uppdaterade på branch `fix/lantmateriet-outrett-relation-object-types`.
- CI och omkörning av samtliga 50 paket återstår; ändringen ska inte betraktas som godkänd förrän dessa passerat.
- Ingen originaldata, geometri, ZIP-fil eller GeoPackage har ändrats. Ingen import, deduplicering, Azure-write eller kundpublicering har utförts.
