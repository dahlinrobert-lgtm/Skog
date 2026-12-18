# Skogssikt – syntetisk readiness- och aktiveringsgrind

## Mandat

Robert är projektägare; ChatGPT förblir huvud-AI/projektledare. Efter #1736 förbereds ett separat, helt offline readiness-kontrakt för en första kandidat (nivå 0, enbart synthetic_review, synthetic input). Endast fixture-ID för leverantör, modellfamilj, exakt modellversion, pilot, ägare och reviewer. Inga verkliga modellversioner, API, credentials, data, krediter, kostnader eller permissions används. Högre ansvar kräver fortsatt separat ansvarstrappa och verklig verifierad kvalificering; synthetic_ready innebär aldrig aktivering.

## Manifest och bevis

Ett fryst Manifest binder pilot/leverantör/modellfamilj/exakt modellversion/owner/reviewer, scope, källcommit, nivå/capability/data, positiva hela token- och kostnadstak i en valuta samt exakt koordinationsplan och snapshot-hash. Modellversion jämförs med tidigare routingens model_id (där ID representerar exakt version). Pengabelopp i mikrounits är syntetiska testvärden, inte kostnadsprognos. Manifestet måste matcha separat retained hash. Följande sju namngivna readiness-krav måste alla vara uppfyllda:

| Typ | Vad framtida verkligt bevis behöver visa |
|---|---|
| identity | Exakt leverantör/modellversion, identitet och attestation |
| provider_terms | Godkända data-/API-villkor, användning och retention |
| synthetic_data | Enbart tillåtet syntetiskt underlag, ingen projekt-/kunddata |
| isolated_runtime | Isolering, minsta behörighet, kontrollerad egress |
| budget_metering | Bindande tak, verifierad faktisk usage, ingen okontrollerad debitering |
| independent_review | Separat granskare, kvalitets- och incidentregler |
| stop_and_revocation | Stoppmekanism, återkallelse och kontrollerad återstart |

Nuvarande Attestation är endast betrodd fixture med manifesthash, typ, exakt oberoende reviewer-ID, unikt artefakthash, observationstid och strict bool passed; faktiska dokument/artefakter, signaturer och identiteter valideras inte. En post per krav, ingen ersättning eller omkörning inom instansen; felaktig bindning/replay avvisas innan mutation. Ett lokalt lås ger expected-head-CAS; två samtidiga append mot samma head kan inte båda lyckas. Snapshot är immutable State (manifestpin, appendordnad attesthistorik, eventuell revocation) med hash, inte persistent ledger.

## Bedömning

Assess kräver aktuell retained readiness-head och aktuell snapshot från samma CoordinationFixture; synthetic_complete, inga incidenter/hold och exakt plan-/snapshotpins. Minst en reserverad uppgift ska matcha exakt modellversion och dess scope/källcommit/reviewer/capability/data/valuta. Tidigare syntetisk provning är inte real kvalificering. Samordningssnapshot läses vid bedömningen, ingen atomisk transaktion över de båda instanserna eller framtida körning. Sen samordningsincident stoppar nästa bedömning.

Sju positiva distinkta attester krävs; samtliga observationstider ska ligga i [now-24h, now] (initial fixturegräns). Separat OwnerDecision binder exakt manifest, readiness-head och owner-ID; approved=True, utfärdad efter samtliga observationer, giltig issued_at <= now < expires_at, max 30 min. Klockan är explicit betrodd syntetisk indata, inte betrodd driftklocka. Saknad/failed/future/expired/replay/mismatch ger hold eller schemafel. Ingen implicit förlängning.

Revocation binder manifest, owner eller reviewer och evidenshash; endast current expected head, append-only historik bevaras, sticky revocation hold även för gamla godkännanden; ingen un-revoke. Readinessbedömning är inert och punktvis: simulated_ready kan vara True men execution_allowed, grant_allowed och promotion_evidence alltid False. Inget Grant skapas, inga provider calls, ingen ändring av befintlig routing- eller F03-/Azure-policy.

## Verifiering och fortsatt utveckling

14 nya automatiserade tester (exakt manifest och owner, sju obligatoriska bevis, versions-/scope-/snapshotbindning, sen incident, manipulation/replay, failed evidence, freshness/future/expiry, concurrent CAS, sticky revocation, inert readiness); 126 befintliga + 14 = 140/140 lokalt Python 3.12. CI utökad med oförändrade permissions.

Nästa: verifiera ny CI och bygg en syntetisk beständig readiness-/revocation-custody med exakt append/CAS mot separat retained head, krasch- och restart-hold samt adversariella rollback/tamper-fall. Ingen verklig aktivering innan verifierad separat identitet, driftarkitektur, faktisk usage, data/API-villkor och specifikt ägarbeslut. Eventuell verklig kostnad kräver nytt godkännande.

Fortsättning: [syntetisk beständig readiness-/revocation-custody](PROJECT_MANAGER_AI_READINESS_CUSTODY.md) spelar upp exakt SQLite-historik med separat caller-retained head/pending; en separat beständig monotont skyddad anchor-custody återstår. Ingen faktisk aktivering.

Denna kedja avser stadigvarande/automatiserad aktivering, inte en manuell engångsbeställning av rådgivning. Se [separat syntetiskt konsultmandat](PROJECT_MANAGER_AI_CONSULTANT.md) för ett förslag utan permanent Grant eller readiness-attester. Ingen faktisk aktivering i något spår.
