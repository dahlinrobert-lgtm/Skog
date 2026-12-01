# Ortnamn – prototypkontrakt för privat sökindex

**Status:** Designunderlag, ej driftsatt  
**Datum:** 2026-11-30  
**Miljö:** Supabase `skogskoll-test`  
**Syfte:** Avgränsad teknisk prototyp för att lagra och söka i Lantmäteriets Ortnamn-index utan att anropa Lantmäteriet vid varje kundsökning.

## 1. Mål och avgränsning

- Hämta Lantmäteriets Ortnamn Nedladdning, vektor vid separat källuppdatering.
- Bygg befintligt kommunpartitionerat gzip-index med `scripts/build_ortnamn_search_index.py`.
- Lagra en versionssatt bearbetad kopia i privat Supabase Storage.
- Låt en autentiserad Edge Function utföra sökningen.
- Återanvänd domänreglerna i `skogskoll/src/ortnamn-search.mjs`.
- Prototypen ska endast använda Luleåpartitionen (kommunkod `2580`) och manifestet. Ingen full nationell uppladdning, kund-UI-anslutning eller GitHub Pages-publicering ingår.

## 2. Föreslagen Storage-struktur

Bucket: `reference-data`, `public=false`.

Buildern använder `manifest.json` och `places/<kommunkod>.json.gz`. Testartefakten `20261130-lulea-test` har återskapats från den verifierade Luleå-CSV-exporten (6 239 rader) och transformerats från EPSG:3006 till EPSG:4326 med pyproj. Den är en separat testbuild, inte den fullständiga builder-körningens ursprungliga output. Paths:

```text
reference-data/
  ortnamn/
    <index-version>/
      manifest.json
      places/
        2580.json.gz
```

Varje version ska vara append-only: en ny käll-/indexversion får en ny katalog. Skriv inte över tidigare versioner och radera inte historik automatiskt. Manifestet ska innehålla källprodukt, källversion/hämtningstid, builder-version, schema-/identitetsversion, antal kommuner/poster, filstorlek och SHA-256 per partition samt attribution.

Original-GeoPackage bevaras separat och oförändrad. Storage-indexet är en bearbetad sökprodukt, inte originalarkivet.

## 3. Edge Function-kontrakt

Föreslaget namn: `search-ortnamn`.

**Metod:** POST  
**Auth:** Supabase user JWT krävs; `verify_jwt=true`. Handlern ska verifiera användaren innan privilegierad Storage-läsning. Service-role, om den behövs för privat objektläsning, får endast finnas som Edge Function-secret och aldrig i webbläsaren.

Begäran:

```json
{
  "query": "lule",
  "municipalityCode": "2580",
  "limit": 12
}
```

- `query`: trimmas och valideras; minst två normaliserade tecken.
- `municipalityCode`: valfritt, exakt fyra siffror.
- `limit`: heltal, serverhårt max 12.
- Okända fält ignoreras eller avvisas konsekvent; välj ett beteende och testa det.

Svar (skiss):

```json
{
  "status": "choose_place",
  "results": [
    {
      "name": "Luleå",
      "municipalityCode": "2580",
      "municipalityName": "Luleå",
      "detailType": "<source value>",
      "longitude": 22.1547,
      "latitude": 65.5848,
      "coordinateSemantics": "cartographic_label_position"
    }
  ],
  "municipalities": [
    {"code": "2580", "name": "Luleå"}
  ],
  "attribution": "Källa: Ortnamn Nedladdning, vektor, ©Lantmäteriet. Bearbetad information. CC BY 4.0."
}
```

Detta är ett kontraktsexempel, inte verifierade koordinater eller ett faktiskt API-svar. Implementationen ska returnera endast fält som finns i källindexet och ska inte hitta på `detailType` eller koordinater.

Statusvärden från domänlogiken: `idle`, `no_results`, `choose_municipality`, `choose_place`, `ready`. Tvetydiga träffar får aldrig auto-väljas.

## 4. Global sökning – uttrycklig prestandagrind

Kommunfiltrerat sök ska läsa en enda partition. Global sökning kan inte utan mätning implementeras genom att läsa alla 290 gzip-filer vid varje tangenttryckning.

Prototypen ska jämföra:
1. Full partitionsgenomsökning (endast benchmark, inte automatiskt produktionsval).
2. Kompakt prefix-/namnindex eller annan cachebar global uppslagstabell.
3. Cache av partitionsdata i Edge Function-runtime, med dokumenterade begränsningar för kallstart och instanslivslängd.

Mät p50/p95-latens, antal Storage-läsningar, komprimerade/okompresserade bytes, cache-hit och fel. Ange testmiljö och antal repetitioner. Välj strategi först när data finns.

## 5. Säkerhets- och integritetstester

- Bucket är privat; inga publika URL:er eller publika objekt.
- Anonym begäran till Edge Function nekas.
- Ogiltig/utgången JWT nekas.
- Inloggad användare kan söka via Edge Function.
- Webbläsarkoden innehåller ingen service-role/secret key.
- Söktext, kommunkod och limit valideras server-side.
- Resultat begränsas till max 12.
- CORS tillåter endast relevanta app-origin när detta konfigureras; CORS ersätter inte autentisering.
- Fel i Storage, korrupt gzip, felaktig manifesthash och saknad partition ger kontrollerat fel; de får inte ge ett skenbart tomt sökresultat.
- Manifestets SHA-256 verifieras mot uppladdad Luleåpartition.
- Attribution följer varje svar.

## 6. Funktionella regressionstester

- Accentokänslig normalisering och svenska tecken.
- Minst två tecken krävs.
- Exakt träff prioriteras före prefix och delsträng.
- Kommunfilter returnerar endast rätt fyrsiffriga kommunkod.
- Samma namn i flera kommuner ger `choose_municipality`.
- Flera poster inom samma kommun ger `choose_place`.
- Inga träffar ger `no_results`.
- Resultatgränsen kan inte kringgås med klientvärde.
- Koordinater märks som kartografisk etikettplacering och auto-val sker endast vid entydig träff enligt befintlig domänlogik.

### Framställd Luleå-testartefakt (2026-11-30)

- Källa: OneDrive `ortnamn-lulea-2580.csv`, 2 602 674 byte, 6 239 rader; tillhörande rapport anger 6 239 exporterade features från GeoPackage med SHA-256 `3a3d26bc3ec95142f47208cc6afaff45a70e5ee04417f770d058777a5465a92d`.
- Skapad partition: `places/2580.json.gz`, 89 091 byte, SHA-256 `77f9b5c5d0369a9919422fd0ab3fe373ff48d16fd4e866833a88675873a45785`.
- Manifest: `manifest.json`, anger en kommun och 6 239 poster. Testversion `20261130-lulea-test`.
- Paket: `ortnamn-lulea-test-upload.zip`, 90 234 byte, SHA-256 `7e9d556175cb5db7ca1afa1a67a09a417adc8529e4a2013c998d5cc971229379`.
- Gzip round-trip, JSON-parsning, postantal, koordinatintervall och partitionens SHA-256 verifierades lokalt. Detta är inte en full ny körning av originalbuildern från GeoPackage; det är en avgränsad återuppbyggnad från den kontrollerade kommunexporten.
- Uppladdning verifierad i Supabase Storage genom `storage.objects`: `ortnamn/20261130-lulea-test/places/2580.json.gz` (89 091 byte, `application/x-gzip`) och `ortnamn/manifest.json` (1 431 byte, `application/json`). Bucket `reference-data` är privat (`public=false`).
- Supabase innehåller även `ortnamn/20261130-lulea-test/places/.emptyFolderPlaceholder` (0 byte), skapat av Dashboard när mappen skapades; det är inte en indexpost och ska ignoreras.
- **Avvikelse före funktionsimplementation:** manifestet ligger på `ortnamn/manifest.json`, inte i versionskatalogen `ortnamn/20261130-lulea-test/manifest.json` som kontraktet anger. Flytta manifestet i Dashboard till versionskatalogen utan att skriva över partitionen. Läs därefter tillbaka manifestet och verifiera att dess versions-/path-/SHA-256-fält pekar på `places/2580.json.gz`. Storage-metadata visar objektens existens och storlek men verifierar inte innehållets SHA-256.
- Inga Edge Functions finns ännu. Ingen kundintegration är aktiverad.

## 7. Genomförandeordning

1. Kontrollera faktisk lokal builder-output och manifestformat.
2. Granska Storage bucket-/policy-SQL innan någon liveändring.
3. Skapa privat bucket i testprojektet.
4. **Delvis klart:** Luleåpartitionen och manifestet är uppladdade; flytta manifestet till den versionssatta katalogen.
5. Läs tillbaka båda objekten server-side och verifiera gzip, postantal, manifestkoppling och SHA-256.
6. Skapa Edge Function med JWT-krav och server-side Storage-läsning först efter verifierad manifest-/objektkoppling.
7. Kör säkerhets-, funktionella och prestandatester.
8. Dokumentera mätresultat och beslut innan full nationell uppladdning.

## 8. Kända begränsningar och separata risker

- Supabase-liveinventeringen 2026-11-30 visade inga buckets, Edge Functions eller registrerade migrationer. Den 2026-11-30 skapades därefter testbucketen `reference-data` som privat bucket via migration `create_private_reference_data_bucket` (version `20261130223123`).
- Security Advisor rapporterade RLS avstängt på `public.spatial_ref_sys` och varningar om publikt exekverbara SECURITY DEFINER-funktioner. Ortnamn-prototypen får inte tyst ändra dessa befintliga objekt; separat granskning krävs.
- Liveprojektets fullständiga Dashboard-konfiguration, lagringskvoter och faktiska funktionsgränser är ännu inte verifierade.
- Rättighetsbedömningen avser exakt Ortnamn Nedladdning, vektor och CC BY 4.0. Den ska inte generaliseras till andra Lantmäteriet-produkter.
- Källans koordinater representerar kartografisk textplacering, inte garanterat ortscentrum eller ortsgräns.

- Bucketverifiering efter skapande: `reference-data` finns med `public=false`, tillåtna MIME-typer `application/json`, `application/gzip`, `application/x-gzip`; ingen filstorleksgräns satt. `storage.objects` har inga policies, så ingen direkt klientåtkomst har beviljats. Partition och manifest har laddats upp, men manifestet ligger ännu på fel nivå i sökvägsträdet. Ingen Edge Function har skapats.

## 9. Definition of Done

Prototypen är klar först när privat åtkomst, JWT-verifiering, Luleåpartitionens checksumma, sökfunktionens regressionstester, dubbletthantering, felhantering och prestandamätning är dokumenterade med reproducerbara resultat. Skapad bucket/funktion i testmiljön får inte beskrivas som kundproduktion.


## 2026-12-01 – Readback verifierad och Edge Function-kod i separat PR

### Lagringsverifiering
- Manifestet flyttades till `ortnamn/20261130-lulea-test/manifest.json`. Liveinventering av `storage.objects` bekräftade den versionssatta sökvägen och att den gamla felaktiga `ortnamn/manifest.json`-posten inte längre finns.
- Användaren laddade upp manifest och gzip-partition för oberoende innehållsverifiering. Manifestet anger `indexVersion=20261130-lulea-test`, kommunkod `2580`, 6 239 poster, fil `places/2580.json.gz`, 89 091 komprimerade byte och SHA-256 `77f9b5c5d0369a9919422fd0ab3fe373ff48d16fd4e866833a88675873a45785`. Samtliga värden matchade uppladdad partition.
- Gzip-dekomprimering och JSON-parsning passerade. Alla 6 239 poster hade förväntat schema, kommunkod/kommunnamn och giltiga WGS84-koordinater; inga exakta dubblettposter hittades. Attributionen fanns i manifestet.

### Kodförslag i branch
- Branch: `feat/ortnamn-search-edge-function`.
- Gemensam domänlogik ligger i `supabase/functions/_shared/ortnamn-search.mjs`; `skogskoll/src/ortnamn-search.mjs` återexporterar samma funktioner så Node-tester och klientlogik inte får två oberoende implementationer.
- `supabase/functions/_shared/search-ortnamn-handler.mjs` implementerar POST, JWT-verifiering via Auth `/user` före privilegierad Storage-läsning, strikt requestvalidering, Luleå-scope, manifest-/hash-/gzip-/antal-/kommunkontroller, max 12 resultat, attribution och 503 vid indexfel.
- `supabase/functions/search-ortnamn/index.ts` är Deno-entrypoint. `supabase/config.toml` anger explicit `verify_jwt = true`. CORS tillåter endast origins i serverhemligheten/miljövariabeln `ORTNAMN_ALLOWED_ORIGINS`; CORS är inte autentisering.
- Node-regressionstester finns i `skogskoll/tests/ortnamn-search-edge.test.mjs` för auth-grind, Storage-läsordning, lyckad sökning, scopevalidering, felaktig hash och requestvalidering.

**Statusgräns:** Koden är ännu inte driftsatt och testerna behöver köras i CI. Inga secrets har satts. Kund-UI är fortsatt frånkopplat. Före deployment ska Deno-import, deploy-paketets delade moduler, Edge Function secrets och tillåtna app-origins granskas. Testa anonym/ogiltig JWT, giltig JWT, hashfel, saknad partition och Storage-avbrott. Behåll bucket privat.


## 2026-12-01 – Edge Function PR #859 mergad

PR [#859](https://github.com/dahlinrobert-lgtm/Skog/pull/859) är mergad i `main` (merge commit `3932e4b91cbf5cce2ef44339596fcb59ea204468`). Efter korrigering av testimporten passerade GitHub Actions source probe #348 och customer UI tests #696 på PR-head.

Koden omfattar gemensam domänlogik, `search-ortnamn` Edge Function, `verify_jwt=true`, användarverifiering före privat Storage-läsning, manifest-/SHA-256-/gzip-/JSON-kontroller, Luleå-scope, max 12 resultat, attribution och felstatus 503 när indexet inte kan användas.

**Deploymentstatus:** Funktionen är inte deployad. PR-merge ändrar inte Supabase-miljön. Inga nya secrets har satts och kund-UI är fortsatt frånkopplat. Före deployment krävs Deno-/paketeringsgranskning, aktuell inventering av Supabase Edge Functions, explicit origin-allowlist och säkerhetsprov med anonym/ogiltig/giltig JWT samt saknad/korrupt partition och Storage-avbrott. Mät även p50/p95, Storage-läsningar och cachebeteende innan globalt index övervägs.
