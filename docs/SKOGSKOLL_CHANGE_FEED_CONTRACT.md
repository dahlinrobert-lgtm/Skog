# Skogskoll – snapshot- och change-feed-kontrakt

**Status:** Föreslaget domänkontrakt, implementerat som fristående valideringskärna. Inte ett produktions-API.  
**Senast uppdaterad:** 2026-11-22

## Syfte och avgränsning

Detta kontrakt definierar när två källsnapshots får jämföras och vilka händelser som får skapas till Skogskolls dag-för-dag-flöde. Det återanvänder befintlig identitet `source + source_id`, innehållshash, append-only observationshistorik och worker-/service-rollsgräns.

Det inför **inte** en ny databasmodell, kör inte ingestion, publicerar inga data och skickar inga aviseringar. Den befintliga Skogsstyrelsen-ingestionen är fortfarande källspecifik. Kontraktet är en säker, källneutral gräns för nästa lager ovanpå verifierade snapshotleveranser.

## 1. Snapshot-envelope

Varje jämförbar snapshot ska minst kunna beskrivas med:

| Fält | Betydelse |
|---|---|
| `snapshot_id` | Stabilt ID för den oföränderliga snapshotleveransen |
| `run_id` | ID för insamlingskörningen |
| `source` | Källidentitet |
| `product` | Exakt produkt/dataset från källan |
| `layer` | Exakt lager eller delmängd |
| `captured_at` | När Skog tog snapshoten |
| `status` | `complete`, `partial` eller `failed` |
| `coverage_key` | Kanonisk identitet för geografisk/temporal täckning och urval |
| `schema_version` | Version av normaliserat snapshot-schema |
| `identity_version` | Version av stabil källobjektidentitet |
| `customer_visibility` | Separat rättighetsgrind: endast `approved` kan ge kundhändelser |
| `rights_evidence_ref` | Spårbar referens till dokumenterat underlag för kundvisning |

Originalfil, manifest, körningsdiagnostik och kontrollsumma bevaras separat och oförändrade. `snapshot_id` får inte återanvändas för nytt innehåll.

## 2. Jämförbarhetsgrind

Två snapshots får jämföras endast när samtliga villkor är uppfyllda:

1. Båda har status `complete`. `partial`, `failed`, `running`, saknad eller okänd status stoppar jämförelsen.
2. `source`, `product` och `layer` är identiska.
3. `coverage_key` är identisk. En geografiskt eller temporalt ändrad täckning är en ny jämförelsebas.
4. `schema_version` och `identity_version` är identiska.
5. Snapshot-ID och körnings-ID finns och är olika mellan körningarna.
6. `captured_at` är giltig och den nya snapshoten är senare än den föregående.
7. När worker-envelopes tillhandahåller `comparability_key`, `endpoint` eller `query_definition`, måste respektive fält vara giltigt och identiskt på båda sidor. Saknad/ändrad eller tom metadata på ena sidan ger HOLD. Två äldre envelopes utan dessa tilläggsfält följer sitt befintliga kontrakt; detta är inte ett bevis för okänd historisk endpoint/query. Nyckeln är beskrivande, inte en signerad eller kryptografisk integritetsattest.

En likadan posträkning bevisar inte att en extern källa varit transaktionellt oförändrad. Källspecifika krav på paginering, ID-integritet, transfer limits och manifestkontroll måste därför vara uppfyllda innan en leverans får märkas `complete`.

## 3. Baslinje och händelseklassning

- Första kompletta snapshoten etablerar baslinjen. Den skapar **inga** kundhändelser och inga retroaktiva larm.
- Efter etablerad baslinje ger ett nytt stabilt `source + source_id` en `first_seen`-händelse.
- Samma identitet med ändrad `content_hash` ger `changed`.
- Samma identitet och hash ger ingen händelse (oförändrad observation/touch).
- Geometriförändring ingår i innehållshashen och klassas som `changed`; den får inte döljas genom en separat geometriidentitet.
- Frånvaro i en senare snapshot ger **aldrig** `removed`, `deleted`, `cancelled` eller genomförd avverkning. Den kan endast bli en intern granskningssignal efter källspecifik verifiering. En framtida frånvaromodell kräver separat evidens för explicit tombstone/återkallelse från källan och ett eget beslut.
- En ändring i attribut eller geometri är inte automatiskt en ny avverkningsanmälan.

## 4. Tidssemantik och proveniens

Varje händelse skiljer på:

- `detected_at`: när Skogskoll först kunde härleda händelsen från en godkänd jämförelse,
- `source_event_at`: källans händelsedatum, om dess semantik är verifierad,
- `source_published_at`: källans publiceringsdatum, om det finns och är verifierat,
- `snapshot_captured_at`: när snapshoten hämtades.

Saknade eller oklara källdatum lämnas null; de får inte ersättas med insamlingsdatum. Händelsen ska kunna spåras till source, product, layer, source_id, snapshot_id, run_id, content_hash och rights_evidence_ref.

## 5. Kundvisningsgrind

En tekniskt åtkomlig observation är inte automatiskt kunddata. Kundhändelser får skapas endast när den exakta produkten/lagret har `customer_visibility = approved` och en icke-tom `rights_evidence_ref`. Alla andra statusar innebär fail-closed: ingen kundhändelse.

Rättighetsgrinden är separat från teknisk jämförbarhet. En jämförbar snapshot kan därför vara användbar för intern kvalitetssäkring men inte för kundvisning.

## 6. Föreslaget event-envelope

```json
{
  "event_id": "deterministic-or-persisted-id",
  "event_type": "first_seen | changed",
  "detected_at": "2026-11-22T12:00:00Z",
  "source_event_at": null,
  "source_published_at": null,
  "snapshot_captured_at": "2026-11-22T12:00:00Z",
  "source": "source.key",
  "product": "product.key",
  "layer": "layer.key",
  "source_id": "stable-source-id",
  "snapshot_id": "snapshot-id",
  "run_id": "run-id",
  "content_hash": "sha256",
  "rights_evidence_ref": "docs/source-rights-reviews/evidence.md"
}
```

Detta är ett domänkontrakt, inte ett löfte om att alla fält redan finns i befintliga tabeller. Persistens-/API-mappning ska göras separat efter inventering av faktiska manifest och migrations.

## 7. API-yta – föreslagen, ej implementerad

Kundens läs-API bör senare exponera en autentiserad, paginerad vy, exempelvis:

- `GET /v1/feed?watch_area_id=…&day=YYYY-MM-DD&cursor=…`
- `GET /v1/feed/events/{event_id}`

Svaret ska innehålla event-envelope, matchat bevakningsområde och kartgeometri eller referens till godkänd geometri. API:t ska filtrera på användarens behörighet och källans kundvisningsstatus på serversidan. Webbläsaren får aldrig anropa källornas worker eller använda service-role-nyckel.

Dagval ska baseras på `detected_at` (Skogskolls upptäcktsdag). Källans händelsedatum och publiceringsdatum visas som separata metadata, inte som ersättning för upptäcktsdag.

## 8. Acceptanskriterier före riktig feed

- Samtliga jämförbarhetsvillkor testas positivt och negativt.
- Första baslinjen ger noll kundhändelser.
- Partial/failed/unknown status ger noll kundhändelser och ingen frånvarosignal.
- Byte av källa, produkt, lager, täckning, schema eller identitetsversion stoppar jämförelsen.
- Oförändrad hash ger ingen händelse; ändrad hash ger `changed`.
- Frånvaro kan inte skapa borttagningshändelse.
- Saknad/ej godkänd rättighet eller evidens stoppar kundhändelser.
- Händelser har full proveniens och separata tidsfält.
- Persistens, API, auth/RLS och PostGIS verifieras i separat testprojekt innan aktivering.


## 9. Offline-kandidat för nationellt avverkningsarkiv (2026-12-19)

[Adapter](../skogskoll/src/national-archive-envelope-adapter.mjs) återanvänder buildComparabilityKey utan att imitera worker-rader. Endast manifest schema 2 med exakt nationell produkt/scope, avstämda positiva counts, stabilt dubbelt ID-inventory, noll unresolved/duplicate/unexpected, transfer-limitkontroll och daterad arkivhead med SHA-256 accepteras. Den kräver matchande read-only restore_state-rapport (exakt snapshot, tidsstämpel, path, count och canonical hash) och separat granskad snapshot-specifik proveniens med exakt archive-/state-hash, run/attempt, produkt, endpoint/lager, scope samt query/schema/identity-version. Ingen default från dagens kod för historiska körningar; archive-schema är namespaced och run-ID skiljer inte omförsök från samma insamlingsrun. Rapport och proveniens är trusted inputs, fältmatchning verifierar varken signatur, payload-hash eller rättighetsunderlag; ingen ny restore-/collector-implementation. Ogiltig/saknad evidens ger envelope=null, inte noll poster. En tekniskt godkänd envelope har alltid customer_visibility=not_assessed och rights_evidence_ref=null; inte ens indata med approved kan ändra detta. Ingen record mapping, runtime, baslinjepersistens eller kundpublicering. Faktiska payloads och historisk endpoint/query/identity-proveniens återstår att avstämma via befintlig offline audit innan verklig jämförelse.


## 10. Strikt offline record-normalisering (2026-12-19)

[Python-kandidat](../scripts/national_archive_record_normalizer.py) konsumerar JSON-avkodad, redan återställd state + trusted restore_state-rapport (ingen egen hämtning/restore). Kontrollerar exakt käll-/scope-/count-/snapshot/time/säkerhetsmetadata, återberäknar befintlig producer-canonical SHA-256, avvisar mismatch/NaN/Inf. Kräver GeoJSON Feature och grundläggande Polygon/MultiPolygon-container, inte full geometri-/CRS-/topologivalidering. Positiva kanoniska numeriska id/OBJECTID, båda om närvarande ska överensstämma; avvisar dubbletter och osäkert Beteckn-fallback (striktare än ursprunglig producent). Hela råa feature hashad med befintliga canonical_hash, ingen omprojektion, inget fälturval eller formatekvivalensgissning. Resultat stabilt sorterat source_id/content_hash, båda source-datum null även vid råa Avvdatum/Inkomdatum; inget råinnehåll returneras. Representation/attribut/geometry-ändring kan konservativt ge ny hash; ingen tolkning om faktisk avverkning. Versioner `national-objectid-strict-v1` och `national-full-feature-python-canonical-v1` är separata kandidatkontrakt, inte identiska med producentens historiska fallback. Inget partiellt resultat vid fel. 10/10 syntetiska Python-testmetoder lokalt. Ingen runtime wiring, geometri-/identity-stabilitet på verklig kohort, rättighetsbeslut eller händelsepersistens verifierad. Nästa: binda kandidatversionerna och normaliseringsreceipt till envelope i syntetiskt gränsöverskridande feedprov; verkligt arkiv först separat audit av ID/format/topologi/datum, inga kundlarm.


## 11. Offline receipt- och feed-bindning (2026-12-19)

Ny Node-only offline-bindning `skogskoll/src/national-archive-record-binding.mjs` med Python-normaliseringsreceipt från `scripts/national_archive_record_normalizer.py`. Exakt snapshot/time/state-hash/count/version, strikt sorterade unika positiva kanoniska numeriska ID, SHA-256 och null-datum; row-digest omräknas med Python-kompatibel canonical JSON för den begränsade ASCII-radstrukturen. Kandidatversionerna binds till schema/identity och befintlig comparability key räknas om. Fel avvisar hela resultatet; båda sidor binds innan befintligt feed-kontrakt anropas. Receipt är trusted input; digest är konsistenskontroll, inte signatur/autentisering eller Node-verifiering av råpayload. Verklig Python-normalisering via subprocess enbart på syntetiska fixtures; 41/41 riktade Node-tester (6 nya), 10/10 Python-regressioner lokalt. Positiv feed-test använder uttryckligen syntetiska testkopior med godkänd rättighetsstatus; första baslinjen tyst, ny/ändrad/saknad klassificeras utan falsk borttagning. Ordinarie bound feed alltid rights HOLD (not_assessed/null), även om caller skickar approved. Ingen browser/runtime wiring, workflowändring, persistens, ny datainsamling eller live/Azure/kostnad.

Nästa: avgränsa offline recordcensus (ID/format/duplikat, geometri/CRS/topologi, datumsemantik) och definiera fail-closed evidens/testfixture innan separat godkänt scope för faktiskt arkiv. Verklig recordcensus, andra jämförbara snapshot, rättigheter, beständig baslinje/serverfilter, verklig tvåkontos-RLS, browser 0/8, kart-/historiksynk och aviseringar kvarstår.


## 12. Aggregerad offline census (2026-12-19)

Ny [offline census](../scripts/national_archive_record_census.py) återanvänder normaliserarens exakta validering av trusted restore-rapport, nationellt scope, snapshot/time, count, canonical state-SHA och read-only-flaggor. Hela kohorten summeras i fasta kategorier: id/OBJECTID/konflikt/fallback, duplikatgrupper och extra poster, formatkandidat/malformed properties, Polygon/MultiPolygon ringstruktur (2D, slutning, minst tre distinkta punkter) och global lon/lat-intervallkontroll under antagande; förekomst av CRS-deklaration utan tolkning; Avvdatum/Inkomdatum representationsklasser från GeoJSON properties (ingen ArcGIS attributes-normalisering). Inga råa ID, koordinater, datumvärden, feature-hashlistor eller exempel returneras. Explicit max_records/max_positions; fel/budgetöverskridande ger inget partiellt resultat. Begränsningarna är inte byte-/RSS-/CPU-/nesting-/deadline-grindar: indata redan avkodad, full state-hash före geometry-scan. Census complete betyder att samtliga poster inventerats, inte att kvalitet är godkänd. Bow-tie kan passera ringstruktur; faktisk topologi, CRS/axelordning, datumsemantik och ID-stabilitet mellan snapshots fortfarande not_assessed. Resultat alltid HOLD, customer_visibility=not_assessed, rights_evidence_ref=null; inte kopplat till runtime/feed. 21/21 lokala Python-testmetoder (11 nya, 10 regressioner), 41/41 riktade Node-regressioner, YAML OK. Befintlig customer-UI-workflow kör nu explicit de syntetiska Python-testmetoderna, med paths för normaliserare/census/producer/test; ingen ny workflow eller dependency.

Nästa: separat offline syntetisk topologi-/CRS-grind med verifierad geometriimplementation och uttrycklig provenance; dokumentera resursgränser (lokal bytes/RSS/deadline) för eventuell verklig, ägargodkänd census av exakt befintligt arkiv. Ingen faktisk payloadcensus, andra jämförbara snapshot, kundrättighet, beständig baslinje/serverfilter, verklig tvåkontos-RLS, browser 0/8, kart-/historiksynk eller aviseringar verifierade. Ingen live/Azure/ny åtkomst/kostnadsåtgärd.


## 13. Villkorad planär topologi (2026-12-19)

Ny [offline topologikandidat](../scripts/national_archive_record_topology.py) återanvänder `validate_restored_state` och census 2D ringstruktur. Obligatorisk independently reviewed trusted CRS-pin med exakt snapshot/time/state-SHA/count, producer-revision/evidensdigest, OGC:CRS84/lon-lat/GeoJSON/query outSR=4326. Hashmatchning verifierar konsistens, inte evidensauth eller verklig axelordning; 4326-request ensam räcker ej. Explicit CRS/spatialReference på state/collection stoppar, per feature/geometry ger not_assessed; inget tyst överskrivande av CRS. Ambigua antimeridian-/polutbredningar och ej godkänd struktur/format not_assessed. Befintlig pinnad Shapely 2.2.0/GEOS används (utsatt package-version checks, GEOS-version rapporteras, ej binary attestation), endast planär `is_valid`, icke-tom geometri och positiv finit area, ingen transform/reparation/payloadoutput. Aggrerade fasta counters valid/invalid/not_assessed, komplett observation är inte ett kvalitetsgodkännande; enginefel/budgetöverskridande ger inget partiellt resultat. Kontrollerar inom en record, inte överlapp mellan skilda records eller geodetisk topologi; verklig CRS/axelordning fortfarande not_assessed. Max records/visiterade positioner ej hard byte/RSS/CPU/deadline. Rights alltid HOLD, ingen runtime/feed-wiring.

29/29 lokala Python-testmetoder (21 regressioner + 8 nya kontrakttester med privat adapter-fixture). Lokal oberoende system GDAL 3.10.3/GEOS 3.13.1 verifierade 9/9 syntetiska geometrier och aggregering 3 valid/6 invalid/HOLD via testadapter. Shapely saknas lokalt; production-adaptern avvisar utan dependency. Exakta två nya Shapely-testmetoder (nio geometrifall + aggregate) väntar hosted CI; befintlig GeoPackage QA-workflow kör dem med redan pinnade `requirements-lantmateriet-qa.txt`, ingen ny dependency eller workflow. YAML OK. Inget faktiskt arkiv läst.

Nästa: bygg/testa avgränsad lokal resurs- och rapportgrind (input bytes, RSS, deadline, processavbrott, endast aggregate receipt) inför separat ägargodkänt exakt befintligt arkivscope. Verkligt arkiv, källans CRS/datumsemantik/ID-stabilitet, andra jämförbara snapshot, kundrättighet, beständig baslinje/serverfilter, verklig tvåkontos-RLS, browser 0/8, kart-/historiksynk och aviseringar kvarstår. Ingen live/Azure/ny åtkomst/kostnadsåtgärd.


## 14. Bunden lokal resurs- och rapportgrind (2026-12-19)

Ny [Linux offline resurskandidat](../scripts/national_archive_record_resource.py) för explicit betrodd redan lokal JSON-export, ingen CLI/default-path/hämtning/restore. Parent kräver exakt expected bytes/SHA, restore snapshot/time/count/state-SHA, positiva explicita policygränser (kandidatmax 1 GiB input, 8 GiB address space, 120 s, 200000 records, 100000000 positioner), optional exakt trusted CRS-pin. Spawn en direkt daemon-child, O_RDONLY/O_NOFOLLOW sista vägkomponent/O_NONBLOCK, fstat före/efter regular file, bounded 64 KiB reads exakt bytes, fil-SHA, strict UTF-8/JSON utan dubbla nycklar eller nonfinite; full state-hash via befintlig census och optional topologi. Inga writes i källan; betrodd lokal katalog, ej sandbox eller ägarbehörighet. Child RLIMIT_AS (hard virtual address space efter spawn, inte fysisk RSS-gräns); /proc sampled child RSS efter worker-ready som tidig stoppsignal och Linux /proc/self/status VmHWM sedan spawn-exec före receipt (ej whole-process-tree/parent/full-lifecycle/hard continuous RSS); numerical threads satta till 1 före optional import. Parent monotonic deadline inkl start, terminate/kill med separat grace och bekräftad direkt-child exit. Ingen retry; OS schemaläggning/cleanup ej hard realtime. Fixed-size shared numeric packet med digest, inga deserialiserade child objects, inga raw IDs/coordinates/date values/paths eller exceptiontext; kontroll av count-summor, identitet/digest, budgets och timely clean exit före aggregate receipt. Digest konsistens, inte autentisering; status COMPLETE betyder fullständig observation, alltid HOLD. Census-only topology=null (inte noll); optional pinned engine conditional, ingen kundfeed. Max positions per census/topologi-steg, inte summan av två scanningar.

35/35 lokala Python-testmetoder (21 regressioner + 14 nya). Verkliga lokala child-tester för byte/filhash/pin, symlink/FIFO, dubblett-JSON, positionbudget, faktisk MemoryError under RLIMIT_AS, RSS-threshold, partial/corrupt packet, crash efter full packet, blockerad exit och SIGTERM-ignore/kill. Syntetiskt skaltest 133809 enkla trianglar, 25201961 bytes, 535236 positioner, child VmHWM 259452928 bytes, sampled child RSS 259293184 bytes, 5675 ms (en separat lokal körning; 133809-fixture även i testsuite). Ej verklig arkivkapacitet, ej topologisk skaltest. YAML OK. Befintlig UI-workflow kör core/resursfixture, befintlig GeoPackage QA-workflow utökad med en sammanfogad pinned Shapely spawn-testmetod (lokalt Shapely saknas, tidigare [pinnad Shapely-spawn CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50534457810) success, slutlig CI återstår). Ingen ny dependency eller workflow.

Nästa: ägarbeslut om exakt redan lokalt tillgänglig återställning/scope och körmiljö för verklig census; Linux-kandidat eller separat verifierad Windows-resursgrind om privat Windows används. Godkänn faktiska input byte SHA/size, state-pin, resursbudget och lokal temporär hantering innan en verklig körning. Historisk referens `20261202T180727Z` 133809 poster, inte live; ingen ny hämtning/restore godkänd. Verklig CRS/datumsemantik/ID-stabilitet, andra jämförbara snapshot, rättigheter, beständig baslinje/serverfilter, verklig tvåkontos-RLS, browser 0/8, kart-/historiksynk och aviseringar kvarstår. Ingen live/Azure/ny åtkomst/kostnadsåtgärd.

CI-korrigering #1882: [Snapshot storage #1898](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50534457773) hade 1 failure på 3640 tester (2 skipped): `test_exact_input_aggregate_and_no_write` REJECTED. Reproducerat med resident parent 205783040 bytes och oförändrad child RSS-cap 128 MiB; exit 0 och sampled child ca 19 MB, tidigare ru_maxrss kunde ärva fork-förälderns peak. Nu child `/proc/self/status` VmHWM (sedan exec) och receipt markerar mätbas; sampled RSS börjar först efter worker-ready. Saknad/ogiltig VmHWM stoppar. RLIMIT_AS, RSS-cap, deadline, digest/packet och HOLD oförändrade. Regression håller 160 MiB resident i parent och kräver COMPLETE under samma child-cap; 35/35 riktad lokal suite inkl skala. Ny CI inväntas; tidigare UI och GeoPackage success. Mätningen är fortfarande kernel-reported high-water vid receipt, ej continuous hard RSS eller hela processlivscykeln.

## 2026-12-19 – Verklig historisk census verifierad; CRS-proveniens granskad (HOLD)

[#1888](https://github.com/dahlinrobert-lgtm/Skog/pull/1888) mergad `bc839c04a68f009dd5b32fdcbf3e5f8f7fd1c31b`. [UI #50542023324](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50542023324) och [snapshot #1913](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50542023363) success. Ägaren körde [National historical archive census #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50542374110), job [155952882538](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50542374110/job/155952882538) success inkl. restore/census och artifact upload. Ingen ny dispatch eller hämtning/restore i detta uppföljningssteg.

- Exakt aggregerat [kvitto](NATIONAL_ARCHIVE_CENSUS_RECEIPT_20261219.json) bevaras i dokumentation: artifact [17332175345](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50542374110/artifacts/17332175345), ZIP 1280 bytes, SHA-256 `5ae74174aee9ba24040991c16156a22cc0c1ad0c0d373b9893b5d1e401e74bcd` verifierad mot GitHub metadata; enda medlem `national-census-receipt.json`, 2476 bytes SHA-256 `ad0e6271a7d1f7eeb1bb8d3511a83700b33fa3bb598ff39065d302d8bf13c015`. Ingen rå export eller per-postdata bevarad. Snapshot `20261202T180727Z`, canonical state SHA `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`, analysis revision enligt ovan, archive revision `87989c3b653ec59db8e9b67b6a8baf30b381b4cf`. Export 319998857 bytes SHA-256 `b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2` exakt samma i restore och census. COMPLETE/HOLD, 133809 poster / 6417145 positioner.
- Alla 133809 GeoJSON Feature; `id` och OBJECTID överensstämmer enligt census, inga dubblettgrupper, extra dubblettposter, identitetskonflikter, malformed properties eller avvikande format. 114249 Polygon + 19560 MultiPolygon strukturellt OK; 0 saknade/unsupported/invalid_structure/out_of_range. Detta är struktur och globala intervall, inte topologisk giltighet eller geolokaliseringsbevis. Avvdatum saknas i alla 133809 och Inkomdatum integer i alla 133809 (representation, inte datumsemantik). CRS-deklaration collection=false/records=0; topology=null, faktisk axelordning/geodetisk/cross-feature/cross-snapshot och kundsynlighet ej bedömda, rights null. Ingen ny baslinje eller larm.
- Restore 177405 ms, child VmHWM 5589655552 bytes, samplad RSS 5590052864 bytes (ca 86,8 % av 6 GiB cap); census 35425 ms, VmHWM 2408718336 bytes, sampled RSS 2388721664 bytes. Inom explicita gränser i denna faktiska körning; ingen hard/continuous RSS eller garanti för ny körning/topologi. 
- Historisk proveniens: manifest blob `ba0a90671f0ac33802a8630f54f50f04111fba2d` anger run 46935593703 attempt 1; [archive job 143656508570](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46935593703/job/143656508570) success, checkout log `31390905d01382e312617d69bf9fabe43e07b5af`. [Exakt producerkod](https://github.com/dahlinrobert-lgtm/Skog/blob/31390905d01382e312617d69bf9fabe43e07b5af/scripts/monitor_national.py#L376-L392) blob `20ac69986977ea690a553356a1bdc76a4eae7f65`: objectIds batch med returnGeometry=true, returnTrueCurves=false, outSR=4326, f=geojson; fallback json möjlig. Logg och manifest batch_diagnostics jämförda som JSON (nyckelordning ignorerad): exakt samma 536 rader; alla response_format=geojson, 1 attempt, requested=returned=unique per batch, matchande ID-digest, 0 saknade/oväntade/transfer-limit; totalsumma 133809, ingen per-ID retry, 2 stabila inventory-checks. Full insamling av featureobjekt och canonical full-state hash före delta i producerkod, matchande state hash efter restore. Inga per-ID-värden eller batch-digests kopierade till detta dokument.
- [RFC 7946 §§3.1.1,4](https://www.rfc-editor.org/rfc/rfc7946.html) beskriver WGS84/CRS84 med longitude före latitude. [Esri Query (Feature Service/Layer)](https://developers.arcgis.com/rest/services-reference/enterprise/query-feature-service-layer/) anger RFC 7946-kompatibel GeoJSON med outSR 4326 från version 10.8. Detta styrker avsedd CRS/axelordning för just snapshoten men historisk tjänsteversion och faktisk serverkonformans/koordinatsemantik har inte verifierats oberoende. Avsaknad av CRS-deklaration är förenlig med RFC 7946, inte i sig bevis. Ingen trusted CRS-pin utfärdad eller topologi körd; inte tillåtet att sätta pin från format/extent ensamt.
- [Fem nya offline evidenstester](../tests/test_national_archive_record_historical_evidence.py) 5/5 lokalt: exakt receipt-bytes, snapshot/state/exports/resources, samstämmiga aggregat, HOLD/null och mutation/partial reject. Befintlig UI-workflow tar testet och reagerar också på kvittofilen. Hosted CI väntar. Ingen ny runtime-/kundkonfig, extern källa eller Azure.

Nästa: oberoende historisk tjänsteversions-/CRS-konformansgranskning (befintliga historiska metadata eller bekräftelse från källägaren; ingen ny live-hämtning utan separat beslut). Om bevis tillräckligt, skapa snapshot-specifik granskad CRS-pin och separat ägargodkänd resursbegränsad topologikörning med exakt export-SHA/state, efter kontroll av faktisk återställningsmarginal. Annars HOLD för topologi och fortsätt andra verifieringsgrindar utan att påstå verklig topologisk kvalitet. Datumsemantik/ID-stabilitet, andra jämförbara snapshots, rättigheter, beständig baslinje/serverfilter, verklig tvåkontos-RLS, webbläsaracceptans 0/8, kart-/historiksynk och aviseringar kvarstår. Ingen omkörning av #1.


## 2026-12-19 – Historiskt CRS-underlag från två tidigare diagnostikkörningar; separat granskningsgrind (HOLD)

[#1893](https://github.com/dahlinrobert-lgtm/Skog/pull/1893) mergad `f4b2ba464a1c2b1dce94bde3a016b6bb2c55ffeb`; slutlig [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50543754830) och [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50543754972) success. Tidigare census #1 och dess bevarade kvitto oförändrade. Sökning i befintliga GitHub-dokument, kod och tidigare diagnostik gav två faktiskt observerade närliggande källmetadata; inga nya anrop mot Skogsstyrelsen.

- [Metadata/ID-only run #46197560336](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46197560336), [artifact 15283289752](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46197560336/artifacts/15283289752): ZIP 1788 bytes SHA-256 `2bf6b8c63352618cf111c3aff0b90bd34548ff8a68a8780ea308df4edb8a0413` verifierad, enda JSON 5315 bytes SHA-256 `ab7d58595affaa01f3b03e4a76bf2da0832bf52956b7e4fefda48b9c3b50d0f2` [exakt bevarad](NATIONAL_ARCHIVE_CRS_SERVICE_METADATA_20261128.json). 2026-11-28 22:38:04.056 UTC, exakt samma MapServer/0 som senare producent, service currentVersion=11.1, polygonlayer OBJECTID, Inkomdatum esriFieldTypeDate, globalIdField/editFieldsInfo/dateFieldsTimeReference=null, datesInUnknownTimezone=false. Servicebeskrivning anger senaste publicering 2025-09-03; inte bevis om oförändrad drift mellan mätningarna. Ingen feature/koordinat/ID-lista i artifact.
- [Bounded feature-batch diagnostic #46198304057](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46198304057), [artifact 15284890340](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46198304057/artifacts/15284890340): ZIP 1150 bytes SHA-256 `9150514e26f4e32a2c275df1d9119187714f6d98282b7c8769f0c4c6eddb8a45` verifierad, enda JSON 2264 bytes SHA-256 `bac4b9375b372b8a97f8846ea60d18d1531663b5dd651d019cc5e6435f604a09` [exakt bevarad](NATIONAL_ARCHIVE_CRS_BATCH_METADATA_20261128.json). 2026-11-28 22:47:23.647183 UTC, exact layer, metadata currentVersion=11.1; 400 records i två identiska pass, 4 batchar per pass, alla checks true, 133471 ID före/efter. Layer metadata objectIdField=null i just denna rapport, inte nytt identitetsbevis; annan rapport anger OBJECTID. Endast aggregerad rapport utan råa ID/attribut/koordinater. Två diagnostikkörningar, inte två olika källägare eller bevis för andra snapshoters ID-stabilitet.
- Kombinationen av de två faktiskt observerade versionerna 11.1, tidigare #1893:s exakta producer-/manifest-/loggbevis (outSR=4326 och 536/536 GeoJSON) och [RFC 7946](https://www.rfc-editor.org/rfc/rfc7946.html)/[Esri Query](https://developers.arcgis.com/rest/services-reference/enterprise/query-feature-service-layer/) stärker avsedd CRS84/longitude-latitude. Båda metadataobservationerna är dock cirka fyra dagar före exakt snapshot `20261202T180727Z`, inte samtidig version eller oberoende koordinatkontroll. Ingen explicit historisk source-owner/evidence confirmation för exakt tid hittad i sökta underlag. Topology fortsatt null, faktisk axelordning ej bedömd, rights HOLD. Inkomdatum är datumfält, inte verifierad ändrings-/avverkningstid; inget global ID-besked för identitetsstabilitet.
- Ny ren offline [CRS review gate](../scripts/national_archive_record_crs_review.py) binder de två historiska metadata-JSON och census-kvittot till exakt byte-SHA, ger HOLD utan pin. Separat trusted caller kan efter oberoende evidensgranskning tillföra explicit source-owner confirmation eller reviewed historical capture, exakt layer/snapshot/state/export-SHA/producer, historiskt täckande UTC-intervall, numeric service version >=10.8, CRS84/lon-lat/geojson/outSR4326 och uttrycklig faktisk koordinatsemantik. SHA för separata evidensbytes (max 64 KiB) måste matcha claim och vara annan än tidigare receipts. Claim canonical digest binder även evidens-SHA till kandidat i befintligt topology-pin-format. Ingen saknad/nearby evidence kan ensam ge pin, ingen dispatch/integration; även syntetiskt positiv claim ger bara HOLD-kandidat för manuell acceptans. Trusted human caller och oberoende källkontroll är uttryckliga förutsättningar: byte-/claim-hash autentiserar inte källa eller påstående, godtyckliga fabricerade claims kan inte uteslutas kryptografiskt. Ingen faktisk claim tillförd.
- 55/55 riktade lokala Python-testmetoder (47 tidigare + 8 nya). Verkliga tre pinned aggregerade metadata/receipt-filer, syntetiska review-claims: scope/byte/time/version/axel/evidence negative, near-date självcertifiering avvisas, kandidat HOLD. Befintlig UI-workflow tar testet och reagerar på båda metadatafilerna; hosted CI återstår. Ingen ny runtime-/kundkonfig, datahämtning, restore, live-/Azure-åtgärd.

Nästa: ägaren kan inhämta bekräftelse från Skogsstyrelsen utan nytt maskinellt anrop: ”Kan ni bekräfta att GeodataportalVisaAvverkningsanmalan/MapServer/0 den 2 december 2026 omkring 18:07 UTC använde ArcGIS Server 10.8 eller senare (vilken version), och att POST Query med f=geojson, outSR=4326 returnerade RFC 7946/WGS84/CRS84 med faktisk longitud först, latitud därefter? Finns historisk versions-/konfigurationslogg eller motsvarande evidens som täcker denna tid? Bekräfta gärna vad Inkomdatum representerar och om OBJECTID är stabilt mellan separata fulla inventeringar.” Inget skickat. Utan tillräckligt historiskt bevis förblir topologi HOLD. Fortsätt parallellt med oberoende syntetisk beständig baslinje/serverfilter och övriga kundresegrindar; ingen ny faktisk topologikörning, ny historisk restore eller kundrelease utan separat scope- och ägarbeslut.


## 2026-12-19 – Beständig syntetisk baslinje och atomiskt förändringskvitto (offline)

[#1897](https://github.com/dahlinrobert-lgtm/Skog/pull/1897) mergad `badf1cfd7b77b778e249f29c3dcf125f15ba9373`; slutlig [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50544602366) och [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50544602376) success. CRS-review HOLD oförändrad; ingen faktisk pin, topologi, restore eller ny datainsamling.

- Inventerat befintlig [Supabase schema](../skogskoll/db/schema.sql), [003 atomiska page commits](../skogskoll/db/migrations/003_atomic_page_commit.sql), [005 immutable snapshot_envelopes](../skogskoll/db/migrations/005_snapshot_envelope_registry.sql), [004 matchning](../skogskoll/db/migrations/004_watch_area_matching.sql) och [006 grants](../skogskoll/db/migrations/006_explicit_api_grants.sql). Befintlig observation/history/scan/envelope registry och separat målarkitektur för serving-lager förblir auktoritativa; inget nytt produktionsschema, migration, collector eller datalager införs. Ingen live Supabase-inspektion eller ändring.
- Ny [test-only Node SQLite-fixture](../skogskoll/tests/fixtures/durable-baseline-fixture.mjs) i temporär betrodd lokalkatalog, ej runtime/browser. Explicit create (wx), ingen implicit reinit om fil saknas; Node built-in DatabaseSync, DELETE journal/synchronous FULL, BEGIN IMMEDIATE och append-only commitrad med snapshot/run unique, exact predecessor head, canonical payload och events, SHA-chain, SQL triggers mot update/delete. Head hämtas från senaste verifierade commitrad; re-open/replay verifierar hela begränsade historiken inkl. exakt payload/result/hash och återskapar eventklassning. Explicit expected-head CAS, exakt replay silent (lästa historikevents kvar), återanvänt snapshot-ID med annat innehåll eller run-ID med annan snapshot nekas; ingen automatisk ombasering vid scopeändring.
- Återanvänder befintliga buildComparabilityKey/buildFeedEvents, inga nya klassningsregler i produktionskoden. Endast synthetic: source, fixture.invalid endpoint, fixture-only rights, full worker envelope, positiva avstämda counts och explicit normalized records SHA, strikt unique ID/hash/null source dates. Inga tomma snapshot-baser (konservativ testpolicy, inte slutlig produktsemantik), max 10000 records/snapshot och 64 snapshots. Första godkända baslinjen tyst; partial/failed/rights mismatch/invalid count/hash/ID/stale/head/old capture/incompatible scope stoppar utan uppdatering. Nya/ändrade kandidathändelser och baseline-head committas i samma SQLite-transaktion; deterministic event-ID SHA-256 av eventfält, ingen extern outbox/delivery.
- Förslag till konservativ gap-policy i fixture: jämför endast mot direkt föregående kompletta snapshot, bevara all tidigare ID-historik. Frånvaro ger ingen borttagning. När tidigare känt ID återkommer efter lucka undertrycks classifierns first_seen (även vid hashändring under luckan); ingen ny anmälan påstås pga återkomst. Fortsatt kontinuerligt observerad senare hashändring kan ge changed. Policy behöver separat produkt-/källbeslut före runtime, ingen bevisad verklig ID-stabilitet.
- 41/41 riktade lokala Node v24.24.0 testmetoder (12 nya + 29 befintliga feed/adapter/syntetisk kundresa), inkl. faktisk separat child-process exit 77 efter INSERT före COMMIT, reopen till exakt föregående head, retry en gång, två konkurrerande faktiska skrivarprocesser med samma CAS (en commit, en stale-head), explicit rollback/SQL immutability, manipulerad result rad efter triggerbypass avvisas, replay/duplicate/reappearance och misslyckad första baseline. Första [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50545518574) på Node 22 gav 154/154 (inkl. samtliga 12 SQLite-tester); [source probe #446](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50545518643) på Node 20 gav 142 godkända + ett importfel `ERR_UNKNOWN_BUILTIN_MODULE` för `node:sqlite`. SQLite-testet flyttat till `skogskoll/tests/sqlite/durable-baseline-fixture.test.mjs` och körs explicit i befintlig UI-workflow (Node 22), medan den gemensamma top-level-globen och Node 20-källproben är oförändrade. Inga testfall borttagna eller hoppade över i Node 22. Lokal omkörning med separata kommandon på Node 24: 29/29 + 12/12. Ny hosted CI på rättat head återstår; inga nya dependencies/workflows eller ändringar av live-probe.
- Avgränsning: trusted filesystem och caller, maxgränser på record/snapshot-count inte byte/RSS/runtime-garanti. Lokal SHA-chain upptäcker inkonsistens, inte autentisering/extern high-water eller koordinerad rollback av en äldre giltig DB, inte hard powerloss/remote/distributed transaction guarantee. Endast syntetiska rader, ingen faktisk nationell skala, ingen production deployment eller migration; rättighetsstatus i fixture är aldrig verklig rättighet. Ingen auth/RLS, spatial owner filtering, server API, verklig kundfeed eller avisering. Ingen parallell auktoritativ historik.

Nästa: syntetisk server-side owner-/right-filter över persistenta candidates och watch-area metadata, deny cross-owner/disabled/rights-revoked, kontrollera historik- och map-paritet med stabila event-ID, därefter separat målarkitekturmappning av befintlig snapshot registry/serving och verifierad tvåkontos-RLS i godkänd testmiljö. Verklig CRS/topologi, datumsemantik/ID-stabilitet, jämförbara snapshots, rättigheter och browseracceptans kvarstår. Ingen live/Azure/Supabase eller kundpublicering utan separat godkännande.

## 2026-12-19 – Syntetisk serverbaserad ägar- och rättighetsgrind för beständiga feedkandidater

[#1901](https://github.com/dahlinrobert-lgtm/Skog/pull/1901) mergad `913d0f0ea6503d0f6413f9c6f4ae986c83d6c08d`; slutlig [source probe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50546107412) och [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50546107422) success. Inventerat befintligt [schema](../skogskoll/db/schema.sql) (auth.uid() = user_id på watch_areas/alert_events), [004 PostGIS-matchning](../skogskoll/db/migrations/004_watch_area_matching.sql) (service_role-only RPC) och [006 grants](../skogskoll/db/migrations/006_explicit_api_grants.sql) (interna observations-/snapshot-tabeller ej browserläsbara). Inga ändringar av SQL, grants eller produktionsarkitektur.

- Ny [test-only serving fixture](../skogskoll/tests/fixtures/customer-feed-serving-fixture.mjs) läser exakt verifierad beständig SQLite-historik från #1901, inte caller-supplied eventlista. Trusted server-callbacks modellerar autentiserad principal, klocka och aktuell policy; request tillåter endast watch_area_id plus event_id för detalj. Ingen klientvald ägare, rättighet eller tid. Ägarskap, enabled, area revision/owner/event-ID-bound positiv syntetisk match, area creation <= detected_at och exakt aktuell source/product/layer + approved + samma rights_evidence_ref samt giltighetsintervall vid upptäckt och läsning krävs för release. Ingen retroaktiv backfill före område eller rättighet (konservativ testpolicy, inte slutligt produktbeslut). Överlapp ger samma event-ID per behörigt område, aldrig annan användares områden. Nytt/ändrat/överlåtet område använder inte gammal match; gamla events raderas inte när rättighet återkallas.
- List/detalj delar exakt release-predicate: ok + tom lista bara för ägt aktivt område med verifierad policy men inga synliga kandidater; främmande/saknat/inaktivt område och dolt/okänt event ger samma not_found. Ogiltig request/avsaknad av principal separata statusar; korruption, felande dependency, stale baseline-head, duplicate policy keys eller överskriden (20000) row-budget ger unavailable, inte falsk tom feed. Minimal allowlist event_id/watch_area_id/type/tider/source/product/layer, deterministisk ordning; inga hash-, rårecord-, andra ägare-, internmatch-, snapshot/run- eller rights-evidensfält. Ingen timing-side-channel-, pagination-, transport-/cache- eller rate-limit-garanti.
- 55/55 riktade lokala Node v24.24.0 testmetoder i vald testmirror (29 tidigare shared + 12 SQLite-baslinje + 14 nya serving), inklusive verkligt SQLite-reopen och ny commit som gör tidigare policyhead stale, två konton, overlap, list/detail parity, request injection, deny disabled/foreign/reassigned/stale revision, no match, revoked/missing/expired/mismatched rights, duplicate/malformed/missing state, generiskt fel, inga historiska larm/ändring av historik och projektion. Testet körs explicit i befintlig Node 22 UI-workflow; Node 20-källproben och shared glob oförändrade. Hosted CI på nya ändringen återstår. Inga nya dependencies.
- Avgränsning: ren offline testmodell, inte ett verkligt API, token-/JWT-/RLS-verifiering eller DB-session. Trusted synchronous policy snapshot + exakt baseline-head modellerar konsistens, inte atomisk distribuerad policyrevocation eller autentiserad policy/geometry evidence; matchreceipts är explicita syntetiska booleska bevis, inte faktisk PostGIS-geometrimatchning. Ingen riktig auth, CRS/topologi, rådata, Supabase/Azure, verklig kundpublicering eller avisering. Nationell CRS/topologi/rättighet fortsatt HOLD.

Nästa: syntetisk karta/historik/feed-paritet över exakt samma auktoriserade event-ID och snapshot-specifik geometri/matchbindning; jämför med befintlig service-only PostGIS-modell utan ny datainsamling. Därefter separat målarkitektur/API-persistensmappning och tvåkontos-RLS i separat ägargodkänd testmiljö. Verkliga rättigheter, jämförbara snapshots och full browser-/kundacceptans återstår.

## 2026-12-19 – Syntetisk karta/historik/feed-paritet med snapshotbunden geometri

[#1904](https://github.com/dahlinrobert-lgtm/Skog/pull/1904) mergad `f2ded9b166071ad1085020c1df245a31cc5352ef`; slutlig [source probe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50546946205) och [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50546946089) success. Inventerat befintlig [lokal geometry-match](../skogskoll/src/geometry-match.mjs), [watch-area preview](../skogskoll/src/watch-area-preview.mjs) och [004 service-role-only PostGIS RPC](../skogskoll/db/migrations/004_watch_area_matching.sql): RPC matchar aktiva aktuella observationer med ST_DWithin/ST_Intersects, inte en historisk snapshotversion. Ingen SQL-/runtime-/grantändring.

- Ny [test-only view fixture](../skogskoll/tests/fixtures/customer-view-parity-fixture.mjs) återanvänder #1904 owner/rights serving gate och #1901 verifierad SQLite-historik. Trusted, synchronously copied principal/clock/policy/geometry inputs; owner gate körs före geometry lookup, ny final serving gate efter matchning mot exakt baseline-head. Read-only snapshot-specific syntetisk geometry sidecar måste täcka varje beständig kandidat exakt en gång, med event_id, snapshot_id, run_id, source_id och recomputed content_hash som matchar faktisk committad fixture-record. Hash över versionerat synthetic geometry + revision_label, inte det riktiga arkivets record hash. Area revision binder owner/id/created_at och exakt kanonisk synthetic geoform. Ingen caller-supplied matched-bool eller aktuell observation får ersätta historisk eventgeometri.
- Avsiktligt smalt stöd: exakt 2D Point och enkel kanoniskt ordnad axelparallell rektangel-Polygon utan hål/wrap; rektangulär bevakningsyta matchas med befintlig lokala geometry-match; radius + Point med befintligt Haversine-preview. Radius + Polygon, point på rektangelgräns, andra geometrier eller malformed avvisas som unavailable (inte noll). Ingen generell topologi-/geodetisk-/PostGIS-paritet. Samma befintliga rights/owner/current-area predicates används även för historisk visning. En enda release-lista på vald UTC detected_at-dag (fixtureval, inte slutligt kundtidszonsbeslut) projiceras till feed, history, GeoJSON FeatureCollection och detalj med identiska stabila event-ID, ingen rå source_id, intern hash, snapshot/run eller rights-evidens i vyn. Felaktig/stale/duplicate/ofullständig geometry binding blockerar hela vyn; 2000 event/area-sidecar-row fixture-budget, inte produktionsprestanda.
- 69/69 riktade lokala Node v24.24.0 testmetoder i vald testmirror (55 tidigare + 14 nya), inkl. två separata historiska event för samma source-ID med olika geometri, två konton/overlap, list/history/map/detail exact parity, revocation utan historikradering, radius/rectangle, silent baseline, fel dag, invalid/injected request, output allowlist, malformed/stale/missing/duplicate binding, area revision/shape, actual SQLite-commit före och under geometry read som ger unavailable utan cached fallback. Befintlig UI-workflow kör explicit SQLite-test i Node 22; Node 20-källproben oförändrad. Hosted CI på nya ändringen återstår. Inga nya dependencies.
- Inget verkligt API, auth/JWT/RLS, producer-data, browser rendering, transport/cache/latens, distribuerad atomisk policyrevocation eller kundpublicering. Trusted synthetic geometry/rights inputs, inte verklig kommersiell rättighetsattest, inte verifierad fysisk/CRS-axelproveniens, inte produktions spatial match. Ingen live/Azure/Supabase eller ny datainsamling; nationell CRS/topologi/rättighet fortsatt HOLD.

Nästa: konkret offline målarkitektur-/API-persistensmappning mot befintlig snapshot registry, observation history och match-RPC (historisk geometry key/design, current-rights/owner gate, versionerad release-view och pagination/freshness); därefter separat testmiljö/ägarmandat för verklig tvåkontos-RLS, PostGIS och browseracceptans. Inga produktionsmigreringar eller liveåtgärder utan separat godkännande.

