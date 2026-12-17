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


## Efter merge av #1677 – CI och read-only browserförhandskontroll (2026-12-18)

- [#1677](https://github.com/dahlinrobert-lgtm/Skog/pull/1677) mergad `89573b9921d51a226cecd7b785bf2e8f3ec9a17e`. [PR UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50181596486), job 154755632167, och [main UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50181940772), job 154756852087: råloggar 122/122 Node (0 fail, 0 skip) samt 2/2 Python boundary OK. Source probe PR 50181596570/main 50181940631 success (råloggar ej granskade här). Browser är inte del av dessa CI-körningar.
- Aktuell executor: Playwright 1.62.0 installerad; den förväntade Chromium-binären och /usr/lib/chromium/chromium saknas fortfarande. Inget browserstartförsök med ny binär. `python -m playwright install --dry-run --only-shell chromium` (ingen hämtning/installation) anger Chrome Headless Shell 151.0.7922.34, Playwright revision 1234; dessutom FFmpeg revision 1011. URL:er visas som leverantörskandidater: cdn.playwright.dev/builds/cft/151.0.7922.34/linux64/chrome-headless-shell-linux64.zip och cdn.playwright.dev/dbazure/download/playwright/builds/ffmpeg/1011/ffmpeg-linux.zip (två fallback-hosts/paths i dry-run). Ingen hämtning, bytehash, signerad proveniens, licensgranskning, CVE-bedömning, arkivstorlek eller runtime verifierad. Dry-run är versions-/leveransplan, inte integritetsbevis.
- [Playwright Python: Browsers](https://playwright.dev/python/docs/browsers) anger editionsbundna browserbinärer; [BrowserType](https://playwright.dev/python/docs/api/class-browsertype) föredrar matchande bundlad Chromium framför godtycklig executable_path. Använd först en matchad, granskad kandidat, inte en obekräftad systembrowser. Inget automatiskt install-deps/with-deps, systempaket, root/provisionering eller uppgradering av Playwright.
- OS-preflight: `unshare --user --map-root-user --net true` exit 0. En separat nätverksnamespace visade tom /proc/net/route och endast lo med noll RX/TX. Det visar att ett avskilt nätverksnamespace kan skapas i aktuell executor, inte att browsern körs där, att sandboxen fungerar eller att alla miljöer stöder detta. Inga externa testanrop. Vid faktisk testkörning krävs nätverksnamespace utan väg ut, rena fixturefiler, inga secrets, ingen åtkomst till användarprofiler, verifierad browseridentitet, rimliga tids-/diskgränser och explicit browser-sandbox-kontroll. Stoppa om förutsättningarna inte kan verifieras; lätta inte skydd för att få grönt resultat.

**Nästa arbetssteg – kräver separat ägargodkännande:** granska version/advisories/leverantörsproveniens, verifierbara hash-/signaturbevis och begränsat hämtnings-/lagringsscope för endast nödvändiga testartefakter (utred om FFmpeg verkligen behövs). Om nätverkspolicy eller betrodd leverans inte kan uppfyllas, stoppa och återkom med separat alternativ, t.ex. verifierad CI-/lokal testmiljö. Först därefter separat godkänd hämtning och körning av de åtta fallen i isolerat namespace med försiktigt granskad browserlaunch. Ingen hämtning eller installation har godkänts av endast #1677-merge. Fortsatt 0/8 browserfall exekverade; inga liveanrop, kundvisningar eller ändringar av Auth, källregister, DNS, Azure eller produktionskod.
