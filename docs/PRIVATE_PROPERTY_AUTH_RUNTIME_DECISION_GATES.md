# Privat fastighetssökning – beslutspunkter för autentisering och drift

**Granskning:** 2026-12-13. **Status:** read-only repoanalys; inget driftbeslut eller produktionsgodkännande.

## Verifierad utgångspunkt
- PR [#1415](https://github.com/dahlinrobert-lgtm/Skog/pull/1415) är mergad i `main` via `292dad21ee350b28c5688703f904b226b81fc1f1`. Manuell [Private property synthetic transport #10](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49163051698), `main` på samma SHA, `workflow_dispatch` attempt 1, `completed/success`: `Ran 18 tests`, `OK` och `Ran 35 tests`, `OK`; 53 exekveringar med återkörda ärvda indexfall.
- `scripts/private_property_synthetic_transport.py` är socketfri Python och kräver exakt `SyntheticIndexStore`. De tre injicerade callbacks är uttryckligen testfixtures, **inte** tokenverifiering, kundbehörighet eller rate limiter. Indata avgränsas och resultatet minimeras utan historisk källa till klienten.
- `supabase/functions/_shared/search-ortnamn-handler.mjs` är befintlig Deno/Edge-referens: användarsession via Supabase Auth `/auth/v1/user`, origin-allowlist, `POST`, `no-store`, service-role Storage-läsning. Den är byggd för ortnamn, inte fastighetsdata. Ingen motsvarande fastighetsfunktion verifierad.
- `docs/LANTMATERIET_AZURE_IMPORT_ADAPTER.md` anger dedikerad OIDC writer på `lantmateriet-fastighetsdata`, create-only och nekad Blob.List genom ABAC, med genomförda syntetiska read-/write-prober. Dessa bevisar **inte** en separat, least-privilege serving-identitet. Äldre `skogskoll-github-actions` har kontoövergripande Contributor enligt äldre IAM-export och ska inte användas som serving-identitet.
- Rättighetsmatrisen och `docs/source-rights-reviews/2026-12-04-lantmateriet-fastighetsindelning.md` ger villkorat stöd för registrerad kundvisning inom beviljat ändamål LM2026/171968 (Nedladdning, vektor), men inte oberoende OAPIF Direkt, rådataexport eller obegränsat bevarande. GDPR, gallring, åtkomstisolering, molnleverantörsvillkor och eventuell bolagsövergång måste behandlas separat.

## Arkitekturval som fortfarande är öppna

| Fråga | Alternativ att undersöka | Blockerande verifiering |
|---|---|---|
| Verifiering av inloggning | Supabase Auth-verifiering i serveradapter; alternativ fristående OIDC/JWKS-verifiering | Exakt issuer/audience, signatur, utgångstid, återkallning och nätverksfel; tester för felaktiga tokens |
| Produktbehörighet | Serverstyrd entitlement knuten till verifierat subject | Rätt tenant/användare, status och återkallelse; ingen klientstyrd flagga eller testcallback |
| Python-index + HTTP-runtime | Isolerad Python-service med autentiserad gateway, eller separat Deno-gateway med strikt intern Python-adapter | Driftsäkerhet, språkgräns, privat anslutning, minimerade svar, timeout och spårbarhet utan personuppgiftslogg |
| Azure serving-läsning | Separat managed identity/workload identity med access endast till explicit aktiva serving-objekt | RBAC/ABAC/ärvda roller, named-object read, negativ read/list/write/delete och tvärcontaineråtkomst; inga lagringsnycklar i klient |
| Data/retention | Versionerat serving-index från fullständiga, verifierade kommunpaket | Aktiv pekare, checksumma, releasekompletthet, GDPR-lagringstid, säker gallring samt ingen falsk borttagning |

**Teknisk bedömning, inte beslut:** behåll Python-indexet och befintlig Supabase Auth som möjliga byggblock; gör inte en Deno-port bara för att ortnamn redan körs på Edge. Ett separat HTTP-gränssnitt får inte implementeras mot verkligt Azure-index innan identitets- och IAM-designen är godkänd. Den exakta runtime-miljön är **ej vald**.

## Föreslagna acceptanskrav före produktionsadapter

1. Säker tokensignatur, issuer, audience, session och giltighet kontrolleras av serversidan; ingen trust i body eller godtyckliga headers. Fel och utgångna tokens ger deny-before-read. Skilj `401`, `403` och tekniskt `503`; logga inte tokens eller fastighetsbeteckningar.
2. Produktentitlement, tenant-scope och begärd geografisk omfattning verifieras server-side före Azure/index read. Uttagsbegränsning, samtidighetsgräns och tydlig timeout behövs oberoende av befintlig offline-bytebudget.
3. Serving-identitet får endast läsa nödvändiga **namngivna** indexobjekt. Den får inte skriva, lista råarchive, skriva över aktiva pekare eller komma åt annan container. Testa både positiva och negativa rättigheter med syntetiska canaries före livekoppling.
4. Aktivering kräver komplett release (inklusive 290 kommuner för nationell täckning), manifest/checksums och känd aktiv version. Partiella körningar bevarar föregående aktiva version; ingen false no-match eller falsk borttagning. Kundresultat ska inte innehålla onödig original-/personuppgiftsproveniens.
5. Dokumentera attribut som visas, attribution `©Lantmäteriet`, behörig registrerad kund, GDPR-roller och retention, ingen rådataexport och separat bedömning för framtida bolag.
6. Före driftbeslut: uppdaterad *live* inventering av Azure IAM, Supabase tenant/auth och aktuella juridiska villkor; denna granskning bygger på GitHub-kod och dokumentation, inte livekonfiguration.

## Nästa konkreta implementation (fortfarande endast syntetisk)

Bygg en fristående **injekterbar autentiserings-/entitlement-kontraktsprototyp** utan riktiga tokens, hemligheter eller socket; testa issuer/audience/expiry, nekad produktåtkomst, verifierarfel och separation av subjects. Använd inte testcallbacken `verify` som bevis för verklig JWT. Därefter välj runtime genom en explicit jämförelse och separat godkännande. Ingen Azure-rolltilldelning, Deno-deploy eller kundanslutning i detta steg.


## 2026-12-13 – Syntetiskt identitetskontrakt staged

PR #1416 verifierad mergad på `05b011515e6ae91d51552cec3e204d919a1de98c`. Ny fristående `scripts/private_property_identity_contract.py` testar fixture-claims (issuer, audience, subject, expiry) och separat produktbeslut med åtta unittest-fall. Ingen JWT/signaturverifiering, nätverk, riktig identitet, Azure eller integration med transporten. CI ännu ej verifierad. Nästa steg: granska PR-CI, merga och kör `Private property identity contract synthetic` manuellt på main; därefter utvärdera integration och runtime-val separat.

## Verifiering #1417 och syntetisk identitet–transport-paritet (2026-12-13)

PR [#1417](https://github.com/dahlinrobert-lgtm/Skog/pull/1417) är mergad i `main` via `a7b363683b2b66d0a09f52826f63e8d984f59429`. Manuell [Private property identity contract synthetic #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49163874664) kördes från `main` på samma SHA: `workflow_dispatch` attempt 1, `completed/success`; logg `Ran 8 tests` och `OK`. Endast fristående fixture-kontroll, inte verifierad integration eller verklig JWT.

Nästa PR-stage tillför en **paritetskontroll**, inte en produktionskoppling: samma syntetiska claims och entitlement-fixtures jämförs mot den separata Python-transportens vägran före indexläsning. Den testar issuer, audience, expiry, subject, produktbehörighet, admit samt verifierarfel. Positiv identitetsbedömning med saknat aktivt index ska fortsatt ge generiskt `503`, aldrig påhittad `no_match`. Inga verkliga tokens, hemligheter, socketar, Azure-read eller kunddata. Observera att testets transportverifierare duplicerar syntetiska claimsregler och därför **inte** i sig utgör en säker integrerad identitetsadapter; framtida integration behöver en auktoritativ verifierargräns. PR-CI och manuell main-körning återstår.

## Verifierad PR #1418 och gemensam fixture-verifierargräns (2026-12-13)

PR [#1418](https://github.com/dahlinrobert-lgtm/Skog/pull/1418) är mergad i `main` via `bf97b0d454af360b749ae850d1ad4b099fb4e545`. Manuell [Private property identity contract synthetic #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49164357451) kördes från samma SHA i `main`, `workflow_dispatch` attempt 1, `completed/success`: `Ran 8 tests` och `Ran 4 tests`, båda `OK`. Tolv exekveringar godkändes.

Nästa PR-stage extraherar `verify_fixture_subject` till `scripts/private_property_identity_contract.py`, vilket ger en gemensam **syntetisk** verifiering av issuer/audience/subject/expiry och återanvänds av `decide_fixture` och transportens paritetstest. Status `503` vid verifierarfel mappas till generiskt tekniskt block i transportfixturen; giltiga fixtures får ett subject och separat produktkontroll. Detta minskar dupliceringen i testkedjan men inför ingen verklig JWT-signaturverifiering, ingen providerintegration, ingen HTTP-runtime och ingen Azure-åtkomst. PR-CI och manuell main-körning återstår.


## Syntetisk verifierargräns efter #1419 (2026-12-13)

PR [#1419](https://github.com/dahlinrobert-lgtm/Skog/pull/1419) mergad på `8979dd461df8a8d23b1d814bcbee20c60ff61ace`. Manuell [identity contract synthetic #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49164828510) på samma `main` SHA, `workflow_dispatch`, `completed/success`; verifierad jobblogg visar `Ran 10 tests`, `OK` samt `Ran 4 tests`, `OK`. Den gemensamma `verify_fixture_subject` är fortsatt en fixture-funktion utan JWT, signatur, provider eller driftautentisering.

På separat branch `test/private-property-identity-boundary-matrix` läggs en syntetisk regressionsmatris för ogiltig token, claim-typ/issuer/audience/subject/expiry, separat entitlement, admission, callback-fel, deny-before-read samt frånvarande aktivt index. Workflowet utökas för att köra testfilen på PR och manuellt. Detta är **staged, inte CI-verifierat eller mergat** vid dokumentationstillfället. Förväntad regel: `401` ogiltig verifiering, `403` nekad produktåtkomst, `429` nekad admission och `503` tekniskt fel eller frånvarande index. Ingen verklig identity provider, Azure-read, socket eller kunddata.

**Nästa arbetssteg:** kontrollera PR-CI för nya matrisen och korrigera eventuella testfel; merga först efter grön kontroll. Kör därefter `Private property identity contract synthetic` från `main` och kontrollera SHA, jobblogg och tre sviter. Verklig JWT/OIDC, separat serving-identitet, runtime och kommersiell kundvisning kräver fortfarande självständiga beslut och verifieringar.


## PR #1420 verifierad, separat syntetiskt scope-kontrakt staged (2026-12-13)

[PR #1420](https://github.com/dahlinrobert-lgtm/Skog/pull/1420) verifierat mergad på `0e279f5c207652687ce3b635ca29a99a2af78f6a`. Manuell [identity contract synthetic #8](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49165224146) kördes från `main` på samma SHA, `workflow_dispatch` attempt 1, `completed/success`. Granskad jobblogg visar 10 identitetskontraktstester, 4 transportparitetstester och 5 boundary-matristester, samtliga `OK` (19 exekveringar totalt).

Separat branch `test/private-property-authz-scope-contract` innehåller en **rent syntetisk** `FixtureEntitlement` och `authorize_fixture_scope` som testar serverägd association mellan subject, tenant, produkt, aktiv status och en explicit mängd kommunkoder. Ingen tenant- eller behörighetsuppgift får betraktas som klientauktoritet. Den nya kontraktsfixturen ger `200` endast när alla fält överensstämmer; tvärsubject, fel tenant/produkt, inaktiv status, fel kommun eller feltyp nekas (`403`); ledger-fel ger tekniskt `503`. Separata tester kontrollerar nekad indexläsning och att behörig fixture utan aktiv indexrelease ger `503`, aldrig falskt `no_match`.

**Begränsning:** Den nya fixturen är inte kopplad till verklig JWT/OIDC, ett verkligt entitlementsystem eller en produktionsgateway. Exempelintegrationen i testerna använder en fast testkommun och ett injicerat servervärde för tenant; den verifierar inte faktisk geografisk request-to-scope-bindning. **PR-CI och merge återstår.** Ingen Azure-identitet, nätverksserver, kunddata eller release ändras.

**Nästa arbetssteg:** granska CI för fjärde sviten, merga först efter lyckade tester och kör manuellt `Private property identity contract synthetic` från `main`, med exakt SHA- och testloggkontroll. Efter det: designa och granska bindning av begärd kommunkod till behörighetskontrollen, innan någon verklig runtime eller Azure-serving-åtkomst godkänns.


## #1421 verifierad och begärd kommunkod bunden i syntetisk transport (2026-12-13)

[PR #1421](https://github.com/dahlinrobert-lgtm/Skog/pull/1421) är mergad i `main` via `3c3217e74640b3700a828c8e2d1b6738a4baa6c3`. Manuell [identity contract synthetic #10](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49165842913) kördes från samma SHA, `workflow_dispatch` attempt 1, `completed/success`. Verifierad logg: 10 identitetskontrakt, 4 transportparitet, 5 boundary-matris och 6 scope-kontrakt = 25 godkända tester.

Följande separata PR-stage lägger till valfri `scoped_entitled(subject, municipality)` i den socketfria syntetiska transporten. Kommunkoden kommer från begärans validerade `designation.kommunkod` och kontrolleras innan `private_search` kan anropas. Den tidigare produktbehörighetskontrollen ligger fortsatt före läsning av begärandekroppen. För anrop utan `scoped_entitled` bibehålls tidigare admission-före-body-ordning; för anrop med scope gäller produktbehörighet, begärandevalidering, scope, admission, indexläsning. Tester omfattar otillåten kommun, andra tillåtna kommunen, försök att injicera tenant och tekniskt ledger-fel. **Ännu inte CI- eller main-verifierat**.

Detta är inte verklig JWT/OIDC, ett säkert tenant-ursprung, en driftsatt gateway, verklig rate limiter, Azure-serving eller kundpublicering. Ingen riktig källa eller behörighet ändras. **Nästa konkreta steg:** granska PR-CI för alla fyra existerande sviter samt de nya regressionerna, korrigera fel, merga efter grönt och kör `Private property identity contract synthetic` manuellt från `main`. Verifiera exact SHA och förväntat testantal. För verklig runtime krävs separat design och godkännande.


## #1422 verifierad och strikt geografisk fixture-grind staged (2026-12-13)

[PR #1422](https://github.com/dahlinrobert-lgtm/Skog/pull/1422) mergad i `main` via `5ed8b6c123c3f0f3b30ad454ab433af0eb7a94a2`. Manuell [identity contract synthetic #12](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49166389938) på samma `main`-SHA, `workflow_dispatch` attempt 1, `completed/success`: verifierad jobblogg `10+4+5+10=29` tester, alla `OK`.

Nästa PR-stage inför `require_scope=True` som ett **uttryckligt testläge** i `scripts/private_property_synthetic_transport.py`. Där måste `scoped_entitled` vara callable före någon identitetscallback, begärandeparsning, admission eller indexläsning. Saknad/icke-anropbar kontroll eller icke-boolsk flagga ger generiskt `503`; testerna kontrollerar att index aldrig läses. Läge utan `require_scope` finns kvar för bakåtkompatibla offlinefixtures och är **inte** en säker produktionsdefault. Ny PR-CI och manuell verifiering återstår.

**Arkitekturgrind:** Det syntetiska läget kan inte bevisa faktisk klient-/tenantidentitet. En framtida produktionstransport måste välja en säker obligatorisk kontroll i egen kod, inte lita på klientvald flagga eller testcallback. Ingen JWT/OIDC, Azure IAM, kunddata eller drift ändras. Nästa: granska CI och merga efter grönt, kör identity workflow manuellt från `main`, verifiera SHA och alla sviter. Därefter designa faktisk runtime-/identity-/tenantauktoritet samt scope-/release-grind separat.


 
## PR #1423 verifierad; obligatorisk scope-fixture staged (2026-12-13)

[PR #1423](https://github.com/dahlinrobert-lgtm/Skog/pull/1423) är mergad i `main` via `6618e38b51f96374970008f73d41c398b3edca03`. Den manuella [identity contract synthetic #14](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49167107206) kördes från samma SHA och gav `completed/success`; granskad jobblogg visar 10 identitetskontrakt, 4 transportparitet, 5 säkerhetsmatris och 12 scope-tester, totalt 31 OK.

En separat PR-stage introducerar `scripts/private_property_strict_fixture_adapter.py` med `handle_strict_fixture` som **alltid** anropar socketfri syntetisk transport med `require_scope=True`. Ingen anropare kan välja `require_scope=False` genom adaptergränssnittet. Sex nya offline-regressioner testar saknad scope-callback, fel kommun, produkt-/ledgerfel, nekad admission, frånvarande aktiv release och den obligatoriska flaggan. CI har utökats med en femte testsvit. **PR-CI och merge återstår.**

Adaptern är inte en produktionsruntime, verklig JWT/OIDC-verifiering eller tenantauktoritet; den har inga verkliga nätverksanrop, användare, Azure-läsningar eller kundsvar. En produktionsadapter ska dessutom härleda tenant pålitligt, använda verklig rättighetskälla och ha dokumenterad rate limit och IAM. Nästa: granska CI, merga först efter grön kontroll, kör därefter manuell `Private property identity contract synthetic` från `main` och verifiera SHA och alla fem sviter.


## PR #1424 verifierad; strikt offline-sekvensmatris staged (2026-12-13)

[PR #1424](https://github.com/dahlinrobert-lgtm/Skog/pull/1424) är mergad i `main` som `aec465c71a7e197db5e9a445cbd585fb035d5071`. Manuell [identity contract synthetic #16](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49167702009) på exakt samma SHA, attempt 1, jobb `151250985403` med `success`; verifierad logg: 10 identitet, 4 transportparitet, 5 denial-matris, 12 scope och 6 strikt adapter = 37 tester `OK`.

Nästa separata PR-stage lägger till en **ren offline-testmatris** för att kontrollera ordning och deny-before-read i den obligatoriska scope-adaptern: identitet, produktbehörighet, validerad begäran, geografiskt scope, admission och indexsökning. Tester omfattar varje nekad grind, tekniska undantag utan feltextläckage, ogiltig begäran/tenant-injektion och att kommunkoden skickas oförändrad. Ingen produktionskod eller arkitektur ändras. Den sjätte CI-sviten är staged men **inte CI-verifierad eller mergad**.

Fortsatt blockerade frågor: riktig JWT/OIDC och pålitligt tenant-ursprung, produktentitlement, faktisk rate limiter, Azure-serving-IAM, releasekompletthet, rättigheter, GDPR och kundpublicering. Nästa: granska CI, merga först efter grön status, kör manuell workflow på `main` och kontrollera SHA och sex sviter.


## PR #1425 verifierad; parallell syntetisk isoleringsmatris staged (2026-12-13)

[PR #1425](https://github.com/dahlinrobert-lgtm/Skog/pull/1425) är mergad i `main` via `b3ac5c68c06c16fbbde8f6de1d716a6fb78c20c8`. Manuell [identity contract synthetic #18](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49168123911) på exakt samma SHA, `workflow_dispatch` attempt 1, `completed/success`: verifierad logg 10 identitet, 4 paritet, 5 denial, 12 scope, 6 strikt adapter och 5 ordningsmatris = 42 tester `OK`.

Nästa PR-stage inför tre rent syntetiska 2-trådarsregressioner med en avgränsad barriär som tvingar samtidiga sökförsök att överlappa vid kommunbehörighetskontrollen. Varje försök använder separat fixture-subject, tenant, kommunkod och spårning. Kontroller: två tillåtna försök behåller sina uppgifter; nekad kommunbehörighet för försök B påverkar inte försök A; tekniskt ledger-fel för B läcker inte feltext och påverkar inte A. Ingen sökning läser faktiskt index eftersom aktiv syntetisk release saknas. Sjunde CI-sviten är staged men **inte CI-verifierad eller mergad**.

Begränsning: testen verifierar inte delad tillståndshantering i framtida produktionsdatabas, JWT/OIDC, distribuerad rate limiter eller Azure. Ingen verklig behörighet, källa eller kundvisning ändras. **Nästa konkreta steg:** granska CI och korrigera fel, merga först efter grön status, kör manuell workflow på `main`, verifiera commit-SHA och sju sviter; därefter separat bedömning av produktionsidentitet, runtime och Azure-serving.


### PR #1426 CI correction (2026-12-13)
Both [identity CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49168461917) and [snapshot CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49168461912) failed on the same three new parallel tests; snapshot suite ran 1339 tests with three failures. The test incorrectly asserted zero private_search calls even for admitted attempts. Commit `d633e1b441706fe9c42d0b8df22118219a8352bd` corrects the mock to return an explicit missing-release block and asserts exact municipality call multiset (two allowed, or only 2580 when B is denied/fails), store identity and authorization argument. No actual index read is performed by the mock. This supersedes earlier wording implying zero search-function calls for admitted attempts. No serving code changed. Corrected CI remains to be verified before merge.


## 2026-12-13 – PR #1426 verifierad på main; produktionsidentitet/runtime: avgränsad beslutsgranskning

**Verifierad baslinje:** [PR #1426](https://github.com/dahlinrobert-lgtm/Skog/pull/1426) är mergad i `main` via `29192424e6ab5f02256545cfe96be135fbd0a7d5`. Den manuella [Private property identity contract synthetic #23](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49169156745) kördes från `main` på exakt samma SHA (`workflow_dispatch` attempt 1, `completed/success`): inspekterad jobblogg visar 10 + 4 + 5 + 12 + 6 + 5 + 3 = **45/45** offline-tester `OK`. PR-head-CI efter korrigeringen var också grön: [identity #49168692929](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49168692929) och [snapshot #49168692921](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49168692921) (1 339 tester, `OK`). Detta är testbevis, inte produktionsgodkännande.

### Vad som faktiskt finns i koden

- `scripts/private_property_strict_fixture_adapter.py` är en socketfri Python-wrapper som alltid sätter `require_scope=True`. `scripts/private_property_synthetic_transport.py` använder injicerade, **betrodda testcallbacks** för `verify`, `entitled`, `scoped_entitled` och `admit`. Inget säkert token- eller tenant-ursprung finns i den adaptern.
- `scripts/private_property_synthetic_scope.py` representerar en immutable fixture-entitlement med subject, tenant, produkt, status och kommunmängd. Ingen extern behörighetskälla, revokationsmekanism eller skarp rate limit har granskats som integrerad fastighetslösning.
- `scripts/private_property_offline_api.py` och `scripts/private_property_versioned_index.py` kräver en syntetisk lokal release och validerar aktiv pekare, manifest, checksumma och paket-/radinventering. De är inte en skarp Azure-serving-läsare eller nationell publiceringsgrind.
- Den befintliga `supabase/functions/_shared/search-ortnamn-handler.mjs` använder Supabase `/auth/v1/user` för ortnamn, origin-allowlist och service-role-Storage-läsning. Den är en **annan produkt och datakälla**; den verifierar inte fastighetsbehörighet, tenant-binding eller privat Azure-access.
- `docs/LANTMATERIET_AZURE_IMPORT_ADAPTER.md` dokumenterar create-only **skrividentitet** samt syntetisk Azure-readback, inte en separat least-privilege-läsidentitet för serving. Rättighetsgranskningen `docs/source-rights-reviews/2026-12-04-lantmateriet-fastighetsindelning.md` anger tillstånd inom godkänt ändamål, men lämnar GDPR, retention och framtida bolagsövergång som separata grindar.

### Arkitekturalternativ som ska granskas – inget val är fattat

| Alternativ | Återanvändning | Huvudrisk och krav |
|---|---|---|
| A. Isolerad Python-service med autentiserad ingång | Bevarar befintligt Python-index och avgränsad söklogik | Välj faktisk identitetsverifiering, privat ingress, strikt serverägd tenant/entitlement, timeout, loggminimering och dedikerad serving-identitet. |
| B. Supabase/Deno Edge-gateway med privat Python-adapter | Kan använda befintliga Supabase Auth-mönster från ortnamn | Tillit över två runtime-gränser måste granskas: oåterspelbar/auktoriserad intern identitet, request-municipality-binding, sekretess och ingen oavsiktlig rådataexponering. |
| C. Fristående OIDC/JWKS-verifiering i Python-ingång | Möjlig utan särskild Deno-gateway | Exakt provider, issuer/audience/JWKS, algoritmbegränsning, rotation, expiry, revokations-/sessionsmodell och felbeteende måste väljas och verifieras. |

**Avgränsad teknisk bedömning, inte beslut:** behåll Python-indexet och använd verifierad Supabase Auth som kandidat för identitetsursprung; besluta inte om Edge kontra Python-runtime innan aktuell driftkonfiguration och trust boundary har inventerats. Inga externa web-/Azure-konfigurationspåståenden ingår i denna bedömning.

### Krävd evidens före första skarpa adapter-PR

1. **Identitet/tenant:** välj authoritative provider och verifierad serverside sessionskontroll. Dokumentera exakt trusted subject/tenant-derivation; inga tenant-värden från request-body eller klientstyrda headers. Testa felaktig/utgången session, identitetsprovider-fel, revokation och tenant-separation.
2. **Behörighet:** definiera verklig serverägd entitlement-store för produkt, kommun och aktiv status; verifiera återkallelse, datakälla och transaktions-/cachebeteende. Den validerade kommunkoden från samma request ska alltid krävas före första index-/Azure-read.
3. **Runtime/transport:** välj ingress, intern autentisering mellan eventuella komponenter, body-size/timeout/rate limit, generiska felkoder, `no-store`, minimal resultatyta och frånvaro av personuppgiftslogg. Syntetiska callbacks får inte marknadsföras som autentisering.
4. **Azure reader:** läs en ny *live* IAM-export för relevanta resurser. Utforma separat least-privilege serving identity med named-object-read samt explicit negativa prov för List/Write/Delete, tvärcontainer och äldre ärvda roller. Ingen reader/credential skapas av detta dokument.
5. **Datagrind:** definiera versionspekare och signerad/checksummad release-fullständighet. Nationell sökning får inte visa `no match` på ofullständig 290-kommunstäckning eller transient läsfel. Gammal godkänd aktiv release ska ligga kvar vid partiell rotation.
6. **Kundrättigheter:** kontrollera aktuella villkor, geografisk behandling, attribution, GDPR-roller, personuppgiftsminimering/retention och kommersiell registrerad kundvisning före faktisk publicering.

**Nästa konkreta arbetssteg:** granska denna beslutsmatris på en separat PR. Därefter verifiera aktuell Supabase-auth-konfiguration, tänkbar Python-servingmiljö, Azure IAM och rättighetsvillkor med read-only inventering. Först efter explicit designbeslut och säkerhetstester ska en **skild**, icke-produktionsansluten integration prototypas. Ingen molnåtkomst, deployment, datamigrering eller kundåtkomst ingår här.


## 2026-12-13 – Read-only live Supabase inventory after PR #1427

PR #1427 merged at `56f3e34652721ade4fadc851fd528b4dfaf5e8c6`. Live Supabase management inventory returned one visible project, `skogskoll-test`, ACTIVE_HEALTHY, eu-west-1, PostgreSQL 17.12. Edge function inventory returned only `search-ortnamn`, ACTIVE, version 1, verify_jwt=true. A SELECT-only pg_class/pg_namespace metadata query covering public/private schemas returned nine application tables with RLS enabled (alert_events, poll_runs, push_subscriptions, scan_seen_ids, scan_sessions, snapshot_envelopes, source_observation_history, source_observations, watch_areas), plus spatial_ref_sys and two spatial metadata views with relrowsecurity=false. No dedicated property entitlement relation identified in that limited scope. RLS presence is not proof of correct policies. No user rows, tokens, secrets, writes or deployment accessed. Actual Auth settings, signing keys/issuer, session revocation and policies remain unverified. No Azure resource-management connector available; live IAM and runtime inventory pending. Recommendation, not approved decision: retain Supabase Auth as candidate, Python search logic and Azure storage; choose ingress/runtime only after evidence. Next: read-only Azure Cloud Shell inventory of resource types, storage scope, inherited role assignments and existing reader identities; verify Supabase Auth settings without exposing secrets; review legal/retention gates. No production integration authorized.


## 2026-12-13 – Azure read-only resource and IAM inventory after PR #1428

User-supplied Cloud Shell outputs (not independently executed by assistant) show the documented enabled subscription, tenant 1aca8cf3-88c0-4883-8e34-7ef391fec619, one visible ARM resource: stskogkolldata in rg-skogskoll-data, swedencentral. HTTPS only, TLS1_2, anonymous blob access false, public network enabled/default Allow, Shared Key true. No Python runtime visible in this subscription inventory. Initial role list command combining --all and --scope failed; corrected scoped queries with --include-inherited succeeded. Storage account assignments: subscription Owner (user), unconditional Storage Blob Data Contributor (skogskoll-github-actions). Container lantmateriet-fastighetsdata additionally shows user Storage Blob Data Reader and custom Skogsspan Lantmateriet Blob Writer with condition !(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read'} AND SubOperationMatches{'Blob.List'}). Entra lookup resolves both enabled applications: github-actions appId 3a9a0242-7e24-4c8d-be1d-1f0eef56610c, SP objectId 3e2c096b-326c-432e-aa0c-e6a161efd74e; lantmateriet appId 78558a02-e338-4040-a18f-3631fd2be2ba, SP objectId ef30cf06-9d72-49f9-b3f1-256882a442ba. CLI principalName displayed app IDs; raw principalId still to be checked. Custom role 76b62011-4b1f-48f1-a03c-fa556d4a8897 has no management actions, blob read/write only, subscription assignable scope (not grant scope). Assignment condition excludes Blob.List, no delete grant in this role. Write permission is NOT inherently create-only; conditional writes and ETag are application controls. Broad account contributor is inherited by container and not constrained by another principal's ABAC. Shared Key is an alternative authorization path. No evidence of unauthorized access; no effective-access tests, group expansion, key/SAS dependency audit or changes performed. Separate storage account is a candidate, not approved; compare with narrowing existing account roles, preserving original data and ingestion, costs and inherited subscription access. Next: verify raw principalId/conditionVersion and role assignment IDs, inventory workflow auth dependencies without secret values, then compare isolation designs before any provisioning or role changes. Customer publication remains blocked.


## 2026-12-13 – Azure OIDC and storage authentication evidence (follow-up to #1429)

Evidence: owner-supplied read-only Azure Cloud Shell outputs, not independently executed by assistant. Raw principalId matches the previously recorded SP object IDs. Direct assignment inventory (--assignee-object-id, --all) returned one assignment each: general github-actions account-wide Storage Blob Data Contributor (assignment b6075bef-1c75-471c-ba24-1fb5173fa413); lantmateriet container writer (1a63f1a2-ce0e-4b5f-b422-9fb8a5870eb2, conditionVersion 2.0); national harvest writer (appId 67c08a68-0d58-4968-bb70-e3ed81b2c036, SP bf0d11f5-aca7-43f4-b944-a22d89ca6b83), custom Skog National Harvest Archive Writer scoped to skogsstyrelsen-national-harvest. User Owner and container Reader assignments also confirmed. Group-derived access and effective access remain untested.

Four federated credentials, all issuer https://token.actions.githubusercontent.com and audience api://AzureADTokenExchange: general identity Skog main and alg-grasmyr main; lantmateriet Skog main; harvest writer Skog environment national-harvest-archive. Subjects include immutable owner/repository IDs in returned configuration. These are configured trust paths, not proof of actual token exchange or access. All three applications and all three SPs returned zero passwordCredentials and zero keyCredentials. General identity's account-wide grant includes property data; alg-grasmyr trust therefore expands potential exposure. No evidence that it actually accessed property data.

StorageV2 Standard_LRS, TLS1_2, allowBlobPublicAccess=false, allowSharedKeyAccess=true, defaultToOAuthAuthentication=false, publicNetworkAccess=Enabled, network default Allow. Blob service diagnostic-settings list empty; available StorageRead/Write/Delete logs and Capacity/Transaction metrics. No active diagnostic export established; historical logs elsewhere not ruled out.

30-day Azure Monitor Transactions metric, daily Total, same start/end variables throughout (exact UTC boundaries not printed; observed 2026-12-13). Authentication and ResponseType totals reconcile:

| Authentication | Total | Success | ClientOtherError | AuthorizationError |
| --- | ---: | ---: | ---: | ---: |
| OAuth | 4662 | 4009 | 634 | 19 |
| AccountKey | 439 | 412 | 27 | 0 |
| SAS | 275 | 273 | 2 | 0 |
| AnonymousPreflight | 94 | 94 | 0 | 0 |
| Anonymous | 86 | 0 | 9 | 77 |
| Total | 5556 | 4788 | 672 | 96 |

Initial API dimension query returned only ten series (5328 transactions); --top 100 returned 32 combinations reconciling to 5556. API counts by authentication:
- OAuth: GetBlob 1934, PutBlob 1319, GetBlobProperties 1285, ListBlobs 60, PutBlock 39, CreateContainer 10, GetContainerProperties 6, DeleteBlob 4, ListContainers 4, PutBlockList 1.
- AccountKey: GetBlobServiceProperties 190, GetContainerProperties 115, GetContainerServiceMetadata 94, ListContainers 23, GetContainerACL 5, CreateContainer 3, SetContainerMetadata 3, SetContainerACL 3, SetBlobServiceProperties 2, SetContainerServiceMetadata 1.
- SAS: BlobPreflightRequest 134, ListBlobs 84, GetBlobProperties 24, GetBlobTags 11, GetBlobMetadata 11, GetBlob 9, PutBlob 2.
- AnonymousPreflight: BlobPreflightRequest 94.
- Anonymous: ListBlobs 79, GetBlob 3, Unknown 2, GetContainerProperties 2.

Separate API and response marginals are not a joint API/result breakdown. At least seven SAS GetBlob requests succeeded (nine requests, only two SAS errors overall); SAS PutBlob success unknown. No AccountKey GetBlob/PutBlob/DeleteBlob observed; administrative operations attempted, individual outcomes unknown. No anonymous success in observed window; preflight success is not blob access. Metrics cannot identify caller, container, SAS type, or authorization legitimacy. No breach established. Do not disable Shared Key on existing account before dependency audit; account/service SAS and user delegation SAS have different implications.

Partial static workflow review on Skog main: lantmateriet-azure-municipal-pointer-probe, lantmateriet-azure-readonly-access-test and lantmateriet-azure-synthetic-upload-probe use dedicated AZURE_CLIENT_ID_LANTMATERIET_FASTIGHET secret; national-harvest-azure-analysis-copy uses literal harvest writer client ID and vars.AZURE_CLIENT_ID; national-harvest-azure-reader-serving-benchmark uses vars.AZURE_CLIENT_ID; sync-kungjort-azure, viltdata-azure-archive and test-azure-blob-oidc use secrets.AZURE_CLIENT_ID. All eight use Azure login/OIDC. Actual secret/variable identity parity and full workflow/script dependencies remain unverified.

Next: read-only cost comparison of existing account role narrowing versus separate property account (Sweden Central LRS/ZRS, actual retained bytes including versions, transactions, transfer, migration overlap, diagnostics and Python runtime separately). Separate account with Shared Key disabled, OAuth default, dedicated writer and reader, no general GitHub grant is recommended for evaluation, NOT approved. Subscription Owner remains a privileged path. Complete workflow and group-access inventory, verify actual identity bindings and SAS dependencies; plan checksum-verified migration preserving originals and rollback, then positive/negative access tests after explicit provisioning approval. No Azure changes, new logs, data migration, production runtime or customer publication authorized. Customer publication remains blocked.


## 2026-12-13 – Property storage ZRS decision and preliminary cost/retention gate

Owner explicitly selected ZRS for the proposed separate property storage account. Record Standard_ZRS, StorageV2, Hot, Sweden Central as the design target, subject to availability and remaining security/cost gates. This is a redundancy decision, not authorization to provision, migrate, change existing RBAC or activate retention. Existing account remains unchanged.

Owner-supplied read-only Cloud Shell listing via Entra login: 13 current blobs, 130921 bytes, all Hot; two OIDC canaries (408 bytes), five synthetic delivery/active-pointer objects (1284 bytes), six private review CSV/manifest objects (129229 bytes). No complete municipal source package in this current listing. Private review files are protected real review outputs, not synthetic fixtures. No historical versions/snapshots/deleted blobs counted. Blob versioning enabled; blob and container soft delete enabled for 14 days; blob permanent-delete option false. This does not imply automatic expiry of old versions. Lifecycle policy and retained bytes not yet inventoried.

Cost evidence: SENTINEL_V2_STORAGE_COST_AND_SECURITY_GATE.md records Sweden Central General Block Blob v2 Hot USD retail meters: capacity LRS 0.0184 / ZRS 0.023 per billed GB-month; writes and list/create 0.05 / 0.0625 per 10k; reads and other 0.004 per 10k both. Reuse as planning rates, not subscription quote. National STAC metadata sum 4077655370 bytes (290 assets), not downloaded volume. Luleå ZIP 28033470 bytes, GPKG 74293248 bytes; ratio 2.65 extrapolates to about 10.81 decimal GB GPKG and 14.89 GB combined, not a national measurement. At illustrative 10 SEK/USD and treating decimal GB as billed units for conservative planning, combined capacity ~2.74 SEK LRS / 3.42 SEK ZRS monthly; 50 billed GB ~9.20 / 11.50 SEK; 100 ~18.40 / 23.00 SEK. Add index, staging, retained versions, operations, transfer, network/DNS, diagnostics, runtime and tax separately. No verified all-in cost or budget headroom. ZRS is zone redundancy, not independent backup or geographic disaster recovery.

Preserve existing 27-group calendar design: groups 1–27 run on corresponding days each month, 28–31 reserve; not a fixed 27-day interval. Average metadata ZIP volume ~151 MB/group; extrapolated GPKG ~400 MB/group. Actual group load, index size and import cost require pilot evidence. Do not silently choose PostGIS or another serving store; runtime decision remains open.

Proposed retention boundary (not approved): keep last validated active release and original source package as permitted; stage new version separately, validate complete group, checksums and scope before atomic activation; retain prior release for rollback only within explicitly approved rights/retention limits. Failed/incomplete run never triggers removal or replaces active data. No automatic lifecycle deletion until legal basis, exact retention, references, version/soft-delete/backup/log behavior and rollback tests approved. Current 14-day settings are evidence, not a new-account policy decision. Preserve existing private review outputs pending separate handling decision.

Next: read-only lifecycle policy and retained-version inventory (aggregate metadata only, no payload); compare network paths (public authenticated endpoint with restricted access versus private endpoint/DNS and compatible runner/runtime) and diagnostic ingestion/retention cost; establish subscription budget and all-in envelope. Complete identity dependency and effective-access design, obtain explicit provisioning approval before any cloud writes. Customer publication remains blocked.


## 2026-12-13 – Property retained-version inventory completed

Owner-supplied read-only Cloud Shell evidence: account management-policy show returned ManagementPolicyNotFound; no account lifecycle management policy currently exists. Blob versioning enabled, blob and container soft delete enabled for 14 days, blob permanent-delete option false. Property container listing with --include v and subsequent --include dsv returned 13 current versions (130921 bytes) and three previous versions (1419 bytes: 460, 460, 499), total 16 entries / 132340 logical bytes. No additional deleted entries or snapshots shown in the combined listing. This is scoped to the existing property container and visible listing, not deleted containers or account-wide inventory, and logical bytes are not unique billed block bytes. Previous version timestamps are consistent with synthetic pointer tests but object-name association was not verified. Initial spaced include flags failed; combined dsv succeeded.

Retention remains undecided: candidate 14 days after successful replacement for rollback, 14-day soft delete, versioning enabled and seven days for failed staging only if rights allow. These are proposals, not policy or approval; soft delete can extend effective recoverability beyond deletion time. Never use age alone to delete an active or referenced release. No automated deletion, Azure writes or changes to existing retention authorized. Rights, backup/recovery copies and reference-aware cleanup must be reviewed before activation.

Next: compare authenticated public endpoint versus private endpoint/DNS and runner/runtime connectivity, including network and diagnostic costs. Verify subscription budget and all-in envelope, then complete effective-access and provisioning gates. ZRS selection remains approved; separate account provisioning and customer publication remain blocked.


## 2026-12-13 – Property network options and Private Link price evidence

Owner-supplied read-only Azure CLI VNet and private DNS zone lists returned no rows in the current subscription. No network resources provisioned. Retail Prices API regional search returned Container Apps Environment Private Endpoint 0.100 USD/hour and Blob Features Private Endpoint Premium Hour Enabled 0.650 USD/unit and Data Processed 0.004 USD/GB; these are not selected standard Storage Private Link meters. Global search with regional deduplication initially obscured region; subsequent untruncated Global/Sweden Central output verified Virtual Network Private Link Global Standard Private Endpoint 0.01 USD/hour (meter e6ab7238-e433-4fe0-a2b2-2b2564df2cdb, effective 2020-02-01); Standard Data Processed Egress e7f162f6-7cb8-4cea-ad4f-12cdb5dda25b and Ingress 10caa28b-6479-4852-9eb7-610870cb6417, both 0.01/0.006/0.004 USD/GB at tiers 0/1000000/5000000, effective 2021-11-01. Duplicate rows are not additive. Global list rates are planning evidence, not subscription quote. Fixed Private Endpoint T1 14 USD/hour (8f81163e-4536-59a8-9b51-bc7e1d1ba0f2) not selected.

New Global Standard Service Endpoint Virtual Network meter 7220c6f4-ac36-524c-8535-64bae74b9758, 0.10 USD/hour, effective 2026-10-01. Microsoft Learn https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-service-endpoints-overview and https://learn.microsoft.com/en-us/azure/private-link/private-link-faq state ordinary VNet service endpoints have no additional charge; https://azure.microsoft.com/en-us/pricing/details/private-link/ lists a separate Standard service endpoint per-VNet hourly product. Do not equate products based on names; exact meter/resource applicability remains open. Confirm before provisioning. Candidate ordinary Microsoft.Storage service endpoint with Storage selected-network/default-deny firewall, dedicated runner and backend subnets, no bypass by default, Shared Key and anonymous access disabled, separate least-privilege identities. Public service address remains; Private Endpoint alternative permits disabling public network access. Service endpoint policies may restrict storage egress where supported; managed runtime compatibility must be checked, not assumed. No network option approved.

Illustrative 730h/month, 10 SEK/USD, 50 billed GB ZRS and 30 GB aggregate processed traffic: storage 11.50 SEK, standard Private Endpoint 73 SEK, traffic 3 SEK, DNS placeholder 5 SEK, subtotal 92.50 SEK. Ordinary VNet service endpoint candidate subtotal 11.50 SEK assuming no endpoint charge; hypothetical new meter adds 730 SEK/month, not expected cost or established applicability. Excludes compute, runner egress, diagnostics, operations, tax and other network costs. DNS rate, subscription budget/headroom and runtime still open. Next compare Python runtime VNet compatibility, minimum fixed costs and runner outbound path; verify DNS/diagnostic rates and new meter applicability before any provisioning. No Azure writes or customer publication authorized.


## 2026-12-13 – Python runtime regional retail price comparison

Owner-supplied read-only CLI confirms swedencentral in functionapp list-flexconsumption-locations. Microsoft.Web, Microsoft.App and Microsoft.OperationalInsights NotRegistered; Microsoft.Insights not returned, status unknown. No provider registration or provisioning performed. Availability listing is not proof of quota or successful deployment.

Sweden Central Flex Consumption USD retail meters: On Demand Execution Time a5521323-e093-53b5-b6bf-cabc4e098293 zero to tier 100000 GB-s then 0.000026/GB-s; On Demand Total Executions 784e0fc6-81bd-55cc-9f0b-3d0f628a7392 zero to tier 25000 units of 10 then 0.000004 per 10 executions. Always Ready Baseline a66216e4-91d6-57b7-b92a-edfc3676f116 0.000004/GB-s; Execution Time 6d2d0cea-6458-52fd-b9d2-1c4afbd42760 0.000016/GB-s; Total Executions 7df0d9a1-dd56-5167-b3c6-56bb85463e2b 0.000004 per 10. At 730h and 2GB, baseline alone 21.024 USD (~210.24 SEK at illustrative 10 SEK/USD); prefer on-demand for evaluation, not an approved runtime choice.

Sweden Central Container Apps USD retail meters (tier zero): Standard vCPU Active 4ea1c35d-d999-57d0-88f2-e689d3475fcd 0.000024/vCPU-s; Idle 27beb741-e49b-5a71-9f81-8a6703defc18 0.000003/vCPU-s; Memory Active 05396e31-2622-5cc8-9bb4-06d0ac9c6047 and Idle 7c930da8-0777-5729-8384-84010d2555da both 0.000003/GiB-s; Requests b0e8dad1-2d3f-594d-8b67-2bbeba27dc67 0.40/1M. Environment Private Endpoint 49cfd541-7844-558f-a645-6a1ee30f3a53, Environment Management dabe3e92-b5fb-51b8-a7a8-89f04686729e, Environment Planned Maintenance aa711df6-66a0-5367-a7c7-8e902390b653 and Dedicated Plan Management f2e51aaf-6c2e-5bdb-acdd-45ece8b2d2db each 0.10 USD/hour; applicability depends on configuration, do not sum or assume mandatory. Each continuous meter would cost 73 USD/month. Dedicated, GPU, hybrid and sandbox meters not selected. No subscription quote or confirmed free-grant eligibility.

Illustrative active-only comparison: Flex 2GB, ACA 1vCPU/2GiB, one second per request, full available monthly grants (Flex 100000 GB-s/250000 executions; ACA assumed standard Consumption grants 180000 vCPU-s/360000 GiB-s/2M requests, verify eligibility). At 100000 requests Flex 2.60 USD, ACA zero; at 250000 Flex 10.40 USD, ACA 2.10 USD. Not equivalent measured compute capacity; excludes startup, idle/cooldown, concurrency, host storage, image registry, network, diagnostics, tax and other costs. No measured latency or memory evidence yet. Verify ACA environment meter applicability, runtime subnet delegation and Storage firewall/endpoint compatibility, including Flex host storage dependencies. Next inspect existing synthetic Python implementation and stage bounded offline benchmark (cold/warm startup, peak RSS, latency, index loading, multiple designations and denial parity) without real property data or Azure calls. No runtime or network selection, provider registration, provisioning or customer publication approved.

## 2026-12-16 – villkorad lokal SQLite-arkitekturkandidat

[Beslutsunderlaget](PRIVATE_PROPERTY_SHARED_READER_ARCHITECTURE_DECISION.md) sammanställer verifierade 20k/200k syntetiska mätningar inklusive [ordinarie 200k writer-körning #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49840731830). Fyra oberoende shared-läsare rekommenderas som fortsatt syntetisk lokal kandidat, inte en godkänd driftmodell. Exakt signerad läsarvägs fasvisa CPU/RSS/disk/resursbudget återstår; inga runtime-/Azure-storlekar, nätverk, kommersiella rättigheter, live-identiteter, kundgränser eller kundpublicering beslutas. Nästa: isolerad syntetisk resursprob med oförändrade säkerhetsgrindar, därefter separat bedömning av produktionskraven ovan. Befintliga auth/runtime-grindar gäller oförändrade.

## 2026-12-16 – synchronized synthetic four-reader lifecycle evidence available

Exact [main 200k run #49902503670](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49902503670), job 153793174449, completed/success: 21/21 preflight, 726 bounded paired observations, sequential builder/serving RSS max 1401.40 MiB and whole-root allocated-file sample max 1359.49 MiB, no rewalks; old 4/4 denied after generation transition, new reference match and cleanup verified. The finite synthetic distinct-generation gate is now passed; retain existing local four-reader candidate and independent builder. See [architecture decision update](PRIVATE_PROPERTY_SHARED_READER_ARCHITECTURE_DECISION.md) and [exact resource evidence](PRIVATE_PROPERTY_ISOLATED_GENERATION_RESOURCE_20261216.md). Not full process-tree/cgroup attribution, real data, sustained customer workload, or cloud sizing. Next design minimal attributable resource envelope and bounded normal read load during build, then evaluate runtime/margins/private-pilot readiness under existing identity, rights, network and rollback gates. No provider registration, new resource, SKU, source access, key or customer publication authorized.
