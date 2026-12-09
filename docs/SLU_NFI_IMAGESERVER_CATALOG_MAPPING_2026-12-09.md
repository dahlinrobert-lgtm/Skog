# SLU NFI – ImageServer catalog mapping (2026-12-09)

**Status:** read-only metadata mapping complete for 18 geometric candidates. No raster pixels or change outputs retrieved.

## Method

For each of the 18 candidates, the requested comparison years were the reported Skogsstyrelsen Avvdatum year ±2 calendar years plus the SLU inventory year. These years were compared against the 22 catalogue records in the Skogsstyrelsen Satellitdata 2.0 ImageServer audit dated 2026-12-07.

The catalogue records span ImageYear 2004–2025. The source values ImageYear, OBJECTID, Name and Mission are retained in the local workbook. The OBJECTID sequence is 22–43, one annual record per year. Mission spelling is not normalized.

## Aggregate result

| Measure | Result |
|---|---:|
| Geometric candidates | 18 |
| Catalogue records | 22 |
| Requested candidate-year references | 106 |
| References with an ImageServer catalogue record | 91 |
| Candidates with full coverage of their requested years | 10 / 18 |
| Missing requested years | 1999–2003 and 2026–2028 |

The 106 count represents candidate-year references, not unique catalogue objects. A given annual mosaic may be referenced by multiple candidates.

## Interpretation limits

- A catalogue record establishes only that an annual mosaic object exists for that ImageYear.
- It does not identify the source acquisition scene, acquisition date, exact mosaic composition, cloud-free pixel coverage or whether the NFI plot is visible in the raster.
- ProductionDate is not verified as acquisition time.
- Preserve the raw Mission values, including source spelling differences such as SENTINEL2A and SENTINEL-2A.
- The annual mosaics are 10 m; this is contextual stand/landscape evidence, not reliable classification of a 7 m-radius NFI plot.
- No raster pixels, export images or Forandringsanalys outputs were requested. No archive, Azure object, customer view or reference label changed.
- Commercial/internal terms for raster analysis, derived outputs, storage and customer display remain unverified.

## Local review workbook

SLU_NFI_spatial_review_imageserver_catalog_mapping_2026-12-09.xlsx

- Size: 47,969 bytes
- SHA-256: 398a4f784e8a682a9f1f96b4e120dbdf550cf17322edcfc28cdd787d48e1805b
- Includes candidate-level year-window mapping, available ImageServer years, OBJECTID/Mission values, missing years, and the complete 22-record catalogue table.
- Not committed to the public repository because it also contains exact plot identifiers and coordinates.

## Next step

Ask Skogsstyrelsen's product owner/support to clarify ImageYear, Mission, OBJECTID and ProductionDate, and to confirm terms for internal raster analysis, derived results, storage and customer display. Consider a separate small method test only after written rights clarification and explicit approval.

## Uppföljning: katalogdatumens semantik (2026-12-09)

Det hämtade originalartifactet visar 22 `ProductionDate`-värden; 19 har samma kalenderår som `ImageYear`, medan tre ligger året därpå. Fältet är ett ArcGIS Date-fält med alias `Production Date`, men saknar definition i den tekniska PDF:en. Det får därför inte användas som acquisition date. Läs [den fullständiga granskningen](SENTINEL_IMAGESERVER_PRODUCTIONDATE_REVIEW_2026-12-09.md).

PDF:ens band 4 pekar vidare till `mosaic_index` i `.dim`-filens `Dataset_Sources/Source_Information`. En metadata-only mapping av detta är nästa steg innan någon pixelbaserad kontroll. Inga rasterpixlar eller förändringsresultat hämtades.
