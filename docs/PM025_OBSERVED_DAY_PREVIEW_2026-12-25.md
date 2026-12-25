# PM-025-B – separat syntetisk observationsvy (2026-12-25)

Status: kandidat, test-only. Befintlig P1 PM025-B, fortsättning efter verifierad merge #2271 på `0ad8463bb246d3ee8c25fc2110575eecdd987029`. Raw PR/main UI job 160145727189/160146895769: UI 299/299, SQLite-sviter 12/14/43/31, source probe 51801558844/51801932790 success. Inga nya faktiska data eller behörigheter.

## Avgränsning

Den befintliga PM021-vyn, urvalskoordinatorn, observation-adaptern, produktions-/Pages-filer och workflows lämnas byteoförändrade. Separat deterministisk HTML med exakt tidigare CSS och samma valda händelse i flöde/karta/historik/detalj. Ny tunn test-only wrapper för separat observation-markör; kräver exakt två fält, whole_day_verified=false, baseline utan händelser och matchande detaljmarkör, återanvänder gamla strikta urvalskontraktet. Epoch och revision stoppar sena svar och föråldrad status. Inga externa resurser, autentisering, verklig karta, privata data, nätverksanrop eller browserstart. CSP script/style SHA-256, connect-src none. Endast lokalt genererad syntetisk SQLite-kedja; ingen actual release/coverage authority.

## Fem dagar, två syntetiska områden

| UTC-dag | Syntetiskt underlag | Status | A/B antal |
|---|---|---|---|
| 2026-01-01 | Första kompletta baseline | baseline_only | 0/0 |
| 2026-01-02 | Avvisad partial, ingen commit | unavailable | okänt/okänt |
| 2026-01-03 | Komplett jämförbar capture | comparable_snapshot_observed | 2/1 |
| 2026-01-04 | Komplett oförändrad capture | comparable_snapshot_observed | 0/0 |
| 2026-01-05 | Ingen capture | unavailable | okänt/okänt |

Alla kvalificerade svar exakt tidigare auktoriserad view/detail plus observation; inga intern-ID:n, receipt-, rättighets- eller rådatafält. Avvisad partial ändrar inte historiken. Hela dygnets täckning är inte verifierad i något fall; noll betyder inga registrerade testhändelser i urvalet, inte inga verkliga förändringar. Ingen historisk baseline-notifikation, ingen ny eventproduktion.

## Verifiering

Node 24.24.0: `node --test skogskoll/tests/sqlite/*.test.mjs skogskoll/tests/snapshot-envelope-adapter.test.mjs skogskoll/tests/change-feed-contract.test.mjs`: 125 tidigare +7 nya =132/132 per Europe/Stockholm, America/Los_Angeles, Pacific/Auckland. Kundvy 50/50. De tio återanvända beroendefilernas blobs verifierade mot bascommit. `node skogskoll/tests/fixtures/pm025-observed-day-preview-build.mjs --check` PASS; script syntax PASS; tre mutationer (full-day false, baseline-event guard, detail marker) avvisade/restaurerade. Exakt inline JS i Node VM med syntetisk DOM, inte webbläsare. Alla verkliga browser/owner/accessibility/coverage/release-fall NOT_RUN/HOLD. Ny HTML är inte en publicerad appversion.

## Handover och nästa steg

Preflight REVIEW 23 observerade öppna PR, nio äldre endast AI_HANDOVER-overlap; inga observerade aktuella, completeness ej styrkt. Äldre risk bedöms avgränsad genom unikt tillägg på färsk main; inga gamla rader ersätts. Ingen auto-merge. Efter merge: verifiera faktiskt PR/main CI. Separat beslut om browser/owner-acceptans i kvalificerad miljö eller fortsatt oberoende mobiluppgift från PM038; ingen produktionskoppling eller status-/prioritetsändring. PM025-B partial. AI-inkorg: 41 observerade issues, ingen observerad AI-REVIEW, README och befintlig incoming 001; full census ej styrkt.
