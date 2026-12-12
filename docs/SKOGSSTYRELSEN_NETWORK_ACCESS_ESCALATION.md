## Uppföljning efter oavsiktlig regional monitor #794 – 2026-12-12 16:08 UTC

Efter PR #1301 utlöstes monitor-workflowet automatiskt av push-triggern. Run [#794](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48995386332) återställde historik och byggde derived notification history i runnerns temporära arbetskatalog, men `scripts/monitor.py` misslyckades med samma `ConnectTimeoutError` efter 45 sekunder mot `geodpags.skogsstyrelsen.se:443`. Loggens slutpunkt: 2026-12-12 16:08:54 UTC. Samtliga senare steg hoppades över. Ingen ny snapshot, historikpersistens, Azure-/Supabase-skrivning eller snapshot-PR genomfördes. Körningen bekräftar att GitHub-runnerns nätverksproblem kvarstod.

PR [#1302](https://github.com/dahlinrobert-lgtm/Skog/pull/1302) har nu tagit bort både push- och schedule-triggern. Monitor-workflowet är endast manuellt och kräver `confirm_network_ready=true` (default false). Ingen ny monitor får startas innan nätverksorsaken isolerats och källägarens svar har bedömts.

## Uppföljning efter regional monitor #791 – 2026-12-12

Efter jämförelsen den 11 december misslyckades även den regionala monitorvalideringen [#791](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48987843254) den 12 december. Historikåterställningen passerade, men `scripts/monitor.py` fick återigen `ConnectTimeoutError` vid anslutning till `geodpags.skogsstyrelsen.se:443` efter 45 sekunder. Felet inträffade före TLS/HTTP och innan Sentinel- eller efterföljande datasetsteg; dessa hoppades över. De senast giltiga datauppgifterna bevarades.

Körningens relevanta loggrad är tidsstämplad `2026-12-12T14:54:29Z`. Den bekräftar att problemet kvarstod efter den tidigare låg-nivå-proben, men den är inte en ny Ubuntu/Windows-jämförelse.

**Samlad bedömning:** 11 december-proben visar att GitHub-hosted Ubuntu och Windows båda kunde slå upp samma DNS-adress (`193.183.24.47`) men misslyckades med TCP-anslutning. Lokal Windows kunde däremot nå TCP/TLS och genomföra begränsade REST-, ZIP-range- och XML-kontroller. Detta talar för en skillnad i nätverksväg/egress mellan GitHub-hosted runners och den lokala miljön. Det fastställer inte om filtreringen finns hos Skogsstyrelsen, deras nätverksleverantör, en mellanliggande routing-/säkerhetskomponent eller i GitHub-runnerns utgående väg.

De rapporterade publika egressadresserna `20.42.9.230` och `172.179.6.2` är endast observationer från respektive körning; de är inte bekräftade fasta adresser eller officiella allowlistintervall.

**Nästa steg:** be tjänste-/nätverksägaren kontrollera brandväggs-, WAF-, IPS-, proxy- och routingloggar kring:
- 2026-12-11 21:46:26–21:47:04 UTC (Ubuntu)
- 2026-12-11 21:46:36–21:47:10 UTC (Windows)
- 2026-12-12 14:53–14:55 UTC (regional monitor #791)

Begär bekräftelse på om försöken nådde nätverksperimetern och vilka källadresser som faktiskt observerades. Ingen allowliständring bör begäras innan detta är verifierat. Skapa inte Azure NAT Gateway, self-hosted runner eller annan nätverksresurs utan ett separat beslut baserat på källägarens svar. Full regional monitor fortsätter vara stoppad.

# Skogsstyrelsen – begäran om kontroll av nätverksåtkomst från GitHub Actions

## Syfte

Vi felsöker read-only anslutningskontroller mot Skogsstyrelsens tjänster på geodpags.skogsstyrelsen.se:443. Samma uppdaterade probe kördes från GitHub-hosted Ubuntu, GitHub-hosted Windows och en lokal Windows-miljö. Vi önskar hjälp att fastställa om GitHub-hosted runnertrafik filtreras eller blockeras och vilken officiell åtkomstväg som gäller för automatiserade, read-only-anrop.

## Senaste jämförelse – 2026-12-11

GitHub Actions [manuella nätverksprobe #15](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48882306276) körde samma diagnostik från båda runner-OS:

| Körmiljö | Tid (UTC, cirka) | Egressreflektorer | System-DNS | TCP | TLS | REST | ZIP Range | XML-feed |
|---|---:|---|---|---|---|---|---|---|
| GitHub Actions Ubuntu | 21:47:03 | matched; observerad 20.42.9.230 | success | failed | failed | failed | failed | failed |
| GitHub Actions Windows | 21:47:09 | matched; observerad 172.179.6.2 | success | failed | failed | failed | failed | failed |
| Lokal Windows | 22:01:17 rapporttid | lokal adress utelämnad | success | success | success | success | success | success |

De två GitHub-egressadresserna är observationer från respektive körning och är inte garanterat fasta runneradresser eller officiella intervall. De anges endast som ledtrådar för loggsökning; vänligen bekräfta vilka källadresser ni faktiskt ser. Den lokala egressadressen utelämnas eftersom den identifierar användarens nätverksanslutning.

Den lokala körningen bekräftade även XML-feeden. En tidigare lokal körning kl. 21:22:19 UTC hade redan verifierat REST HTTP 200 och ZIP Range HTTP 206 (bytes 0-0/72534184, en byte läst). Ingen hel ZIP har hämtats.

## Måltjänster

- Värd: geodpags.skogsstyrelsen.se
- Port/protokoll: TCP 443 / HTTPS
- DNS-adress i tidigare jämförelser: 193.183.24.47 (run #15:s sammanfattade jobblogg redovisar DNS-status, inte resolverad adress)
- ArcGIS REST: /arcgis/rest/services/Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer
- ZIP-resurs: /geodataport/data/sksAvverkAnm_gpkg.zip
- XML-feed: /geodataport/feeds/AvverkAnm.xml

## Frågor till drift-/nätverksägaren

1. Kan ni kontrollera brandväggs-, WAF-, IPS-, proxy- eller routingloggar för anslutningsförsök till tjänsten på port 443 omkring 2026-12-11 21:47:03 UTC och 21:47:09 UTC?
2. Ser ni anslutningsförsök eller nekade anslutningar från de observerade GitHub-egressadresserna 20.42.9.230 och 172.179.6.2? Om loggarna visar andra källadresser, vilka?
3. Finns geografisk, ASN-baserad, molnleverantörsbaserad eller annan filtrering/rate limiting som kan påverka GitHub-hosted runners?
4. Om åtkomst behöver tillåtas: vilken officiell process och vilket underlag krävs? Finns en rekommenderad stabil åtkomstväg för automatiserade, read-only-anrop?

Vi ber inte om en allowliständring innan ni har bekräftat vad som faktiskt blockeras och vilken åtkomstpolicy som gäller.

## Avgränsning och säkerhet

Samtliga kontroller var read-only. TCP misslyckades före TLS från båda GitHub-runnerna, medan lokal Windows kunde genomföra kontrollerna. TLS-verifiering var aktiverad. HTTP-proben läste högst 4096 bytes; ingen hel ZIP hämtades. Inga källpayloads, XML-payloads, features, ObjectID:n, snapshots, arkiv, databaser, Azure-resurser, kunddata eller aviseringar skrevs.

Vi vill endast fastställa nätverksorsaken och lämplig åtkomstväg. Vi ber inte om att produktionsåtkomst eller alternativ dataleverans aktiveras i detta skede.

## Referenser

- [GitHub Actions nätverksprobe #15](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48882306276)
- [Ubuntu artifact 16572228028](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48882306276/artifacts/16572228028)
- [Windows artifact 16572831123](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48882306276/artifacts/16572831123)
- [PR #1278 – TCP/TLS och XML-feed-probe](https://github.com/dahlinrobert-lgtm/Skog/pull/1278)

