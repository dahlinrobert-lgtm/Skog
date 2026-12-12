# Nationell avverkningsanalys – arkitektur- och säkerhetsgranskning av framtida tjänsteläsare

**Granskningsdatum:** 2026-12-12  
**Granskad main:** `78a9d6831a40c8caa288261373387741ed05531d`  
**Status:** Dokumentbaserad arkitekturgranskning genomförd. Ingen tjänsteläsare, RBAC, nätverksregel eller kundfunktion har aktiverats eller ändrats.

## 1. Sammanfattande beslut

Den verifierade Azure-kopian kan användas som teknisk grund för fortsatt design, men den befintliga GitHub Actions-reader-identiteten ska inte automatiskt bli produktionsidentitet för Skogskoll.

Rekommenderad målbild är:
1. Behåll GitHub OIDC-reader som separat drift-/auditidentitet för manuella inventeringar och verifieringar.
2. Skapa först när en faktisk runtime och dess behov är bestämda en separat tjänsteidentitet (helst Azure Managed Identity om tjänsten körs i Azure; annars workload federation/OIDC utan klienthemlighet).
3. Ge tjänsteidentiteten enbart läsbehörighet till den minsta datayta som tjänsten behöver. Föredra en separat curated/serving-container framför åtkomst till hela råarkivet.
4. Låt ett server-side API kontrollera användarens identitet, kund-/fastighetsbehörighet och ändamål. Ge inte webbläsaren eller kunden direkt åtkomst till råarkivcontainern.
5. Håll licens, dataskydd, intern analys, tjänsteläsning och kundvisning som separata godkännandegrindar.

**Ingen produktionsaktivering rekommenderas i detta steg.** En dokumentbaserad granskning är inte en livekontroll av Azure IAM, nätverk eller applikationsruntime.

## 2. Verifierat nuläge och evidens

- GitHub `main` dokumenterar en privat container `stskogkolldata/skogsstyrelsen-national-harvest` i Sweden Central.
- Den daterade analyskopian av snapshot `20261202T180727Z` innehåller 133 809 features. JSON-storlek och SHA-256 samt canonical SHA-256 finns dokumenterade i `AI_HANDOVER.md`, `SKOGSKOLL_DATA_OVERVIEW.md` och `STORAGE_INVENTORY.md`.
- Workflow [Copy national harvest analysis export to Azure #5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48963632766) rapporterade `status=verified`; en separat reader gjorde byte-for-byte-readback av JSON, manifest och restore-rapport. Destinationens exakta blob-set fanns redan, så `azure_writes=0`.
- GitHub-originalet `data/national/` och OneDrive-reserven lämnades orörda.
- Containern är dokumenterad som privat (`publicAccess=None`). Reader-identiteten har container-scope `Storage Blob Data Reader`; reader-smoketest har verifierat listning och nekad upload.
- Den dedikerade reader-identiteten är en GitHub OIDC-identitet knuten till GitHub Environment `national-harvest-archive`. Det verifierar GitHub Actions-läsning, inte en separat runtime-identitet för en kundtjänst.
- Den dokumenterade container-WORM-policyn är en dag och `Unlocked`. Overwrite-skydd har verifierats under retention; olåst policy ger inte delete-skydd.
- Rättighetsmatrisen anger CC0-grund för kopiering/kommersiell återanvändning av den specifika geodataprodukten. Den säger uttryckligen att dataskydd/indirekt identifiering och kundvisning måste bedömas separat.

## 3. Identiteter och behörighetsgränser

| Identitet | Avsedd användning | Dokumenterad behörighet/evidens | Slutsats |
|---|---|---|---|
| Dedikerad GitHub reader (`6348d03f-5b10-45b8-8e50-40022b901b49`) | GitHub Actions inventory, readback, audit/restore | Container-scope `Storage Blob Data Reader`; negativ upload-test passerat | Behåll som CI-/auditidentitet. Den kan läsa/lista containern, inte bara analys-prefixet. |
| Dedikerad GitHub writer (`67c08a68-0d58-4968-bb70-e3ed81b2c036`) | Avgränsade manuella arkivskrivningar | Separat container-scope custom role; syntetiskt delete-test nekades; create-only-flöde använt | Ska inte användas av kundtjänstens runtime. |
| Framtida tjänsteläsare | Server-side läsning för applikationsfunktion | Inte identifierad, skapad eller live-verifierad i denna granskning | Kräver separat design, identitet, federering/managed identity, RBAC och negativa tester. |

### Behörighetsrekommendation

- Använd inte den breda gemensamma `skogskoll-github-actions`-identiteten.
- Återanvänd inte writer-identiteten för runtime.
- Tilldela ingen `Storage Blob Data Contributor` till tjänsten.
- `Storage Blob Data Reader` på container-scope ger list-/läsåtkomst till hela containern. Det är en rimlig CI-readergräns, men kan vara bredare än vad en produktionskonsument behöver.
- Om tjänsten endast behöver en begränsad delmängd: föredra separat serving-container med uttryckligt publicerat, minimerat material. Alternativt utred Azure ABAC-villkor för blob-prefix och verifiera dem med positiva och negativa tester innan användning; anta inte att prefixisolering följer av vanlig container-scope RBAC.
- Inventera även ärvda rolltilldelningar på konto-, resursgrupps- och prenumerationsnivå för den slutliga principalen. En snäv rolltilldelning tar inte bort bredare ärvda rättigheter.
- Om tjänsten körs i Azure är Managed Identity normalt förstahandsval. Utanför Azure: workload federation/OIDC med exakt avgränsad issuer/subject/audience. Inga långlivade klienthemligheter.

## 4. Rekommenderad data- och applikationsarkitektur

Skilj mellan tre lager:

1. **Rått källarkiv:** den daterade, integritetsverifierade analyskopian och framtida källobservationer. Endast betrodda backend-/dataförvaltningskomponenter får åtkomst.
2. **Curated serving-lager:** ett separat, versionsmärkt dataset med endast de attribut och geometrier som godkänts för en bestämd tjänstefunktion. Här sker dataminimering och eventuell generalisering/filtrering.
3. **Kund-API/UI:** server-side API autentiserar användaren, kontrollerar kund-/fastighetsbehörighet och returnerar endast tillåtna resultat. Klienter får aldrig råa Azure-credentials, breda SAS-token eller direkt list-/read-åtkomst till råcontainern.

Kundspecifik filtrering ska ske server-side och vara fail-closed. Ett saknat kund-/fastighetsunderlag får inte leda till att hela nationella datasetet returneras. Logga åtkomstbeslut och datasetversion utan att i onödan skriva geometri, ärendebeteckningar eller andra identifierande payloadvärden i loggar.

## 5. Dataskydd och indirekt identifiering

Den granskade produktens dokumenterade attribut omfattar bland annat OBJECTID, geometri, ärendebeteckning, anmälningsår/-datum, län/kommun, avverkningstyp, skogstyp, arealer och ärendestatus. Den publicerade fältlistan saknar namn och personnummer, men det är inte tillräckligt för att klassificera datasetet som anonymt.

Geometri och ärendebeteckning kan i kombination med fastighetsregister, andra öppna källor eller kunduppgifter möjliggöra indirekt identifiering. Exakt polygongeometri ska därför behandlas som potentiellt identifierande tills en dokumenterad bedömning visar annat.

Före kundvisning ska ansvarig part dokumentera:
- ändamål och rättslig grund för den egna behandlingen;
- personuppgiftsansvarig/biträdesroller och eventuell personuppgiftsbiträdeskedja;
- dataminimering per kundfunktion, inklusive om OBJECTID/ärendebeteckning verkligen behöver exponeras;
- om geometri kan visas exakt, generaliseras, aggregeras eller endast användas server-side;
- lagringstid, gallring, åtkomstloggning, incidenthantering och registrerades rättigheter;
- om en konsekvensbedömning (DPIA) krävs utifrån behandlingens art, omfattning, sammanhang och risk.

CC0 löser inte dessa dataskyddsfrågor. Denna granskning är inte en juridisk bedömning eller DPIA.

## 6. Nätverk, lagringsskydd och drift

- Privat containeråtkomst (`publicAccess=None`) är verifierad i dokumentationen; det betyder inte i sig att Storage Account har privat nätverksåtkomst.
- Tidigare Azure-inventering dokumenterar Storage Account public network access som Enabled/default Allow. Aktuell status måste kontrolleras på nytt före runtime-anslutning. Ändra inte kontogemensamma nätverksregler utan beroendeinventering.
- En-dags olåst WORM skyddar verifierat mot overwrite under retention, inte mot delete och inte som långsiktigt bevarandebeslut. Definiera separat retention och återställningsmål.
- Säkerställ TLS, kryptering, hemlighetsfri autentisering, larm på ovanlig läsvolym/åtkomst och spårbarhet till runtime-/kundidentitet.
- Begränsa applikationens läsbudget och svarsstorlek; använd cache med versions-/snapshot-ID så att ett kundresultat kan spåras till exakt källobservation.

## 7. Grindar före implementation

| Grind | Krav för godkännande | Nuvarande status |
|---|---|---|
| Källdata och integritet | Manifest, postantal, SHA-256 och restore verifierade | Godkänd för den daterade analyskopian |
| Licens | Produktspecifik CC0-bedömning dokumenterad | Godkänd för kopiering/återanvändning enligt matrisen |
| Runtime-identitet | Separat managed identity/OIDC, minsta RBAC, ärvda rättigheter inventerade | Öppen |
| Nätverk | Aktuell account-/container-/runtime-väg verifierad; inga oavsiktliga publika vägar | Öppen |
| Dataskydd | Ändamål, rättslig grund, minimering, retention och DPIA-behov dokumenterade | Öppen |
| Kundbehörighet | Server-side tenant-/fastighetskontroll och negativa isoleringstester | Öppen |
| Kundvisning | Fält-/geometrispecifikt godkännande och produktbeslut | Öppen |

## 8. Testplan för framtida tjänsteläsare

Innan driftsättning ska minst följande verifieras i isolerad testmiljö:
1. Tillåten läsning av exakt avsedd serving-data och nekad läsning av råarkiv/andra containrar där det inte behövs.
2. Nekad upload, overwrite, delete, policyändring, rolländring och containerhantering.
3. Nekad åtkomst från fel GitHub-repo/environment eller fel runtime-identitet.
4. Tenant-isolering: kund A kan inte läsa kund B:s fastighetsurval, cache, export eller historik.
5. Saknat/ogiltigt behörighetsunderlag ger tomt/avvisat svar, aldrig nationell fallback.
6. API returnerar endast godkända fält och geometrier; loggar innehåller inte råa payloads.
7. Återstart/cacheinvalidering bevarar datasetets snapshot-ID och ger inte blandade versioner.
8. Återställning och incidentprocedur testas utan att ändra källarkivet.

## 9. Avgränsning och nästa steg

Denna granskning har endast använt dokumentation och källfiler på GitHub `main`. Ingen Azure Portal/CLI-livekontroll, Entra-rollinventering, nätverkskontroll, kodändring i runtime eller kundpublicering har utförts.

**Nästa konkreta steg:** uppdatera och godkänn denna design som målarkitektur; därefter inventera den faktiska Skogskoll-runtime som ska läsa materialet och besluta om curated serving-lager behövs. Först därefter ska runtime-identitet och RBAC skapas. Behåll kundvisning avstängd tills dataskydds- och kundbehörighetsgrindarna är dokumenterat godkända.


## 10. Uppföljning 2026-12-12 – faktisk runtime inventerad

Efter denna dokumentbaserade granskning har liveprojektet och kundkodens runtime inventerats. Resultatet och det mer konkreta arkitekturbeslutet finns i [NATIONAL_HARVEST_SERVICE_RUNTIME_INVENTORY.md](NATIONAL_HARVEST_SERVICE_RUNTIME_INVENTORY.md).

Den faktiska kundappen är statisk GitHub Pages med Supabase Auth. Det enda anslutna Supabase-projektet är `skogskoll-test`; den enda aktiva Edge Function är `search-ortnamn`, som är en separat Luleå-testfunktion och inte läser Azure. Den manuella ingestion-workern läser ArcGIS direkt och använder Supabase service-role/RPC. Ingen nationell payload är importerad i Supabase och ingen tjänsteläsare finns.

**Målbeslut:** Azure Functions HTTP API med system-assigned Managed Identity, läsbehörighet endast på en ny privat curated serving-container. API:t validerar Supabase user JWT och läser kundens område med användarens JWT/RLS. Supabase Edge Function ska inte få en Azure client secret som genväg. Råcontainern förblir utanför kundruntime.

**Nästa steg:** utforma och benchmarka serving-datasetkontraktet innan någon Azure- eller Supabase-resurs skapas. Kundvisning är fortsatt avstängd.
