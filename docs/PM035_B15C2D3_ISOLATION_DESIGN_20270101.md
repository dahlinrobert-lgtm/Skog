# PM-035 B15c.2a-D3 – separat isoleringsdesign och kritisk väg mot beta

Bas `de0b26cb13e3e7aed32377da3762e25c7bcea66e`; [#2843](https://github.com/dahlinrobert-lgtm/Skog/pull/2843) verifierad mergad. Ägaren bad fortsätta mot beta. Tolkat som förberedande repo-only design och utvecklingsordning, **inte** godkännande av B15c.3b:s exakta deltagar-/samtyckes-/custodyprotokoll, rekrytering, ny host, installation, produktinställning, molnkostnad, faktisk körning eller ändrad säkerhetsgrind. **DESIGN_PROPOSAL / ACTUAL_HOLD / NOT_RUN**.

## 1. Återanvänd vad som redan visats, inte påstått visats

[D1](PM035_B15C2D_STATIC_BROWSER_DESIGN_20270101.md): exakt 10 offentliga renderingsfiler (160083 byte, ej runtime/scratch/resursbudget), 16 symbolplaceringar, koncept med exakt virtuell lokal route; [D2](PM035_B15C2D2_CLOUD_SHELL_REVIEW_20270101.md) Azure/Google standard Cloud Shell ej kvalificerade. [Tidigare PM035 GitHub hostreview](PM_035_GITHUB_HOST_CAPABILITY_REVIEW_B2B2B5D_20261230.md) 12/12 faktiska HOLD. Privat Windows WSL-indikator systemfil PRESENT, användarregistrering NOT_OBSERVED (inte uttömmande). Ingen redan fungerande separat guest/host etablerad.

Granskade dessutom befintligt Sentinel-arbete, enbart publicerade repo-källor och dokumenterade historiska prov (inga loggar omhämtade eller prov återkörda):

| Tidigare mekanism | Återanvändningsvärde / begränsning |
|---|---|
| [Windows native Job / AppContainer runbook](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md), [C-fixture](../scripts/sentinel_reference_laser_windows_appcontainer_fixture.c) blob `48f415e34ed5fe94ca2f6bfca3a57cf2e20a5c3a` | #2086 dokumenterad hosted Job-kontroll av fast inert child och cleanup; #2115 suspended zero-capability token witness, #2117 fixed child exit. #2123 socket provider unavailable före connect; inga fullständiga egress-/deadline-/proveniensbevis. En fast child-fixture med processgräns 1 är inte flerprocessbrowser; ingen återkörning eller bredare token/capability/exemption. |
| [Linux namespace fixture](../scripts/sentinel_reference_laser_linux_namespace_fixture.py) blob `f06c135f47ef43b562fa0eab66d15a08278b1318` | Runbook dokumenterar tidigare lokal syntetisk namespace-/pidfd-/cleanup-observation i specifik miljö; hosted probe unconfirmed. Koden observerar två fixa processer, interface-/routetabell och monotont stopp från yttre process, inte full no-egress, hård OS-deadline, filesystem separation eller oberoende runtimeproveniens. Ingen överföring till ägar-PC, WSL eller Cloud Shell; inget nytt unshare-, socket- eller processprov. |
| PM035 [R/N joint review](PM_035_JOINT_BOUNDARY_REVIEW_B2B2B5C_20261229.md), [R](PM_035_RESOURCE_CONTRACT_B2B2B5A_20261229.md) / [N](PM_035_NETWORK_CONTRACT_B2B2B5B_20261229.md) | Bevara modeller och pinnad fallback/stop-semantik. MOck-värdena gäller tidigare acquisition, inte browserbudget eller faktiskt bevis. Ändra inte gamla kontrakt. |

Sammantaget: processkontrollmönster kan inspirera ny lösning (pre-bootstrap admission, separat observer, kill/reap), men befintlig Windows-/Linux-fixture får inte bli browserlauncher. Inga nya mikrodiagnostiska försök för dessa gamla prov. Runbook rekommenderar redan separat kontrollerad disposable guest som designkandidat, inte tillgänglig host.

## 2. Föreslagen huvudväg: lokalt kontrollerad, engångsanvänd gästmiljö

Rekommenderad **design**, inte produktval eller provisionering: en dedikerad lokal gäst med separat, betrodd värd som kontrollerar hela guest-livscykeln. Testet kräver ingen verklig nätverksdestination. Bevara den virtuella lokala route-designen; oberoende yttre isolering skiljs från browserns CSP/route.

- E-outer på värden (oberoende av W), med fast attempt-ID och separat behörighet; endast administrerar den dedikerade gästens ena körning, inte övriga processer, filer eller konto. Skyddad E-inner om det krävs för gästkontroll/mätning, styrkt separat från W, och själv begränsad. Bind outer+inner till samma attempt, exakta identities och monotona phases. Ingen självattribuerad W-attest.
- W omfattar från före bootstrap all browser/runtime, mätadapter, virtuella routehjälpare och samtliga descendants. Guestgränsen ensam är inte verifierad W-admission, threadcap eller minnes-/swap-kontroll. Förbjud nätverksbryggor, delade mappar, clipboard integration, delade profiler, host credential-/IPC-vägar och otillåtna mediatörer i den faktiska designen; exakt effektiv konfiguration och scope ska granskas, inte antas. Inga värdprivilegier åt W.
- S: endast dedikerat begränsat scratchutrymme för hela W/E-staging (profil, cache, temp, metadata, handles, deleted-open, overlay). A: separat begränsad, privat resultatkanal via i förväg granskad exact-byte överlämning först efter W-stop/teardown; inga ambient services, automatiska CI uploads eller externa tjänster. Förseglad basimage och separat verifierad runtime/custody; hur de anskaffas/licensieras är en separat grind. Ingen device, ISO, hypervisor, binär, storage eller budget vald.
- Yttre nätmål: ingen aktiverad verklig nätväg för W/E-/hjälpartrafik, ingen implicit host proxy/fallback eller DNS, oberoende före/under/efter-observation och noll attribuerade egressbytes. Avstängd virtuell nätadapter kan vara ett konceptuellt kontrollsteg, inte ensam ett no-egress-bevis. Mätning måste täcka även mediatörer och kvarvarande trafik, skilja A-överföring. Inga verkliga anrop eller probe till externa mål i detta steg.

## 3. Exakt verifieringsordning för ny miljö (förslag, ej faktisk körning)

| Gate | Första nödvändiga framtida evidens |
|---|---|
| R01 | Separat kontrollerad E, behörighets-/identitetsgräns, exact guest och image/runtime/custody utan W:s självattest. Beslutspunkt först, ingen nästa fas om okänd. |
| R02 | Komplett före-bootstrap W-medlemskap/ancestors/admission, ingen migration, escape, untracked children. |
| R03 | Hårt ändligt aggregerat minnestak, faktisk gränsreadback/overlimit-witness. |
| R04 | Effektiv swap-/paging-kontroll för hela W och eventuellt relevant hostlager, oberoende readback. |
| R05 | Hårt sammanlagt process-/trådtak (inte endast processantal), alla browserdescendants. |
| R06 | Ändlig CPU och yttre monotonic deadline med reserv för full cleanup och fast fail-close; ingen budget väljs från äldre mock. |
| R07 | Hård samlad S-kvot (disk, temp, cache, metadata, FD/handles, overlay/deleted-open). |
| R08 | Separat hårt begränsade E och A samt privat verifierad custody, exakta receipts, trace-/capturegränser. |
| R09 | Oberoende kill/reap och verifierad full cleanup av exakt W, S, gästresurser och routes/handles, utan påverkan på andra workloads. |
| N01 | Alla verkliga nätvägar och E-mediation default-deny, lokala route/allowlist och request/console-observation, ingen fallback, peer eller DNS. |
| N02 | Runtime-/beroendeidentitet, ursprung, rättigheter, custody och godkänd trust-/transportdisposition för verkligt nätlöst alternativ. Ingen substitution för B3. |
| N03 | Oberoende scoped counters, cutoff/latent/teardown, noll attribuerad egress och separat A-budget. Avsaknad av observerad paketström från en enda punkt räcker inte. |

Alla 12 actual HOLD; inget kapitel är en attest. Efter trovärdig nominering: (i) dokumentär jämförelse av exakt kandidat och befintliga kontroller, (ii) separat begränsat read-only underlag och ägarattesterad design med kostnads-/runtime-/rättighets-/resursgrindar, (iii) separat godkänd inert syntetisk miljökvalificering utan browser/produktion, med stop vid första okända/avvikande kontroll och ingen retry/privilege escalation, (iv) dedikerad B15-mätadapter, exact source/host/runtime-pinnar samt separat captureplan, (v) efter samtliga godkännanden 30 faktiska fall i kvalificerad miljö. Fullt validerad syntetisk fixture är inte bevis om verkliga browserresurser. Ingen installation eller kommando i denna review.

## 4. Kritisk väg / parallella beroenden

| Steg | Status och nästa beslut |
|---|---|
| B15b / B15c.1 / B15c.3a-R | Isolerade källor och planer klara; 50/50 tidigare offlinehistoriska (ej återkört här). |
| B15c.2a-D3 | Designkandidat; faktisk guest ej nominerad. Ägaren väljer nedan. |
| B15c.2 | 0/30 actual, 12/12 HOLD. Separat exakt runtime/trust, resource/network/custody och mätadapter. Tidigare B2b.2/B2b.3/B3/C/D/E och 0/45 actual kvar oförändrade. |
| [B15c.3b.1](PM035_B15C3B_RECOGNITION_PROTOCOL_20270101.md) | Kandidatprotokoll klart; 16/20 möjliga försök, oberoende kodare, 20 min/30 dagars retention, privat custody, consent och återkallelse är ej godkända. Fortsätt endast planering parallellt; faktisk presentation, rekrytering/0 deltagare HOLD. |
| B15c.4-M | Mistral 004 endast efter kvalificerade faktiska mobil-/desktop-captures och separat exakt PNG-klarering, modell/mandat/budget. Mistral 003 redan använd för metod. |
| B15d / B16 | Separat ägarbeslut, actual visual/recognition, font, full accessibility, rights samt befintliga beta-/security-/production-grindar. Ingen release på mock eller konsultresultat. |

## 5. Ägarval – inte installation

- **A – befintlig lokal gäst:** om en separat lokalt kontrollerad VM redan finns, ange endast typ och om den är dedikerad/har separat värdkontroll. Inga privata namn, paths, ID, login, screenshots eller kommandon. Efter nominering separat dokumentär produkt-/kontrollgranskning och ägarbeslut om eventuella read-only checks, inte automatiskt browserstart.
- **B – planera lokal gäst (rekommenderad om ingen finns):** separat avgränsad dokumentär produkt-/plattformskompatibilitet, resurs-/proveniens-/rättighets- och kostnadsbedömning för privat PC, före beslut om eventuell lokal setup. Ingen produkt antagen kompatibel med befintligt Windows. Ingen installation, aktivering, nedladdning, ny resurs, licensköp, ändrad säkerhetsinställning eller providerregistrering genom godkännande av planering. Ingen garanti om att en möjlig setup är kostnadsfri eller uppfyller alla krav. Välj först om denna planering får göras.
- **C – pausa isoleringsspåret:** prioritera annan godkänd utveckling; beta-gates kvar. Standard Cloud Shell/GitHub/vanlig Windows-browser får inte användas som workaround.

Dokumentär verifiering: main och obligatoriska tre projektdokument, design-handover, aktuella R/N/host- och D1/D2-/protokolldokument, offentlig Sentinel-runbook och två isoleringsfixtures lästa. Tidigare resultat är historik, inga nya Windows/Linux/runtime/host-/kodtester. 12 gate-ID och oförändrad HOLD kontrolleras mot D1. AI-intake #2825 och observerade inkommande metadata utan ny relevant konflikt; ingen Mistral-överföring. B15c.3b merge är dokumentationsmerge, inte studieattest. No new cloud resources, inga tillkommande kostnader initierade; faktisk billing/usage ej mätt. Inga nya externa dokumentläsningar, installationer, workflow-ändringar, faktisk hoståtkomst, data, rättigheter eller release.
