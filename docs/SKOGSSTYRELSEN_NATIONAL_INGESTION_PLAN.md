# PM-033 – Nationell insamlingsmotor för Skogsstyrelsens avverkningsdata

**Status:** Pågående. Nationell planned-harvest-insamling finns redan; dess 2026-12-02 publicering blockerades av GitHubs 100 MB-filgräns. Completed-harvest och Samråd är fortfarande Gräsmyr-piloter.
**Issue:** [#888](https://github.com/dahlinrobert-lgtm/Skog/issues/888)
**Senast uppdaterad:** 2026-12-02

## Syfte
Etablera en gemensam, verifierbar metod för nationell insamling och historik av tre Skogsstyrelse-lager: planerade avverkningsanmälningar, utförda avverkningar och Samråd (punkt, linje, polygon). Nationell täckning ska bevisas separat per lager; en framgångsrik hämtning av ett lager får inte innebära att övriga betraktas som kompletta.

## Verifierat nuläge från main

| Källa | Nuvarande implementation | Begränsning |
|---|---|---|
| Planerade avverkningsanmälningar | `scripts/monitor_national.py` + `.github/workflows/national-monitor.yml` | Nationell fullscan finns; senast publicerat manifest 2026-11-29: 133 392 objekt, 534 batchar, två stabila ID-inventeringar och 0 saknade/dubbletter/oväntade ID:n. Publicering blockerad 2026-12-02 av GitHub 100 MB-gräns. `skogskoll/scripts/probe-source.mjs` är separat bounded QA-probe om 3 × 100. |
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

### Fas 0 – konsolidera verifierad nationell planned-harvest
- Återanvänd `scripts/monitor_national.py`; bygg ingen parallell scanner.
- Verifiera senaste manifestet och befintlig auditkedja mot aktuell main.
- Följ upp publiceringsfel run #23: insamling passerade men PR-publicering blockerades av GitHubs 100 MB-gräns för `latest.json.gz`.
- Granska Azure Blob-design, exakt lagringsrätt, containerexistens, separata OIDC-identiteter/RBAC samt audit/restore innan verklig payload flyttas.
- Skilj periodisk full arkivkontrollpunkt (`CHECKPOINT_DAYS=30`) från återupptagbar batch-checkpoint; den senare saknas i nuvarande kod.
- Ingen ändring av befintlig historik, ingen payloadmigrering och ingen ny schemaläggning innan verifieringsgrindarna passerat.

### Fas 1 – planned-harvest publicering och återhämtning
- Lös payloadstorleksgränsen med en rättighetsgodkänd arkivlösning; GitHub behåller kod och små manifest/pekare när restore och konsumenter är verifierade.
- Lägg till återupptagbara staging-/batch-checkpoints endast efter design och tester; nuvarande 30-dagars fullsnapshot är inte en resumable checkpoint.
- Behåll dubbla ID-inventeringar, batchavstämning, retry, fail-closed-publicering och oberoende SHA-256/audit.
- Den befintliga 300-radersproben fortsätter som separat bounded QA.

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

Åtgärda först publiceringsblockeraren för den redan nationella planned-harvest-kedjan. Kör inte om samma publicering oförändrad: den kommer att träffa GitHubs 100 MB-gräns igen. Granska rättighets- och Azure-identitetsunderlaget, verifiera om resurserna faktiskt finns, och ta fram en separat PR för en säker lagrings-/manifestövergång med testad audit och restore. Därefter implementeras nationell completed-harvest och nationell Samråd i separata källspecifika arbeten.
