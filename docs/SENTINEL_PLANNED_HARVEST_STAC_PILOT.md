## Live acquisition-group verification – run #6

The five-event metadata-only run [#6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48168845095) completed successfully on main commit `b18e0b5b7af094a3c37d15624465f04a58ce1644`. Artifact [16221532782](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48168845095/artifacts/16221532782) was downloaded and inspected. All five events and both collections per event are complete: 488 items across Sentinel-1 GRD and Sentinel-2 L2A, grouped into 451 acquisition groups. All 488 item footprints and all 451 group unions are measured; every group has 100% event-polygon coverage and zero invalid item geometries. Two partial S1 item footprints for event 6151317 (16.8197% and 80.6916%) are included in a four-item acquisition group with 100% union coverage.

This verifies metadata-level footprint coverage only; it does not assess pixel quality or detect forest change. Safety counters confirm no asset/raster requests, archive modifications, Azure writes or customer publication. Shapely 2.2.0 deprecation warnings for `shapely.ops.transform` were observed.
# Sentinel – metadata-pilot mot planerade avverkningsanmälningar

**Status:** Implementerad; liveförsök #2 avbröts med HTTPError under STAC-sökningen. Ingen komplett inventering skapades.  
**Avgränsning:** fem verkliga händelsepolygoner från det kompletta nationella arkivet, metadata-only.

## Syfte

Koppla planerade avverkningsanmälningar till faktiska Sentinel-1 GRD- och Sentinel-2 L2A-observationer genom polygonbaserad STAC-sökning. Detta är första datakopplingen i den händelsebaserade tidsserien, inte en förändringsklassificerare.

## Händelseurval och proveniens

- Urvalet skapas av `scripts.prepare_national_harvest_event_pilot.prepare_events`, som granskar hela nationella full-/deltakedjan, manifestpekaren och canonical SHA-256 innan några händelser väljs.
- Piloten är avgränsad till Luleå (2580) och Boden (2582).
- Fem polygoner väljs deterministiskt och arealstratifierat: tre från 2580 och två från 2582. Urvalet spänner över kvantiler i respektive kommuns giltiga polygonarealer.
- Källans händelse-ID, kommun, inkomdatum, geometrihash och beräknad areal bevaras i rapporten. Geometrin ändras inte.
- Om en kommun inte har tillräckligt många giltiga polygoner avbryts hela piloten.

## Tidsfönster

Anmälningslagret har `Inkomdatum`, inte ett verifierat planerat avverkningsdatum. Därför används endast en provisorisk sökankare:

`provisional_anchor = Inkomdatum + 42 dagar`

STAC-fönstret är 14 dagar före till och med 42 dagar efter detta ankare. Fönstret är en initial inventeringsdesign, inte en avverkningsprognos eller larmregel. Rapporten anger uttryckligen `provisional_incoming_plus_42_days`. Saknat inkomdatum ger `insufficient_time_anchor`; inget datum antas.

## STAC-frågor

För varje vald polygon görs separata STAC-sökningar mot:
- `sentinel-1-grd`
- `sentinel-2-l2a`

Sökningen använder polygonens GeoJSON-geometri via `intersects`, faktisk STAC `datetime`-filtrering och paginering. Rapporten bevarar Item-ID, collection, acquisition datetime, publiceringstid, plattform, molnprocent när tillgänglig, grid/tile- och processeringsmetadata samt bbox/geometrihash.

Scenens molnprocent är endast metadata på scenivå och får inte tolkas som molnandel inom anmälningspolygonen.

## Skyddsgränser

- Metadata-only: STAC Item-assets exkluderas från svarsfälten.
- Ingen asset-GET, rasterhämtning, pixelanalys eller bildexport.
- Ingen ändring av nationellt arkiv eller dess historik.
- Ingen Azure-write, beständig analyslagring eller kundpublicering.
- Redirects, felaktiga svar, pagineringsloopar och nådd pagineringsgräns avbryter körningen fail-closed.
- Ofullständig STAC-inventering får inte publiceras som komplett.
- Detta är inte bevis på att avverkning har skett eller inte skett.

## Körning

Workflow: `.github/workflows/sentinel-planned-harvest-stac-pilot.yml`

Manuell `workflow_dispatch` kräver explicit boolean-bekräftelse `confirm_metadata_only_probe=true`. Rapporten laddas upp som ett 30-dagars artifact. PR-CI kör syntetiska tester; livekörningen görs separat efter merge eller på godkänd branch.

## Liveförsök #2 och HTTP-diagnostik

Körning [#48098443247](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48098443247) passerade beroendeinstallation och modulstart men avbröts under STAC-sökningen med `HTTPError`. Loggen saknade HTTP-status, collection och sidnummer, så orsaken kunde inte klassificeras. Körningen avslutades fail-closed med 0 asset-anrop, 0 rasterhämtningar, 0 arkivändringar, 0 Azure writes och 0 kundpublicering. Inget scenresultat ska tolkas från försöket.

Diagnostikändringen exponerar endast fas, collection, sidnummer, HTTP-metod, statuskod och händelseposition. URL:er, parametrar, svarskroppar och källidentifierare ska inte loggas.

## Nästa steg efter metadata-piloten

1. Kontrollera om varje händelse har observationer på båda sidor om det provisoriska ankaret.
2. Bedöm tidsluckor, scenöverlapp och metadatafullständighet. Avsaknad av STAC-träff är inte bevis på oförändrad skog.
3. Välj ett ännu mindre urval för eventuell rasterhämtning först efter separat beslut och kostnads-/kvotkontroll.
4. Implementera pixelbaserad observerbarhet (moln/skugga/snö/giltig pixelandel) innan förändringsmått.
5. Använd utförda avverkningar endast som separat referens med dokumenterad osäkerhet och proveniens.

Ingen fastighetsmatchning ingår i denna pilot.


## Acquisition-level footprint coverage

The probe additionally groups scene footprints into conservative acquisition groups and calculates the union footprint coverage of each event polygon in EPSG:6933. This avoids treating individual partial footprints as spatial gaps when several scenes from the same acquisition/pass complement one another.

For Sentinel-1, grouping requires a shared UTC acquisition date, platform, orbit direction and relative orbit; instrument mode and polarization are retained. Items without orbit identity are kept separate. Sentinel-2 grouping uses exact acquisition timestamp and platform. Any missing/invalid geometry makes the group coverage unavailable. Only derived coverage metrics and safe metadata are reported; raw footprint coordinates are not stored.

This is still metadata-only evidence. It does not determine whether pixels are cloud-free or whether a harvest has occurred. The existing five-event live artifact predates this addition, so the new group metrics require a separate manual metadata-only run after merge and approval.

## Acquisition-group footprint coverage – PR #1153 merged

PR [#1153](https://github.com/dahlinrobert-lgtm/Skog/pull/1153) is merged into main (merge commit 2978061d6e70a59730d81c142c219a765a3226d9). The probe now calculates event-polygon coverage from the union of scene footprints within conservative acquisition groups. Sentinel-1 grouping requires a matching UTC acquisition date, platform, orbit direction and relative orbit; unknown orbit identity keeps items separate. Sentinel-2 grouping uses exact acquisition timestamp and platform. Raw geometry coordinates are not persisted.

This remains metadata-only. It does not determine pixel-level cloud/shadow/snow validity or detect forest change. Merge-commit build #48167702458, test #48167705060 and customer-ui-tests #48167705229 all completed successfully. A separate metadata-only live run is required to verify the new group metrics on the five-event sample; it has not yet been started.
