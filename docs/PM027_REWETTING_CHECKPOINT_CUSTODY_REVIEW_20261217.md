# PM-027 – Oberoende kontrollpunkt och journalcustody, 2026-12-17

**Status: offline design/rehearsal, NO-GO för verklig pilot.** Ingen produktionsauktoritet eller lagringsprovider vald. Ingen relation till kommersiell källrättighet.

## Verifierat nuläge

- [Skog #1655](https://github.com/dahlinrobert-lgtm/Skog/pull/1655) mergad i `6fdb22e6ed285530057718ed134226fdbb1cc8aa`; [offline CI #18](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50166582752) rålogg 230/230 godkänd, snapshot storage #1634 och customer UI #2278 success.
- Journal och checkpoint i två lokala filer kan detektera restore av en fil men inte gemensam restore. Inga verkliga källanrop eller auktoritativa reservationsposter. Lokala fixtures får aldrig vara faktisk authority.
- Ny `scripts/rewetting_pilot_witness_rehearsal.py` / `tests/test_rewetting_pilot_witness_rehearsal.py`: en separat kvarhållen in-memory witness modellerar en oberoende head. Init endast vid explicit genesis; före lokal reserv jämför head, sedan exakt en generation fram och readback; lock serialiserar witness calls. Ingen fallback om witness saknas, bypass/unknown outcome/mismatch hold. Verklig custody/authentication/durability simuleras inte. 242/242 lokala tester (+12), 36 exakta GitHub blobmatchningar, hosted CI återstår.
- Två lokala filer återställda tillsammans medan witness behålls: både replay och annan ny plan nekas. Om witness också ersätts vid återställd genesis kan fixture-reservation återuppstå; ingen faktisk authority eller execution. Detta visar modellens antagande, inte en attestation eller anti-rollback-garanti. Förlorad ack före witness advance leder till mismatch-hold; efter advance förblir konsumtion spärrad. Ingen automatisk reparation. Witness process-memory är varken persistent eller oberoende säkerhetsdomän.

## Kontrollplanets befintliga riktning

Läst från Control main:
- [Signed approval assertion design](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/blob/main/docs/SIGNED_APPROVAL_ASSERTION_DESIGN.md), blob `8c4a82ad82f84277264fe5d48ac6a312acd125a6`: föreslagen oberoende broker med egen identity, single-use assertion och durable consumption; Skogs produktdata ligger uttryckligen utanför designens nuvarande scope.
- [F02–F04 trust boundary](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/blob/main/docs/APPROVAL_TRUST_BOUNDARY_F02_F04.md), blob `17f6c34581d8ca35a19f9b70970bf1ad9c52ef83`: separat autentiserad requester/approver, autentiserad run-proveniens och serverstyrd policy.
- [Model B request ledger](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/blob/main/scripts/model_b_request_ledger.py), blob `a62774904865cdec2935e1e349adc783252f1113`: lokal SQLite append-only request, unique digest/run och transaktion.
- [Model B decision ledger](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/blob/main/scripts/model_b_decision_ledger.py), blob `5e5ab420300f8b67bc2a4f090935713ba529e6e1`: lokalt challenge/decision-bindning, nonce, unique jti och atomic consumption; test HMAC, ej produktion.
- [Control handover](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/blob/main/docs/CONTROL_PLANE_HANDOVER.md), blob `9ed44c11f909c7ff0544f8c854df4f21e094a2ec`: persisted ledger proof #3 samma SQLite-databas, uttryckligen ej distributed durability, authentic Entra authority eller protected broker policy.

Återanvänd principerna och granska gemensam trust boundary, inte Control-provisioneringens faktiska policy/schema/behörigheter. Befintligt no-self-approval gäller oförändrat. F03, clock source, authority lifecycle och custody är öppna för PM-027. Undvik att skapa parallell produktionsauktoritet enbart för att få pilotkörningen snabbt.

## Kandidatjämförelse (design, ej providerverifiering)

| Modell | Bedömning |
|---|---|
| Runner-local SQLite/filer, även flera kopior | Otillräcklig: samma återställningsdomän kan rulla tillbaka båda. |
| Central brokerstyrd journal + separat skyddad monoton kontrollpunkt utanför runner och dess backup-/restore-domän | Rekommenderad fortsatt feasibility inom gemensam trust boundary; kräver faktisk autentisering, atomisk CAS/consumption, verifierad oberoende custody, anti-rollback/recovery, oberoende tid. |
| Append-only/immutability- eller versionerat externt arkiv som witness | Möjlig delkomponent, inte beslut; måste bevisa oberoende administration, aktuell head, unika generationer, CAS, retention, restore-/delete-/bypass- och outage-policy. En signerad gammal head eller versionshistorik ensam räcker ej. |

Ingen Azure/container/role/identity/secret/plan-/inställningsändring. Inga påståenden om aktuell provider-konfiguration.

## Beslutsgrind och nästa konkreta steg

1. Ägare beslutar requester/approver/separation-of-duties för PM-027:s separata read-only scope (tidigare tillfrågad, inget uttryckligt val dokumenterat). Provisioning no-self-approval inte ändrat.
2. Föreslagen target: auktoritativ broker tar emot autentiserad exact request/run + approval-id, verifierar policy, clock och scope och konsumerar atomiskt. Runner får inte direkt write/delete/restore eller välja witness head/policy. Separat witness med kontroll över monoton head/epoch och oberoende administrativ custody; ny bootstrap/recovery kräver separat granskad authority och bevarad consumption-historik.
3. Innan provider väljs: dokumentera roller och write/read/delete/restore-gränser, autentiserat fresh witness read/CAS, generation/epoch, bindning till approval-id/request/run/policy, revocation och utgångstid. Bevisa oberoende drift- och restore-domäner, minst single/dual restore, stale signed head, lost ack, race, process- och förlorad witness, unavailable upstream/clock samt recovery utan replay. Ingen fallback eller automatisk reinitialisering.
4. Nästa tekniska arbete: granska konkret custody/authority feasibility och definiera verifierbart run-bound proof/enrollment/recovery-kontrakt utan nya livebehörigheter. Endast efter ägarbeslut och säkerhetsgranskning får gränssnitt eller verklig infrastruktur väljas; fram till dess kan övrig metadata-only adaptermappning fortsätta separat.

Pilotens befintliga max 4 attempts, max 500 ID, 0 retries, 11 MiB body/30s observation kvarstår, ingen publicering; ny exakt granskad aktiveringsrevision/run + autentiserat godkännande först efter gates. Plan/census retention 2026-12-24T20:45:55Z/21:03:12Z, ny plan om underlag försvinner eller ändras. PM #103 senast 12/56 adapterevidens, 44 utan; ingen ny inventory/källrapport verifierad. Ingen source status/data overview ändring krävs.
