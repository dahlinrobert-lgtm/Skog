# Projektstyrningsverktyget – verifiering efter #1806 (2026-12-19)

## Avgränsning

Projektstyrningsverktygets struktur, publiceringskedja och browserfunktioner bedöms separat från hela Skogssikts produktutveckling. PM-027:s källadapterarbete, full daglig rapportdrift, custody och PM-029:s schema-/alert-/felacceptans är egna fortsatta arbetsområden. Inget nytt käll-, Azure-, auth-, kund- eller rättighetsbeslut.

## Verifierade mergningar och CI

- #1799 merge `b772abd5a9b745d538c9ec8bdde25d8c5c76095c`, 2026-12-18T23:22:22Z, backloggblob `7a16fb5c791c3585448329e8c2ef1e3541997e94`.
- #1803 mergad; ägarobserverad minimering/återställning av huvudruta och sammanfattningsruta oberoende fungerar. Mobil, tangentbord och alla enskilda kort inte live-testade.
- #1806 merge `4d09a9cb083ef71c0c2304bfd693c778bd9c6021`, 2026-12-19T10:51:27Z. Main [PM](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50478411054), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50478410947), [webb JS](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50478411371), [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50478410986) success. Appblob `d58076254dba723e3baf2cc09cab0c9bde52c8b7`. Tidigare syntetisk polling-/felacceptans och nya main-CI är bevis på implementation, inte i sig autentiserad livepolling.

## Inventory och publicering efter #1799

Collector `507f5f63b16317ee38f41d440bc36e4b269eec65`. Tre schemalagda observationer, samtliga efter #1799 men före #1806. Hela ZIP hämtad via GitHub artifact, SHA-256 över rå ZIP matchar GitHub, exakt en JSON-payload per ZIP.

| Inventory | Observerad UTC | Artifact-ID | ZIP bytes | Payload bytes | Publisher |
|---|---|---:|---:|---:|---|
| [#115](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/50428667898) | 2026-12-19T01:59:33.056530Z | 17285177291 | 52317 | 393956 | [#105](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/50428800056) |
| [#116](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/50436721837) | 2026-12-19T03:18:25.514075Z | 17288512414 | 52309 | 393956 | [#106](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/50436847540) |
| [#117](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/50472454019) | 2026-12-19T09:46:53.979455Z | 17303741678 | 52322 | 393911 | [#107](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/50472573641) |

| Inventory | ZIP SHA-256 | Payload SHA-256 |
|---|---|---|
| #115 | `87359e774dc303bc349f99c3482c8c093f136083f0fa3d111f4e68efb3ce1099` | `daa9861d4bd2d1d3613eb862e87ba2a6bbbe1de9757ba3d1cf2f10c67a539cea` |
| #116 | `16d9e74944d616b4fa69c5a75cb46fe0556be631312a230f84e37aa432cf4ea0` | `a7ac9a49a890c95328641564f4b82768aa618c51df921c9602686814c33c68b1` |
| #117 | `41347974e8cd1281e7707ce8d72d50af45a0a626ec310cb32da6fc1d58af6b3f` | `5665b2e5df5dbe8f13d3480133550bba83e549262b688619f52b753be7676227` |

Publisher-job 155596848130 / 155623425576 / 155736775638: success och faktiska loggrader för respektive SOURCE_RUN_ID 50428667898 / 50436721837 / 50472454019, snapshot och manifest byte-exakt readback samt uppdaterad och byte-exakt läst latest.json. Ingen egen Azure-request; beviset är från faktiska publisher-jobbloggar.

Alla tre: 3/3 projekt, registryblob `0d9135d808f518a96d06c910eeae01b91a3beabb`, backloggblob `7a16fb5c791c3585448329e8c2ef1e3541997e94` exakt #1799. Collectorparser körd offline mot exakt #1799-backlogg: hela parserobjektet lika i alla tre payloads. **12 uppgifter, 51 unika delmål, 3 verified, 33 partial, 7 planned, 1 in_progress, 1 blocked, 6 unknown.** Historiska PM-023/024/027 rubrikkollisioner kvar; en strukturerad post vardera, en aktiv PM-033.

Offline #139 rapportreplay mot alla tre verkliga artifacts: 56/56 källrader, 13 med adapterevidens, 43 utan; 2 fresh, 6 stale, 38 unknown, 10 not_scheduled vid respektive observation. Oförändrad täckning; inte källfullständighet. Mergad #1806 app med verifierad blob kördes offline i minimal DOM mot samtliga verkliga payloads och rekonstruerade pointerfält från kända artifact-/loggevidens: kompletthetsgrind, monotont nyare run, 12/51 statusöversikt och 56 renderade källrader passerade. Inte live auth-/Azure-/browserbevis.

PM-029 schema: #115 aktiva helgtrigger `5-55/5 0,10-23 * * 0,6` försenad till 02:59 svensk tid, gate/collect success, alert skipped. #116/#117 timtrigger `0 * * * *` faktiskt 04:18/10:46 svensk tid, gate/collect/alert success; båda alert-loggar: Inventory passed; no open alert to resolve. Försenade triggers, aktiv/timseparation och positiva readbacks dokumenterade, inte jämn kadens/SLA, full vardagsgräns- eller negativt alertfall.

## Autentiserad liveacceptans

Tidigare ägarkontroll av #1795 (Entra, 12/51, PM-033 A–E) och #1803 (oberoende minimering) finns dokumenterad. Ny #1806 manuell/automatisk kontroll efter sidladdning med kvarstående minimerat kort har begärts; resultat ännu inte mottaget vid dokumentframställning. Ingen credentials-/tokeninsamling. Stale/partial/401/403/timeout/utloggningsrace provade syntetiskt, inte framprovocerade live.

## Vad som kan avslutas och vad som kvarstår

| Arbetsområde | Evidensläge |
|---|---|
| Organisation, 12 uppgifter/51 delmål, prioriteringar och evidens | Verifierad publikationskedja och tidigare ägarvisning |
| QoL minimering | Ägarverifierad grundinteraktion |
| Browserpolling och felgrind | Implementerad/mergad, main-CI grön; ägarens normala livekontroll återstår |
| Nya statusantal efter #1799 | Verifierade i publicerade #115–117 och i offline DOM |
| Ny inventory efter #1806 | Ännu ej observerad vid kontroll; #117 föregår #1806 |
| PM-027 källrapport, full daglig drift, 43 adaptergap och custody | Fortsatt operativt arbete; rättighets-/säkerhetsgrindar kvar |
| PM-029 A–D | Fortsatt partial; nya bevis uppgraderar inte automatiskt beroenden eller alla acceptanskriterier |

Nästa: ägarens normala pollingkontroll och jämförelse av status/källrapport, observera kommande publicerad inventory (inte manuellt dispatch här). Efter normal liveacceptans kan verktygets implementationsspår avslutas som egen avgränsad leverans, och resterande drifts-/källarbete styras med befintliga PM-uppgifter. Full produkt- eller PM-027/029-slutstatus får inte härledas ur detta.


## Ägarbeslut 2026-12-19 – löpande projektstyrning

Efter merge av [#1808](https://github.com/dahlinrobert-lgtm/Skog/pull/1808) har ägaren beslutat att avsluta verktygets avgränsade organisations-/implementationsspår och övergå till löpande projektstyrning. Normal livepollingkontroll efter #1806 är inte uttryckligen rapporterad; post-#1806 inventory, PM-027/029 operativa grindar och övriga produktdelmål kvarstår i ordinarie backlogg. Befintliga mandat, prioriteringsregler, godkännandegrindar och scheman oförändrade. Se [AI_HANDOVER.md](AI_HANDOVER.md) för arbetssätt och nästa steg. Inga nya automatiseringar eller driftåtgärder godkänns.
