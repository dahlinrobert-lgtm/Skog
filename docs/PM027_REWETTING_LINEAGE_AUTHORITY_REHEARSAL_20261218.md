# PM-027 – Beständig engångs-lineage-grind och färdigställandekriterier

2026-12-18 (svensk tid). **NO-GO** för verklig sourcekontakt, produktionsauktoritet eller Azure-provisionering.

## Nuläge och testresultat

Skog [#1687](https://github.com/dahlinrobert-lgtm/Skog/pull/1687) mergad `202855497c55fdfa9e69b6f09606f64a906541af`; [offline CI #30](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50275334654) rålogg 389/389 OK, snapshot #1676/customer UI #2340 success. Beständig engångs-lineage-review fixture staged med femte lokal SQLite-fil, explicit enrollment mot separat förankrad full census Pin, egen fjärde distinct recovery/state test-HMAC key, exact schema/canonical state MAC, generation 0→1 CAS och exact receipt digest. Lock order authority→third→fourth→journal→checkpoint; predecessor full observation behålls låst genom authority commit/readback. Endast en inert review per enrolled predecessor, ingen receipt-reissue efter omstart, ingen migration eller verklig epoch-advance. 404/404 lokala Python 3.12 tester OK (+15), hosted CI återstår.

## Implementerat kontrakt

- Ny `scripts/rewetting_pilot_lineage_authority_rehearsal.py` / `tests/test_rewetting_pilot_lineage_authority_rehearsal.py` i befintlig offline CI. Tidigare epoch-review använder privat contextmanager för att hålla konsistenta fixture-lås, public observation/review kvarstår. Ingen live-integration.
- Explicit ny exklusivt skapad femte fil (separat katalog i test, inte separat säkerhetsdomän), endast mot i förväg retained full census Pin. Ingen automatisk creation/bootstrap/re-enrollment. Exact schema, canonical bounded 512 KiB state, domain-separated HMAC, distinct fyra recovery/witness/authority testnycklar. Generation 0 har ingen receipt, generation 1 har exact inert receipt + digest; inga andra generationsvärden. CAS i BEGIN IMMEDIATE; FULL synchronous, DELETE journal enligt tidigare fixture. Verifierar receiptens predecessor, +1 policy/custody proposal, consumption digest och samtliga no-go flags. Proof från två roller måste valideras och föregående fyra filer måste exakt matcha pin medan lås hålls genom commit och readback. Ingen caller-supplied receipt.
- En enda granskning tillåts per explicit enrollment (även distinkt andra request nekas). Receipt lämnas först efter commit och exact readback. Reopen returnerar endast metadata om consumption/digest och held, aldrig ny receipt. Inga befintliga fyra filers bytes ändras. Ingen migrering, restart av worker eller faktisk ny policy/epoch.

## Tester

Tester: oförändrade fyra predecessor-filbytes, samtliga fyra lås vid authority commit, faktiska process-exits före/efter commit, två processer med samma eller distinkt request exakt en lyckas, ny start och lost-ACK consumption, stale pin/all-four rollback mot retained fifth, missing/alias/existing/wrong key/MAC, explicit stale enrollment, pending/incomplete nonce hold, korrekt MAC men execution_allowed=true nekas. Pre-commit process-exit lämnar generation 0 (ingen utfärdad receipt), post-commit generation 1 även vid förlorad caller receipt; endast metadata readback, ingen återutgivning.

## Begränsningar

Negativ kontroll: rollback av själva femte authority-filen till autentiserad generation 0 med oförändrad predecessor kan upprepa den inaktiva review-receipten. Lokalt filsystem och testnycklar är samma admin-/restore-domän i verkligheten; explicit re-enrollment efter förlust kan inte betraktas som säker recovery. Ingen generaliserad multi-epoch chain, ingen verklig transition, authority, person-/workload-auth, trusted clock, custody, sourcekontakt, execution eller publicering. Inga nya produktionsbehörigheter. Detta är avslutande lokala feasibility-test för just denna engångsgrind, inte ett skäl att skapa en sjätte lokal databas.

## Completion gate för verklig separat auktoritet (designkrav, inte verifierad leverantör)

Tidigare [custody review](PM027_REWETTING_CHECKPOINT_CUSTODY_REVIEW_20261217.md) föreslog gemensam broker och separat skyddad monoton kontrollpunkt; det tidigare ägarinventerade Azure-kontots rapporterade Shared Key allowed, unlocked 1-dagars policy och potentiella grants räcker inte som custody-bevis. Följande kräver separat evidence och godkännande innan verklig pilot:

| Grind | Kräv bevis | Status |
|---|---|---|
| Oberoende admin-/restore-domän | Inventera identitets- och resursgräns, effektiva grants inklusive arv/grupper/PIM/deny, break-glass, key/SAS och restore/delete/policy-write; runner/broker får inte rulla tillbaka huvudreferensen. Separat konto/subscription i sig är inte bevis. | Ej verifierad |
| Beständig monotoni | Auktoritativ fresh head/census över just denna pilot, conditional compare-and-append + unique consumption, oberoende autentiserat readback, fail-closed outage/lost ACK, retained head vid restore av workload och dess backup. | Fixture only |
| Identitet och tidsgrind | F03/authority verifierad personlig autentisering, teknisk requester separat, run/revision/scope/approval-ID/nonce, serverstyrd policy, revocation och betrodd tid. Kontrollplanets no-self-approval oförändrad; ingen överföring av provisioning-behörighet. | Ej verifierad |
| Återställning och drift | Ingen auto-unhold/auto-bootstrap; separat explicit recovery authority, lineage över alla förbrukade identiteter och sticky unknown hold, retention och oberoende återställningspolicy. Dokumenterade kostnads- och exitvillkor. | Ej verifierad |
| Pilotaktivering | Ny separat ägargranskad exakt plan/revision/run, färska underlag, verifierade rättigheter och source scope. Tidigare inert receipt får inte återanvändas. | NO-GO |

Rekommendation: slutför provider-neutral bevismatris och kontrollera faktisk möjlighet till separat custody inom befintlig broker-arkitektur. Ingen vald provider/roll/lock/ny kostnad; inga skrivande cloud-anrop. Om oberoende administration inte kan uppnås med ensam ägare, redovisa det uttryckligen som blockerare och separera personoberoende från teknisk rollseparation. Fortsätt andra metadata-only adapterspår parallellt utan att inferera coverage/completeness.

## Nästa steg

Nästa: efter merge/grön CI övergå till konkret custody/authority feasibility och skriftlig beslutspunkt, inte fler lokala vittnen. Utgå från tidigare owner ARM metadata och role/policy census; verifiera faktiskt separata admin-/restore-domäner och effective permission paths, gemensam broker-gräns med F03, separat scope/identity och aktuellt kostnads-/retentionsförslag. Föreslå endast avgränsad read-only evidensinsamling, inga nya resurser, retention lock, IAM-/policy-/Shared Key/SAS-ändringar utan nytt uttryckligt ägargodkännande. Owner personlig autentisering + separat teknisk requester oförändrat, Control no-self-approval oförändrad. PM #103 12/56 adapterevidens, 44 utan enligt senast verifierad inventory i detta spår; återvätning unknown, ingen ny inventory/källrapport här. Source status/data overview bedömda, ej ändrade. Inga kund-/rättighets-/schema-/publiceringsändringar.
