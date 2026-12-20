# Fastighetsrotation – avgränsad ARM-census, fas A (förslag)

**Status:** offline-kandidat, ingen verklig körning godkänd. HOLD kvar. Task-ID PROPERTY-ANCHOR-CENSUS-A. Detta är ett privat körplanskontrakt, inte ett live-runbook/CLI-kommando, autentiserat ägarbeslut, resursbeslut eller produktionsauktorisation. Inga verkliga resurs-ID, principal-ID, tokens eller råsvar i detta publika repo.

## 1. Varför denna etapp

#1966:s fem lokala SQLite-stores visar att ett separat kvarvarande checkpoint stoppar lokal samordnad rollback; all-five rollback är en negativkontroll. Detta säger inget om faktisk oberoende restore-, admin- eller retentiondomän i Azure. Den tidigare [rotationsplanen](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md) och #1945:s censusutkast är underlag. Återanvänd tidigare PM-027:s ARM-only scope/role-inventerings normaliserare i `scripts/rewetting_pilot_azure_custody_inventory.py`; tidigare konto-/role-rapporter är historiska och kan inte användas som aktuell evidens. Ingen ny datakälla skapas.

## 2. Föreslagen exakt avgränsning att godkänna separat

| Fält | Förslag, ej godkänt |
|---|---|
| Mål | Ett befintligt privat storagekonto i avsedd privat subscription, och exakt en befintlig privat fastighetscontainer. Inga nya resurser. |
| Identitet | Separat Entra-identitet i godkänd tenant, med minsta erforderliga ARM-readbehörighet; inte importer/writer, Shared Key, SAS, Owner/Contributor som köridentitet. Om sådan identitet saknas: STOP, inga spontana RBAC-ändringar. |
| Körplats | Ägarens privat kontrollerade befintliga miljö; exakt körplats, verktyg och autentisering specificeras innan exekveringskandidat tas i bruk. Ingen automatisk login/token-export eller installation. |
| Bindning | Tenant, subscription, principal, account ARM-ID, container, unikt nonce, explicit UTC-fönster och exakta 8 GET-begäranden binds i privat plan-SHA. Inget rått ID skickas i chatt/PR. |
| Budget | Max 8 ARM wire-försök i ordning, en samtidig; max 25 s per försök och 300 s totalt föreslagna gränser. Ingen retry, redirect, pagination eller extra discovery. Autentiserings-/preflight-trafik separat scope/budget före eventuell körning; inte dold i de 8 ARM-anropen. |
| Bytes | Max 256 KiB per svar, 2 MiB totalt; offline-reduceraren validerar post-capture storlek, **inte** nätverksgräns. En framtida exekverare måste ha faktisk streaming-/deadline-/cleanup-grind före godkännande. |
| Kostnad | Ingen ny resurs, licens, VM, datatransfer eller kostnad avsiktligt; ägaren godkänner kostnadsgräns separat. Ingen garanti om noll fakturerade kostnader. |
| Resultat | Kort sanerad JSON med fasta fält, counts, flags, okänt/partiellt. Ingen rå Azure JSON, feltext, scope-ID, role-/principal-ID, IP, policytext, token, blobnamn eller datainnehåll publiceras. |

Målens exakta ID och identitet väljs privat av Robert. Inget konto antas utifrån äldre rapporter. Runtime-dispatch är **inte implementerad**; planen är inte en instruktion att köra befintliga CLI-skript hela. Ingen implicit ärvning av tidigare one-shot-godkännanden.

## 3. Fast requestlista

Bas `A=/subscriptions/{sub}/resourceGroups/{rg}/providers/Microsoft.Storage/storageAccounts/{account}`, `C=A/blobServices/default/containers/{container}`. Endast HTTPS `management.azure.com`. Alla requests GET utan body, med Entra ARM-audience (framtida exekverare). Kontrollera API-versionerna mot aktuell Azure-miljö innan godkännande; avsaknad av endpoint/behörighet = STOP, inte fallback.

| Nr | Logical operation | Path | API | Utdata |
|---:|---|---|---|---|
| 1 | account | A | 2025-06-01 | Shared Key, public blob/network, default network action, SKU, HNS, HTTPS only, version-WORM flag |
| 2 | blob_service | A/blobServices/default | 2025-06-01 | Versioning, blob/container soft-delete, change feed, point-in-time restore metadata |
| 3 | container | C | 2025-06-01 | Public access, immutability/legal hold + version-WORM flags |
| 4 | lifecycle | A/managementPolicies/default | 2025-06-01 | Antal rules, enabled/disabled/unknown, rules med delete actions |
| 5 | account_roles | A/providers/Microsoft.Authorization/roleAssignments | 2022-04-01 | Scope/condition/principal-type counts, definition reference count |
| 6 | account_denies | A/providers/Microsoft.Authorization/denyAssignments | 2022-04-01 | Scope/condition och deny-metadata counts |
| 7 | container_roles | C/providers/Microsoft.Authorization/roleAssignments | 2022-04-01 | Som nr 5 |
| 8 | container_denies | C/providers/Microsoft.Authorization/denyAssignments | 2022-04-01 | Som nr 6 |

Nr 5–8 använder exakt `$filter=atScope()` (URL-escaped). Ingen roll-definition, Graph, PIM, management group discovery eller data-plane-anrop i fas A. En 404, även för lifecycle, blir unavailable, inte bevis för att policy saknas. Över 32 assignment rows eller nextLink stoppar; ingen automatisk uppföljning. En tom page betyder endast observerad tom page, inte fullständig effektiv åtkomst. Över 100 lifecycle rules stoppar. Första icke-200, ogiltiga/för stora svar, fel identity, fel ordning, omdirigering, timeout, okänd/partiell täckning stoppar faktisk körning när den senare implementeras. Offline-reduceraren behåller okända enskilda fält i korrekt returnerade svar; alla resultat är HOLD, även åtta observerade 200-svar.

## 4. Offline-kontrakt och gränser

`scripts/lantmateriet_azure_anchor_census_plan.py` bygger fasta requests och privat bindning, utan dispatch/CLI/credentials. Reducerar en strikt ordnad prefix av syntetiska/privata trusted observation envelopes, exakt plan- och request-SHA, ordinal/tidsfönster, status och begränsat JSON-svar; upptäcker swappade/replayade, främmande resurs-ID, omfång, överstorlek, dubbla JSON-nycklar, pagination/duplicerade assignment ID, främmande scope och svar efter STOP. Reporten är inte en autentiserad receipt; envelope kan fabriceras i en obetrodd miljö. Ingen verifiering av verklig transport, access token, trusted clock, MFA, roll/restore/completeness eller cross-account isolation. SHA är bindning, inte signatur. Ingen dold godkännande-/releaseväg.

Tidsramen bindes i planen; offline reduceraren kan inte bevisa real verklig förbrukning. Framtida exekverare måste observera varje wire-försök, strikt endpoint och status, inte förlita sig på CLI:s eventuella interna retry, samt stoppa och bekräfta cleanup. Separat autentiserad ägardisposition mot exakt kodrevision, plan-SHA, kort giltighet, unik engångsreservation och godkänd identitet/verktyg krävs före dispatch. Ingen bredare discovery om den godkända resursen inte hittas.

## 5. Kvarstående faser

- **B:** efter A:s sanerade partiella/kompletta resultat, separat bounded explicit role-definition-/condition-/group-/PIM-/inherited-/deny- och management-scope analys. Policy-/role-change-, key-/delegation-/SAS-auktoritet måste kartläggas. Inga roll-/policyändringar.
- **C:** separat godkänd HEAD på förhand pinad *syntetisk* exakt blobversion (version-ID + ETag), inga blobbody-anrop, ingen latest-fallback. Verifiera faktiskt locked WORM och retentionhorisont per version; container-/accountflagga eller soft delete räcker inte. Ingen syntetisk blob provisioneras i fas A.
- **D:** verifiera separata kontroll-/evidens-/restore-/admin-domäner och oberoende behörigheter, besluta retentionhorisont, kostnad, recovery/HOLD. WORM löper ut och blockar inte nödvändigtvis nya versioner; full referens- och versionscensus krävs. En framtida skrivpilot måste vara separat godkänd, disposable, syntetisk och explicit scoped. Ingen release, dataimport, schemaläggning eller gallring.

## 6. Officiella servicekontrakt kontrollerade 2026-12-20

- [Account Get Properties](https://learn.microsoft.com/en-us/rest/api/storagerp/storage-accounts/get-properties?view=rest-storagerp-2025-06-01), [Blob Services Get Service Properties](https://learn.microsoft.com/en-us/rest/api/storagerp/blob-services/get-service-properties?view=rest-storagerp-2025-06-01), [Container Get](https://learn.microsoft.com/en-us/rest/api/storagerp/blob-containers/get?view=rest-storagerp-2025-06-01), [Management Policies Get](https://learn.microsoft.com/en-us/rest/api/storagerp/management-policies/get?view=rest-storagerp-2025-06-01).
- [Role Assignments List For Scope](https://learn.microsoft.com/en-us/rest/api/authorization/roleassignments/listforscope?view=rest-authorization-2022-04-01), [Deny Assignments List For Scope](https://learn.microsoft.com/en-us/rest/api/authorization/deny-assignments/list-for-scope?view=rest-authorization-2022-04-01).
- [Prevent Shared Key authorization](https://learn.microsoft.com/en-us/azure/storage/common/shared-key-authorization-prevent), [Version-level WORM](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-version-level-worm-policies), [Get Blob Properties](https://learn.microsoft.com/en-us/rest/api/storageservices/get-blob-properties).

Dessa dokument visar API/form och principer, inte nuvarande kontoinställning, verifierad effektiv RBAC eller oberoende retention. HOLD kvar.

## 7. Offline-exekveringsrepetition (PROPERTY-ANCHOR-CENSUS-A-EXEC)

Denna kandidat är **avsiktligt inert**. Endast en fast publik syntetisk tenant/subscription/principal/account/container och en publik testnyckel accepteras. Den kan inte anropa ARM eller hämta credentials. Ed25519-dispositionen binder exakt plan-SHA (inklusive nonce och UTC-fönster), uppgiven kodrevision, per-request- och totalbudget; den verifieras före lokal engångsreservation. Nyckeln är en testnyckel, inte ägarautentisering, och revisionen är jämförd mot ett förväntat argument, inte mätt kod. Ingen verklig ägardisposition, tokenbindning eller trusted clock är bevisad.

Linux-fixture: förhandsvald kanonisk befintlig lokal katalog, O_EXCL per nonce, fsync av marker och katalog innan barnprocess startas; ingen reuse/repair/retry även vid ofullständig marker, avbrott eller samma nonce med nytt signerat budgetvärde. Förutsätter betrodd, kvarvarande katalog; alternativ root, radering, rollback, administratör eller direkt bypass kan undandra spärren. Ingen ny produktionsjournal eller WORM-lagring.

En spawnad direktbarnsprocess per planerat GET i fast ordning, exakt planerad requestdigest kontrollerad före lokal terminal-fixture. Barn använder en bounded BytesIO-läsning i högst 8192 B chunks, fast shared buffer 256 KiB och en-byte överskridandedetektion, inga verkliga HTTP-anrop. Fixture body är i förväg tillhandahållen, alltså inte wire- eller total RAM-bevis. Icke-200 avbryter utan att läsa felbody; därefter reduceras endast exakta observationer med befintliga saneraren. Max åtta processstarter (konservativt antal, inte nätverksförsök), monotona tidsbudgetar före spawn och accept av direktbarnsresultat, kill/reap vid timeout, separat upp till två 1 s cleanup-grace-perioder. Inget resultat efter timeout även om barnet hunnit fylla bufferten. Processstart, lokal fsync och reducering har ingen hård realtidsgräns; ingen process-tree-, remote-quiescence-, transport-retry-, TLS- eller streaming-wire-verifiering. Osäker cleanup stoppar fortsatt exekvering; ingen release. Alla resultat är HOLD med live_dispatch=false, owner_authorized=false. Inga verkliga resursidentifierare eller rådata in/ut.

Nästa steg efter grön CI: separat offline HTTP-terminaltransport som kontrollerar faktiska metod/URL, försök, redirect, response stream och timeout/cleanup, och separat autentiserad ägardisposition med verifierad revision/identitet samt beständig scope-reservation. Inget verkligt Azure-anrop innan samtliga grindar och uttryckligt nytt ägarbeslut.

## 8. Offline HTTP-wire-repetition (PROPERTY-ANCHOR-CENSUS-A-WIRE)

Endast fast publik syntetisk scope och namnlöst lokalt AF_UNIX/SOCK_STREAM socketpar. Ingen DNS, connect/listen/bind, TLS, token, extern nätverksanslutning eller Azure. En ny domän i den publika Ed25519-testdispositionen binder socketpair/HTTP1-profilen, utöver plan/revision/tid/budget. Den gamla BytesIO-profilens signatur är inte giltig här och vice versa. Samma befintliga nonce-reservation, direkta barnsupervisor, tidsbudget, reducerare och HOLD återanvänds; ingen ny auktoritativ journal. Lokalt rollback/radering/alternativ root och oautentiserad revision kvarstår.

Exakt planerad requestdigest verifieras i barnet; en enda GET-sendall med origin-form, exakt Host management.azure.com, planens path och query, fasta Accept/Accept-Encoding/Connection-headers, ingen body eller credentials. Lokala peer-tråden läser högst 2049 B genom write-half-close och kräver exakt syntetisk förväntad request; inga callbacks till externa nätverk. Endast en socket per anrop, inget redirect/retry/pipelining eller fallback, max åtta spawnförsök (konservativ övre gräns, inte bevis om verkliga ARM-försök).

Strikt HTTP/1.1 parser: högst 8192 B headers och 64 fält, endast slutstatus 200–599, inga dubletter, foldade/ogiltiga headers, transfer-encoding, trailers, upgrade eller komprimering. 200 kräver application/json (ev. charset=utf-8) och exakt Content-Length 0–256 KiB; recv i högst 8192 B chunks i tidigare bounded buffert; för kort/extra data eller saknad EOF stoppar. Icke-200 avbryter utan att läsa error/redirect-body eller följa Location; inga råa svar/URL:er publiceras. Den befintliga reduceraren får endast validerad body och kontrollerar semantik/pagination. Skilda profile-signaturer och gemensam reservation mot replay mellan profiler.

Verklig socketpair-byteöverföring, inte verklig HTTPS/ARM eller OS-egress-isolering: den privata testpeeren körs i samma barnprocess, svar är förladdade, ingen generell HTTP-klient, TLS/DNS/certifikat/HTTP2/komprimerad eller chunked ARM-response-stöd bevisat. Per-request/total monotona budgetar och direktbarnsavslut återanvänds; blockerad header/body/EOF/efter resultat och crash stoppar, inget resultat om barn inte är avslutat i tid. Spawn, fsync och reducering har ej hård realtidsgräns; ingen process-tree eller fjärrstädning verifierad. Alltid HOLD, actual_azure_attempts=0, owner_authorized=false, live_dispatch=false, release=false. Nästa: isolerad produktionsnära HTTPS-policy-/terminalrepetition med faktisk offline TLS, verifierad transportprofil och revisions-/identitetsbunden ägardisposition; separat beslut om verkliga credentials och Azure-scope först efter dessa grindar.

## 9. Offline TLS/HTTPS-repetition (PROPERTY-ANCHOR-CENSUS-A-TLS)

Native Python ssl/OpenSSL över namnlöst AF_UNIX/SOCK_STREAM socketpair; ingen DNS, connect/listen/bind, extern network/TLS, system-store mutation, token eller Azure. En separat publik Ed25519-testdomän binder TLS-profil, tidigare plan/revision/tid/budget. Samma befintliga nonce-reservation, direkta barnsupervisor, HTTP-requestdigest och bounded parser/reducerare (liten phase-5 TLS-felrefactor); signaturer mellan BytesIO, HTTP och TLS-profiler avvisas, samma nonce förbrukas över alla profiler. Ingen ny auktoritativ journal.

Parent genererar en temporär publik syntetisk ECDSA P-256 root/intermediate/servercertifikatkedja och särskilda negativa profiler, privat testkatalog, nyckelfiler 0600, automatisk städning. Ingen extern certifikatimport; preparering sker före supervisorbudget/reservation, använder verklig lokal väggklocka men ingen trusted time eller kodattest. Native TLS min 1.2, CERT_REQUIRED, strict X.509, SAN/värdnamn management.azure.com, CN-fallback av, exakt SNI och ALPN http/1.1. Inga HTTP-bytes innan native handshake och separat verifiering lyckas.

**Miljöfynd:** lokal Python 3.12.16/OpenSSL 3.5.10 hade redan en ambient CA i nyskapad SSLContext före explicit root-load. Ingen systemtrust ändrades eller antogs tom. Därför verifieras den faktiska DER-leafens SHA-256 mot det förberedda fixture-certifikatet och verifieras dessutom med cryptography PolicyBuilder/Store som innehåller exakt egen syntetisk root, med förberedd fixture-intermediatekedja och exakt DNSName. Detta är inte en oberoende upptagning av den faktiskt presenterade TLS-intermediatekedjan, men kombinerar native servercheck med en separat explicit-root-verifiering av faktiskt peer-leaf. Extra ambient CA räcker inte. Cryptography 50.0.0 lokalt, verifierings-API måste finnas i CI (ingen downgrade/fallback).

Testat giltig kedja/TLS 1.2 och 1.3-kompatibel profil, fel SAN trots matchande CN, CN-only, okänd root, expired/future, saknad intermediate, fel EKU, saknad ALPN, extra-root/leaf-swap-negativkontroller, ändrad request, redirect, framing, övergräns, truncation och ragged EOF. 200 kräver både bounded HTTP-body/EOF samt ren TLS close_notify/unwrap på båda sidor; abort på felstatus/invalid wire utan retry. Blockerad handshake/header/body/EOF/efter resultat och crash stoppar via samma monotona per-request/total tidsbudget, terminate/kill/reap. Ingen hård realtidsgräns för certgenerering/spawn/fsync/reducering, ingen fysisk oberoende retention, process-tree eller fjärrstädning. Resultatet visar en faktisk lokal syntetisk HTTPS-kedja, aldrig produktions-trust, verklig Azure-transport, ägarautentisering, OS-egress-isolering eller revocation/CRL/OCSP. Alltid HOLD, actual_azure_attempts=0, owner_authorized=false, live_dispatch=false, release=false. Nästa: autentiserad ägardisposition med revisions-/identitetsbindning i offline-fixture, verifierad trust-/körmiljö, därefter separat ägarbeslut om konkret Azure-scope och read-only körning.
