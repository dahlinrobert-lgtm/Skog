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

