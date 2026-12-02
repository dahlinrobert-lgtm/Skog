# PM-033 – Nationell insamlingsmotor för Skogsstyrelsens avverkningsdata

**Status:** Designfas. Ingen nationell insamling eller schemaläggning aktiverad.
**Issue:** [#888](https://github.com/dahlinrobert-lgtm/Skog/issues/888)
**Senast uppdaterad:** 2026-12-02

## Syfte
Etablera en gemensam, verifierbar metod för nationell insamling och historik av tre Skogsstyrelse-lager: planerade avverkningsanmälningar, utförda avverkningar och Samråd (punkt, linje, polygon). Nationell täckning ska bevisas separat per lager; en framgångsrik hämtning av ett lager får inte innebära att övriga betraktas som kompletta.

## Verifierat nuläge från main

| Källa | Nuvarande implementation | Begränsning |
|---|---|---|
| Planerade avverkningsanmälningar | `skogskoll/scripts/probe-source.mjs` | 3 × 100 poster, bounded QA-probe, `complete_scan=false`; inte fullständig insamling |
| Utförda avverkningar | `scripts/snapshot_completed.py` | En geografisk fråga runt Gräsmyr med 10 km radie; ingen nationell partitionering eller fullständig nationell pagination |
| Samråd | `scripts/collect_samrad.py` | Separat pagination för tre lager, exakt cirkelfilter i EPSG:3006, scope-hash och SHA-256-manifest; konfigurerad för en pilotgeografi |

Skogsstyrelsens brandområdesarkiv (`scripts/collect_skogsstyrelsen_burn_areas.py`) är en teknisk förebild: inventering av ObjectID, batchvis hämtning, avstämning av förväntade och returnerade ID:n, gzip-snapshot, append-only historik och PR-publicering. Dess borttagningslogik får inte kopieras till dessa lager utan separat källspecifik semantik och fullständighetsbevis.

## Målarkitektur

1. **Källadapter per lager:** URL, metadata, ObjectID-fält, geometri-/attributschema, maxRecordCount, stödda query-parametrar, edit-tracking och källans totalräkning.
2. **Nationell omfattningsdefinition:** använd full ObjectID-inventering när tjänsten stöder det. Annars partitionera geografiskt/administrativt med dokumenterade gränser och kontrollerade överlapp. Bevisa att partitionerna tillsammans täcker källans avsedda nationella scope.
3. **Batchhämtning:** begränsad batchstorlek, POST när URL-längd blir problem, timeout, retry/backoff och respekt för tjänstens belastningsgränser.
4. **Deduplicering och avstämning:** stabila tekniska ID:n; redovisa dubbletter, saknade/oväntade ID:n, geometri-/schemafel och totaler per partition. Bevara ursprungliga råobjekt.
5. **Återupptagning:** checkpoints innehåller source URL/layer, scope-hash, schema-hash, queryversion, inventeringsfingerprint och slutförda batchar. Checkpoint får inte återanvändas efter ändrat scope/schema/källkontrakt.
6. **Atomisk publicering:** skriv staging först; publicera snapshot/latest/manifest endast när alla obligatoriska partitioner och kontroller är kompletta. En ofullständig körning får aldrig skriva över senaste kompletta snapshot.
7. **Manifest:** run ID, observed_at, source/layer, scope- och schema-hash, partitioner, pagination status, expected/fetched/unique counts, fel/retries, bytes, format, SHA-256 och explicit `complete`/`partial`/`failed` status.
8. **Historik:** append-only observationer och versionssatta original. Första kompletta körningen skapar baseline utan historiska larm. Frånvaro eller minskning i en senare körning är endast en observerad skillnad och får inte i sig klassas som borttagning, avbokning eller utförd avverkning.

## Genomförandeordning

### Fas 0 – read-only teknisk inventering
- Läs service- och layer-metadata för planned-harvest.
- Verifiera OID-fält, maxRecordCount, returnIdsOnly, pagination (offset/orderBy), transfer-limit, geometri, fält och edit-tracking.
- Testa små, deterministiska read-only-frågor och dokumentera om totalantal och ID-inventering är stabila.
- Bedöm om hela nationella lagret kan hämtas via ObjectID-batcher eller om partitionering krävs.
- Ingen beständig import, ingen schemaläggning.

### Fas 1 – planned-harvest scanner
- Ny scanner separerad från den befintliga 300-radersproben.
- Full ID-inventering eller verifierad uttömmande pagination.
- Checkpointad batchhämtning och fullständig avstämning.
- Först efter komplett körning skapas versionssatt snapshot och manifest.
- Testa avbrott, återupptagning, tomma svar, ändrad schemahash, transfer limit, dubbletter och ID-avvikelser.

### Fas 2 – utförda avverkningar
- Välj och verifiera nationell query-/partitioneringsmetod.
- Bevara nuvarande Gräsmyr-arkiv; migrera inte eller ersätt inte pilotens scope tyst.
- Nationellt scope får egen identitet/hash och separat baseline.

### Fas 3 – Samråd
- Utöka varje geometri-lager separat.
- Hantera gränsöverlapp och deduplicering utan att förlora objekt.
- Behåll pilotarkivet oförändrat och ge nationellt scope egen identitet/hash.

### Fas 4 – driftkvalificering
- Minst två kompletta nationella körningar med jämförbar scope/schema.
- Mät körningstid, antal requests, retries, minne, artifactstorlek och lagringskostnad.
- Schemaläggning beslutas separat efter granskning av bevis och belastning.

## Acceptans- och stoppregler

- Fullständighet verifieras per lager och partition mot källans inventering/total där detta finns; annars dokumenteras exakt vad som inte kan bevisas.
- `complete` får aldrig sättas om en partition, sida eller batch saknas eller om kontrollsummor/antal inte stämmer.
- Staging och checkpoints får finnas kvar efter fel, men senaste kompletta publicerade snapshot lämnas orörd.
- Bevara historik och originaldata; ingen destruktiv rensning eller implicit ersättning.
- Första baslinjen ger inga historiska larm.
- Ingen frånvaro tolkas som borttagning, avbokning eller utförd avverkning.
- Teknisk åtkomst är separat från kommersiell rätt och kundvisning. Ingen kundvisning eller kundavisering aktiveras inom PM-033.

## Öppna frågor som måste besvaras innan implementation

- Returnerar planned-harvest layern en komplett ObjectID-lista via `returnIdsOnly` eller kräver den geografisk partitionering?
- Är OBJECTID stabil mellan körningar och finns ett bättre käll-ID/case-ID?
- Vilket datumfält är edit-/publiceringstid respektive inkomstdatum? Fältsemantik får inte antas.
- Finns max antal ObjectID:n per batch och request-/service rate limit?
- Hur ska nationell omfattning verifieras om källan inte exponerar ett tillförlitligt totalantal?
- Ska nationell råsnapshot lagras i Git LFS, Azure Blob eller annan befintlig arkivlösning? Beslut ska följa repoarkitekturen och lagringsinventeringen, inte antas.

## Nästa konkreta arbetssteg

Genomför en read-only probe av planned-harvest service/layer metadata och querybeteende. Dokumentera råa svar, tidpunkt, parametrar, antal och hash. Därefter välj ObjectID-batchning eller partitionering med verifierade data, och skapa separat implementation-PR.
