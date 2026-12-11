# Skogsstyrelsen – begäran om kontroll av nätverksåtkomst från GitHub Actions

## Syfte

Vi felsöker en read-only anslutningskontroll mot Skogsstyrelsens ArcGIS-tjänst och vill få klarhet i om trafik från GitHub-hosted runners filtreras eller blockeras på vägen till tjänsten.

## Observerade resultat

Kontrollerna genomfördes 2026-12-11. Samma värdnamn löstes till `193.183.24.47` via system-DNS samt Cloudflare och Google DNS-over-HTTPS.

| Körmiljö | Publik egress enligt två reflektorer | TLS mot mål | REST | ZIP Range |
|---|---|---|---|---|
| GitHub Actions Ubuntu | `13.87.216.125` | Anslutningstimeout | Anslutningstimeout | Anslutningstimeout |
| GitHub Actions Windows | `172.206.23.55` | Anslutningstimeout | Anslutningstimeout | Anslutningstimeout |
| Lokal Windows PowerShell 5.1 | Ej uppmätt i den körningen | TLS 1.2 lyckades | HTTP 200 | HTTP 206 |

De publika egressadresserna verifierades av både ipify och Amazon checkip i respektive GitHub-körning. De är observationer från dessa specifika körningar och ska inte betraktas som garanterat fasta adresser. Den lokala Windows-kontrollen gjordes tidigare och dess egress-IP behöver kompletteras.

Måltjänst:
- Värd: `geodpags.skogsstyrelsen.se`
- DNS-resultat: `193.183.24.47`
- Port/protokoll: TCP 443 / HTTPS
- REST-tjänst: `/arcgis/rest/services/Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer`
- ZIP-resurs: `/geodataport/data/sksAvverkAnm_gpkg.zip`

## Frågor till drift-/nätverksägaren

1. Kan ni kontrollera brandväggs-, WAF-, IPS-, proxy- eller routingloggar för anslutningsförsök till `193.183.24.47:443` vid de angivna UTC-tiderna?
2. Ser ni trafik eller nekade anslutningar från `13.87.216.125` eller `172.206.23.55`? Om loggarna visar andra källadresser, kan ni ange vilken adress ni faktiskt ser?
3. Finns geografisk, ASN-baserad, molnleverantörsbaserad eller annan filtrering/rate limiting som kan påverka GitHub-hosted runners?
4. Om åtkomst behöver tillåtas: vilken officiell process och vilket underlag krävs? Finns en rekommenderad stabil åtkomstväg för automatiserade, read-only-anrop?

Vi ber inte om en ändring av skydd eller allowlist innan ni har bekräftat vad som faktiskt blockeras och vilken åtkomstpolicy som gäller.

## Avgränsning och säkerhet

Kontrollerna är read-only. Ingen ZIP-fil har laddats ned i sin helhet, inga källfeatures eller ObjectID:n har sparats, och inga snapshots, arkiv, Azure-resurser, kunddata eller aviseringar har skrivits. TLS-verifiering har varit aktiverad.

Vi vill endast fastställa nätverksorsaken. Vi ber inte om att produktionsåtkomst eller någon alternativ dataleverans aktiveras i detta skede.

## Referenser

- [GitHub Actions nätverksprobe #12](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48871844512)
- [Ubuntu artifact](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48871844512/artifacts/16566409185)
- [Windows artifact](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48871844512/artifacts/16568385413)
