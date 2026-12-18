# Sentinel V2 – offline laser service-root metadata contract (2026-12-19)

Owner approved preparation, implementation and synthetic tests only, explicitly excluding real API calls. The local inventory/private review completed in [#1791](https://github.com/dahlinrobert-lgtm/Skog/pull/1791), merge 3f02a8ef3604ee09b734477b475bd82f136e3f8a; customer UI CI successful. No historic tree-height raster identified. Refer to [forest-frame feasibility](SENTINEL_LULEA_BODEN_FOREST_FRAME_FEASIBILITY_2026-12-18.md). Actual independent reference labels: 0 positive / 0 negative.

## Source and endpoint evidence (public documentation only)

Skogsstyrelsen [technical specification, 2026-05-13, pp. 2–4](https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/raster-tradhojd-laserdata-skog---teknisk-beskrivning.pdf#page=2) indexed text identifies the public tree-height REST root and the scan-date metadata MapServer. It describes a 1 m raster, 16-bit signed values in decimetres and scan-date metadata for three rounds (2009–2016, 2016–2025, 2025 onward); the date ranges are documentary statements, not measured AOI coverage or proof of historical raster versions. Page 2 spells the metadata host geodapgs; page 4 uses geodpags, which also matches the existing [poller](../scripts/poll_skogsstyrelsen_scan_metadata.py) and the earlier scan metadata baseline. Resolve that discrepancy before enabling any transport; no fallback or alternate host should ever be attempted by a run.

The [REST overview](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/rest/) describes newer tree-height raster as open data and first-round raster separately in the authority-participation context. The [general terms](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/villkor/) describe CC0 unless otherwise stated for Skogsstyrelsen-produced geodata. This is documentary evidence only, not a blanket authorization for historic versions, third-party raw laser data, or customer publication.

## Exact proposed request contract (not executed)

| Role | Root with fixed query string |
|---|---|
| Tree height | `https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/Tradh%C3%B6jd_3_2/ImageServer?f=json` |
| Scan dates | `https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSkogligaGrunddataMetadata/MapServer?f=json` |

Both fixed GETs, at most one per root, no redirects, retries, arbitrary URL/params, AOI, layer query, export/identify/tile/asset or credentials. Per-root proposed 262,144-byte response and 15-second absolute deadline, to be implemented/verified in any later transport stage; the current code contains **no transport**. No network enforcement is claimed for a hypothetical later transport or the CI environment generally. No request was made to either API in this work. Public documentation search only.

## Implementation and tests

[Offline contract](../scripts/sentinel_reference_laser_service_metadata.py) accepts exactly two ordered in-memory synthetic response fixtures with the exact request plan. Checks HTTP 200, JSON media type, identity encoding, bounded UTF-8 bytes, duplicate keys, nonfinite numbers, structural limits, ArcGIS error objects and unexpected data responses. Distinguishes image root schema from map root schema. Output uses fixed status/reason codes, counts and narrow booleans; provider descriptions, arbitrary fields, URLs and layer names are not returned. No source file, report, image, geometry or network access path. A synthetic schema result is not live capability, valid data, acquisition chronology, historical availability, or independent ground truth. Map root response does not establish date field names or semantics. Pixel size of one unit does not establish metric CRS.

[Tests](../tests/test_sentinel_reference_laser_service_metadata.py): 13 new targeted cases (including multiple negative subcases); local Python 3.12.16 isolated run 32/32 passed including 19 existing local inventory tests. Full hosted reference regression not yet observed; CI minimum raised from 321 to 334. CLI always exits 2 with live_transport_not_implemented, even with arbitrary flags. No live workflow or live CLI flag added.

## Next gate

After merge/CI verification: review exact host discrepancy, source-specific terms and root schema expectations; prepare separately reviewed bounded HTTPS transport and commit-pinned one-shot runbook only after that review. Transport must enforce total deadline including DNS/TLS/read, response cap, exact host/path/method, certificate validation, no proxy/redirect/retry/credential or follow-up request; verify using synthetic I/O before any explicit owner authorization of real execution. If hostname/terms/transport cannot be established, stop. A separate owner authorization for the actual two requests is mandatory; no current permission to execute even one. No local source bytes, hydration, raster/native/XML, AOI, actual selection, evaluation, Azure or publication. Fixed 5+5, 2022–2025, 60/360 and all existing F03/F04/Norrbotten/Satmosaik/custody gates unchanged.
