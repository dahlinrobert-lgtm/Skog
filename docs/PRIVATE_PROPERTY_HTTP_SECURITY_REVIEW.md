# Privat fastighetssökning – säkerhets- och rättighetsgranskning 2026-12-13

## Evidens från main
- [Källspecifik rättighetsgranskning](source-rights-reviews/2026-12-04-lantmateriet-fastighetsindelning.md) och [rättighetsmatris](rights-and-restrictions-matrix.md): LM2026/171968, villkor LM2025/009269 v1.1, villkorat stöd för registrerade kunders kartor, analyser och bevakning inom ansökt ändamål. Ingen fristående rådataexport. OAPIF separat. Originalbeslut och villkor har inte återhämtats i denna granskning.
- [RBAC-export](LANTMATERIET_AZURE_RBAC_ASSIGNMENT_EXPORT_2026-12-06.md): äldre bred kontoövergripande Contributor-identitet får inte återanvändas för serving. [OIDC-probe](../.github/workflows/lantmateriet-azure-readonly-access-test.yml) testar namngiven syntetisk blob och nekad listning för pipelineidentitet, inte en separat runtime-läsare. Aktuell Azure IAM har inte liveinventerats.
- [Ortnamn-handler](../supabase/functions/_shared/search-ortnamn-handler.mjs) verifierar användarsession via auth/v1/user före Storage-read, har CORS-allowlist, POST och no-store. Den använder service role, läser hela request-body före faktisk storlekskontroll och saknar i denna fil särskild produktbehörighet/rate limit. Återanvänd principerna, inte automatiskt identiteten eller implementationen.
- [Offline API](../scripts/private_property_offline_api.py) är Python, inte direkt körbart i Deno. Run 49144248064 verifierar syntetisk funktion, inte nätverk. Ingen portning eller runtime vald.

## Föreslagna acceptansgrindar (ej godkänd deployment)
1. Verifierad session samt separat serverstyrd produktbehörighet; neka före indexåtkomst. CORS är inte autentisering. Testa saknad/utgången session, fel issuer/audience, nekad behörighet och verifierarfel.
2. POST med strikt JSON-schema, streaming bytegräns, timeout, begränsad samtidighet och per-användare kvot. Ingen söktext, token eller källrad i loggar. Generiska fel, no-store.
3. Separat runtime-identitet med minsta läsbehörighet till namngivna serving-objekt; ingen writer, listning, råarkiv, andra containrar eller klientcredentials. Verifiera faktiskt scope och ärvda roller före tilldelning; negativa tester på syntetiska canaries först efter godkännande.
4. Minimera svar: kandidatbeteckning, nödvändig referens och status; full intern proveniens stannar server-side. Ingen bulkexport, ingen automatisk juridisk upplösning, ingen falsk no-match vid fel. Attribution och explicit användarval. Separat geometri-/bevakningskontrakt.
5. Dokumentera GDPR-grund, roller, retention, gallring, EU/EES, DPF, biträden och bolagsövergång. Ansökt Azure-lagring innebär inte automatiskt godkännande av annan lagring eller behandling.
6. Nästa steg: syntetisk transportadapter utan socket, deployment eller verkliga credentials, med injicerad verifierare och deny-before-read tester. Jämför därefter Python-runtime med befintlig Deno-gateway utan att välja driftplattform i förväg.

Ingen produktionskod, Azure/Supabase-konfiguration, rättighetsstatus eller kundvisning ändras.

## Syntetisk transport mot faktisk versionslagring – staged 2026-12-13

PR efter #1411: `tests/test_private_property_transport_store_integration.py` integrerar den riktiga `SyntheticIndexStore.publish/current/search_current` med `scripts/private_property_synthetic_transport.handle` utan mock av datalagret, nätverk eller verifieringstjänst. Fall: inget aktivt index, komplett release med tvetydig referens, en kandidat, olöst referens, scoped no-match, ofullständig ersättning, korrupt katalog/checksumma, otillåtet kommunområde och nekade förfrågningar före indexläsning. Referenssvar är minimerade och bevarar status; full intern proveniens ligger endast i lagret. Separata callbacks är fortfarande **simulerade**, inte verklig session, produktentitlement eller kvot. Även streaming-timeout, attackbudget och runtime-identitet återstår.

Testklassen ärver `VersionedIndexTests`, så unittest-discovery återkör de befintliga indexfallen utöver nya tester; CI-antalet inkluderar dessa ärvda tester, inte bara unika integrationstester. PR och main-test återstår; inga produktionsrättigheter ändras.

## Run #4 och transportgränsens negativa tester, 2026-12-13

PR [#1412](https://github.com/dahlinrobert-lgtm/Skog/pull/1412) mergad i `main` via `f15c09c46e551d796866f1ec5003ab854d2442ad`. Manuell [Private property synthetic transport #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49161904002) från samma `main`-commit, `workflow_dispatch` attempt 1, `completed/success`: två suites `7/7` samt `34/34` (ärvda indexfall återkörs). Ingen verifiering av verklig autentisering, tjänstedrift eller kunddata.

Nästa avgränsade PR förstärker strikt offline-transportvalidering: JSON får inte innehålla NaN/Infinity, extra requestfält avslås före indexläsning, backend-scope kräver explicit `source_attested=false` och `national_coverage_verified=false`, duplicerade eller felaktiga kandidat-ID:n blockeras, och trasiga chunkgeneratorer fail-closed. Testerna är syntetiska och ska köras i CI och manuellt på `main` innan de betraktas verifierade. Bytegräns i adaptern är inte en verklig nätverks-timeout, rate limiter eller runtime-resursgräns. Ingen annan autentisering eller driftmodell väljs här.

## Syntetisk typ- och komponentgrind (staged, 2026-12-13)

PR [#1413](https://github.com/dahlinrobert-lgtm/Skog/pull/1413) är mergad i `main` via `5d115c0fb1e5f2dcc93f1252d0a7aab30e4a4b39`. [Private property synthetic transport #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49162295075) kördes på samma SHA från `main` (`workflow_dispatch` attempt 1, `completed/success`): loggen visar `Ran 12 tests`, `OK` och `Ran 35 tests`, `OK`; 47 exekveringar med återkörda ärvda indexfall. Inga verkliga identiteter eller kunddata användes.

Nästa steg gränsar syntetisk transport till exakt `SyntheticIndexStore` samt validerar alla fyra komponentvärden före anrop till den privata sökmodulen. Det förhindrar att ogiltiga, redan avvisningsbara förfrågningar läser det lokala indexet. Testcallbacks är fortfarande endast simulerade förfrågningsgrindar. Ingen JWT-verifierare, faktisk kvotstyrning, deployment eller Azure-läsidentitet har implementerats. Testa PR-CI och manuell main-körning före verifieringspåstående.

## Verifierad main-körning #8 och syntetisk verifierargrind (2026-12-13)

PR [#1414](https://github.com/dahlinrobert-lgtm/Skog/pull/1414) är mergad i `main` via `e6f73e6b71870b6550d8501e06c6e8f2059a52af`. Manuell [Private property synthetic transport #8](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49162660280) kördes från `main` på exakt samma SHA (`workflow_dispatch` attempt 1, `completed/success`): loggen visar `Ran 14 tests` och `Ran 35 tests`, båda `OK`; 49 exekveringar inklusive ärvda indexfall.

Nästa PR-stage inför explicita kontroller för saknade/icke-anropbara injicerade verifierings-, entitlement- och admissionsfunktioner, samt utökar negativa tester för felaktigt formaterade subject, truthy-värden som inte är bokstavligen `True`, och callback-undantag. Det är fortfarande **mockad offline-auktorisering**, inte riktig JWT- eller produktautentisering, verklig kvot, uppdaterad IAM eller en HTTP-tjänst. Testerna återstår att verifiera med PR-CI och manuell main-körning.
