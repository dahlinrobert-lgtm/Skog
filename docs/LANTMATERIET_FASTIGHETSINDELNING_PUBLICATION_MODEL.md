# Lantmäteriet – syntetisk modell för kommunvis publicering

**Status:** Lokal referensmodell med syntetiska tester; inte produktionsimport eller lagringsadapter.

## Syfte

Visa att en godkänd kommunversion kan publiceras utan att en ofullständig eller felaktig körning ersätter den senast aktiva versionen. Publiceringsenheten är en kommun. En kommun kan uppdateras utan att andra kommuners aktiva pekare ändras.

## Sekvens

1. Kontrollera befintlig aktiv pekare och dess manifestchecksumma. En korrupt/okänd aktiv version stoppar publiceringen.
2. Kräv valideringsstatus complete, fyrsiffrig kommunkod, säkra versions-/körnings-ID:n och giltig SHA-256.
3. Skriv ett oföränderligt versionsmanifest till en temporär katalog under samma filsystem.
4. Flytta katalogen till sin slutliga versionssökväg med atomisk katalogrename. Samma versions-ID får bara återanvändas med identiskt manifest.
5. Skriv en temporär aktiv pekare, flush/fsync och ersätt active.json med os.replace. Detta är publiceringens commit-gräns och sista fallerbara operation.

Om validering eller skrivning av aktiv pekare misslyckas ligger föregående active.json kvar. En komplett men ej aktiverad version kan bli kvar som orphan för separat diagnostik; den får inte automatiskt rensas av denna modell.

## Avgränsningar

- Modellen lagrar endast syntetiska metadata/manifest, aldrig ZIP, GeoPackage eller fastighetsdata.
- Den använder lokalt filsystem och förutsätter en enda skrivare per kommun. Den bevisar inte atomiska garantier för Azure Blob, Supabase, distribuerade samtidiga skrivare eller nätverksfilsystem.
- Den implementerar inte gallring, historisk retention, kundvisning, attribution eller rättighetsbedömning.
- Den hanterar inte geometri, registerenhetsmatchning eller import av källfeatures.
- Atomisk pekarväxling är inte samma sak som en transaktion över flera kommuner. Varje kommun publiceras separat.

## Regressionstester

Syntetiska tester täcker första publicering, avvisad partial validering, fel vid atomisk pekarväxling, idempotent retry, konflikt vid återanvänt versions-ID, oberoende kommunpekare samt ogiltiga identiteter/checksummor.

Kör lokalt med följande kommando:

    python -m unittest tests.test_lantmateriet_municipal_publication -v
