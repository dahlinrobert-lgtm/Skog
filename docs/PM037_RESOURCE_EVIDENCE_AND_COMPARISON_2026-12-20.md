# PM-037 – mätkällor och jämförbar verklig förbrukning

Status 2026-12-20: read-only källcensus och första offlinekontrakt. Ingen kostnad, drift, behörighet eller faktisk uppgiftsförbrukning godkänd.

## Återanvändning och luckor

| Resurs | Befintlig evidens och vad den betyder | Vad som återstår |
|---|---|---|
| AI-arbetstid och ägartid | PM-037-A/PM-038-A har preliminära intervall i [backloggen](PROJECT_BACKLOG.md); de är inte mätningar. | Explicit aktiv tidsmätning per avgränsat arbetspaket; väntan/kalendertid separat. |
| Tokens, modell och AI-kostnad | [Konsultmandat](PROJECT_MANAGER_AI_CONSULTANT.md) har separata syntetiska caps och Settlement; verklig usage saknas här. | Tillåten verklig modell/version, input/output/cache-definition, full/partiell täckning och oberoende granskning. ChatGPT-abonnemangets krediter får inte räknas om med API-prislista. |
| GitHub Actions | PM-collector `scripts/collect_github.py` hämtar senaste 20 run-metadata per repo, med run_attempt, run_started_at, updated_at men inte alla jobbtider. updated_at är inte verifierad sluttid. | Exakta jobs-data per run/attempt, komplett paginering och avgränsad attribution. Fakturerade minuter kräver separat verifierad källa; parallella eller delade jobb får inte dubbelräknas. |
| Azure compute, lagring, trafik och SEK | [Sentinel-kostnadsgrind](SENTINEL_V2_STORAGE_COST_AND_SECURITY_GATE.md) är parametriserad plan; [lagringsinventering](STORAGE_INVENTORY.md) har bytes, topologi och skydd. | Inga aktuella fakturor, användningsmätare, pris/valutakurs/skatt eller kostnadsfördelning verifierade här. Budgettak är inte utfall. |
| Lokal CPU, RAM och disk | [Fastighetsresursprovet](PRIVATE_PROPERTY_ISOLATED_GENERATION_RESOURCE_20261216.md) har kontrollpunkter; [sampler](../scripts/private_property_synchronized_resource_sampler.py) har begränsade samtidiga RSS-/filsampel. | Definitioner, period, maskin, processer och täckning per arbetsprov. Sampelmax är nedre gräns för kontinuerlig topp, inte bevis på fysisk RAM/lagringskapacitet eller molnkostnad. |

Återanvänd befintlig inventory, publicering och privata immutable snapshots när kontrakt och tillåten källa är klara. Ingen ny parallell kostnadsdatabas, schedule, API-integration, hemlighet, budget eller write path i denna etapp. Privat faktura, usage, konto-ID, oklara personuppgifter eller privata loggar får inte hamna i publikt repo. Separat beslut före eventuell ny åtkomst.

## Första verkliga men ännu ej uppgiftsattribuerade observation

[Skog JS-syntax-jobb](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50636108408/job/156245589462), efter #1941-merge. GitHub REST jobs response read-only: run 50636108408, job 156245589462, attempt 1, head `1b6d3e82dc13d778442cb3d02490ce646dd1ff35`, success. Start 2026-12-20T14:15:23Z, slut 2026-12-20T14:15:58Z. Ny offlineadapter normaliserade **35 sekunder github_job_elapsed_seconds**. Endast en jobbobservation, inte run-total, fakturerade minuter, AI-tid eller delmålstid. Scope, kostnad och fakturerad tid är null. Ingen faktisk PM-037-A- eller PM-038-A-avvikelse härleds. Ingen ny dispatch.

## Kontrakt och nästa arbetssteg

[PM #147](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/147) staged: `scripts/resource_observations.py` med versionerade exakta enheter, PM-scope, digest av arbetspaket/mätdefinition, backloggblob, period, estimatdigest, täckning och evidensdigest. Granskaren måste oberoende verifiera exakt estimat/utfall och källa; digest bevisar bytebindning, inte identitet/sanning. Estimat före mätperiod, samma scope/revision/period/basis, complete utfall och känt intervall krävs. Partial/unknown jämförs inte; noll är explicit. Ingen summering, kalibrering, fakturahämtning, privat custody eller faktisk uppgiftsattribuering i denna etapp.

Nuvarande v1 uppskattningar saknar exakt arbetspaket, tidsperiod och mätbasis; de är ej automatiskt jämförbara. Föreslagen fortsättning: (1) granska PM #147 och välj en kommande avgränsad repo-only arbetsenhet med ex ante estimat/mätbasis; (2) verifiera explicit arbetsfördelning och observationskälla; (3) kör offline replay med oberoende verifierade records; (4) utreda sanerad observationstransport i ordinarie inventory och autentiserad vy; (5) först efter jämförbar historik kalibrera prognoser och senare AI-arbetsfördelning. Autentiserad ägardisposition i PM-038 kvarstår separat. Inga normativa ändringar eller nya kostnader.


## Förhandsestimerat lokalt prov (staged 2026-12-20)

[PM #148](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/148): estimat i [första commit](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/commit/31e185ba5dfccca5831c6b3faa1c87199dd3083f) före körning. Exakt ett lokalt avgränsat PM-037-D verifieringspaket, fem befintliga tester, 1–2 sekunder låg konfidens; faktisk processväggtid 98,157,461 ns (cirka 0,098 s), förhandsdefinierad ceil 1 sekund, 5/5 success. Inom intervall i villkorad replay; utan oberoende verifiering held. Inte hela delmålet, AI-tid, tokens, fakturerad tid eller SEK. Första fönster-/scopebundna observationen, inte kalibreringsunderlag förrän separat verifierat. Nästa: skyddat intake-kontrakt och ordinarie read-only transport, test av historik/överlapparbete och autentiserad vy; ingen aktivering av privat insamling.

## Skyddat resursintag – offline och stängd publiceringsgrind (2026-12-20)

[PM #149](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/149) staged efter mergade PM #148 och Skog #1975. Exact envelope binder klassificering, estimat och actual; fullständigt immutable historikunderlag, oberoende exakt envelope-digest-verifiering samt separat disclosure-beslut måste lämnas av betrodd extern kontroll. Inga in-band verifieringsflaggor. Replay av max 256 poster är isolerad, utan lagring/nätverk; exakta dubbletter idempotenta, konkurrerande arbetspaket/evidens och överlappande samma-metric-fönster inom PM-familj (även parent/child eller över revisioner) håller kandidaten. Konservativt: legitima parallella fönster kan hållas tills granskat aggregationsunderlag finns. Historiska revisioner projiceras inte som aktuella; partial/unknown döljer actual, noll är explicit. Endast separat godkända kalender-/jobbsekunder kan ingå i offline preview, inte privata poster, tokens, faktura, kostnad eller andra metrics. Preview är aldrig publicerbar eller exekveringsgrund.

Ordinarie collector producerar endast optional `resource_observations` med `not_connected`, tom lista, falska completeness/execution-flaggor. Publisher accepterar enbart exakt denna sentinel eller äldre snapshots utan fältet, och avvisar alla previews/actuals. Ingen ny läsning, provider, datakälla, schemaändring av tidigare fält, ny schedule eller manuell dispatch. 78 riktade lokala tester godkända (inkl. collector/publisher, historik, manipulation, revision, duplicate/overlap, partial/unknown och noll); alla sju kandidatfiler exakt readback. Hosted CI och liveacceptans återstår.

Nästa grind: besluta och prova verkligt autentiserad oberoende verifierare, begränsad immutable append-only custody med fullständig historik och separat disclosure-ansvar; testa verifiering av befintligt #148-paket utan självattestering. Därefter verifierad transport i ordinarie inventory/publisher och autentiserad vy, med fortsatt separata privata värden. Ingen faktisk observation publicerad eller ny kostnad godkänd. PM-037-D fortsatt partial; inga nya prioriteringsändringar.

**Avstämning 2026-12-20:** PM #149 verifierad mergad `7e830815725140d3b7e10bf2ffffa672ed572df3`; PR-kontroller success. Ordinarie liveacceptans av sentinel och verklig verifierad intake återstår.
