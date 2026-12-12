# Sentinel STAC historical year controls #6 – verifierad årsvis metadataåtkomst

**Datum:** 2026-12-12. **Källa:** manuell [körning #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49026936737), branch `main`, commit `dddc38da14a00914b63e147da1504f68a8bb123b`, efter [merge av PR #1318](https://github.com/dahlinrobert-lgtm/Skog/pull/1318).

## Verifieringskedja

- GitHub Actions: `offline-tests=success` (7 av 7), `live-metadata-only=success`, `status=complete`.
- Artifact: [`sentinel-stac-historical-year-controls`, ID 16639775802](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49026936737/artifacts/16639775802). Nedladdat ZIP och SHA-256 verifierat lokalt: `f0cbd4a1c7e99e11be3c8be668ef75522da099449b88776f7c8a46267c2544b3`. ZIP innehöll `sentinel-stac-historical-year-controls.json`; JSON granskad.
- Host `stac.opensearch.dataspace.copernicus.eu`, STAC `1.1.0`, collection `sentinel-2-l2a`; annonserade GET och POST Item Search-metoder användes. `historical_anchor_year=2019`, `sample_semantics=completed_harvest_reference_not_planned_notification`, `temporal_positive_control_status=matched`.

## Sex jämförda tidsfönster

| Variant | GET | POST | `has_next_link` |
|---|---:|---:|---|
| Retrospektivt 2019-fönster ±90 dagar | 1 | 1 | true / true |
| Kalenderår 2018 | 1 | 1 | true / true |
| Kalenderår 2019 | 1 | 1 | true / true |
| Kalenderår 2020 | 1 | 1 | true / true |
| Juni 2024 | 1 | 1 | true / true |
| Känd scenes acquisition ±1 sekund | 50 | 50 | true / true |

Samtliga svar var HTTP 200 FeatureCollection. De första fem tidsfönstren hade `limit=1`; resultatet bekräftar **minst en katalogpost i första sidan**, inte en fullständigt räknad population. `has_next_link=true` visar annonserade fler sidor, men dessa följdes avsiktligt inte. Referenskontrollen hade `limit=50`; referens-ID, acquisition-tid och geometri matchade i både GET och POST. Ett separat exakt ID-uppslag returnerade en verifierad referenspost.

**Tolkningsgräns:** frågorna saknade `bbox` och `intersects` och gällde hela collection. Detta verifierar historisk katalogåtkomst och att samma endpoint kan hantera år 2018–2020. Det verifierar inte svenska orter, fem planerade polygoner, uppdelning i före/efterscener, bildkvalitet eller faktisk avverkning. Historisk positiv träff får inte bli kundlarm eller bevis för förändring.

## Säkerhet och bevarande

`item_search_requests_attempted=13` inklusive uppslag, `item_search_requests_max=13`. Alla räknare för `asset_requests`, `raster_downloads`, `quicklook_requests`, `pagination_requests`, `redirects_followed` och `azure_writes` var **0**. Ingen lagring av råa request/response-bodies, event-ID, geometrier, item-ID eller asset-URL:er; originalarkiv orört och ingen kundpublicering. Säkerhetskontrollen i workflowet passerade. Även post-merge [Snapshot storage tests](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49026551762) rapporterade `success`.

## Nästa avgränsade utvecklingsmoment

Förbered separat PR för en **manuell, opt-in, metadata-only, read-only geografisk fempolygonpilot** med de fem redan valda *planerade* anmälningspolygonerna. Verifiera för varje urval källa/källsnapshot, ID-hash, giltig geometri och koordinatreferenssystem, före-/efterfönster som inte förväxlas med anmälningsdatum, samt positiva geografiska kontrollfrågor. Håll metodparitet GET/POST, explicit svarsfel, begränsade anrop och sanerad artifact. Undvik att kalla `limit=1` för antal bilder eller tolka nollträff som frånvaro. Bedöm därefter om separat pixelpilot ens är motiverad; inget automatiskt pixelflöde.

**Spärrar:** ingen pixel/asset/raster, inga automatiska förändringslarm, ingen kundvisning, inga cloud-/arkivskrivningar, ingen regional produktionsmonitor innan nätfrågan är löst. Ursprunglig historik och baslinje måste skyddas; arkivpilot för nationella ZIP har fortfarande 8/9.
