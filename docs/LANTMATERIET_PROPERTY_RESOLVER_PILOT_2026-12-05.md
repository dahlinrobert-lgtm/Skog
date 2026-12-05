# Lantmäteriet 2026.12 – read-only fastighetsresolverpilot

**Status:** teknisk pilot, inte produktions-API eller kundfunktion.  
**Källa:** kommunvisa Fastighetsindelning Nedladdning 2026.12 GeoPackage.  
**Rättighetsgrind:** LM2026/171968 och kommersiell kundvisning/vidareförädling är fortsatt separat prövning.

## Modell

- Kandidatgenerering sker med exakt matchning på kommunkod, trakt, block och enhet. Enhet måste ha heltalstyp och ingen textnormalisering görs.
- Områdesnummer ingår inte i kandidatnyckeln. Det hålls som ett separat källattribut eftersom en registerenhet kan ha flera områdesrepresentationer och suffix i etikett inte generellt motsvarar områdesnummer.
- Registerenhetsreferens används därefter för att hämta samtliga polygon-, punkt- och linjefeatures med samma referens i respektive paket.
- Objektidentitet, etikett, objekttyp, områdesnummer, samjelittera, FID, lager, paketkod och arkivets SHA-256 bevaras. Inga features slås samman eller dedupliceras.
- Flera referenser ger status ambiguous. En användare kan ange --select-reference för ett uttryckligt val; samtliga alternativ finns kvar i resultatet. Flera komponent-signaturer för samma referens fortsätter ge ambiguous.
- Matchande features utan registerreferens returneras separat som unresolved_matching_features; ingen referens konstrueras. Outrett-objekt som saknar kompletta basfält kan inte lösas via denna nyckel.
- Batchen gör först en komplett integritetskontroll av samtliga begärda ZIP-filer: manifeststatus, storlek, SHA-256, ZIP CRC och exakt ett GeoPackage. Om ett paket saknas eller är ofullständigt returneras inget partiellt resolverresultat.

## Verifiering mot 17 kommunpaket

De 17 paketen från attributsemantikrapporten hämtades read-only från OneDrive Skogskoll/lantmateriet/validation-sample och kontrollerades på nytt mot download_manifest.csv.

- Urval: 0114, 0187, 0461, 0480, 0488, 0584, 0586, 1284, 1421, 1472, 1473, 1480, 2029, 2080, 2082, 2326 och 2380.
- 17/17 ZIP-filer matchade manifestets ActualBytes och SHA-256.
- 17/17 ZIP-arkiv klarade CRC-kontroll och innehöll exakt ett GeoPackage.
- Exempel 0114 / SKÄLBY / 1 / 430: ett registerreferens-kandidatresultat, status resolved, en källrepresentation.
- Exempel 0114 / ANTUNA / 2 / 1: ett registerreferens-kandidatresultat, status resolved, två separata källrepresentationer. Båda behålls; de slås inte ihop.
- Exemplen är faktiska uppslag mot hela 17-paketsurvalet, inte en nationell unikhetsgaranti.

## Tester

Sex syntetiska tester täcker representationer/proveniens, flera referenser och explicit val, flera komponent-signaturer, saknad referens, ingen träff/strikt typning samt manifestverifierad batch och fail-closed vid saknat paket.

Lokal testkörning: python -m unittest tests.test_resolve_lantmateriet_property -v – 6/6 passerade. Samma resolverkod kördes mot de 17 verifierade paketen för de två faktiska exemplen ovan.

## Avgränsning

Read-only: ingen geometri läses, ingen källa ändras, ingen import, Azure-skrivning, gallring, kundpublicering eller grannrelationsberäkning utförs. Detta är en kandidat-/representationsresolver, inte en officiell beteckningsparser, juridisk identitetsbedömning eller produktionsaktivering.
