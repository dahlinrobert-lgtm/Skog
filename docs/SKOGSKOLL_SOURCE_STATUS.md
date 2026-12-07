## 2026-12-07 – Sentinel STAC metadata-pilot mergad (PR #1124)

PR [#1124](https://github.com/dahlinrobert-lgtm/Skog/pull/1124) är mergad till `main` i commit [`f174620b43c676f568ae7bc8c89b387201de61d8`](https://github.com/dahlinrobert-lgtm/Skog/commit/f174620b43c676f568ae7bc8c89b387201de61d8).

- `scripts/probe_sentinel_planned_harvest_stac.py` väljer fem verkliga polygoner deterministiskt och arealstratifierat: 3 × Luleå (2580), 2 × Boden (2582).
- Per polygon söks Sentinel-1 GRD och Sentinel-2 L2A via Copernicus STAC `intersects`.
- Tidsankare `Inkomdatum + 42 dagar` och fönstret −14/+42 dagar är provisoriska, inte verifierade avverkningsdatum. Saknat datum blir `insufficient_time_anchor`.
- Metadata-only: assetfält exkluderas; inga asset-/rasteranrop, arkivändringar, Azure writes eller kundpublicering. Paginering och felhantering är fail-closed.
- Manuellt workflow `.github/workflows/sentinel-planned-harvest-stac-pilot.yml` kräver explicit `confirm_metadata_only_probe=true`; rapport-artifact behålls 30 dagar.
- Regressionstestet för saknat datum har justerats så att det manipulerar ett faktiskt valt event; produktionsurvalet är oförändrat.

**Verifieringsstatus:** PR är mergad. Post-merge build, snapshot storage tests, customer UI tests och regional forest-change validation startade på merge commit; resultaten behöver kontrolleras innan de markeras gröna. Ingen live STAC-körning är ännu verifierad. Därmed är Copernicus-kataloganslutningen implementerad men observationstäckning för de fem polygonerna ännu okänd.

**Nästa steg:** efter grön post-merge CI, separat klartecken för en manuell metadata-only-körning. Ingen rasterhämtning, fastighetsmatchning, permanent analyslagring eller kundpublicering ingår.
 

