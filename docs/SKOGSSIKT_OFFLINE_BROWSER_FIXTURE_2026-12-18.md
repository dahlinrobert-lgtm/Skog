# Skogssikt – offline-browserfixture (2026-12-18)

Bas: [#1674](https://github.com/dahlinrobert-lgtm/Skog/pull/1674) mergad i `e3593a39a9774455ddeff62fa40bc9bedf49177b`; [main UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50180444220) completed/success, rålogg/testantal ej granskade.

## Avgränsning och verifiering

- Filer: [browser runner](../skogskoll/tests/browser/offline_browser.py), [Supabase-stub](../skogskoll/tests/browser/supabase-fixture.mjs), [kartstub](../skogskoll/tests/browser/leaflet-fixture.js), [Node-fixturetester](../skogskoll/tests/browser-fixture.test.mjs).
- Python standardbibliotek verifierar exakt URL/method-allowlist för respektive verklig HTML/CSS/ESM-kopia, plus tre externa resurs-URL:er som alltid ersätts lokalt. Inga filer utanför allowlist eller riktiga SDK-/tile-/Auth-anrop. Browsercontext har offline, blockerade service workers, route fulfillment utan continue/fallback, WebSocket-stopp, resolver-block och no-proxy. Misslyckad/okänd resurs eller JS-fel får inte godkännas. Browserisoleringens faktiska beteende är ännu ej verifierat; detta är inte OS-brandvägg eller produktionssäkerhet.
- 4 bredder × 2 kopior (320, 375, 768, 1440 px): avsedda prov för navigationsankare, touch på de minsta bredderna, Enter-datumbyte, frånkopplad feed, fixture-login/CRUD, cirkel-/polygonstub, karta vid borttagning, syntetisk matchning, logout, document overflow och oväntade requests. Ingen verklig kartbild, Supabase/RLS, e-post eller kunddata. Stubben testar faktisk klientrepository, inte att Supabase verkställer rättigheter.
- Källfilen och Pages-kopian är inte byteidentiska: endast Pages-kopian har readAuthCredentials och anropar den före signup/signin. Detta konstaterades genom jämförelse av hämtade filer. Inga ändringar i någon HTML-kopia här; granska separat och synkronisera enligt befintligt publiceringsflöde innan klienten betraktas som paritetsverifierad.
- Lokalt: 9/9 befintliga riktade statiska UI-test + 2/2 nya Node-fixturetester, 2/2 Python boundary-test, JS syntaxkontroll. Node 24.24.0, Python 3.12 och installerad Playwright 1.62.0. Chromium wrapper finns men saknar faktisk binär; även Playwrights Chromium headless shell saknas. Browser-start stoppade innan sidladdning; **0/8 browserkombinationer exekverade**. Ingen installation eller extern hämtning. Ny PR-CI planerad för boundary-only och Node, inte browser.
- Ändringen ansluter bara standardbibliotekets boundary-test till befintlig UI-CI (Node-fixturetester fångas av befintligt glob). Ingen automatisk browserinstallation, deploy, artefaktpublicering eller nya secrets. Fixturefiler ligger under skogskoll/tests, inte Pages-kopia.

## Körning

Från repo-root:

```sh
python3 -B skogskoll/tests/browser/offline_browser.py --boundary-only
node --test skogskoll/tests/customer-ui.test.mjs skogskoll/tests/browser-fixture.test.mjs
```

Full browserkörning kräver separat verifierad browserinstallation och Playwright med route_web_socket. Efter godkänd miljö- och beroendegranskning kör isolerat utan externa nätverksmöjligheter:

```sh
python3 -B skogskoll/tests/browser/offline_browser.py --chromium-executable /path/to/reviewed/chromium
```

Ingen installation sker genom kommandot. Testet ska stoppa om browser saknas. Granska samtliga åtta resultat och eventuella layout-/interaktionsfel innan frontendändring. Separat beslut om browserberoende/CI, Auth-paritet, riktig kartmotor, tvåkontos-RLS och produktionshosting återstår. Inga liveanrop eller kundpublicering godkända här.
