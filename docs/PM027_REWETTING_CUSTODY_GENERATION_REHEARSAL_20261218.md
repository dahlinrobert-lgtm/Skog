# PM-027 – Extern generation: syntetisk pre-handoff-grind (2026-12-18)

**Status: offline fixture only / NO-GO för produktionsauktoritet, verklig källkontakt och Azure-provisionering.** [#1737 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1737), `e8682ddf2f052d0907d575ed9a4cc0d54161298e`; [offline CI #39](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50373850134) job 155407496667 rålogg 552/552 OK (24.917 s, +19), snapshot #1722/customer UI #2443 success. Ägarval tekniskt separerad administration med ensam ägare; personoberoendet ej verifierat. Tidigare [ACK-lineage rehearsal](PM027_REWETTING_CUSTODY_ACK_LINEAGE_REHEARSAL_20261218.md) oförändrad.

## Avgränsad implementation

- Separat RetainedGenerationFixture är en explicit överlevande in-memory modell, INTE en persistent extern tjänst, processoberoende custody eller verklig godkännandeauktoritet. Pinnad föregångare från separat retained epoch pin, inga automatiska initialiseringar från lokal fil. Domain-separerad HMAC med separat fixture key, exakt pinned predecessor digest, intent SHA-256, fresh challenge, generation/stage och receipt SHA-256; max 2 s monotonic proof age, ingen betrodd wall clock. Generation 0 proof räcker inte för handoff.
- Ordning: verifiera redan enrolled lokal genesis, verifiera proof, atomic external fixture CAS 0→1 reserved/unknown held före lokal durable claim, därefter exact signed retained local receipt readback, seal 1→2 sealed held, verify signed seal/receipt och aktuell witness state, ytterligare retained local readback före worker.run. En gemensam tidigare monotonic attempt deadline kontrolleras mellan stegen. SQLite CAS/locks ej asynkront avbrytbara, ingen ny DB. Endast en vinnare, ingen reset/repair/renew/retry. Lost reserve or seal response, mismatch eller failure förblir consumed eller held, även om ingen lokal claim finns. Exact ACK + separat census confirm krävs fortsatt och ger aldrig authority.
- Femte/all-five restore före ny launch nekas medan separat witness object överlever; restore under seal identifieras genom slutlig readback. Ingen garanti om rollback race efter sista kontrollen, atomicitet mellan domäner eller att witness överlever parent exit. Om även witness återskapas kan inert fixture replay ske (explicit negative control). Fristående äldre offline fixtures finns kvar utan denna nya kontroll, ej produktionsväg. All authority flags false; ingen Azure/SDK/network, nya resurser, kostnader eller credentials.

## Verifiering

21 nya unittest: exakt CAS före lokal claim och seal före handoff, missing witness/proof, wrong key/MAC/pin/intent/challenge, valid signed stale/future/sealed proof, concurrent reservation one winner, lost reserve/seal, local claim/readback failure, wrong signed seal receipt, actual child exit efter fixture commit, fifth/all-five restore, pending restore, recreated witness negative control, local already consumed, premature/duplicate seal, restore during seal and late deadline after reserve. Python 3.12.16 **573/573 OK** (+21, 27.839 s), 75 workflow paths hämtade från exact #1737 merge. Hosted CI återstår; befintliga PR path filters utökade utan nya triggers/permissions.

## Uppdaterad utvecklingsplan – provider/custody feasibility (nästa G2/G3)

Efter merge och grön CI, sammanställ en design-to-evidence matrix från redan verifierad owner ARM metadata och aktuella officiella provider-dokument innan verkligt prov. Avgränsa följande separata bevis:

| Hållpunkt | Krav före separat disposable proof |
|---|---|
| Oberoende kontrollpunkt | Faktiskt administrativt/restore-skydd, förbrukad generation överlever process/restore, separat betrodd fresh proof och CAS/readback, teknisk separation men inget påstått personoberoende |
| Privilegier | Effective RBAC/ABAC, inherited/group/PIM/deny, shared key/SAS, admin/change/delete/restore paths; tidigare role-pattern census ej effective access |
| Retention | Exakt retentionbehov och providerkontrakt, lås/mutations-/restore-beteende, ej lock/provisionering utan separat ägarbeslut |
| Region/SKU/kostnad | Fullständig aktuell regional kalkyl inklusive operationer, lagring och skyddad witness, tidigare delsumma ej budget; separat kostnadsbeslut |
| Reader/writer | Immutable snapshot consistency, conditional create, exact receipt/readback, bounded transport, no retry/unknown hold, extern generation/clock/identity proof |
| Release gate | Skriftlig avgränsning av disposable proof, inget source contact, separat explicit godkännande före ny resurs/roll/kostnad/retention lock |

G2/G3 design only; G4 offline rehearsal är inte verklig custody-verifiering; G5–G7 NO-GO. F03 publisher-wait/auth/clock oförändrat. PM #103 senaste verifierade här 12/56, 44 utan; återvätning unknown. Inga ändringar av käll-, kund- eller rättighetsdata; source status/data overview bedömda, ej ändrade.

## Uppföljning efter #1741

[#1741](https://github.com/dahlinrobert-lgtm/Skog/pull/1741) mergad; [offline CI #40](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50375323895) 573/573 OK. [Samlad G2/G3 custody feasibility](PM027_REWETTING_CUSTODY_FEASIBILITY_20261218.md) dokumenterar öppna P01–P10, regional kostnad/retention/effective-access och design-to-evidence gate. Avgränsad offline public retail response review 15 nya tester, 588/588 lokala; hosted CI återstår. Ingen aktuell regional prisresponse, provider, budget, provisioning, oberoende custody eller source-contact verifierad/godkänd. Nästa: CI, exact script pin och separat avgränsat offentligt pris-GET-beslut. G5–G7 NO-GO.
