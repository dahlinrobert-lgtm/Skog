# Nationellt avverkningsarkiv – serving-datasetkontrakt v1 (förslag)

**Status:** Designförslag, inte publicerat dataset eller godkänd kunddatamodell.  
**Underlag:** GitHub `main` efter PR #1290, källsnapshot `20261202T180727Z`, Skogsstyrelsens produktbeskrivning daterad 2025-03-26 och ArcGIS-lagermetadata.  
**Syfte:** Definiera minsta interna datamängd för privat server-side spatial matchning utan att ändra eller ersätta råarkivet.

## 1. Bindande principer

1. `data/national/` och den verifierade Azure-analyskopian är käll-/analysunderlag och förblir oförändrade.
2. Serving är ett separat, återskapningsbart derivat. Det får aldrig vara enda bevarade kopian.
3. En release är läsbar först när samtliga filer, antal, schema och SHA-256 är verifierade. Partial/failed release får aldrig bli aktiv.
4. Okända källfält ignoreras och loggas som schemaavvikelse; de får inte automatiskt läggas till i serving.
5. Intern matchningsallowlist och kundsvarsallowlist är två skilda policyer. Att ett fält finns i serving betyder inte att det får visas för kund.
6. Ingen kundvisning, larmgenerering eller historisk frånvarotolkning ingår i denna kontraktsversion.

## 2. Källans fältinventering och canonical allowlist

Skogsstyrelsens produktbeskrivning listar följande källfält: `OBJECTID`, `Shape`, `Beteckn`, `Arendear`, `Lannr`, `Kommunnr`, `Avverktyp`, `Skogstyp`, `Inkomdatum`, `Anmaldha`, `Natforha`, `Skogsodlha`, `Avvsasong`, `Lan`, `Kommun`, `Arendestatus`, `Avvha`, `Andamal` och `AvverkningsanmalanKlass`. ArcGIS REST-lagermetadata använder i vissa fall annan versalisering, exempelvis `ArendeAr`, `AnmaldHa`, `NatforHa`, `SkogsodlHa`, `AvvSasong`, `ArendeStatus` och `AvvHa`. Se [produktbeskrivningens fälttabell](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/yttre-granser-for-avverkningsanmalda-omraden---produktbeskrivning.pdf) och [officiell ArcGIS-lagermetadata](https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer/0).

Följande canonical fält är den föreslagna interna allowlisten. Källnyckel måste mappas explicit efter en read-only fältinventering av den faktiska återställda analyskopian. Mappning får inte göras genom fuzzy matchning.

| Canonical fält | Typ | Källfält / alias att verifiera | Användning och exponering |
|---|---|---|---|
| `source_object_id` | string | `OBJECTID` | Intern stabil källnyckel; aldrig i kundsvar |
| `case_reference` | string | `Beteckn` | Känslig/indirekt identifierare; intern deduplicering/proveniens; aldrig i kundsvar |
| `registration_year` | integer/null | `Arendear` / `ArendeAr` | Intern matchning; kundvisning ej beslutad |
| `county_code` | string/null | `Lannr` | Intern geografisk partitionering |
| `county_name` | string/null | `Lan` | Intern geografisk partitionering; kundvisning ej beslutad |
| `municipality_code` | string/null | `Kommunnr` | Intern geografisk partitionering; kundvisning ej beslutad |
| `municipality_name` | string/null | `Kommun` | Intern geografisk partitionering; kundvisning ej beslutad |
| `notification_type` | string/null | `Avverktyp` | Klassificering; kundvisning ej beslutad |
| `purpose` | string/null | `Andamal` | Klassificering; kundvisning ej beslutad |
| `forest_type` | string/null | `Skogstyp` | Klassificering; kundvisning ej beslutad |
| `received_at` | source date/null | `Inkomdatum` | Källans ärendedatum; skiljs från snapshotens observationstid |
| `declared_area_ha` | number/null | `Anmaldha` / `AnmaldHa` | Intern beräkning; kundvisning ej beslutad |
| `natural_regeneration_area_ha` | number/null | `Natforha` / `NatforHa` | Intern beräkning; kundvisning ej beslutad |
| `planting_area_ha` | number/null | `Skogsodlha` / `SkogsodlHa` | Intern beräkning; kundvisning ej beslutad |
| `harvest_season` | string/null | `Avvsasong` / `AvvSasong` | Intern klassificering; kundvisning ej beslutad |
| `case_status` | string/null | `Arendestatus` / `ArendeStatus` | Intern klassificering; kundvisning ej beslutad |
| `harvested_area_ha` | number/null | `Avvha` / `AvvHa` | Intern beräkning; kundvisning ej beslutad |
| `notification_class` | string/null | `AvverkningsanmalanKlass` | Intern klassificering; kundvisning ej beslutad |
| `geometry` | GeoJSON geometry | `geometry` / `Shape` | Exakt polygon behålls endast privat för server-side matchning; får inte returneras i kundsvar i v1 |

### 2.1 Obligatorisk källinventering före transform

Benchmark-/transformsteget ska läsa samtliga 133 809 features och rapportera:
- samtliga faktiskt förekommande property-nycklar, typfördelning och nullandel;
- geometri-typer, tomma/geometriskt ogiltiga objekt och koordinat-bounds;
- antal saknade/duplicerade `OBJECTID` och `Beteckn`;
- vilka av allowlistens fält som saknas eller har oväntad typ;
- eventuella extra källfält, utan att kopiera deras värden till rapporten.

Release ska stoppas om obligatoriska nycklar saknas, om mappningen är tvetydig, om källantal/hash inte matchar restore-manifestet eller om geometri saknas. Inga saknade attribut får fyllas med gissade värden.

## 3. Intern serving-modell kontra kundsvar

### 3.1 Intern serving-modell

Intern serving får innehålla canonical allowlist ovan, men:
- `source_object_id` och `case_reference` är endast interna join-/auditnycklar;
- `geometry` är endast för server-side spatial matchning;
- `source_snapshot_id`, `source_captured_at_utc` och `serving_release_id` läggs till som proveniensmetadata;
- spatiala partitioneringsnycklar är interna och får inte exponeras.

### 3.2 Kundsvarsprofil

**V1 kundsvarsprofil är spärrad / ej godkänd.** Inget källfält är i nuläget godkänt för kundvisning genom detta dokument. Efter separat dataskydds- och produktbeslut kan en minimerad profil övervägas med grov klassificering och datumsemantik, men:
- ingen `OBJECTID`, `Beteckn` eller annan intern identifierare;
- ingen exakt polygon, centroid, koordinat eller länkbar geometrirepresentation;
- ingen rå feature, fullständig källrad eller källspecifik teknisk metadata;
- areal, kommun, skogstyp och datum ska bedömas var för sig för indirekt identifiering och ändamålsbegränsning.

Geometri kan i sig vara identifierande även när namn/personnummer saknas. CC0-licensbedömningen ersätter inte dataskydds- eller publiceringsbedömningen.

## 4. Versionsmanifest

Varje serving-release ska ha ett separat manifest, exempelvis `serving-manifest.json`, med formatet `skogskoll-harvest-serving-manifest/v1`.

Obligatoriska fält:

```json
{
  "manifest_format": "skogskoll-harvest-serving-manifest/v1",
  "release_id": "20261202T180727Z-v1",
  "release_status": "complete",
  "created_at_utc": "RFC3339 timestamp",
  "source": {
    "source_id": "skogsstyrelsen.harvest_notifications",
    "product_id": "skogsstyrelsen.avverkningsanmalan",
    "snapshot_id": "20261202T180727Z",
    "captured_at_utc": "2026-12-02T18:07:27.261546Z",
    "record_count": 133809,
    "canonical_sha256": "9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325"
  },
  "schema": {
    "version": 1,
    "canonical_fields": ["source_object_id", "case_reference", "geometry"],
    "geometry_crs": "EPSG:3006",
    "geometry_encoding": "GeoJSON"
  },
  "partitioning": {
    "strategy": "pending-benchmark",
    "parameters": {},
    "index_file": "spatial-index.json"
  },
  "integrity": {
    "feature_count": 133809,
    "unique_source_object_id_count": 133809,
    "files": [
      {
        "path": "partitions/...",
        "bytes": 0,
        "sha256": "lowercase-hex-sha256",
        "feature_count": 0
      }
    ]
  },
  "policy": {
    "internal_profile": "harvest-matching-v1",
    "customer_display": "disabled",
    "exact_geometry_customer_output": false,
    "source_identifier_customer_output": false
  }
}
```

Manifestexemplet visar kontraktets struktur; nollvärden och platshållare är inte publicerbara värden. Implementationen ska kontrollera schema, poster, hashformat, filstorlek, filantal, källproveniens och release-status. `release_status=complete` får endast skrivas sist efter fullständig verifiering. Aktiv release pekas om atomiskt; API får aldrig välja senaste katalognamn eller en partiell release genom lexikal sortering.

## 5. Spatial partitionering – benchmarkkandidater

Ingen strategi är ännu vald. Benchmarken ska jämföra samma kompletta featuremängd och samma syntetiska/avidentifierade bevakningsgeometrier:

1. Full scan av alla features (referens för korrekthet, inte förväntad produktionslösning).
2. Globalt spatialt R-tree/STRtree-index.
3. Regelbundet SWEREF99 TM-grid med cellstorlek 10 km, 25 km och 50 km. En feature refereras från alla celler som dess bbox täcker; geometri lagras en gång. Dubbletter dedupliceras på `source_object_id` före exakt geometritest.
4. Administrativ länspartitionering som kontrollkandidat, om samtliga features har giltig länskod.

För varje kandidat mäts:
- indexbyggtid, antal indexposter och antal feature-referenser efter partitioneringsdubbletter;
- antal kandidater före exakt geometritest och exakt matchantal;
- p50/p95 för querytid vid små, medelstora och stora bevakningsområden;
- toppminne, bytes på disk för en faktisk serialiserad pilot och antal Blob-läsningar som uppskattad runtime-kostnad;
- korrekthet mot full-scan-resultatet (identiska match-ID-mängder, inte bara samma antal).

Benchmarken ska använda EPSG:3006 meter och syntetiska querygeometrier från datasetets geografiska utbredning. Inga riktiga kunders bevakningsområden ska läsas eller kopieras. Alla körningar ska vara read-only mot analyskopian; mellanresultat skrivs endast till runnerns temporära katalog och rapporten ska inte innehålla råa geometrier eller ärendereferenser.

### Beslutsregel

Välj inte gridstorlek eller format förrän:
- samtliga queryfall ger exakt samma matchmängd som full scan;
- index-/partitioneringskostnad och storlek är rimliga;
- p95 och minne passar vald Functions-plan eller motiverar Container Apps;
- ingen partition ger falska negativa resultat vid cellgränser eller geometrier som korsar flera celler.

## 6. Release- och driftgränser

- Transformen läser endast en komplett, hashverifierad analysrelease.
- Transformen skriver till temporär arbetskatalog, inte `data/national/` eller rå Azure-container.
- Serving-filer laddas inte upp till Azure i benchmarksteget.
- Ingen Azure Function, Managed Identity, RBAC-roll, container, Supabase-migration eller secret skapas i detta steg.
- Ingen kundvisning, kundhistorik, export eller avisering aktiveras.
- Råarkivets full-/deltakedja och originaldata lämnas orörda.

## 7. Öppna beslut

| Beslut | Status |
|---|---|
| Canonical intern fältlista | Föreslagen ovan; måste stämmas av mot faktisk snapshot census |
| Faktisk property-key-mappning | Öppen tills read-only census körts |
| Kundsvarsallowlist | Spärrad i väntan på dataskyddsbedömning |
| Exakt geometri i kundsvar | Inte tillåten i v1 |
| Partitioneringsstrategi och cellstorlek | Öppen tills benchmark |
| Filformat/komprimering | Öppen tills benchmark av faktisk läs-/skrivkostnad |
| Serving-container och Azure runtime | Inte skapade |

**Nästa konkreta steg:** lägg till en manuell, read-only benchmark workflow som återställer snapshot `20261202T180727Z` till `RUNNER_TEMP`, kör property-/geometry-census och jämför full-scan, STRtree och 10/25/50 km grid. Spara endast aggregerad rapport som kortlivad artifact. Först efter att rapporten verifierats kan fältmappning och partitioneringsval låsas.

## 8. Källor

- Skogsstyrelsen, [Yttre gränser för avverkningsanmälda områden – produktbeskrivning](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/yttre-granser-for-avverkningsanmalda-omraden---produktbeskrivning.pdf), 2025-03-26, särskilt s. 2–3.
- Skogsstyrelsen, [ArcGIS REST layer 0 metadata](https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer/0).
- Repo: `scripts/restore_national_archive.py`, `scripts/monitor_national.py`, `data/national/latest-manifest.json`.
