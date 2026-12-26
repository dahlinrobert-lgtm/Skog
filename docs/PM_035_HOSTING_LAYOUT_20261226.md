# PM-035 – permanent utvecklingsportal, inert layout (023)

#2453 merged verifierad, bas `d096408a0ea6db7465698dd142ddc52bee46092d`. Ägarens önskemål: en bokmärkesbar webbadress till app/webb och senaste designversionen. Befintliga beslut: privat autentiserad ägar-/betatestarportal, syntetiska exempel först, skarp/RC separat; privat kvalificeringsrepo är inte en webbtjänst. Ingen förutsatt betald resurs, ny hosting, DNS eller provider. `beta.skogssikt.se` är endast tidigare planexempel, inte verifierad eller publicerad adress.

## Föreslagen struktur – versioner hålls åtskilda

| Ingång | Lokal kandidatväg | Status |
|---|---|---|
| Gemensam portal | index.html | Härledd från exakt tidigare portal, original CSS/pixelträd/CSP |
| Original app | revisions/original-portal/skogskoll/tests/browser/customer-journey/pm035-shell-candidate.html | Tidigare exakt historisk appversion |
| Original webb | revisions/original-portal/skogskoll/tests/browser/customer-journey/pm035-web-candidate.html | Tidigare exakt historisk webbversion |
| Senaste design | revisions/pm035-2443/index.html | Tidigare levererad självständig 390-profil för sammanhållen kundresa |
| Privat beta | Ingen route | Disabled |
| Skarp app/webb | Ingen route | Disabled |

Ingen alias till produkt eller beta. Vid framtida uppdatering: separat immutable revision, verifierat manifest, ägargranskad indexändring, atomisk publicerings-/rollbackmetod först efter separat beslut. Inget faktiskt revisionsregister, hostingadapter eller DNS skapas. Originalets relativa returväg går fortsatt till originalportalen; browser back till nya index behöver faktisk granskning.

## Offlineverifiering

Återanvänder #2453 byteverifierare och redan levererade filer, inte ny sanningskälla. 18 historiska manifestassets exakt (tre modulversioner avviker från main), senaste preview exakt SHA; separat root-index med fast ankarderivat. In-memory layout 20 filer, 233667 bytes, 28 statiskt upplösta href/src/from-referenser; original CSP/logo/CSS oförändrade, tre inerta releaseknappar, typer och sha256 för varje fil. Inget README/ZIP, hemlighet, extern resurs eller rådata i planerade routes. Statiska literalreferenser är inte komplett nätverks-/runtimeanalys, visuellt resultat eller faktiskt serverhuvud. Inline preview granskas via tidigare exakt hash, inte ny JS-tolkning.

```sh
python -B skogskoll/tests/fixtures/pm035-hosting-layout-candidate.test.py
python -B skogskoll/tests/fixtures/pm035-offline-review-delivery.test.py
node --test skogskoll/tests/fixtures/pm035-*.test.cjs
python -B skogskoll/tests/fixtures/pm035-hosting-layout-candidate.py --preflight /path/to/owner-portal.zip /path/to/owner-preview.html
```

9/9 nya Python +10/10 tidigare Python +178/178 Node PASS =197/197. Faktiska tidigare lokalt levererade bytes godkända i CLI; plan HOLD, 20 filer och 28 länkar. 62 ärvda Git-blobbar matchade aktuell main. CLI producerar endast plan/metadata, ingen extraktion, output av filbytes, start, deploy, server, nätverk eller hostingbeslut. Ingen verklig browser/AT.

## Externa granskningsområden – samtliga NOT_VERIFIED

1. Exakt privat host och tjänsteidentitet; jämför alternativ med redan valda projektresurser, inget nytt konto eller antagen Pages-private-access.
2. Ägaråtkomst, HTTPS, unauthenticated denial även för direkta child-URL:er; inte enbart dold länk.
3. Kostnadsgräns, retention, ingen oavsiktlig automatisk uppskalning.
4. Exakt releasebytes, HTTP Content-Type (inkl .mjs), CSP/security headers, inga index-/fallbackläckor.
5. Separat godkänd isolerad browser/AT och mänsklig visuell acceptans av faktisk målmiljö.
6. Rättigheter och syntetiskt-only-scope; ingen kund-/källdata, foto/font utan klarering.
7. Rollback, återkallad åtkomst och verifierad borttagning.
8. Explicit ägarbeslut för exakt hosting/åtkomst/publiceringsscope.

Detta är en ny föreslagen hosting-reviewlista, inte en ny authority-motor och ersätter inte privata beta 0/8 real gates eller 0/45 actual browser. Ingen automatiskt godkännande även vid komplett plan. Inga privata kvalificeringsåtgärder i denna PR. Nästa: separat val av privat host och read-only kapabilitetskontroll inom klarerat scope, kvalificera faktisk browser/AT och rättigheter; nytt uttryckligt hostingbeslut före någon publicering. Tills dess använd den tidigare nedladdningsbara HTML-filen.

Preflight 2026-12-26T19:14:49Z: 23 observerade öppna PR, komplett paginerad observation, nio äldre handover-only REVIEW, inga aktiva HOLD; unik append, ägargranskning och ingen auto-merge.


**Omprövning efter #2454:** merge verifierad; färsk main `06c2d9094103f5a2b8e8e11928d770007f8f9bc0`. Tidigare kandidat `3d9de5c06601a7790fb4f9e036e51977d6527e6a` bevaras. Parallella snapshot-/betadokument och privata kvalificeringsgrindar bevarade; 62 ärvda blobbar matchade. 178 Node + 10 tidigare Python + 9 nya Python =197/197 omkörda PASS, båda leveransfilerna verifierade (20 planerade filer/28 referenser i offlineportalen). Ingen hosting/browser/AT, privat repo eller aktiveringsåtgärd. Färsk preflight 2026-12-26T19:20:42Z: 23 observerade öppna, nio äldre handover-only REVIEW, inga aktiva HOLD. Explicit bedömning: endast unik append på färsk main, befintlig historik bevarad; ägargranskning före merge.
