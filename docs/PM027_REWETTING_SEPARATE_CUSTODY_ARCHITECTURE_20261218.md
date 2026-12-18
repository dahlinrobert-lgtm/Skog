# PM-027 – Separat custody-arkitektur, ensam ägare (2026-12-18)

**Status:** architecture candidate / NO-GO för produktionsauktoritet eller verklig read-only källpilot. Inga resurser, provider, roller, locks, kostnader eller faktiska rättigheter beslutade.

## 1. Evidens och ägarbeslut

Se [slutlig owner scope-role observation](PM027_REWETTING_SCOPE_EVIDENCE_ROLE_REVIEW_20261218.md). #1704 mergad; #1700 offline CI #33 421/421. Fem distinkta definitionsreferenser klassificerade; 70 rader-operationer, 18 pattern_allows (container 2, konto 4, prenumeration 12), 52 pattern_not_granted, 0 unknown; alla authority-flaggor false. Ingen scope-applicability/principal mapping/effective-grants-proof. Prenumerationsradens 12 mönster inkluderar account write/delete, policy write/delete, restore, role assignment/definition write, key/SAS och delegation; blob data-write/delete finns i andra returnerade scope. Inget identitets- eller kompromissbevis. Äldre ownerobservationer: Shared Key allowed och Unlocked policy 1 dag. Befintlig lagringsdomän underkänns som verifierat independent witness; ändra den inte. Sista definition-census avslutad; inte fler lokala witness-filer.

Ägaren valde uttryckligen: **Tekniskt separerad administration med mig som ensam ägare; personoberoendet förblir ej verifierat.** Tidigare personlig manuell approval + separat teknisk requester består. Två personer krävs inte för denna feasibility-design, men personoberoende får inte markeras uppnått eller ersättas med teknisk separation. Ingen self-approval i provisioning; ingen ny trust authority.

## 2. Föreslagen topologi (design, ej deployment)

| Kandidat | Bedömning |
| --- | --- |
| Befintlig container/konto | NO-GO som witness; delad admin-/restore-domän. |
| Ny container eller konto i samma workload-prenumeration | För svagt i sig: arv, tilldelnings-, återställnings-, nyckel- och tenantvägar måste fortfarande granskas. |
| Separat custody-prenumeration + dedikerat lagringskonto, separata tekniska identiteter och admin-/restore-policy utanför workload | **Rekommenderad första feasibility-kandidat** för ensam ägare. Samma tenant/root/billing kan fortfarande ge gemensam överordnad makt; ingen personoberoende eller verifierad custody. |
| Separat tenant och oberoende administratör/custodian | Starkare möjlig administrativ gräns, men även identitets-, recovery- och billingöverlapp måste granskas. Inte valt i denna iteration; om föregående kandidat inte möter completion gate, håll NO-GO och återför beslut till ägaren. |

Azure Blob Storage är en **kandidat** för en liten metadata-only immutable eventlogg, inte vald provider. Broker/authority ska följa samma trust-boundary-principer som [Control F02–F04](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/blob/main/docs/APPROVAL_TRUST_BOUNDARY_F02_F04.md) (blob 17f6c34581d8ca35a19f9b70970bf1ad9c52ef83) och [signed approval](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/blob/main/docs/SIGNED_APPROVAL_ASSERTION_DESIGN.md) (blob 8c4a82ad82f84277264fe5d48ac6a312acd125a6), men separat PM-027 audience/policy/authorization; deras provisioning scope är inte PM-027 authority. [F03 dependency checklist](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/blob/main/docs/F03_CHECKPOINT_AND_KEY_LIFECYCLE_REVIEW_20261216.md) (blob 48337d1aa2bd0274714528a5fa779dc15c96f699) fortsatt OPEN; inget verkligt MFA/clock/authority-bevis eller verifierkontakt.

### Logical roles (krav, ej Azure rolltilldelningar)

| Roll | Nödvändig begränsning |
| --- | --- |
| GitHub runner / teknisk requester | Autentiserad exact repo/workflow/revision/run/attempt/plan/nonce; ingen direkt custody-write, delete, key/SAS, policy, restore eller administrativ access. |
| Mänsklig owner approval (Robert) | Personlig autentisering, approval bundet till begäran och expiry; ej requester identity eller automatiskt godkännande. Inga custody-writes från approval-session. |
| Broker | Serverstyrd policy, verifierad identity/request/clock, får endast begära reservation hos custody authority; ingen write/delete/restore/admin på custody-lagring. Ingen ny parallell authority. |
| Custody authority writer | Egen identitet i separat teknisk domän, endast begränsad create/conditional append av verifierad monotont ordnad metadata, ingen overwrite/delete/restore/role/policy/account operations/keys/SAS; programmatic create-only kontrakt och Azure enforcement måste testas, inte enbart ett HTTP-headerkrav. |
| Oberoende teknisk readback/head verifier | Autentiserad fresh read av authoritative state, skild från caller/runner och stale cache; inga writes, inga caller-supplied pins. |
| Separat teknisk custody-admin/recovery | Ej normal runtime, åtkomst begränsad och spårbar; ingen auto-bootstrap eller rollback; privilege paths och re-enrollment måste granskas. Samma mänskliga ägare kan fortfarande kontrollera båda roller. |

### Kontrollpunkt och commit-semantik

- Skyddad monoton journal är den enda auktoritativa consumed/held-state-källan. Föreslagen append-only immutable record per epoch/sequence med canonical digest, predecessor digest, exact run/request/approval/nonce, policy digest, event-head samt trusted-time interval. Metadata only, aldrig källdata eller creds. En mutable latest-pekare är högst en cache, inte authority.
- Kandidat för unik slot: verifierad authority allokerar nästa exakta sekvens och conditional create `If-None-Match: *` på fast slot; inga konkurrerande alternativa namn. Verifierad create-only access/immutability, komplett authoritative head read, autenticitet och concurrency måste bevisas; varken header, WORM eller signatur räcker separat. Ingen claim att flera Azure blobs kan uppdateras atomiskt. En enda auktoritativ commit måste binda reservation och consumption, annars hold.
- Fresh head-protokoll binder challenge, owner-approved scope, epoch/sequence, digest, verifierad tid och authority identity; independent readback av committed digest före någon dispatch. Vid tvetydigt resultat, outage, saknad/avvikande head, stale signed answer, gap, fork, timeout eller retention expiry: sticky hold. Varken äldre version, lokalt backup-state eller caller-supplied pin kan ersätta live authority.
- Recovery är en separat godkänd operation, behåller hela lineage/used nonce/approval census och unknown-outcome holds, aldrig auto-unhold/restore/re-enroll. Kostnads-/retentionstopp eller driftavbrott får inte återställa genesis. Om komplett head inte kan bevisas, ingen källkontakt.

## 3. Verifierade dokumenterade Azure-egenskaper kontra öppna antaganden

- [Management group inheritance](https://learn.microsoft.com/en-us/azure/governance/management-groups/overview) och [Global Administrator elevation](https://learn.microsoft.com/en-us/azure/role-based-access-control/elevate-access-global-admin): överordnade roller kan påverka resurser under dem; separat prenumeration i samma tenant är inte självständig yttersta åtkomstgräns. Inventera faktisk ancestry, root, group/PIM, break-glass, app credential ownership, billing/cancellation/support och restore; inte bevisat att ägaren har dessa roller.
- [Immutable storage](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-storage-overview): välj **container-level WORM som första testkandidat** för immutable record slots (version-level WORM kan bevara äldre versioner samtidigt som en ny current version uppstår; ingen head-monotoni följer automatiskt). Låst time-based policy får inte förkortas eller tas bort enligt dokumentationen; låsning är inte godkänd. Testa kompatibilitet med conditional create och readback; unlocked är enbart disposable testkandidat, aldrig produktion-custody. Verifiera faktiskt deletion-/recovery-/expiry-/billingvägar, inte antaganden om fullständig provider- eller owner-resiliens.
- [Conditional Blob REST headers](https://learn.microsoft.com/rest/api/storageservices/specifying-conditional-headers-for-blob-service-operations): villkorlig create kan neka existerande objekt; detta är en primitive, inte en komplett CAS över journal/approval eller fresh-head-lösning.
- [Access key management](https://learn.microsoft.com/azure/storage/common/storage-account-keys-manage) och [SAS overview](https://learn.microsoft.com/en-us/azure/storage/common/storage-sas-overview/): föreslagen OAuth-only (Shared Key disallowed på ny kandidat), inga keys/SAS/delegation-key privileges för runtime. Disallowed Shared Key utesluter inte user-delegation SAS, så även det grantet och överordnade policyändringar måste uteslutas/verifieras. Ingen ändring av befintligt konto.

## 4. Färdigställandematris / bevisordning

| Grind | Avgränsad leverans | Status |
| --- | --- | --- |
| G1 ägarmodell/rollgränser | Modell vald för utredning, faktisk tenant/root/admin/restore-person/identity inte verifierad | Design |
| G2 kandidatbevis | Dokumenterad resursskiss, exact scope/principals, privilege-path-matris inklusive RBAC/ABAC/group/PIM/deny, app ownership, key/SAS, root/billing/cancel/restore; ingen effektiv rättighetsclaim från tidigare census | Open |
| G3 kostnad/retention | Kvantifiera record/ops/readback/logg/backup/egress/identity/broker, aktuell prislista och region, hög/låg scenario, budget/exit/no-auto-renew approval; retention minst hela approval/receipt/lineage/recovery-horisonten och separat retention-lock-beslut. Ingen siffra eller låstid vald. | Open |
| G4 offline kontrakt | Syntetiskt remote custody-interface (injicerad transport, ej live), exact single-slot/commit/readback, test race/lost ACK/stale head/outage/foreign scope/rollback/gaps/expiry/restore/recovery; inte en sjätte lokal databas. | Planned |
| G5 disposal proof | Endast efter separat ägargodkännande av kandidat, exakt kostnad, resurser/roller och destruktiva testgränser. Disposabel miljö först utan production lock, verifiera positiva/negativa permission probes och monotoni; test lock endast separat risk-/retentionbeslut. | NO-GO nu |
| G6 verklig auktoritet | F03 verklig auth/clock/authority, extern custody admin/restore boundary test, full authenticated head proof och no replay/recovery; single owner person-independent=false även om teknisk separation styrks. | NO-GO |
| G7 markerad pilot | Exakt ny granskad plan/revision/run/approval, separat auktorisering, oförändrad budget och no publication; inga äldre inerta receipts. | NO-GO |

Nästa konkreta arbetssteg är en **offline kandidat- och privilege-path-matris** med konkret resurs-/rollgräns, verifierbar kontrollpunktssemantik och kostnads-/retentionsunderlag; ingen ny generell owner-census. Efter särskilt review kan en avgränsad injicerad interface rehearsal följa, utan live-resurser. Eventuell verklig feasibility/provisionering kräver nytt uttryckligt beslut; om gemensamma admin/restore-vägar inte kan avgränsas håll NO-GO och återför till ägaren. Ingen försämring av completion gate. PM #103 12/56 adapterevidens, 44 utan enligt senast verifierad i detta spår; återvätning unknown, annan metadata-only adaptermappning möjlig separat. Ingen ändring av källor/kundfeed/rättigheter/publikation. Source status och data overview bedömda, ej ändrade.

## Uppföljning efter #1706

[Resurs-, privilegie- och kostnadsmatris](PM027_REWETTING_CUSTODY_PRIVILEGE_COST_MATRIX_20261218.md) staged: symbolisk resursgräns, exakt kandidat-DataActions och negativa verifieringsvägar, indikativa kostnadsscenarier med öppna priser/retention. Nästa offline injecterat remote custody-interface; inga Azure writes eller ny lokal databas. G2/G3 designunderlag, ej proof; G4 planned, G5–G7 NO-GO.
