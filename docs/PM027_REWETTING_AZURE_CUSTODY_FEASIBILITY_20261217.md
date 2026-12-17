# PM-027 – Azure Blob feasibility och fresh head proof, 2026-12-17

**Status: dokumenterad kandidat och offline testkontrakt, NO-GO för produktionsauktoritet eller verklig källpilot.** Inget provider-/konto-/rollval, ingen Azure-läsning av ägarens prenumeration och ingen infrastrukturändring. Designen gäller endast PM-027:s separata read-only scope, inte Control-provisionering, kunddata eller kommersiell källrättighet.

## Verifierat nuläge

- [Skog #1657](https://github.com/dahlinrobert-lgtm/Skog/pull/1657) mergad i `b6271e4685108cec3aae6fa3139c71f8b5572e49`; [offline CI #19](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50167591858) rålogg 242/242 OK, snapshot storage #1637 och customer UI #2281 success. [Tidigare custody-review](PM027_REWETTING_CHECKPOINT_CUSTODY_REVIEW_20261217.md): retained in-memory witness blockerar gemensam restore av lokala filer ENDAST om witness behålls.
- Control main återläst: [F02–F04](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/blob/main/docs/APPROVAL_TRUST_BOUNDARY_F02_F04.md) blob `17f6c34581d8ca35a19f9b70970bf1ad9c52ef83`, [signed approval design](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/blob/main/docs/SIGNED_APPROVAL_ASSERTION_DESIGN.md) blob `8c4a82ad82f84277264fe5d48ac6a312acd125a6` och [handover](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/blob/main/docs/CONTROL_PLANE_HANDOVER.md) blob `9ed44c11f909c7ff0544f8c854df4f21e094a2ec`. Ingen sådan policy/auktoritet för PM-027 antas finnas. Befintlig Control no-self-approval oförändrad.

## Dokumenterad Azure Blob-kandidat, ej val eller deployment

Microsoft Learn, kontrollerat 2026-12-17:

- [Optimistic concurrency](https://learn.microsoft.com/en-us/azure/storage/blobs/concurrency-manage?tabs=dotnet): If-Match/ETag kan ge villkorad uppdatering, mismatch 412. Detta är inte ett skydd mot en writer som kan göra ovillkorlig eller semantiskt bakåtriktad uppdatering.
- [REST conditional headers](https://learn.microsoft.com/en-us/rest/api/storageservices/specifying-conditional-headers-for-blob-service-operations): If-None-Match: * kan villkora en operation på att objektet inte finns. Förslagsvis unikt record-namn och create-only-villkor, med separat verifierad effektiv behörighet; villkoret är inte en RBAC-policy.
- [Immutable storage](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-storage-overview) och [version-level WORM](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-version-level-worm-policies): låst tidsretention skyddar data/versioner mot ändring/radering under retention; versioner kan bevaras även när en aktuell version byts. Versionshistorik eller WORM-record ger därför inte i sig autentiserad aktuell head. Låst policy får inte skapas/testas i befintlig miljö utan separat kostnads-/retention-/livscykelbeslut.
- [Prevent Shared Key](https://learn.microsoft.com/en-gb/azure/storage/common/shared-key-authorization-prevent): kontrollplansbehörighet kan ändra AllowSharedKeyAccess och få konto-nycklar; kräver uttrycklig bypass-/ärvd roll-/SAS-bedömning. Enbart data-plane scope är inte tillräckligt.
- [Point-in-time restore](https://learn.microsoft.com/en-us/azure/storage/blobs/point-in-time-restore-overview): restore är en separat kontrollplansförmåga med särskilda rättigheter. Bevis krävs för oberoende restore-domain; två containers/versionslager i samma administrativt återställbara domän får inte antas oberoende.
- [ABAC examples](https://learn.microsoft.com/en-us/azure/storage/blobs/storage-auth-abac-examples): själva conditions måste granskas på alla relevanta actions/suboperations och effektiva rättigheter; ett exempel för tags är inte ett bevis på create-only/anti-rollback för vår workload.

Föreslagen kandidat: separat skyddad auktoritativ brokerjournal (transactional consume med unique request/plan/run/nonce/approval-ID) plus separat administrerad checkpoint-service som bevarar monoton epoch/generation. Azure Blob conditional current-head CAS och append-only WORM-historik kan utredas som delar; ingen cross-object/cross-account atomisk transaktion antas. Uppdatera bara från verifierad parent, läs tillbaka, deny vid mismatch, 412, förlorad ACK, timeout eller okänd current head; ingen automatiskt retry av källoperation, overwrite av gammal head, inferring latest från äldre signerad record eller bootstrap från caller. Recovery måste bevara consumption-historik, egen epoch-policy och oberoende administration.

## Föreslagen rollmatris (krav, inte effektiva RBAC-rättigheter)

| Logisk roll | Tillåten uppgift | Ska vara nekad |
|---|---|---|
| GitHub runner/requester | Autentiserad exakt request/run till broker | Direkt journal/head/archive read/write/delete/restore, key/SAS, policy- eller rolländring, bootstrap |
| Oberoende approver | Explicit bound allow/deny för exakt PM-scope | Direkt reservation/head-write, role/policy/restore, provisioning scope |
| Broker service | Verifiera approval/policy/clock, atomisk consumption och anropa checkpoint-service | Direkt ändring av checkpoint-storage/retention/restore, override uppgiftsgrind, roll/nyckelhantering, bred provisionering |
| Checkpoint service | Läs aktuell head, validera parent/epoch och successor-CAS, append verifierbar history | Delete/restore/reset, ändra retention/policy/ACL, self-issue approval |
| Auditor | Separat read-only historik/receipt och revision | Write/delete/restore, issuance/consumption |
| Separat administratör/recovery | Granskad och loggad bootstrap/restore/revocation enligt explicit separat beslut | Ensam rutinmässig approval/consumption, tyst rewrite/reset av authority head |

Rollerna är logiska; verkliga identity mappings, separation of duties, ärvda roller, backup/restore-/break-glass, control-plane, key/SAS, nätverk/retention och kostnad är ej verifierade. Ingen definierad Azure role JSON, inga IDs och ingen ACL tilldelad. Val av approver/requester tidigare tillfrågat, inget uttryckligt val dokumenterat.

## Fresh head proof – syntetiskt kontrakt

`scripts/rewetting_pilot_head_proof_rehearsal.py` / `tests/test_rewetting_pilot_head_proof_rehearsal.py`: test-HMAC över canonical scoped message med repository, epoch/generation, journal SHA-256, exact request SHA-256/run attempt 1, engångschallenge och syntetisk tidsgräns. Max 10 s är **fixturegräns**, inte betrodd driftpolicy. Expected head måste komma från separat oberoende källa i framtida lösning; här injiceras allt. Verifieraren jämför MAC och exakt expected bytes, exclusive expiry och lokal single-use lock. Avvisar korrekt MAC på stale generation/epoch även med rätt challenge, fel head digest, scope/run, gammal challenge, rehashad breddning, expired/absent clock och concurrency/replay. Recreated verifier kan återanvända samma fixture-challenge; detta bevisar ej durable consumption. Receipt `synthetic_head_binding_only`, witness_authenticated/fresh_external_head_verified/clock/custody/ledger/approval/execution/source/publication false. Ingen verklig signer, trusted clock, nätverk eller lagringsskrivning. 254/254 lokala Python 3.12 tester (+12), 38 exakta GitHub blobmatchningar, hosted CI återstår.

## Nästa steg och ansvarsgrind

1. Efter merge: välj uttryckligen separat PM-027 requester/approver-policy, och beslut om endast read-only feasibility i ägarens faktiska Azure-miljö (inga secrets eller ändringar). Inte ett godkännande av resurskostnad, låst retention eller verklig pilot.
2. Om Azure feasibility godkänns: inventera konton/region, versions-/restore-/WORM-/shared-key-/public access-inställningar, control/data-plane och ärvda role assignments/conditions, restore-/backup-gräns, förslag till separat checkpoint identity/namespace och kostnads-/retention-/avvecklingsplan. Ingen befintlig fastighets- eller PM-snapshotcontainer antas kunna återanvändas. Om ägarens identitetsseparation inte kan visas, stoppa. Redovisa bara minimerad metadata.
3. Separat granskad syntetisk proof/recovery med oberoende admin/custody, verkligt authenticated fresh head, exakt approval-ID/request/run/policy, trusted clock/expiry/revocation, conditional-CAS, lost ACK, restore och recovery utan replay; först efter ytterligare godkännande får någon verklig resurs/identity/protocol implementeras. Retention/immutability lock, role delegation och kostnad kräver egna beslut.
4. Till dess: NO-GO källkontakt. I väntan på F03 kan övrig metadata-only adaptermappning fortsätta separat. Senast PM #103 12/56 adapterevidens, 44 utan; ingen ny inventory/källrapport verifierad. Inga kund-/rättighets-/schema-/publiceringsändringar.
