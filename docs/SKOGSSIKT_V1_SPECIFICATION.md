# Skogssikt v1.0 – verifierbar produktspecifikation

**Status:** Arbetsgrund för v1.0, baserad på kod och dokumentation på `main` 2026-11-30  
**Målgrupp:** Privata skogsägare  
**Primär modul:** Skog  
**Primär planerad källa:** Skogsstyrelsens avverkningsanmälningar  
**Relaterade dokument:** [Implementation audit](SKOGSSIKT_V1_IMPLEMENTATION_AUDIT.md), [Web architecture](SKOGSKOLL_WEB_ARCHITECTURE.md), [Change-feed contract](SKOGSKOLL_CHANGE_FEED_CONTRACT.md), [Supabase Auth setup](SKOGSKOLL_SUPABASE_AUTH_SETUP.md), [Source status](SKOGSKOLL_SOURCE_STATUS.md)

Detta dokument skiljer verifierad implementation från krav och spärrar. Det är inte ett påstående om att v1.0 är lanseringsklar.

## 1. Produktmål och avgränsning

Skogssikt v1.0 ska låta en privat skogsägare skapa och förvalta egna bevakningsområden och, när källans fullständighet och kundvisningsrätt är verifierade, följa relevanta skogshändelser i ett kronologiskt flöde med karta och historik.

Produktens kärna är ett spårbart dag-för-dag-flöde. Varje kundhändelse ska kunna härledas till källobjekt, snapshot, körning, jämförelse och rättighetsunderlag.

**Lanseringskanal:** Första kundversionen är en responsiv webbversion för dator och mobil, avsedd att lanseras på `https://skogssikt.se` före eventuell separat mobilapp. Se [beslutad lanseringskanal i releaseplanen](PRODUCT_RELEASE_ROADMAP.md#12-beslutad-lanseringskanal--webb-före-separat-app-2026-12-17) (2026-12-17).

**V1.0 omfattar:**
- konto och säker session,
- skapa, läsa, ändra, inaktivera och ta bort bevakningsområden,
- radie och GeoJSON Polygon/MultiPolygon,
- geografisk matchning på serversidan,
- kronologiskt händelseflöde och objekthistorik,
- karta som visar samma valda händelse/område som flödet,
- tydlig datakvalitets-, aktualitets- och källstatus.

**Utanför första leveransen eller separat lanseringsgrind:**
- automatisk fastighetssökning och fastighetsgeometri från Lantmäteriet tills åtkomst och användningsvillkor är klara,
- e-post och push tills feed, rättigheter, opt-in, idempotens och leverans/retry är verifierade,
- andra produktmoduler än skog,
- kundvisning eller avisering baserad på data som saknar uttryckligt godkännande.

## 2. Verifierat nuläge i koden

| Del | Verifierat nuläge | Kvarstår |
|---|---|---|
| Kundapp | `skogskoll/index.html`, kundnavigation och delad CSS-grund finns på `/Skog/skogskoll/` | Renodling till separata vyer kan ske stegvis; befintlig sida är fortfarande huvudsakligen en HTML-fil |
| Konto | Supabase JS 2.86.0, e-post/lösenord, signup, login, session restore och logout finns i klienten | Dashboard-provider, Site URL, redirect och liveflöde är inte verifierade |
| Bevakningsområden | `watch_areas` repository har list/create/update/delete; `user_id` hämtas från Auth-sessionen; befintlig RLS är ägargräns | Live CRUD och tvåkontosisolering måste testas; UI saknar tydlig paus/återaktivera-funktion och bekräftad kartvisning |
| Geometri | Radie och GeoJSON Polygon/MultiPolygon stöds i datamappningen; UI validerar WGS84-koordinater och slutna ringar | Stärk validering/test för ogiltiga polygoner, hål, multipolygon och gränsvärden |
| Kundkarta | En kartsektion och kartknappar finns | Ingen faktisk kundkarta; "Visa i kartan" ger endast statusmeddelande |
| Kundflöde | Dag-för-dag-skal med datumval och tomt/frånkopplat läge finns | Ingen riktig feed/API eller kundhändelse kopplad |
| Historik/preview | Lokal syntetisk matchningspreview finns och är tydligt testdata | Inte kopplad till verklig källhistorik; syntetiska poster får aldrig visas som kundhändelser |
| Aviseringar | Lokala preferenser finns | Inga e-post-/pushleveranser; preferenserna är inte serverlagrade |
| Worker | Bounded scan core, ArcGIS-adapter, Supabase service-role-adapter, checkpoints, atomiska sidcommits och snapshot-envelope finns | Manuella körvägen är opt-in och inte schemalagd; livekedjan från källa till kundfeed är inte verifierad |

PR #828 är mergad i `main` (merge commit `7f23a8f2ef9e591ac0e950894340e798f28d0131`). Customer UI tests #634 och source probe #324 passerade på PR-head. PR #829 uppdaterade överlämnings- och arkitekturdokumentationen och är mergad i commit `7e7619431a8ea90f411a200986a31a77716b1475`.

Automatiserade tester verifierar mockad repository-logik och statiska kundflöden. De bevisar inte i sig live Auth, e-postbekräftelse, faktisk CRUD eller isolering mellan två riktiga konton.

## 3. Bevakningsområden – krav och acceptans

### 3.1 Skapa och lagra

- Inloggad användare kan skapa flera bevakningar.
- Varje bevakning har namn, geometri, typ, aktiv/inaktiv status och tidsstämplar.
- Radie lagras som GeoJSON Point i WGS84 plus `radius_m`.
- Polygon lagras som Polygon/MultiPolygon i WGS84 och har null `radius_m`.
- `user_id` sätts från autentiserad session. Klienten får aldrig kunna välja en annan ägare.
- Befintlig `watch_areas`, migration 006 och RLS återanvänds. Ingen parallell tabell införs.

### 3.2 Förvalta

- Lista endast egna bevakningar.
- Redigera namn/geometri.
- Pausa och återaktivera genom befintliga `enabled`-fältet.
- Ta bort med bekräftelse och tydligt resultat.
- Efter inloggning, utloggning, sessionens utgång eller nätverksfel ska UI visa korrekt status och inte blanda lokala demoobjekt med serverlagrade bevakningar.

### 3.3 Säkerhetsacceptans

Två separata testkonton A och B ska verifiera:
- A kan skapa, läsa, uppdatera, inaktivera och ta bort A:s områden.
- B kan skapa, läsa, uppdatera, inaktivera och ta bort B:s områden.
- A kan inte läsa, uppdatera eller ta bort B:s områden och omvänt.
- saknad/utgången session nekas före databasåtkomst.
- inga service-role-hemligheter finns i klientkod, Pages-byggartefakter eller browsertrafik.

Befintligt SQL-test kontrollerar grants, ägarbaserad läsning och nekad främmande INSERT i en transaktion. Det täcker ännu inte fullständigt tvåkontosflöde för UPDATE/DELETE i den hostade miljön.

## 4. Insamling och fullständighet för avverkningsanmälningar

Två befintliga flöden måste hållas isär:

1. Det nationella arkivet under `data/national/` har ett manifest-/snapshotflöde med separat fullständighetsaudit.
2. Skogskolls worker under `skogskoll/src/` har en ArcGIS-adapter som frågar lagret med `where=1=1`, sorterar på ObjectID och använder offset-paginering. Den har count-kontroller före sidor och före avslut, beständiga checkpoints och atomiska sidcommits. `run-scan.mjs` kräver uttrycklig opt-in och är inte ansluten till ett schemalagt workflow.

Worker-adapterns `coverage_key=unfiltered-layer-query-v1` är uttryckligen inte ett bevis för nationell täckning eller källans fullständighet. Ett nationellt arkivmanifest innebär inte automatiskt att samma kompletta payload är importerad i Skogskolls Supabase-tabeller. Ingen sådan end-to-end-koppling är verifierad.

**Krav före kundmatchning:**
- besluta och dokumentera vilken befintlig auktoritativ snapshot-/manifestkedja som ska mata kundprodukten; bygg inte en parallell collector,
- verifiera fullständig nationell täckning, stabil ID-inventering, paginering, antal före/efter, transfer limits, geometri och schema,
- minst två kompletta och jämförbara observationer innan förändringar klassas,
- partial/failed/unknown får inte ersätta senaste kompletta tillstånd eller skapa frånvarosignaler,
- bevara originalsnapshots och append-only historik,
- första baslinjen ska vara tyst och får inte skapa historiska larm.

Källans frånvaro i en senare snapshot är inte bevis för avbokning, borttagning eller genomförd avverkning. `not_returned` och delta-`removed` är inte kundhändelser.

## 5. Matchning, historik och kundfeed

### 5.1 Befintlig matchning

Migration 004 ger `skogskoll_match_observations(watch_area_id, since)`, en read-only RPC som är begränsad till `service_role`. Den matchar aktiva current-state-observationer med:
- `ST_DWithin(...::geography, ...::geography, radius_m)` för radie,
- `ST_Intersects` för Polygon/MultiPolygon.

RPC:n skapar inte events eller alerts och är inte tillgänglig för den autentiserade webbläsarklienten. Den läser current state, inte historisk geometri vid respektive observationstid.

### 5.2 Saknad feed-läsmodell

Kundfeed kräver en server-side läsmodell som återanvänder:
- `watch_areas`,
- `source_observations`,
- append-only `source_observation_history`,
- `snapshot_envelopes`,
- befintligt change-feed-kontrakt.

Läsmodellen måste matcha händelsens relevanta geometri mot bevakningsområdets geometri med korrekt historisk tidssemantik. Den ska filtrera på ägare och rättighetsstatus på serversidan och returnera proveniens samt separat `detected_at`, källans händelsedatum, publiceringsdatum och snapshot-/run-ID.

`alert_events` är en leveransorienterad tabell per kanal, inte automatiskt en komplett aktivitetsfeed. Skapa inte en parallell historiktabell. Eventuell ny läsmodell ska först specificeras mot befintliga tabeller och change-feed-kontraktet.

### 5.3 Händelseklassning

- Baseline skapar inga kundhändelser.
- Ny stabil `source + source_id` efter godkänd baslinje kan bli `first_seen`.
- Ändrad content hash kan bli `changed`.
- Oförändrad post ger ingen ny händelse.
- Saknad post ger inte `removed`, `cancelled` eller avverkningshändelse.
- Endast kompletta, jämförbara snapshots får jämföras.

## 6. Rättighetsgrind – blockerar verklig kundfeed

Källstatusrapporten på main anger 0 datakällor uttryckligen godkända för kundvisning. Skogsstyrelsens avverkningsanmälningar är markerade med kommersiell status villkorad och kundvisning i väntan på lagerkontroll.

Därför gäller:
- teknisk åtkomst eller komplett arkiv är inte kundvisningsrätt,
- ingen avverkningsanmälan får visas eller generera kundavisering innan exakt produkt/lager, lagring, bearbetning, historik, attribution och distribution har bedömts och dokumenterats,
- snapshot-envelope måste ha `customer_visibility=approved` och en giltig `rights_evidence_ref`,
- backend ska verkställa grinden; det räcker inte att dölja UI-komponenter.

Om rättighetsgrinden inte är uppfylld kan en teknisk kontoprofil/bevakningsområdespilot testas med syntetiska data, tydligt märkt testläge. Det får inte marknadsföras som fungerande avverkningsbevakning.

## 7. Aviseringar och e-post

E-post/push är inte del av den första tekniska anslutningen. De får aktiveras först när:
1. kundfeedens händelser och rättighetsfilter är verifierade,
2. användaren uttryckligen valt kanal och händelsetyp,
3. outbox, idempotens, retry, felstatus och leveranslogg testats,
4. dubblettskydd och avregistrering fungerar.

Google Workspace Business Starter är valt som framtida e-postleverantör för domänen `skogssikt.se`, men abonnemanget ska inte aktiveras förrän första versionen närmar sig lansering. Inga DNS-/MX-ändringar ska göras före aktivering.

## 8. Lanseringsgrindar och arbetsordning

| Ordning | Grind | Acceptans innan nästa steg |
|---:|---|---|
| 1 | Live Auth och RLS | Dashboard-inställningar kontrollerade; signup/confirmation/redirect/login/logout verifierade; två riktiga konton klarar CRUD och isolering |
| 2 | Bevakningsområden | Flera områden, redigering, paus/återaktivering, borttagning, validering och återhämtning vid session-/nätverksfel verifierade |
| 3 | Auktoritativ avverkningsdatakedja | Vald befintlig pipeline, fullständighet, nationell täckning, jämförbarhet och import till read model verifierade utan parallell collector |
| 4 | Rättighetsbeslut | Exakt produkt/lager godkänt för kundvisning och historik med dokumenterad evidens |
| 5 | Server-side matchning och feed | Historisk geometri/tid, owner isolation, provenance, baseline, A/B/A, dubbletter och fail-closed testade |
| 6 | Kundkarta och historik | Samma händelse/område/dag i flöde, karta och historik; källstatus och osäkerhet tydligt |
| 7 | Aviseringar | Opt-in, outbox, idempotens, retry, leveransstatus och avregistrering verifierade |
| 8 | Lanseringsdrift | Kundwebbens avsedda adress `https://skogssikt.se` verifierad med domänkontroll, DNS, HTTPS och Auth-flöden; e-post, integritetstexter, supportflöde, övervakning, backup/restore och releasekontroll klara |

**Lanseringsbeslut:** Skogssikt v1.0 med verkliga avverkningsanmälningar är inte lanseringsklar förrän grind 1–6 är passerade. En begränsad teknisk testpilot utan riktiga källhändelser är en separat produkt-/kommunikationsfråga och får inte beskrivas som full Skogssikt-bevakning.

## 9. Nästa konkreta arbetssteg

1. Genomför manuell kontroll av Supabase Dashboard för `skogskoll-test` enligt [SKOGSKOLL_SUPABASE_AUTH_SETUP.md](SKOGSKOLL_SUPABASE_AUTH_SETUP.md).
2. Kör tvåkontostest med separata adresser och verifiera CRUD inklusive främmande UPDATE/DELETE.
3. Komplettera automatiska tester för UI-session, paus/återaktivering, misslyckad delete och RLS-isolering.
4. Därefter gör en separat arkitekturgenomgång av den befintliga nationella manifestkedjan mot Skogskolls worker-/snapshot-envelope. Besluta om återanvändning/adapter först efter den jämförelsen.

Inga livekonfigurationer, databasändringar, kundvisningar eller aviseringar aktiveras av denna specifikation.


## 2026-12-18 – Aktuell webb- och lanseringsinventering

Se [verifierat nuläge och prioriterad arbetsordning](SKOGSSIKT_V1_WEB_LAUNCH_READINESS_2026-12-18.md), som kompletterar de daterade nulägestabellerna ovan. Kod har sedan den äldre granskningen kundkarta och redigering; Auth-runbook dokumenterar tidigare avgränsade liveprov. Full tvåkontosisolering, mobil-/desktopbrowserprov och verklig kundfeed kvarstår. Skog först; inga övriga kundmoduler krävs för v1.0. Hosting är inte beslutad; Pages är inte föreslagen kommersiell kundhosting. Nästa: isolerad offline-browserfixture och därefter separat godkänd testmiljöverifiering. Befintliga lanseringsgrindar kvarstår.


## 2026-12-23 – Prioriterad omfattning för skogsförändringsklassificering i v1

Ägarens produktinriktning: prioritera **kalavverkning (föryngringsavverkning) och gallring** som de två specifika klassificeringsmål för första kundversionen (webb före separat app). Detta kompletterar och ersätter inte befintliga lanseringsgrindar för konto, bevakning, källhistorik, karta, feed, rättigheter, säkerhet och drift. Målen är ännu inte verifierade eller kundaktiverade.

- Visa källans rapporterade/indikerade åtgärd separat från en eventuell egen klassificering, med källa, observationsdatum/intervall, aktualitet och osäkerhet. En avverkningsanmälan är inte en utförd kalavverkning; ett gallringsspår är inte ett exakt datum eller bekräftad åtgärd.
- Bygg vidare mot två specifika klasser och ett neutralt läge för observerad förändring med okänd/otillräckligt verifierad orsak. Underlag som inte klarar validering, rättigheter eller täckning får inte visas som bekräftad åtgärd. Stormskador, selektiv plockhuggning inklusive hyggesfria åtgärder, insektsangrepp, övriga och blandade/sekventiella händelser är planerade senare klassificeringar; de ska redan ingå som förväxlingsfall/avståendefall i v1:s oberoende QA, så att de inte felaktigt märks som gallring eller kalavverkning.
- Prioriterat kompletterande källunderlag: Skogsstyrelsens separata [indikationer på gallringsspår i trädhöjdsraster och ortofoton](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/dataproduktspecifikation-indikation-pa-gallringsspar-i-ortofoto-och-tradhojdsraster-version-1.pdf) (dokumenterad 2026-12-10); exakta produktversioner, åtkomst, lagring och användningsvillkor kvarstår. Endast källindikationer, inte automatiskt oberoende facit för egen modell. Källan väntas inte ge dagliga eller exakta åtgärdsdatum.
- Kundvisning av respektive klass kräver separat verifierade källrättigheter, representativ oberoende klasspecifik referensdata, daterad täckning, validerad förväxlings-/avståendelogik och accepterade prestandakrav. Inga empiriska trösklar eller prestandanivåer fastställs av denna programmeringsfixture. Om mål inte nås inför v1 krävs ett uttryckligt releasebeslut om reducerad omfattning; ingen tyst uppgradering av osäkra etiketter eller av befintliga källhändelser till klassificeringsfacit.
