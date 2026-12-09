# SLU NFI – spatial review of sample-plot matches

**Review date:** 2026-12-09  
**Status:** 56-row cohort and 18 geometric candidates independently reproduced on 2026-12-09  
**Branch:** `docs/slu-nfi-row-level-reproduction-20261209`

## Purpose and scope

This note records the reproduced spatial comparison between the SLU NFI sample plots and the Skogsstyrelsen completed-harvest polygons. It is an evidence-review note, not a verification that a harvest occurred on any particular sample plot.

The source-level polygon checkpoint was independently recovered from the short-lived GitHub Actions artifact produced by PR #1173. The checkpoint contains 1,631 completed-harvest polygon features and reports `checked_at=2026-12-08T22:57:54.070825Z`. The artifact was downloaded read-only. No original archive, `main` data, or Azure objects were changed.

The original SLU workbook was reattached and inspected. Its SHA-256 is `862d13f26b868e3b32504f0f714f369018e700e54b245fcd2e16c80640316294` (14,381,338 bytes); it contains 43,892 rows and 47 columns. The 56-plot cohort was reproduced using the recorded 10 km radius around 63.74646°N, 19.66455°E. The full row-level output contains exact plot identifiers and coordinates and is therefore retained only as a local review workbook, not committed to this public repository.

## Reproduced aggregate result

| Measure | Reproduced result |
|---|---:|
| Completed-harvest polygon geometries checked | 1,631 / 1,631 |
| SLU sample plots analysed | 56 |
| Centre-point intersections | 16 |
| Additional possible matches using the nominal 7 m plot radius | 2 |
| Total candidate hits requiring review | 18 |
| Centre-point matches with multiple polygon candidates | 0 |
| Centre-point hits at least 7 m inside polygon boundary | 12 |
| Centre-point hits within 7 m of polygon boundary | 4 |
| Sample plots outside the 7 m candidate buffer | 38 |
| Reported `Avvdatum` earlier than SLU inventory date | 7 of 16 centre hits |
| Reported `Avvdatum` later than SLU inventory date | 9 of 16 centre hits |

The two additional radius-only candidates were reproduced at 1.615 m and 4.326 m from their nearest polygon boundaries and remain particularly sensitive to positional uncertainty.

## Interpretation and limitations

### Position uncertainty

According to SLU's dataset information, field staff navigated to the theoretical plot position using a handheld Garmin GPS through 2023. From 2024, SLU reports using an Emlid RS3 RTK-GNSS device with a stated accuracy of 2–5 cm.

No numerical accuracy estimate is stated in the dataset description for the 2008–2019 plot positions in this reproduced cohort. Therefore:

- A centre point at least 7 m inside a polygon has stronger geometric support than a near-boundary match, but it is not proof of a harvest on the plot.
- Centre points within 7 m of a polygon boundary are sensitive to position displacement and polygon-boundary uncertainty.
- The two additional radius-based candidates at 1.6 m and 4.3 m should remain low-confidence geometric candidates.
- The 38 plots outside the 7 m buffer are not proof that no harvest occurred. They only lack a candidate match under the tested geometric rule and current polygon inventory.

The 7 m radius is an analysis threshold, not a verified historical GPS accuracy or a confidence interval.

### Temporal comparison

Recomputation confirms that seven of the sixteen centre-point matches have a Skogsstyrelsen `Avvdatum` earlier than the SLU inventory date and nine are later. Two of the seven earlier cases have `KallaDatum=Uppgift saknas`; their raw `Avvdatum` values are preserved but provenance is flagged as missing.

This is a review flag, not a verified contradiction. The project's source assessment is that `Avvdatum` must not be interpreted as an exact change-onset timestamp. Further, `Bildanalys` and `Förändringsanalys` are satellite-derived source labels and are not independent ground truth.

The row-level review should preserve both source dates as reported and must not silently adjust, infer or overwrite event dates.

### Dataset purpose

SLU describes the sample-plot dataset as reference and validation data for remote-sensing applications. It explicitly states that the dataset must not be used to calculate geographic area totals or means. Boundary plots are excluded from the dataset.

The observations should therefore be treated as selected field reference observations, not as a statistically representative sample for estimating harvested area or prevalence.

## Required row-level review schema

The next reproducible review should contain one row for each of the 56 sample plots and preserve source values separately from derived review values.

| Field | Meaning |
|---|---|
| `plot_id_source` | Original SLU plot identifier; do not replace with a derived ID |
| `inventory_date_source` | Original SLU inventory date |
| `position_x_source`, `position_y_source` | Original SWEREF 99 TM coordinates; retain in restricted review output |
| `positioning_method_regime` | Garmin-era / RTK-GNSS-era / unknown, based only on documented method |
| `nearest_polygon_objectid` | Nearest candidate polygon, if present |
| `centre_point_intersects` | Whether the plot centre intersects a polygon |
| `centre_to_boundary_distance_m` | Distance from centre to the nearest boundary of the intersecting polygon |
| `plot_radius_candidate` | Whether a polygon intersects the nominal 7 m plot radius |
| `radius_match_distance_m` | Distance supporting the radius-based candidate; method must be specified |
| `avvdatum_source_raw` | Original reported `Avvdatum` value |
| `avvdatum_date_normalized` | Normalized date, without implying exact change onset |
| `temporal_order` | before / same_day / after / unavailable |
| `geometry_review_class` | strong_interior_support / boundary_sensitive / radius_only / no_candidate / ambiguous |
| `evidence_status` | candidate_only / independently_corrobated / contradicted / indeterminate |
| `review_notes` | Human review notes and unresolved caveats |

Coordinates and identifiers should not be put into a public report or customer-facing view unless their access and publication conditions have been checked. The workbook is CC0 according to the supplied SLU description, but a release decision must still consider exact-coordinate sensitivity and the intended use.

## Review protocol for the 18 candidates

1. Recompute centre-point and nominal-radius relations from the original SLU workbook and the verified 1,631-polygon checkpoint. Preserve geometry hashes and use a projected metric CRS suitable for the region.
2. Keep the 16 centre-point hits separate from the 2 additional radius-only candidates.
3. For each of the 18 candidates, inspect source attributes, reported dates, polygon geometry and available image-pair metadata. Do not equate a polygon match or source label with an independently observed harvest.
4. Prioritize the 7 temporal-order flags, while also reviewing the 9 later-date cases and the four boundary-sensitive centre matches.
5. Assign an evidence status only when independent evidence is available. Otherwise retain `candidate_only` or `indeterminate`.
6. Do not infer a negative reference from absence of a polygon.
7. Do not calculate area totals or average harvest rates from the selected SLU plot sample.

## Verification record

- Main revision used as PR base: `6b04110719cbfb911755c46db614166c95cde154`.
- PR #1173: closed without merge; no code from it was merged.
- Reconstructed polygon artifact: workflow run [#48346898926](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48346898926), artifact [16306511483](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48346898926/artifacts/16306511483), name `completed-reconstructed-geometry-read-only`.
- Artifact ZIP: 6,218,757 bytes; SHA-256 `2928addf0fb9dcc946209e1b1ffa66461623a4d5cd32ff58405f67a3f95d5006`.
- Extracted GeoJSON.GZ: 6,216,938 bytes; SHA-256 `9ef65509b2b3693dbf5a0a8b8d9fb209a22cc24bba4aba9896985bd7c70a46cb`; 1,631 features; checkpoint time `2026-12-08T22:57:54.070825Z`.
- Reattached workbook: `swe_nfi_plotdata2(2).xlsx`, 14,381,338 bytes; 43,892 rows / 47 columns; SHA-256 `862d13f26b868e3b32504f0f714f369018e700e54b245fcd2e16c80640316294`.
- Reproduced cohort: 56 plots within 10 km of 63.74646°N, 19.66455°E; 11 within 5 km; nearest 3,786.417 m. Coordinates in the workbook ReadMe are SWEREF 99 TM (EPSG:3006).
- Recomputed spatial results: 16 unique centre hits; no multiple centre matches; 12 at least 7 m from the matched polygon boundary; 4 within 7 m; 2 additional radius-only candidates at 1.615 m and 4.326 m. All 1,631 polygon geometries passed validity checks.
- Recomputed temporal ordering: 7 before and 9 after. Two earlier cases have `KallaDatum=Uppgift saknas`.
- Local row-level workbook: 56 rows and 18 candidates, SHA-256 `6191d65aaa6eefc6c86d784363a6d7dbb70c9f977f2f95c089ec39b3ca4b81e6`. It includes exact plot IDs and coordinates and is deliberately not committed to this public repository.
- No changes to source archives, monitor history, Azure objects, customer views or reference labels. The analysis is read-only. No automated test suite was run because no code was changed; analysis assertions verified cohort size, geometry validity, candidate counts, boundary classes and temporal split.

## Next concrete step

The 56-row cohort and 18 candidates are now reproduced. Next, conduct a human review of the 18 candidates, prioritising the two earlier dates with missing `KallaDatum`, the four boundary-sensitive centre hits and the two radius-only candidates. Seek independent evidence before assigning any status beyond `candidate_only` or `indeterminate`. Do not infer negative labels from the 38 plots without a candidate, and do not estimate harvested area or prevalence from this selected SLU sample.


## 2026-12-09 – Bildunderlag utan årsvisa ortofoto-WMS

Användaren har bekräftat att behörighet saknas till Lantmäteriets avgiftsbelagda Ortofoto Visning Årsvisa via WMS. Den produkten används därför inte som förutsättning för fortsatt granskning.

### Tillgängliga alternativ

- **Skogsstyrelsen Satellitdata 2.0 ImageServer:** primärt historiskt benchmarkspår; årsvisa mosaiker 2004–2025, 10 m, fem band, EPSG:3006 och dokumenterad `Forandringsanalys` med SWIR1/RED/NDVI. Endast katalog-/tjänstemetadata är verifierad i tidigare projektarbete; inga pixelvärden eller förändringsresultat har hämtats i NFI-granskningen.
- **USGS Landsat Collection 2 Level-2:** global ytreflektans från 1982 och framåt, 30 m multispektral upplösning. USGS anger att Landsat-data från deras arkiv saknar begränsningar för användning och vidare distribution. Används som oberoende öppet jämförelsespår, särskilt för datum före 2004.
- **Copernicus Sentinel-2:** tillgängligt från juli 2015; 10 m för synligt/NIR relevanta band. Används som oberoende öppet jämförelsespår för 2016- och 2019-kandidaterna.
- **Lantmäteriet Saccess:** årliga rikstäckande dataset från 2007, 10–30 m. Sökning och resultatvisning kan göras utan inloggning, men beställning kräver konto. Saccess EULA begränsar användningen till eget/internt bruk och förbjuder normalt att produkten eller värdeförädlade produkter görs tillgängliga för tredje part utan skriftligt medgivande. Saccess behandlas därför endast som möjlig intern granskningskälla, inte som kundvisningskälla.
- **Ortofoto Visning Årsvisa:** 0,25 m färg/0,5 m IR för 2006–2018 och 0,16 m färg/0,4 m IR från 2019, men avgiftsbelagd WMS och användaren saknar behörighet. Exkluderad från nuvarande arbetsflöde.

### Upplösningsbegränsning

En provyta med 7 m radie omfattar cirka 154 m². En Sentinel-2-pixel på 10 × 10 m omfattar 100 m² och en Landsat-pixel på 30 × 30 m omfattar 900 m². Inget av dessa satellitunderlag kan därför ensamt klassificera en enskild provyta på ett tillförlitligt sätt. De kan användas för att bedöma förändringar i omgivande bestånd/landskap och för att hitta tidsmässigt rimliga förändringsfönster. De får inte omvandlas till automatiska positiva eller negativa provyteetiketter.

### Lokal granskningsplan

En lokal arbetsbok har skapats med bladet `Imagery_review_plan` (18 kandidater) och `Imagery_source_notes`. Den anger separata sökfönster kring rapporterat `Avvdatum` och SLU:s inventeringsår, föreslagna satellitkällor och tolkningsbegränsningar. Fil: `SLU_NFI_spatial_review_imagery_plan_2026-12-09.xlsx`, 43 992 byte, SHA-256 `587456b809299e23b6a3a41ce2f164dd68cb2bad561455afac48fa471863458a`. Arbetsboken är lokal och innehåller även underliggande granskningsdata; den är inte publicerad i repot.

**Status:** inga Landsat-, Sentinel- eller Saccess-scener har ännu valts, laddats ned eller bildtolkats i denna fortsättning. Ingen oberoende bildbekräftelse finns ännu för de 18 kandidaterna. Nästa steg är read-only-sökning av scenmetadata för de prioriterade tidsfönstren, följt av kontroll av moln/snö/skugga, acquisition date och faktisk bildtäckning innan någon visuell tolkning.


## 2026-12-09 – Prioritering uppdaterad efter kontroll av befintlig Satellitdata 2.0

En genomgång av redan mergade projektunderlag visar att Skogsstyrelsens Satellitdata 2.0 ImageServer redan är den mest relevanta första benchmarkkällan för NFI-kohorten. Liveinventeringen i `docs/SENTINEL_IMAGESERVER_LIVE_CATALOG_AUDIT_2026-12-07.md` verifierade 22/22 katalogobjekt, en årsvis Analysmosaik för varje år 2004–2025, 10 × 10 m, fem band och EPSG:3006. Missionerna är SPOT 2004–2008 och 2010–2013, LANDSAT 2009 och 2014–2015 samt Sentinel-2 2016–2025. Rasterfunktionen `Forandringsanalys` finns med parametrarna `first`, `last`, `marktyp` och `difftyp` (SWIR1/RED/NDVI).

Detta ersätter tidigare prioritering av Landsat som förstahandskälla. **Ny ordning:** (1) använd Satellitdata 2.0 som historisk benchmark och kontrollera vilka årsobjekt som täcker kandidatens händelse-/inventeringsfönster, (2) använd öppna Landsat-/Sentinel-2-arkiv som oberoende jämförelse, (3) överväg Saccess endast för intern analys efter separat licenskontroll.

Evidensgränserna är oförändrade: katalogen innehåller årsvisa mosaikobjekt, inte verifierade enskilda acquisition-scener. `ProductionDate` är inte fastställd som acquisition time. Den tidigare liveinventeringen hämtade endast JSON-metadata; inga pixelvärden eller förändringsresultat lästes. Kommersiella villkor för analys, härledda resultat, lagring och kundvisning är inte fastställda. Ingen rasterhämtning eller pixelbaserad `Forandringsanalys` ska utföras utan separat uttryckligt godkännande.

Den lokala arbetsboken har uppdaterats med ImageServer-år, mission per år och källbegränsningar: `SLU_NFI_spatial_review_imagery_plan_v3_2026-12-09.xlsx`, 45 252 byte, SHA-256 `f96b17acebe8bd8409f13f9820e9fa0812d9ac5417e95eac5f3fe953cd9c06ef`. Den är lokal och inte committad.

**Nästa konkreta steg:** genomför en avgränsad read-only metadata-/katalogkoppling för de 18 kandidaterna till ImageServerns årsobjekt, bevara råa `ImageYear`, `Mission` och objekt-ID:n, och redovisa vilka event-/inventeringsår som saknar mosaik (bl.a. rapporterade 2001/2002 och 2026-datum). Kontrollera därefter med källägaren villkor för rasterfunktionens interna analys och härledda resultat. Inga rasterpixlar, exportbilder eller kunddata har hämtats i detta steg.


## 2026-12-09 – Read-only-koppling till Skogsstyrelsens ImageServer-katalog

De 18 geometriska kandidaternas tidsfönster har kopplats mot den tidigare verifierade Satellitdata 2.0-katalogen. För varje kandidat användes rapporterat Avvdatum ±2 kalenderår samt SLU:s inventeringsår. Katalogens råa ImageYear, OBJECTID, Name och Mission har bevarats i den lokala granskningsarbetsboken.

| Mått | Resultat |
|---|---:|
| Geometriska kandidater | 18 |
| Katalogposter i ImageServer | 22 (2004–2025) |
| Efterfrågade kandidat-årsreferenser | 106 |
| Kandidat-årsreferenser med katalogpost | 91 |
| Kandidater med full täckning av efterfrågade år | 10 av 18 |
| Saknade år | 1999–2003 samt 2026–2028 |

En årsvis katalogpost betyder att en mosaik finns för ImageYear. Det är inte bevis för en specifik acquisition, ett visst flygfotodatum eller att provytan är synlig i pixeldata. ProductionDate är inte verifierad som acquisition time. Mission-värden ska bevaras exakt som källan levererade dem, inklusive skillnaden mellan SENTINEL2A och SENTINEL-2A.

Den lokala arbetsboken SLU_NFI_spatial_review_imageserver_catalog_mapping_2026-12-09.xlsx innehåller 18 kandidatvisa årsfönster, tillgängliga år, OBJECTID, Mission och en fullständig 22-raders katalogtabell. Storlek 47 969 byte; SHA-256 398a4f784e8a682a9f1f96b4e120dbdf550cf17322edcfc28cdd787d48e1805b. Arbetsboken är inte publicerad i repot eftersom den även innehåller underliggande exakta provyteidentifierare och koordinater.

**Evidensgräns:** ingen rasterpixel, exportbild eller Forandringsanalys-utdata har hämtats. Inga av de 18 kandidaterna uppgraderas till verifierad avverkning. Inga arkiv, Azure-objekt, kundvyer eller referensetiketter har ändrats.

**Nästa steg:** inhämta skriftligt svar från Skogsstyrelsen om semantiken för ImageYear, Mission, OBJECTID och ProductionDate, samt användningsvillkor för intern analys, härledda resultat, lagring och kundvisning. Därefter kan ett separat avgränsat metodtest övervägas efter uttryckligt godkännande.
