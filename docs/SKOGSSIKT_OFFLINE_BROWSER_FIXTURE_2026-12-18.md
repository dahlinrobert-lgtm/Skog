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


## Efter merge av #1680 – leveranskedjegranskning och sandboxkontrakt (2026-12-18)

- [#1680](https://github.com/dahlinrobert-lgtm/Skog/pull/1680) mergad i `7a14af9ce46b4123507b5b0eac8e8431c6a7ec4e`; [main UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50182980019) completed/success (inte ny rålogggranskning). Ägaren godkände leveranskedjegranskning och installationsförberedelse, inte hämtning/installation eller browserkörning.
- Installerad Playwright 1.62.0, lokal `driver/package/browsers.json` bekräftar 151.0.7922.34/rev1234 och FFmpeg rev1011. Den officiella [Chrome for Testing-kanalöversikten](https://googlechromelabs.github.io/chrome-for-testing/) visade 159-serien som Stable i hämtade sökresultat från 17 december. 151-kandidaten är därför inte en aktuell stable-kandidat; detta är inte en fullständig CVE-/backportbedömning. Inget exakt säkerhetsbesked som godkänner 151-binären fastställt. [CfT:s dokumenterade metadata](https://github.com/GoogleChromeLabs/chrome-for-testing/blob/main/README.md) identifierar tillgänglighet/version/URL, inte i sig autentiserad arkivhash. Ingen leverantörsbunden, betrott verifierad SHA-256/signatur för det exakta Linux-arkivet eller FFmpeg-arkivet fastställd i granskningen; påstå inte att ingen sådan kan finnas. Lokal installerad kod (`lib/coreBundle.js`, downloadFile) kontrollerar HTTP-status och, vid icke-chunkad överföring, längd; detta är inte signerad proveniens. Egen hash först efter hämtning är inte oberoende leverantörsbevis.
- Samma lokala kod (resolveBrowsers) lägger till FFmpeg även för only-shell. Den observerade FFmpeg-användningen i VideoRecorder.start kräver videoinspelning, som fixture inte använder. FFmpeg behövs därför inte som planerad separat artefakt för detta scenario; slutligt runtimebevis återstår. Använd inte den bredare Playwright-installern här. Ingen FFmpeg-hämtning, video, screenshot eller mediaförbrukning planerad.
- [BrowserType-dokumentationen](https://playwright.dev/python/docs/api/class-browsertype) och den installerade koden (chromiumSandbox !== true lägger till --no-sandbox) bekräftar att tidigare fixture-launch saknade uttrycklig sandboxaktivering. Korrigering i testkod: kräver explicit granskad executable, skickar chromium_sandbox=True, bibehåller nätverksbegränsande argument och propagerar launchfel utan osäker retry. Mockat kontrakt testar exakta argument, saknat executable och fel utan retry; lokalt 3/3 Python boundary/launch, riktad Node 11/11, CLI utan executable exit 2. Inga browserprocesser startade. Mockbevis är inte OS-sandboxbevis; faktisk renderer-/processisolering måste visas separat. Explicit path är inte egen verifiering av binärens proveniens.
- **HOLD – 151/rev1234 ej godkänd för hämtning eller körning.** Inte heller FFmpeg, Playwright-uppgradering eller paketinstallation. Alternativ att förbereda: en redan installerad, säkerhetsaktuell Chrome på dedikerad, tillfällig GitHub-hosted Ubuntu-runner, med utgångspunkt i [runner-images inventering](https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md). Inventeringen är rörlig och inte bevis på en specifik körmiljö eller binär. Alternativet avviker från matchad Playwright-binär och kräver därför kompatibilitetsprov och avtals-/proveniensgranskning; inget slutligt val. Om den inte uppfyller kraven, utred ny matchad version med betrodd leverans eller signerad distributionspaketkedja. Varken signerad kedja eller aktualitet får antas.

### Nästa konkreta arbetssteg (ingen installation)

Förbered en separat plan-only inventering för redan installerad browser i isolerad testmiljö: exakt image-ID/release och OS, pakethanterarens ursprung och betrodda signerade metadata (eller motsvarande verifierbar image-/binärproveniens), exakta versioner och identifierare, aktualitet mot officiell säkerhetsinformation, Playwright-tillgänglighet och kompatibilitetsvillkor, minimerat filscope utan verkliga credentials och sandbox-/nätverksnamespaceförutsättningar. Ingen automatisk installation, sudo, secrets/OIDC, externa kundanrop, deploy eller browserstart. Om tillräcklig proveniens/aktualitet eller sandbox inte kan fastställas: HOLD. Separat ägargodkännande för att exekvera inventeringsworkflow, respektive eventuell programvaruhämtning och därefter faktisk browserkörning.

Före senare körning: frys godkända versions-/SHA-identiteter och signerad referens, avgränsa temporär lagring, tid och storlek, använd utan riktiga kunddata/secrets/profiler, verifiera att namespace saknar väg ut och sandbox faktiskt är aktiv, börja med start-/stoppkontroll och därefter åtta fixturefall. Avbryt vid okänt versionsbyte, blockerad sandbox eller nätverksförutsättningar; inga bypassflaggor. Rensa temporära testdata efter körning. Resultat nu 0/8 browserfall; skog först, separat NVR-release utan modul/nummer oförändrat.


## Efter merge av #1683 – manuell runnerinventering (2026-12-18)

- [#1683](https://github.com/dahlinrobert-lgtm/Skog/pull/1683) mergad i `e0c5653745ebb57382d563db3caced0bca350847`. [PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50252339985) job 154990499908 och [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50274584694) job 155065164672, råloggar: 122/122 Node, 0 fail/skip samt 3/3 Python inklusive test_launch_contract. Source probe PR 50252339912 och main 50274584711 success, ej rålogggranskade. Ingen browser kördes.
- [Runner inventory (plan only)](../.github/workflows/skogssikt-browser-runner-inventory.yml) förberedd. Enbart workflow_dispatch, main och boolesk explicit bekräftelse (default false). Ny tillfällig GitHub-hosted Ubuntu 24.04, timeout 5 min, permissions {}, inga actions eller checkout, inga secrets/OIDC, inga artefakter, kundfiler eller konton. Runnerlabel pin:ar inte exakt image; loggens Set up job / Image Release och image-version måste matchas mot [runner-images release](https://github.com/actions/runner-images/releases) vid granskning. Publicerad [Ubuntu 24.04-inventering](https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md) visar Chrome som förinstallerad men är rörlig och inte ett bevis för körningen.
- Inline Python standardbibliotek: endast sanerade image-/OS-/arkitektur-/Python-/Playwright-metadata (ingen Playwright-import eller driverstart); dpkg-query package/status/ägarskap för google-chrome-stable, apt-cache policy med diskcache avstängd, exakt matchning av en officiell Google URL i lokal policy (inte verifiering av att paketet kom därifrån). SHA-256, byteantal och lokal filägare/mode för fasta Chrome-/wrapper-/sandboxfiler och ett begränsat antal kända lokala APT-metadata-/keyring-kandidater. Inga godtyckliga sökvägar, binärer eller råa APT-resultat; 512 MiB per browserfil, 2 MiB per metadatafil, lokala subprocess-timeouter 10/15 s. Filhash är observerad identitet, inte signerad proveniens, och metadata kan saknas. Ingen signaturverifiering, paketinnehållsparitet eller aktuell CVE-bedömning görs i workflowet.
- Nätverksnamespace-check startar endast system-Python i en separat user+net namespace utan sudo, map-current-user; inspekterar /proc/net/dev, IPv4-route, ej loopback-relaterade IPv6-routes, egen netns-identitet och icke-root. Det är en read-only preflight med tillfällig process/namespace, inte nätverksgräns för hela GitHub-jobbet, browserisolering eller bevis för fungerande Chromium-sandbox. Inga anslutningsförsök. Ett negativt eller saknat resultat bevaras som HOLD; även helt positiva observationer lämnar decision=HOLD, alla verifierings-/exekverings-/installationsflaggor false och live_browser_cases=0. Workflow-success betyder att inventeringen rapporterade, inte säkerhetsgodkännande.
- Lokalt utan körning av riktig inventering: 5/5 syntetiska Python-tester (hash/size/symlink, strikt paket-/metadatafält, lokal origin-match, namespace-negativa kontroller, HOLD-invariant); YAML parse med befintlig PyYAML, Bash -n, kontroll av enbart manuell trigger/main/bekräftelse/permissions/timeout samt att inbäddade Python-koden exakt motsvarar lokalt testad kod. Ingen actionlint eller verklig GitHub-workflowkörning ännu. Ingen ny dependency eller programvaruinstallation.

### Manuell körning – separat ägarbeslut

Efter merge och uttryckligt godkännande: [Actions – Skogssikt browser runner inventory (plan only)](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/skogssikt-browser-runner-inventory.yml), välj Run workflow, main, markera confirm_read_only_inventory. Kör en gång. Vid ej godkänd input/annan branch exekveras inte jobbet. Granska rålogg (setup Image Release, signerad leveransreferens, package/metadata/candidate SHA, namespace och HOLD); ingen automatisk uppföljning. Installera eller starta inte Chrome ens om alla observationer är positiva. Jämför först med officiella aktuella säkerhetsmeddelanden och en självständigt betrodd signatur-/hashkedja för just den observerade binären, verifiera Playwright-kompatibilitet utan att anta stöd för annan version. Om något saknas, dokumentera blockeraren och lämna HOLD. En eventuell senare hämtning/installation och faktisk browserkörning kräver separata beslut. Fortsatt 0/8 browserfall; tidigare 151/rev1234 och FFmpeg ej godkända. Skog först, separat NVR-release oförändrad.


## Efter merge av #1688 – verifierad runnerinventering, avvisad browserkandidat (2026-12-18)

- [#1688](https://github.com/dahlinrobert-lgtm/Skog/pull/1688) mergad i `9a8ef9ecc1f6a1cb2257444610722d65c5f99096`. [PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50275499877), job 155068242080, och [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50324260438), job 155234892806: råloggar 122/122 Node, 0 fail/skip och 3/3 Python inklusive launchkontrakt.
- [Manuell runnerinventering #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50324351978), job 155235204727, attempt 1, workflow_dispatch på #1688 merge-SHA. Rålogg: 5/5 syntetiska tester, JSON schema 1, decision=HOLD, alla sex verifierings-/tillåtelseflaggor false, live_browser_cases=0. Workflow completed/success betyder att rapporten producerades, inte att browsern godkänts. Inget kunddata, checkout, installation eller browserstart.
- Setup logg och JSON: Ubuntu 24.04 x86_64, kernel 7.0.0-1020-azure, image 20261129.29.1, icke-root. [Image Release](https://github.com/actions/runner-images/releases/tag/ubuntu24%2F20261129.29) länk i logg; publicerad [runner-images release-lista](https://github.com/actions/runner-images/releases) med samma image-/kernelversion anger Google Chrome 158.0.8127.88. Direkt tagg-GET ej tillgänglig i verktyget, release-lista/sökresultat matchat; detta är en versionskorsreferens, inte signerad image-/binärproveniens.
- Dpkg-query rapporterar google-chrome-stable 158.0.8127.88-1 amd64 och lokal paketägare för binären. Samtliga tre filer root-owned men group_or_world_writable=true (0777), alltså **avvisas observerad kandidat**. Fingerprints nedan är endast observationer från inventory, inte godkända referenshashar eller oberoende bevis. En skrivbar fil kan ändras efter mätning. Ingen slutsats om faktisk manipulation.

| Observerad sökväg | Bytes | Mode | SHA-256 |
| --- | ---: | --- | --- |
| `/opt/google/chrome/chrome` | 309624136 | 0o777 | `4d7a44aee38b1a1aa1f8d52b13b76208c6230098dc9a29b47a65d3f3a9c42998` |
| `/opt/google/chrome/chrome-sandbox` | 15296 | 0o777 | `c6733ac7189cd66d34b0dc5715d58b7ae30b01984a7cc814a7cd8f824f81ea7a` |
| `/opt/google/chrome/google-chrome` | 1034 | 0o777 | `aea09d69ce7f24d5901f6bfb15dd44d0c856e793e0a498f8d8393ec7d2c308ec` |

- Google APT-origin candidate=false (enbart strikt lokal policymatch), InRelease/Release/Release.gpg saknas bland avgränsade sökvägar. En lokal keyring `/usr/share/keyrings/google-chrome.gpg` 6214 bytes, SHA-256 `5279f80f139fcf962ac44abc4b79b67d14807c8f5a6d9ec8e9e3f7023532961d`, även den 0777; inte betrodd referensnyckel. Övriga undersökta nyckelkandidater missing. Ingen signatur- eller paketinnehållsverifiering gjord.
- Python 3.12.3, Playwright-metadata null för inventeringens interpreter (inte bevis att paketet saknas i alla Python-miljöer). Network namespace unavailable_hold; orsaken kan inte härledas ur den sanerade loggen. Ingen faktisk sandbox-/browserkörning eller kompatibilitetsverifiering. Ingen sudo, chmod, osäker retry eller nätverksskydds-bypass.
- [Googles Linux Stable-uppdatering 17 december](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_01147941507.html) anger 159.0.8154.112 med gradvis utrullning; [uppdaterad säkerhetsinformation](https://chromereleases.googleblog.com/2026/12/stable-channel-update-for-desktop_01147941507.html?hl=en) listar säkerhetsfixar. 158.0.8127.88 saknar verifierad aktuell säkerhetsstatus; inget påstående om varje enskild CVE:s tillämplighet. 151/rev1234 och FFmpeg fortsatt HOLD.

### Alternativ: verifierbar signerad paketleverans innan val av körmiljö

Rekommendation, inte beslut om installation eller ny infrastruktur: utred en aktuell Linux Chrome stable-kandidat genom separat signerad paketreferens i stället för att återanvända osäkra filer på den observerade runnern. [Googles officiella Linux-nyckelsida](https://www.google.com/linuxrepositories/) publicerar aktiv primärfingerprint `EB4C1BFD4F042F6DDDCCEC917721F63BD38B4796` och markerar tidigare nyckel som obsolete. Det är en publicerad referens, inte verifierad nyckel-custody eller signerad metadata. [APT archive authentication](https://manpages.ubuntu.com/manpages/noble/man8/apt-secure.8.html) beskriver signerat Release och index-/paketchecksummor. Ett signerat indexbevis ger inte automatiskt godkännande av installerad browser, säkerhetsaktualitet eller sandbox.

Avgränsa **metadata-only** i en separat ägargodkänd förberedelse/körning, före varje .deb-hämtning:
1. Dokumentera verktyg och isolerad temporär custody. Lokal executor read-only census: Debian 13, uid 1000, Python 3.12.16; gpg, dpkg-deb, unshare och curl tillgängliga, gpgv saknas i PATH. Ingen verklig signaturverifiering eller egress testad i detta steg. Utred explicit, granskad gpg-verifiering i temporär GNUPGHOME eller annan redan verifierad gpgv-miljö, stoppa om tillräcklig verifierare eller tillåten HTTPS-väg ej finns; ingen installation för att kringgå.
2. Tillåt efter godkännande högst tre HTTPS GET till exakt `dl.google.com`: public key `/linux/linux_signing_key.pub` (max 256 KiB), kandidat InRelease `/linux/chrome/deb/dists/stable/InRelease` (max 2 MiB), därefter endast `/linux/chrome/deb/dists/stable/main/binary-amd64/Packages.gz` (max 8 MiB komprimerat, 32 MiB dekomprimerat) om den exakta indexsökvägen och checksum/storlek verkligen finns i verifierat Release. APT-sökvägar är kandidater, inte verifierade endpoint-resultat. Max 30 s per GET, 90 s total transfer, ingen redirect/fallback/retry eller automatiskt apt update, inga autentiseringsuppgifter. Stoppa om endpoint eller signerad referens inte stämmer. Ingen .deb, browser/FFmpeg/Playwright-wheel, nyckelimport i systemets keyring eller kunddata.
3. Karantän: registrera byteantal och SHA-256 som observation; verifiera hämtad nyckels exakta aktiva primärfingerprint mot separat publicerad officiell fingerprintreferens (inte en oberoende tredje parts attestering) och tillåten signeringssubnyckel via granskad verifierare. Inga extra nycklar, automatisk key retrieval eller nyckelförtroende från den skrivbara runner-keyringen. Verifiera InRelease-signatur och signerad klartext, versions-/arkitektur-/distribution-/komponentfält, aktuell UTC-tid, Date/Valid-Until och begränsad freshness. Om Valid-Until saknas krävs separat dokumenterad konservativ freshness-policy; inga undantag för att få grönt. Stopp vid okänd signerare, utgången/återkallad nyckel, felaktig signatur eller tvetydig metadata.
4. Verifiera Packages.gz mot signerad SHA-256 och size före dekomprimering; strikt unik amd64 google-chrome-stable post med exakt version, tillåten relativ Filename, SHA-256 och storlek. Jämför faktisk kandidat mot då aktuell officiell Linux Stable och advisories; ingen hårdkodad framtida godkänd version. Paketets SHA-256 är först efter detta en verifierad kandidatreferens; inte bevis på installerade filer.
5. Separat beslut om isolerad, dedikerad testmiljö, programvaruhämtning och Playwright-leveranskedja (matchande eller uttryckligen kompatibilitetsprövad version). Ingen återanvändning av skrivbara browserfiler, ingen root-/hostprovisionering, Docker/Azure/VM eller annan kostnad godkänd i detta steg. Före browserstart: verifiera paketinnehåll, full runtime-filscope och skrivskydd, identitet, namespaces utan egress, faktisk Chromium-sandbox och explicit exekveringsgodkännande. Vid brist HOLD.

**Nästa arbetssteg:** separat godkännande av tre begränsade metadatahämtningar och offline-verifiering enligt ovan, eller alternativ betrodd leveransmiljö om nätverk och verifierare inte kan uppfylla kraven. Ingen metadatafil eller programvara hämtades i denna granskning (endast publicerad text/sökmetadata granskad). Inga ändringar av runtime-/produktkod. Browserfall fortsatt 0/8.


## Efter merge av #1689 – metadata-only verifierare förberedd, capture HOLD (2026-12-18)

- [#1689](https://github.com/dahlinrobert-lgtm/Skog/pull/1689) mergad `8e48d98dbc19f9d6d5a5760dcd32446687128c45`. Ägaren godkände de högst tre metadatahämtningarna, ej Chrome. Återkontrollerad [officiell Google fingerprint](https://www.google.com/linuxrepositories/) överensstämmer med tidigare pin. **0/3 GET**: aktuell executor nätverkspolicy omfattar inte dl.google.com. Inget anslutningsförsök, ingen alternativ proxy, workflow, spegel eller annan väg runt policyn. Ingen signerad metadata hämtad.
- Lokal verktygscensus: GPG 2.4.7, curl 8.14.1, Python 3.12.16, gpgv saknas. Syntetisk lokal GPG-keygen misslyckades; separat diagnostik gav GPG-agent can't create socket: Operation not permitted. Ingen säkerhetsförsvagning eller installation. Ingen signerad Google-nyckel eller index verifierad.
- [Verifierare](../skogskoll/tests/browser/chrome_metadata.py) staged, två uttryckliga lägen offline (filer redan i custody) och capture (ny katalog, enbart på redan godkänd host med tillåten direkt HTTPS). Fastlagda tre URL:er och storleksgränser från planen, curl >=8.4, ingen config/proxy/redirect/retry/credential, endast HTTP 200; index hämtas först efter signerad Release-referens. Tillfällig GPG-home med no-options, no-auto-key-retrieve, disable-dirmngr, och scope-bunden gpgconf-agentcleanup; strikt exakt primärpin och aktiva signerare, ett VALIDSIG med korrekt primärfingerprint/signaturklass/digest, inga fel-/revocation-/expiry-statusar. Kandidatnyckelbundlar med extra primärnycklar stoppas. Kräver Date + Valid-Until, max observerad ålder sju dagar och högst fem minuters framtidsmarginal; saknad Valid-Until avvisas, inte automatisk dispens. Kontrollerar index SHA/size före bounded gzip, unik korrekt amd64 paketpost och exakt relativ pool-sökväg. Capture kräver explicit absoluta redan granskade gpg/curl-paths och gpgconf i samma katalog. Ingen .deb eller installation; beslut alltid HOLD även om signerad metadata är verifierad. Kandidatens säkerhetsaktualitet och runtime måste granskas separat. Implementationens strikta schema kan stoppa legitim men annorlunda Google-metadata; granska observerat schema utan att automatiskt sänka kraven.
- [Tester](../skogskoll/tests/browser/test_chrome_metadata.py): lokalt 8 godkända av 9, ett riktigt syntetiskt GPG-signatur-/manipulationsprov explicit skip efter socketblockering (först försökt och felat, ej verifierat). CI-step i befintliga UI-workflowet kör samtliga tester, tar bort lokal skip-variabel, ingen Chrome-hämtning. Faktisk GPG-verifiering i annan miljö återstår. Syntetiska datum/nyckel-/index-/paket-/HOLD-grindar godkända; py_compile och testkörning utan dependencies. SHA-256 för exakt staged verifierarskript: `cc979be27911a8fb39346152b57da1a2ade44e3a0d998ae67371e42b17d51892`. SHA-256 testskript: `bbf1ceb3dbb44cb19f2dc0866ae50692d5e816c105ffb6bebed10c8cb6f1b15f`.

### Nästa arbetssteg: full CI först, därefter ägarens tillåtna lokala metadata-only miljö

Efter merge och verifierad 9/9 CI utan skip: utred privat Windows-PC (tidigare GPG/Git for Windows och Python observerade av ägaren i F03, ej inventerade för denna körning). Ingen arbetsdator/VPN, inga nya installationer. Ägaren behöver kunna verifiera exe-sökvägar och SHA mot granskad tidigare referens, gpg/gpgconf i samma katalog, curl >=8.4, Python och korrekt UTC-klocka. Hämta endast de två hashpinnade repository-skripten, inte programvaruarkiv. Kör hela syntetiska testsviten lokalt utan skip; vid fel STOP. Först därefter kan ägaren i en ny privat katalog genomföra den redan godkända metadataavgränsningen med `python -B chrome_metadata.py --capture --directory <new-private-directory> --gpg <reviewed-absolute-gpg-path> --curl <reviewed-absolute-curl-path>` (ingen körning här). Rapportera endast JSON-resultat, inte råa kataloger eller credentials. Om tillåten egress eller verktyg saknas: HOLD, inget byte av endpoint/verktyg utan ny granskning. Vid senare godkänd metadatareferens återstår verifiering mot aktuell Linux Stable/advisories, eventuell paket- och Playwright-leveranskedja, faktisk miljö/sandbox och separat godkännande av programvaruhämtning/browserstart. 0/8 webbläsarfall.


## Efter merge av #1693 – full syntetisk CI och Windows verktygscensus (2026-12-18)

- [#1693](https://github.com/dahlinrobert-lgtm/Skog/pull/1693) mergad i `d9dec9d1c26d695209ae4aa50ffe156f924e7800`. [PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50327112438) job 155244860043 och [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50327697639) job 155246838256: råloggar 122/122 Node utan fail/skip, 3/3 boundary, 9/9 metadata inklusive test_real_synthetic_signature_and_tamper och test_reject_extra_or_expired_key, OK utan skip. Source probe PR 50327112768/main 50327697651 completed/success, ej rålogggranskade. Det styrker det syntetiska GPG-provet, inte verklig Google-nyckel, index, browser eller Windows-miljö. Ingen browserstart.
- [Control #270](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/pull/270) och F03_UBUNTU_ROOT_SOURCE_AUDIT_20261216.md dokumenterar ägarens tidigare GPG 2.4.9 observation under Git for Windows, SHA-256 `14953ed8b4549020e185c0f7ab600bb9d0384457ea74da9d574e8d31139aff4f`. Referensen är tidigare ägarrapporterad identitet, inte attestering av EXE eller DLL/proveniens. Gpgconf och curl för denna capture ej verifierade. Inga nya program eller förändringar av F03.
- Nästa körning är endast lokal verktygscensus på privat Windows-PC utan arbets-VPN/proxy. Observera filidentiteter och file-version metadata, inga exe-anrop, ingen nätverksåtkomst, ingen installation, ingen nyckelimport. Inga personliga fullständiga sökvägar i rapporten. Sökvägskandidater är standardplaceringar, ej säkert att de finns. Saknad eller ändrad fil: HOLD, inte generell PATH-sökning, installation eller automatiskt godkännande. Lokalt script ej exekverat eller verifierat i PowerShell här; instruktion kontrollerad mot tidigare Windows-census och verifierarens CLI-krav.

### Lokal read-only preflight (PowerShell)

Kör en gång i privat 64-bitars PowerShell. Kontrollera själv att kandidatkatalogerna är lokala och inte omdirigerade till nät-/synkplatser. Kommandot använder endast fasta kandidatvägar, läser filmetadata/SHA-256 (ingen exekvering), stoppar på fil-reparse point eller annan än fixed drive; det är inte fullständig custody-/reparse-parentkontroll eller säkerhetsattestering.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $ExpectedGpg = '14953ed8b4549020e185c0f7ab600bb9d0384457ea74da9d574e8d31139aff4f'
    $Candidates = [ordered]@{
        'gpg'       = Join-Path $env:ProgramFiles 'Git\usr\bin\gpg.exe'
        'gpgconf'   = Join-Path $env:ProgramFiles 'Git\usr\bin\gpgconf.exe'
        'curl'      = Join-Path $env:SystemRoot 'System32\curl.exe'
        'Python312' = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
        'Python314' = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python314\python.exe'
    }
    $Rows = foreach ($Name in $Candidates.Keys) {
        $Path = $Candidates[$Name]
        $Drive = [System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($Path))
        if ($Drive.DriveType -ne [System.IO.DriveType]::Fixed) { throw 'Non-fixed drive; stop' }
        if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
            [pscustomobject]@{ tool = $Name; state = 'missing' }
            continue
        }
        $Item = Get-Item -LiteralPath $Path
        if (($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Reparse point; stop' }
        $Hash = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
        [pscustomobject]@{
            tool = $Name; state = 'observed'; bytes = $Item.Length
            file_version = $Item.VersionInfo.FileVersion; sha256 = $Hash
            matches_F03_gpg = $(if ($Name -eq 'gpg') { $Hash -eq $ExpectedGpg } else { $null })
        }
    }
    [pscustomobject]@{
        utc_observed = [DateTime]::UtcNow.ToString('o')
        is_64bit_process = [Environment]::Is64BitProcess
        metadata_requests = 0; tools_executed = 0; decision = 'HOLD'
        tools = @($Rows)
    } | ConvertTo-Json -Depth 4
}
```

Skicka JSON-resultatet. Vid saknad kandidat, ändrad SHA eller fel: stoppa och återge feltext; ingen installation. FileVersion och rapporterad UTC är observationer och inte verifierad runtimeversion eller klockkälla. Nästa granskning ska avgöra om gpg/gpgconf, curl >=8.4 och privat Python är tillräckligt granskade (inkl. leveransreferenser och nödvändiga beroenden) för att hämta de två hashpinnade repo-skripten och köra det lokala syntetiska provet 9/9 utan skip. Därefter, om godkänt, högst tre tidigare ägargodkända metadata-GET till Google, aldrig .deb. Ingen förnyad browser-/FFmpeg-/Playwright-installation, inga kostnader eller kunddata. 0/3 GET och 0/8 browserfall, beslut HOLD.


## Efter merge av #1695 – ägarrapporterad census och lokalt syntetiskt test (2026-12-18)

- [#1695](https://github.com/dahlinrobert-lgtm/Skog/pull/1695) mergad `ebd124b4c2af9b9d14bb20cd8d5501e52c301988`. [PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50328308427) job 155248952617 och [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50328774673) job 155250600538 raw logs: 122/122 Node, 3/3 boundary, 9/9 metadata utan skip inklusive verkligt syntetiskt signatur-/manipulationsprov. Ägaren rapporterade lokalt census 2026-12-18T15:38:55.5193400Z, 64-bit, metadata_requests=0, tools_executed=0, decision=HOLD. Ingen privat sökväg eller råa binärbytes lagrade.
  
| Verktyg | Bytes | FileVersion | Ägarrapporterad SHA-256 |
| --- | ---: | --- | --- |
| gpg | 1129818 | null | `14953ed8b4549020e185c0f7ab600bb9d0384457ea74da9d574e8d31139aff4f` |
| gpgconf | 145721 | null | `5432e0f3363e7f2ba5c6322ab0888c901381f8c8e46cfa12fa7a50d8768d08ad` |
| curl | 844104 | 8.23.0 | `c1d74ce1185a4466c7da3bc0727f29f103e8c27b99df219720f58599bad33376` |
| Python312 | 104952 | 3.12.10 | `4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a` |
| Python314 | — | missing | — |

GPG matchar exakt tidigare F03 ägarrapporterade referens (#270). Gpgconf/curl/Python-hash är ny censusreferens för omhash, inte signerad provenance eller oberoende verifiering. Curl FileVersion uppfyller numeriskt minimikravet men runtime ej verifierad. Python 3.12.10 observerad även i tidigare projektkörningar; standardbibliotekstest kräver inte 3.14. Python314 saknas endast på fasta sökvägen, inte generell maskinstatus. Ingen ny installation eller sökning behövs. **Tillräckligt för att förbereda begränsat syntetiskt prov med ägarens befintliga, av ägaren betrodda verktyg**, inte godkännande av Google-capture eller produktion. Förutsätter privat dator utan arbets-VPN/proxy, att verktyg är ägarens normala kända installationer och att fasta kataloger är lokala och inte omdirigerade. Om ägaren är osäker på ursprung, stoppa. Full leverans-/DLL-custody och runtime ej attesterad. Inget krav på att installera ny programvara.

### Steg A – endast två hashpinnade repository-skript

På privat dator med tillåten direkt HTTPS till GitHub. Använd redan observerad, av ägaren betrodd Windows curl; cmd återhashar. Endast två GET till exakt publikt repo och #1693 merge SHA (exakt filinnehåll verifierat igen via GitHub). Ingen Google-request, inte browser/installer/wheel; max 16 KiB per GET, 30 s, ingen retry/redirect/proxy. Ny lokal katalog. Vid fel stoppa och återge feltext; ingen överskrivning eller upprepning. PowerShell-instruktion granskad mot kod men ej exekverad här.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Root = Join-Path $env:LOCALAPPDATA 'Skogssikt\ChromeMetadataSynthetic-20261218'
    $Curl = Join-Path $env:SystemRoot 'System32\curl.exe'
    $ExpectedCurl = 'c1d74ce1185a4466c7da3bc0727f29f103e8c27b99df219720f58599bad33376'
    if ((Get-FileHash -LiteralPath $Curl -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedCurl) { throw 'Curl identity changed; stop' }
    $CurlVersion = & $Curl --disable --version
    if ($LASTEXITCODE -ne 0 -or -not ($CurlVersion[0] -match '^curl ([0-9]+\.[0-9]+\.[0-9]+) ')) { throw 'Curl runtime version unavailable; stop' }
    if ([version]$Matches[1] -lt [version]'8.4.0') { throw 'Curl below transfer-limit minimum; stop' }
    if (Test-Path -LiteralPath $Root) { throw 'Directory already exists; stop, do not overwrite' }
    $Parent = Get-Item -LiteralPath (Split-Path -Parent $Root)
    if (($Parent.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Parent reparse point; stop' }
    if ([System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($Root)).DriveType -ne [System.IO.DriveType]::Fixed) { throw 'Non-fixed drive; stop' }
    $Files = [ordered]@{
        'chrome_metadata.py' = 'cc979be27911a8fb39346152b57da1a2ade44e3a0d998ae67371e42b17d51892'
        'test_chrome_metadata.py' = 'bbf1ceb3dbb44cb19f2dc0866ae50692d5e816c105ffb6bebed10c8cb6f1b15f'
    }
    New-Item -ItemType Directory -Path $Root | Out-Null
    $Base = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/d9dec9d1c26d695209ae4aa50ffe156f924e7800/skogskoll/tests/browser/'
    foreach ($Name in $Files.Keys) {
        $Dest = Join-Path $Root $Name
        $Status = & $Curl --disable --proto '=https' --max-redirs 0 --noproxy '*' --retry 0 --max-time 30 --max-filesize 16384 --fail --silent --show-error --output $Dest --write-out '%{http_code}' ($Base + $Name)
        if ($LASTEXITCODE -ne 0 -or $Status -ne '200') { throw 'GitHub script retrieval failed; stop' }
        if ((Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Files[$Name]) { throw 'Script hash mismatch; stop' }
        Write-Output "$Name SHA256 OK"
    }
    Write-Output 'Two repository scripts verified; zero Google requests; no test executed.'
}
```

### Steg B – lokalt syntetiskt GPG-test utan Google-anrop

**Historisk instruktion, ersatt av Steg B2 nedan efter konstaterat native quoting-fel. Kör inte detta block igen.**

Först efter Steg A ger båda SHA OK: koppla från nätverket tillfälligt om det kan göras på din privata dator utan att påverka annat arbete; kör inte detta i företagets miljö. Kontrollera lokala kataloger inga omdirigeringar. Inga nätverksanrop avsedda; manuell frånkoppling är extra skydd, inte verifierad OS-isolering av oss. Återhashar alla tre exekverbara filer och båda scripts; Python 3.12 isolerat läge -I -B, explicit GPG-resolverkontroll, ny tempkatalog, PATH och temporära variabler återställs. Ingen skip tillåts. Testet skapar egna syntetiska GPG-nycklar i temporära hem, städar isolerad agent, läser inte verklig Google-metadata eller F03-custody; utför ingen installation. Om Windows-socket/städning eller annan kontroll fallerar, STOP, ingen ändring av skydd eller rerun. Rapportera testoutput, gärna enbart nödvändig feltext utan privata sökvägar. Återanslut normalt nät först efter avslutad testkörning. Instruktion ej faktisk Windows-körverifierad här.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Root = Join-Path $env:LOCALAPPDATA 'Skogssikt\ChromeMetadataSynthetic-20261218'
    $GitBin = Join-Path $env:ProgramFiles 'Git\usr\bin'
    $Gpg = Join-Path $GitBin 'gpg.exe'
    $Gpgconf = Join-Path $GitBin 'gpgconf.exe'
    $Python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    $Pins = [ordered]@{}
    $Pins[$Gpg] = '14953ed8b4549020e185c0f7ab600bb9d0384457ea74da9d574e8d31139aff4f'
    $Pins[$Gpgconf] = '5432e0f3363e7f2ba5c6322ab0888c901381f8c8e46cfa12fa7a50d8768d08ad'
    $Pins[$Python] = '4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a'
    $Pins[(Join-Path $Root 'chrome_metadata.py')] = 'cc979be27911a8fb39346152b57da1a2ade44e3a0d998ae67371e42b17d51892'
    $Pins[(Join-Path $Root 'test_chrome_metadata.py')] = 'bbf1ceb3dbb44cb19f2dc0866ae50692d5e816c105ffb6bebed10c8cb6f1b15f'
    foreach ($File in $Pins.Keys) {
        $Item = Get-Item -LiteralPath $File
        if ($Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected file type; stop' }
        if ((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Pins[$File]) { throw 'Identity changed; stop' }
    }
    if ($env:SKOGSSIKT_TEST_SKIP_GPG_AGENT -eq '1') { throw 'Skip flag prohibits test; stop' }
    $Scratch = Join-Path $Root 'SyntheticTemp'
    if (Test-Path -LiteralPath $Scratch) { throw 'Scratch already exists; stop' }
    New-Item -ItemType Directory -Path $Scratch | Out-Null
    $SavePath = $env:PATH; $SaveTemp = $env:TEMP; $SaveTmp = $env:TMP; $SaveTmpDir = $env:TMPDIR
    $Code = @'
import pathlib, shutil, sys, unittest
root = pathlib.Path(sys.argv[1]).resolve()
expected = pathlib.Path(sys.argv[2]).resolve()
actual = shutil.which("gpg")
if not actual or not pathlib.Path(actual).samefile(expected):
    raise SystemExit("Unexpected GPG resolution; stop")
sys.path.insert(0, str(root))
suite = unittest.defaultTestLoader.discover(str(root), pattern="test_chrome_metadata.py")
result = unittest.TextTestRunner(verbosity=2).run(suite)
print(f"tests={result.testsRun} skipped={len(result.skipped)} success={result.wasSuccessful()}")
raise SystemExit(0 if result.testsRun == 9 and not result.skipped and result.wasSuccessful() else 2)
'@
    Push-Location -LiteralPath $Root
    try {
        $env:PATH = "$GitBin;$env:SystemRoot\System32;$env:SystemRoot"
        $env:TEMP = $Scratch; $env:TMP = $Scratch; $env:TMPDIR = $Scratch
        & $Python -I -B -c $Code $Root $Gpg
        if ($LASTEXITCODE -ne 0) { throw 'Synthetic test not approved; stop' }
    } finally {
        $env:PATH = $SavePath; $env:TEMP = $SaveTemp; $env:TMP = $SaveTmp; $env:TMPDIR = $SaveTmpDir
        Pop-Location
    }
    Write-Output 'Synthetic test complete; decision HOLD; zero Google requests.'
}
```

Resultat 9/9 utan skip krävs för nästa bedömning. Om godkänt: granska curl runtimeversion/leveransförutsättningar och ägarens tillåtna direkta HTTPS för tidigare godkänd Google metadata-only capture, högst tre GET, inte .deb. Ingen synk, faktiska signerade Google-nycklar/metadata ännu ej verifierade. 0/3 Google GET, 0/8 browserfall, HOLD.


## Efter merge av #1699 – script-custody godkänd, fel i PowerShell-anropsmetod (2026-12-18)

- [#1699](https://github.com/dahlinrobert-lgtm/Skog/pull/1699) mergad `be638f5035dc1db732b5c55d68fde87ddc736f78`. [PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50329821894) job 155254236126 och [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50330062194) job 155255064279: råloggar 122/122 Node, 3/3 boundary, 9/9 metadata utan skip, verkligt syntetiskt GPG-signatur-/manipulationsprov OK.
- Ägaren rapporterade Steg A `chrome_metadata.py SHA256 OK` och `test_chrome_metadata.py SHA256 OK`, två fixerade GitHub GET och noll Google-anrop. Agenten har inte läst de lokala bytesen. Steg B passerade preconditions fram till Python-anropet, men `File "<string>", line 6`, `raise SystemExit(Unexpected`, `SyntaxError: '(' was never closed` och stop-meddelande. Det är ett parserfel innan scriptet exekveras, inte fel i testsvit/GPG/metadata. 0/9 lokala tester körda. Nätfrånkoppling ej verifierad av agenten. Bevara första katalogen SyntheticTemp och repo-scripten, ingen överskrivning/omnedladdning.
- Sannolik orsak är legacy native argumentparsing i Windows PowerShell när en fler-radig Python-kod med inbäddade citattecken skickas som `-c`. [Microsoft officiell dokumentation om native parsing](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_parsing) beskriver skillnaden mot PowerShell 7.3; [Python 3.12 kommandoradsdokumentation](https://docs.python.org/3.12/using/cmdline.html) anger att `-` läser kod från stdin. Ändra inte testlogiken, använd inte execution-policy-bypass, installera inte PowerShell/Python/GPG, och ändra inte globalt PATH.
- Korrigering: samma ASCII-kod skickas via pipe till Python stdin, enbart två vanliga sökvägsargument efter `-`, isolerat -I -B. Ny separat tempkatalog SyntheticTemp-stdin-v2 för det korrigerade provet. Linux-kontroll av exakt Python stdin-harness med mockad gpg-sökväg och testsvit i kataloger med mellanslag: 4/4 kontrollfall (nio pass exit0, nio inklusive skip exit2, åtta pass exit2, avvikande resolver exit1). Inte actual PowerShell/Windows eller lokalt GPG-signaturbevis. Inga nya repo-codeändringar, datahämtningar eller programvaruinstallationer. HOLD.

### Steg B2 – korrigerat lokalt syntetiskt test via stdin

**Utförd av ägaren: 8/9 OK, GPG-keygen exit 2. Kör inte detta block igen; Steg B3 nedan är endast avgränsad diagnostik.**

Kör endast en gång på privat dator med samma förutsättningar som tidigare Steg B, nät frånkopplat om möjligt utan att störa annat arbete. Ingen ny Steg A-download. Alla fem filhashar återkontrolleras, inga skip tillåtna, befintlig tidigare scratch lämnas orörd. Testet använder ny scratch och ingen Google-request. Vid fel, stanna och återge resultat; kör inte om automatiskt eller sänk skydd. Instruktionen är inte körverifierad i Windows här.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Root = Join-Path $env:LOCALAPPDATA 'Skogssikt\ChromeMetadataSynthetic-20261218'
    $GitBin = Join-Path $env:ProgramFiles 'Git\usr\bin'
    $Gpg = Join-Path $GitBin 'gpg.exe'
    $Gpgconf = Join-Path $GitBin 'gpgconf.exe'
    $Python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    $Pins = [ordered]@{}
    $Pins[$Gpg] = '14953ed8b4549020e185c0f7ab600bb9d0384457ea74da9d574e8d31139aff4f'
    $Pins[$Gpgconf] = '5432e0f3363e7f2ba5c6322ab0888c901381f8c8e46cfa12fa7a50d8768d08ad'
    $Pins[$Python] = '4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a'
    $Pins[(Join-Path $Root 'chrome_metadata.py')] = 'cc979be27911a8fb39346152b57da1a2ade44e3a0d998ae67371e42b17d51892'
    $Pins[(Join-Path $Root 'test_chrome_metadata.py')] = 'bbf1ceb3dbb44cb19f2dc0866ae50692d5e816c105ffb6bebed10c8cb6f1b15f'
    foreach ($File in $Pins.Keys) {
        $Item = Get-Item -LiteralPath $File
        if ($Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected file type; stop' }
        if ((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Pins[$File]) { throw 'Identity changed; stop' }
    }
    if ($env:SKOGSSIKT_TEST_SKIP_GPG_AGENT -eq '1') { throw 'Skip flag prohibits test; stop' }
    $Scratch = Join-Path $Root 'SyntheticTemp-stdin-v2'
    if (Test-Path -LiteralPath $Scratch) { throw 'Scratch already exists; stop' }
    New-Item -ItemType Directory -Path $Scratch | Out-Null
    $SavePath = $env:PATH; $SaveTemp = $env:TEMP; $SaveTmp = $env:TMP; $SaveTmpDir = $env:TMPDIR
    $Code = @'
import pathlib, shutil, sys, unittest
root = pathlib.Path(sys.argv[1]).resolve()
expected = pathlib.Path(sys.argv[2]).resolve()
actual = shutil.which("gpg")
if not actual or not pathlib.Path(actual).samefile(expected):
    raise SystemExit("Unexpected GPG resolution; stop")
sys.path.insert(0, str(root))
suite = unittest.defaultTestLoader.discover(str(root), pattern="test_chrome_metadata.py")
result = unittest.TextTestRunner(verbosity=2).run(suite)
print(f"tests={result.testsRun} skipped={len(result.skipped)} success={result.wasSuccessful()}")
raise SystemExit(0 if result.testsRun == 9 and not result.skipped and result.wasSuccessful() else 2)
'@
    Push-Location -LiteralPath $Root
    try {
        $env:PATH = "$GitBin;$env:SystemRoot\System32;$env:SystemRoot"
        $env:TEMP = $Scratch; $env:TMP = $Scratch; $env:TMPDIR = $Scratch
        $Code | & $Python -I -B - $Root $Gpg
        if ($LASTEXITCODE -ne 0) { throw 'Synthetic test not approved; stop' }
    } finally {
        $env:PATH = $SavePath; $env:TEMP = $SaveTemp; $env:TMP = $SaveTmp; $env:TMPDIR = $SaveTmpDir
        Pop-Location
    }
    Write-Output 'Synthetic test complete; decision HOLD; zero Google requests.'
}
```

Skicka slutraden `tests=9 skipped=0 success=True` samt testoutput eller feltext. Återanslut normalt nät först efter avslutad körning. De tidigare 9/9 CI-testerna är fortfarande verifierade; den lokala Windows-verifieringen är ännu inte utförd. Efter 9/9 lokalt behöver vi granska metadata-captureförutsättningar (ingen .deb/browserinstallation). 0/3 Google GET, 0/8 browserfall.


## Efter merge av #1701 – Windows start fungerar, faktisk syntetisk keygen fallerar (2026-12-18)

- [#1701](https://github.com/dahlinrobert-lgtm/Skog/pull/1701) mergad `7709f56abad99186fa4843d9df089e1b39315f01`. [PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50330926157) job 155258053379 och [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50331215568) job 155259051566: raw logs 122/122 Node utan fail/skip, 3/3 boundary, 9/9 metadata utan skip inklusive verkligt syntetiskt GPG-test.
- B2 ägarrapport: hashgrindar och GPG-resolverkontroll passerade, stdin-invocation lyckades. Windows `Ran 9 tests in 0.835s`, FAILED(errors=1), `tests=9 skipped=0 success=False`. Åtta tester OK (ambiguous/scope, capture stop, decompression, freshness, reference, extra/expired key, HOLD invariant, tampered index); ett error i verklig syntetisk signaturtest. Vid rad 84 misslyckades `--quick-generate-key` med loopback, tom synthetic passphrase, Ed25519 sign 1d, exit 2. Den faktiska signatur-/tamper-delen kördes inte på Windows. Felmeddelandet innehåller inte stderr (subprocess capture_output=True, check=True). Därför är grundorsaken ännu okänd. Ingen ändring av GPG-agent-, pinentry- eller socketpolicy; [officiell GPG-agent](https://gnupg.org/documentation/manuals/gnupg-devel/Invoking-GPG_002dAGENT.html) beskriver agentens privatnyckelroll, inte en diagnos för denna exitkod. Den separata verifieraren/CI är oförändrad. Tidigare scratch SyntheticTemp och SyntheticTemp-stdin-v2 behålls, nätfrånkoppling ej verifierad, Google-request ej utförd.
- Korrigering ska inte väljas på gissning. Först avgränsad diagnostik av det första misslyckade anropet, inga algoritm-/sökvägs-/policybyten. Om det visar nyckelgen-specifik begränsning kan en separat signerad syntetisk public-only fixture (utan hemlig nyckel) övervägas för faktisk lokal verifieringsväg, men det ersätter inte obemärkt det tidigare 9/9-målet. Om det visar agent/cleanup/sandboxproblem: fortsatt HOLD. Ingen global agentkill, inga konfigändringar, nyckelimport till systemhome, installation eller omkörning av ofullständig miljö.
- Diagnostikens Python-del lokalt mocktestad 3/3 (keygen exit2 med rapport/cleanup, exit0 fortfarande HOLD, cleanup-fel report/exit2), kända sökvägsmasker kontrollerade, inget riktigt GPG-anrop här. PowerShell och faktisk Windows-diagnostik ej körverifierade. Accepterar inte positiv diagnostik som godkänt fullständigt test.

### Steg B3 – avgränsad GPG keygen-diagnostik

Kör endast en gång på privat dator, frånkopplat nät om möjligt utan att störa annat arbete, samma fasta tidigare kända lokala kataloger. Ingen ny download, ingen full testsvit. Samma fem SHA-pins och resolvergrind, ny scratch SyntheticTemp-gpgdiag1, `m.isolated_home` från den redan hashverifierade verifieraren. Ett syntetiskt keygen-anrop med exakt samma argument och 30 s timeout, stdin DEVNULL; ingen riktig privat nyckel, inga egna credentials, ingen Google-metadata. Agentcleanup med gpgconf endast för ny temporär home. Rapporterar exitkod, stderr (max 4096 tecken, kända lokala sökvägar maskeras men granska och redigera privata detaljer innan du skickar), home path längd, cleanup-state. Ingen automatisk retry eller full test vid exit0. Vid cleanup-fel, stoppa. Scriptet har inte körverifierats på Windows här.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Root = Join-Path $env:LOCALAPPDATA 'Skogssikt\ChromeMetadataSynthetic-20261218'
    $GitBin = Join-Path $env:ProgramFiles 'Git\usr\bin'
    $Gpg = Join-Path $GitBin 'gpg.exe'
    $Gpgconf = Join-Path $GitBin 'gpgconf.exe'
    $Python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    $Pins = [ordered]@{}
    $Pins[$Gpg] = '14953ed8b4549020e185c0f7ab600bb9d0384457ea74da9d574e8d31139aff4f'
    $Pins[$Gpgconf] = '5432e0f3363e7f2ba5c6322ab0888c901381f8c8e46cfa12fa7a50d8768d08ad'
    $Pins[$Python] = '4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a'
    $Pins[(Join-Path $Root 'chrome_metadata.py')] = 'cc979be27911a8fb39346152b57da1a2ade44e3a0d998ae67371e42b17d51892'
    $Pins[(Join-Path $Root 'test_chrome_metadata.py')] = 'bbf1ceb3dbb44cb19f2dc0866ae50692d5e816c105ffb6bebed10c8cb6f1b15f'
    foreach ($File in $Pins.Keys) {
        $Item = Get-Item -LiteralPath $File
        if ($Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected file type; stop' }
        if ((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Pins[$File]) { throw 'Identity changed; stop' }
    }
    if ($env:SKOGSSIKT_TEST_SKIP_GPG_AGENT -eq '1') { throw 'Skip flag prohibits test; stop' }
    $Scratch = Join-Path $Root 'SyntheticTemp-gpgdiag1'
    if (Test-Path -LiteralPath $Scratch) { throw 'Scratch already exists; stop' }
    New-Item -ItemType Directory -Path $Scratch | Out-Null
    $SavePath = $env:PATH; $SaveTemp = $env:TEMP; $SaveTmp = $env:TMP; $SaveTmpDir = $env:TMPDIR
    $Code = @'
import json, os, pathlib, re, shutil, subprocess, sys
root = pathlib.Path(sys.argv[1]).resolve()
expected = pathlib.Path(sys.argv[2]).resolve()
actual = shutil.which("gpg")
if not actual or not pathlib.Path(actual).samefile(expected):
    raise SystemExit("Unexpected GPG resolution; stop")
sys.path.insert(0, str(root))
import chrome_metadata as m

report = {"decision": "HOLD", "google_requests": 0, "keygen_attempts": 0,
          "keygen_returncode": None, "cleanup_state": "not_confirmed"}
def clean(data, home):
    text = (data or b"").decode("utf-8", "replace")
    paths = [str(home), str(root), str(expected.parent), os.environ.get("USERPROFILE", "")]
    for path in sorted(filter(None, paths), key=len, reverse=True):
        forms = {path, path.replace(chr(92), "/")}
        if len(path) > 2 and path[1] == ":":
            forms.add("/" + path[0].lower() + path[2:].replace(chr(92), "/"))
        for form in forms:
            text = re.sub(re.escape(form), "<local-path>", text, flags=re.IGNORECASE)
    return text[:4096]

try:
    with m.isolated_home(str(expected)) as home:
        report["home_path_chars"] = len(str(home))
        report["keygen_attempts"] = 1
        args = m.gpg_base(str(expected), home) + [
            "--pinentry-mode", "loopback", "--passphrase", "",
            "--quick-generate-key", "Synthetic metadata <synthetic@example.invalid>",
            "ed25519", "sign", "1d"
        ]
        try:
            r = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True,
                               timeout=30, check=False)
            report["keygen_returncode"] = r.returncode
            report["stderr"] = clean(r.stderr, home)
        except subprocess.TimeoutExpired as e:
            report["keygen_timeout"] = True
            report["stderr"] = clean(e.stderr, home)
        except OSError:
            report["keygen_os_error"] = True
    report["cleanup_state"] = "context_exited"
except (m.Hold, OSError):
    report["cleanup_state"] = "context_failed"
print(json.dumps(report, indent=2, ensure_ascii=True))
raise SystemExit(0 if report["cleanup_state"] == "context_exited" else 2)
'@
    Push-Location -LiteralPath $Root
    try {
        $env:PATH = "$GitBin;$env:SystemRoot\System32;$env:SystemRoot"
        $env:TEMP = $Scratch; $env:TMP = $Scratch; $env:TMPDIR = $Scratch
        $Code | & $Python -I -B - $Root $Gpg
        if ($LASTEXITCODE -ne 0) { throw 'Diagnostic cleanup not confirmed; stop' }
    } finally {
        $env:PATH = $SavePath; $env:TEMP = $SaveTemp; $env:TMP = $SaveTmp; $env:TMPDIR = $SaveTmpDir
        Pop-Location
    }
    Write-Output 'Diagnostic complete; decision HOLD; zero Google requests; no full test executed.'
}
```

Skicka JSON-rapporten med `keygen_returncode`, `stderr` och `cleanup_state`, utan privata sökvägar/credentials. Om det inte kommer JSON, återge endast den relevanta feltexten. Beslut alltid HOLD. Återanslut normalt nät först efter avslut. Ingen metadata-capture eller browserinstallation innan den riktade korrigeringen har granskats. 0/3 Google GET, 0/8 browserfall.


## Efter merge av #1703 – B3 påvisar felaktig MSYS2-sökväg (2026-12-18)

- [#1703](https://github.com/dahlinrobert-lgtm/Skog/pull/1703) mergad `b91be4d0b435236eaf3843be5ef84e6607b2a3ef`. [PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50332103962) job 155262183989 och [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50332713046) job 155264338124: råloggar 122/122 Node, 3/3 boundary, 9/9 metadata inklusive verklig syntetisk GPG-verifiering utan skip.
- Ägarrapporterad B3 JSON: HOLD, google_requests=0, keygen_attempts=1, keygen_returncode=2, cleanup_state=context_exited, home_path_chars=119. Stderr visar prefix + en andra Windows drive-absolute sökväg för pubring.kbx och lockfil, No such file or directory, därefter gpg-agent unavailable. Inga privata fullständiga sökvägar eller värdnamn återges. Detta är konkret path-handling-evidens; trolig förklaring native Windows-backslash-path skickad direkt till MSYS2 GPG. Inte bevis att socketlängd eller agentpolicy är grundorsak. Cleanup context exited är den observerade funktionsstatusen, inte oberoende attestering av agentidentitet eller borttagning.
- [MSYS2 filesystem paths](https://www.msys2.org/docs/filesystem-paths/) beskriver inkompatibilitet mellan Windows-native och Unix paths; [Git for Windows MSYS2 runtime](https://gitforwindows.org/the-difference-between-mingw-and-msys2) beskriver usr/bin-miljön. [gpgconf documentation](https://gnupg.org/documentation/manuals/gnupg26/gpgconf.1.html) beskriver explicit --homedir och --list-dirs med namngiven output utan escape. Korrigering i [kodcommit](https://github.com/dahlinrobert-lgtm/Skog/commit/b717fcb8a0ae718b839a47e76040b1fd19abb97e): endast Windows Git/usr/bin/gpg.exe-layout, drive-absolute native path till MSYS2 /c/...; stoppa UNC/device/relative/traversal/alias/annan GPG-layout. Python-native Path behålls för egna filoperationer. All GPG home/import/output/verify/signing och scopebunden gpgconf cleanup översätts konsekvent; curl/native Python oförändrade. Read-only gpgconf --homedir <converted> --list-dirs homedir måste ge exakt samma MSYS-path före någon keygen/import eller cleanup. Vid avvikelse stoppa före agentoperation, ingen gissad fallback. Inga nya exekveringsflaggsundantag, algoritmbyten, globala konfigändringar eller global agentkill. Integrationstestet klassificerar fel-stderr utan privata sökvägar i stället för att utelämna orsaken.
- Lokalt 11/12 (8 tidigare icke-GPG plus tre nya path/scope/cleanup-kontroller), verkligt signaturtest explicit skip pga tidigare kända lokala socketbegränsning; befintlig UI-CI ska köra samtliga 12 utan skip. Path-mapping och negativa probe-/cleanupfall syntetiskt verifierade; faktisk Git for Windows-körning ännu ej verifierad. SHA-256 för exakt ny verifierare `d3776dc1245f7a793310584773c5929395c2abe252662a4a795fdbdd7cb1b376`, testskript `8fc5f4e3ffa03be0a637ab557f4cff05cdbbb4cf0756ac498824b42a79de60ec`. Inga nya programvaruinstallationer eller verkliga Google-metadata-GET. Endast ny kod i offline testspåret och dokumentation.

### Verifierad CI efter #1707 (2026-12-18)

PR [#1707](https://github.com/dahlinrobert-lgtm/Skog/pull/1707) mergad `7199d3cd8f922b933f4655d1cf6b4e1452405db2`. [PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50334136575) job 155269315321 och [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50335529336) job 155274212969: råloggar 122/122 Node 0 fail/skip, 3/3 boundary, 12/12 metadata utan skip (explicit env -u SKOGSSIKT_TEST_SKIP_GPG_AGENT), inklusive verkligt syntetiskt GPG-signatur- och manipulationstest. Main source probe success 50335529219. Båda kodfiler lästa från merge och pinnad kodcommit b717fcb8a0ae718b839a47e76040b1fd19abb97e, byteidentiska; SHA-256 omräknade d3776dc1245f7a793310584773c5929395c2abe252662a4a795fdbdd7cb1b376 (14 457 byte) och 8fc5f4e3ffa03be0a637ab557f4cff05cdbbb4cf0756ac498824b42a79de60ec (8 970 byte). Båda under 16 KiB. CI är Linux; Windows MSYS2 körning är inte bevisad. C1 och C2 är nästa ägarsteg på privata Windowsdatorn, oförändrade hashpinnar och kommandon från #1707. C1 endast två hashpinnade GitHub GET; C2 offline syntetiskt (12/12, 0 skip). Vid avvikelse stopp, rapportera sanerad felklass; inga ytterligare försök. 0/3 Google GET, 0/8 browserfall, HOLD; ingen installation, ingen .deb, kunddata eller produktion. Separat metadata-capturebedömning efter lokal verifiering.

### Steg C1 – hämta korrigerade repository-skript efter grön CI

Kör först efter PR merge och verifierad 12/12 CI utan skip. Befintliga äldre script och scratch bevaras; två nya repo-GET till exakt kodcommit, ny katalog, ny hashpin, samma 16 KiB/30s per GET, ingen Google-request, no retry/redirect. Privat dator med tidigare granskad befintlig curl. Windows-runbook granskad men ej exekverad här.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Root = Join-Path $env:LOCALAPPDATA 'Skogssikt\ChromeMetadataPathFix-20261218'
    $Curl = Join-Path $env:SystemRoot 'System32\curl.exe'
    $ExpectedCurl = 'c1d74ce1185a4466c7da3bc0727f29f103e8c27b99df219720f58599bad33376'
    if ((Get-FileHash -LiteralPath $Curl -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedCurl) { throw 'Curl identity changed; stop' }
    $CurlVersion = & $Curl --disable --version
    if ($LASTEXITCODE -ne 0 -or -not ($CurlVersion[0] -match '^curl ([0-9]+\.[0-9]+\.[0-9]+) ')) { throw 'Curl runtime version unavailable; stop' }
    if ([version]$Matches[1] -lt [version]'8.4.0') { throw 'Curl below transfer-limit minimum; stop' }
    if (Test-Path -LiteralPath $Root) { throw 'Directory already exists; stop, do not overwrite' }
    $Parent = Get-Item -LiteralPath (Split-Path -Parent $Root)
    if (($Parent.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Parent reparse point; stop' }
    if ([System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($Root)).DriveType -ne [System.IO.DriveType]::Fixed) { throw 'Non-fixed drive; stop' }
    $Files = [ordered]@{
        'chrome_metadata.py' = 'd3776dc1245f7a793310584773c5929395c2abe252662a4a795fdbdd7cb1b376'
        'test_chrome_metadata.py' = '8fc5f4e3ffa03be0a637ab557f4cff05cdbbb4cf0756ac498824b42a79de60ec'
    }
    New-Item -ItemType Directory -Path $Root | Out-Null
    $Base = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/b717fcb8a0ae718b839a47e76040b1fd19abb97e/skogskoll/tests/browser/'
    foreach ($Name in $Files.Keys) {
        $Dest = Join-Path $Root $Name
        $Status = & $Curl --disable --proto '=https' --max-redirs 0 --noproxy '*' --retry 0 --max-time 30 --max-filesize 16384 --fail --silent --show-error --output $Dest --write-out '%{http_code}' ($Base + $Name)
        if ($LASTEXITCODE -ne 0 -or $Status -ne '200') { throw 'GitHub script retrieval failed; stop' }
        if ((Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Files[$Name]) { throw 'Script hash mismatch; stop' }
        Write-Output "$Name SHA256 OK"
    }
    Write-Output 'Two repository scripts verified; zero Google requests; no test executed.'
}
```

### Steg C2 – lokalt syntetiskt pathfix-test

Efter båda nya SHA OK, privat Windowsdator, nät frånkopplat om möjligt utan störning, inga externa requests. Samma omhash och scope som tidigare, ny katalog/scratch, stdin startmetod. Förväntad slutrad tests=12 skipped=0 success=True. Om MSYS2 home scope inte bekräftas eller GPG-testet fallerar, STOP och rapportera diagnostikklasser/eventuell feltext, inga automatiska försök eller säkerhetsundantag. Stegen är ej körverifierade i Windows här.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Root = Join-Path $env:LOCALAPPDATA 'Skogssikt\ChromeMetadataPathFix-20261218'
    $GitBin = Join-Path $env:ProgramFiles 'Git\usr\bin'
    $Gpg = Join-Path $GitBin 'gpg.exe'
    $Gpgconf = Join-Path $GitBin 'gpgconf.exe'
    $Python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    $Pins = [ordered]@{}
    $Pins[$Gpg] = '14953ed8b4549020e185c0f7ab600bb9d0384457ea74da9d574e8d31139aff4f'
    $Pins[$Gpgconf] = '5432e0f3363e7f2ba5c6322ab0888c901381f8c8e46cfa12fa7a50d8768d08ad'
    $Pins[$Python] = '4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a'
    $Pins[(Join-Path $Root 'chrome_metadata.py')] = 'd3776dc1245f7a793310584773c5929395c2abe252662a4a795fdbdd7cb1b376'
    $Pins[(Join-Path $Root 'test_chrome_metadata.py')] = '8fc5f4e3ffa03be0a637ab557f4cff05cdbbb4cf0756ac498824b42a79de60ec'
    foreach ($File in $Pins.Keys) {
        $Item = Get-Item -LiteralPath $File
        if ($Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected file type; stop' }
        if ((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Pins[$File]) { throw 'Identity changed; stop' }
    }
    if ($env:SKOGSSIKT_TEST_SKIP_GPG_AGENT -eq '1') { throw 'Skip flag prohibits test; stop' }
    $Scratch = Join-Path $Root 'SyntheticTemp-msys-v1'
    if (Test-Path -LiteralPath $Scratch) { throw 'Scratch already exists; stop' }
    New-Item -ItemType Directory -Path $Scratch | Out-Null
    $SavePath = $env:PATH; $SaveTemp = $env:TEMP; $SaveTmp = $env:TMP; $SaveTmpDir = $env:TMPDIR
    $Code = @'
import pathlib, shutil, sys, unittest
root = pathlib.Path(sys.argv[1]).resolve()
expected = pathlib.Path(sys.argv[2]).resolve()
actual = shutil.which("gpg")
if not actual or not pathlib.Path(actual).samefile(expected):
    raise SystemExit("Unexpected GPG resolution; stop")
sys.path.insert(0, str(root))
suite = unittest.defaultTestLoader.discover(str(root), pattern="test_chrome_metadata.py")
result = unittest.TextTestRunner(verbosity=2).run(suite)
print(f"tests={result.testsRun} skipped={len(result.skipped)} success={result.wasSuccessful()}")
raise SystemExit(0 if result.testsRun == 12 and not result.skipped and result.wasSuccessful() else 2)
'@
    Push-Location -LiteralPath $Root
    try {
        $env:PATH = "$GitBin;$env:SystemRoot\System32;$env:SystemRoot"
        $env:TEMP = $Scratch; $env:TMP = $Scratch; $env:TMPDIR = $Scratch
        $Code | & $Python -I -B - $Root $Gpg
        if ($LASTEXITCODE -ne 0) { throw 'Synthetic test not approved; stop' }
    } finally {
        $env:PATH = $SavePath; $env:TEMP = $SaveTemp; $env:TMP = $SaveTmp; $env:TMPDIR = $SaveTmpDir
        Pop-Location
    }
    Write-Output 'Synthetic test complete; decision HOLD; zero Google requests.'
}
```

Först vid verifierad 12/12 lokal testsvit och vidare custody/runtime-bedömning kan tidigare godkänd Google metadata-only capture övervägas. Ingen browserstart eller .deb hämtning. 0/3 Google GET, 0/8 browserfall, HOLD.

## Efter ägarens C1/C2 – agent unavailable (2026-12-18)

Ägarrapporterad C1: två SHA-256 OK, två repository-skript verifierade, inga Google GET. C2 med omhashade verktyg/skript: 12 körda, 11 OK, 1 failure, 0 skip, 0.597 s. De tre nya mock-/path-/cleanup-testerna passerade. Verkligt syntetiskt test kom förbi `checked_home_arg` och stoppade vid quick-generate-key med rc2 och endast diagnostikklassen `agent_unavailable`; tidigare `missing_path` rapporterades inte. Det visar att homedir-scopegrinden passerade, inte att samtliga agent-/sockethanteringsproblem är lösta. Ingen verklig signatur eller manipulationstest genomfördes lokalt, ingen metadata-capture. Ingen automatisk retry eller ändring av GPG-konfiguration. D1: endast lokalt metadata-inventory av förväntade binärer (ingen exekvering av agent, pinentry eller connect-agent); redan hashpinnad gpgconf får endast fråga om explicit ny tom homedir, komponentlista och agent-socket-namn. Inga globala agentstopp, launch, keygen, nya paket eller nätanrop. Socketlinjens längd/delvis klassificerade form är diagnostik, inte bevis om socketbegränsning. Inga privata sökvägar skrivs ut. Efter D1 separat granskning av rapport före eventuellt nytt explicit scoped agentprov. HOLD: 0/3 Google GET, 0/8 browserfall.

### Steg D1 – avgränsad agentinventering utan agentstart

Använd privata Windowsdatorn, gärna offline. Endast metadata och tre explicit avgränsade gpgconf list-kommandon; ingen agent körs avsiktligt. [GnuPG gpgconf-dokumentation](https://www.gnupg.org/documentation/manuals/gnupg/Invoking-gpgconf.html). Ny tom katalog bevaras, inga tidigare filer rörs. Återrapportera endast JSON eller STOP-text, inte osanerade paths. Ej Windows-körverifierad. `not_observed_at_expected_sibling_path` betyder inte att binären saknas överallt.


**D1-revision efter #1711:** [#1711](https://github.com/dahlinrobert-lgtm/Skog/pull/1711) mergad `c6986c5fff6d1a2174c4391ffc85659504a1d600`; [PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50336631769) och [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50337000519) workflow success. Ägaren körde D1 och stoppade vid tilldelning `$Home = ...` med PowerShell `VariableNotWritable` (HOME är skrivskyddad och variabelnamn är skiftlägesokänsliga). Inget slutligt JSON; binärmetadata i minnet är inte rapporterad. Stopp före skapande av inventory-home, före samtliga gpgconf list-kommandon; ingen agentstart/keygen/Google GET i den visade körningen. D1-revision: ersätt samtliga 7 `$Home`-referenser med `$InventoryHome`, ny exklusiv katalog `AgentInventory-v2` (inga tidigare kataloger rörs). Statisk reverseringskontroll: exakt ursprungskod efter återställning av endast namn och katalogversion. Hashpin, kommandon, output, scope och övriga grindar oförändrade. PowerShell-runtime saknas i aktuell exekveringsmiljö; Windows-körning fortfarande ej verifierad. Nästa: D1 korrigerad, returnera JSON eller STOP-text, ingen agentstart eller retry av C2. HOLD: 0/3 Google GET, 0/8 browserfall.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Root = Join-Path $env:LOCALAPPDATA 'Skogssikt\ChromeMetadataPathFix-20261218'
    $GitBin = Join-Path $env:ProgramFiles 'Git\usr\bin'
    $Conf = Join-Path $GitBin 'gpgconf.exe'
    $ExpectedConf = '5432e0f3363e7f2ba5c6322ab0888c901381f8c8e46cfa12fa7a50d8768d08ad'
    foreach ($Dir in @($Root, $GitBin)) {
        $Item = Get-Item -LiteralPath $Dir
        if (-not $Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected directory type; stop' }
        if ([System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($Dir)).DriveType -ne [System.IO.DriveType]::Fixed) { throw 'Non-fixed drive; stop' }
    }
    $Item = Get-Item -LiteralPath $Conf
    if ($Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected gpgconf file type; stop' }
    if ((Get-FileHash -LiteralPath $Conf -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedConf) { throw 'Gpgconf identity changed; stop' }
    $Rows = foreach ($Name in @('gpg-agent.exe','gpg-connect-agent.exe','pinentry.exe')) {
        $File = Join-Path $GitBin $Name
        if (-not (Test-Path -LiteralPath $File -PathType Leaf)) {
            [pscustomobject]@{ name = $Name; state = 'not_observed_at_expected_sibling_path' }
            continue
        }
        $Item = Get-Item -LiteralPath $File
        if ($Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected candidate type; stop' }
        [pscustomobject]@{
            name = $Name; state = 'observed'; bytes = $Item.Length
            sha256 = (Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant()
            file_version = $Item.VersionInfo.FileVersion
        }
    }
    $InventoryHome = Join-Path $Root 'AgentInventory-v2'
    if (Test-Path -LiteralPath $InventoryHome) { throw 'Inventory home already exists; stop' }
    if ($InventoryHome -notmatch '^[A-Za-z]:\\' -or ($InventoryHome.Substring(3) -match '[:*?<>|"]')) { throw 'Unexpected home path; stop' }
    $Arg = '/' + $InventoryHome.Substring(0,1).ToLowerInvariant() + '/' + $InventoryHome.Substring(3).Replace('\','/')
    New-Item -ItemType Directory -Path $InventoryHome | Out-Null
    $SavePath = $env:PATH
    try {
        $env:PATH = "$GitBin;$env:SystemRoot\System32;$env:SystemRoot"
        $Scope = @(& $Conf --homedir $Arg --list-dirs homedir 2>$null)
        if ($LASTEXITCODE -ne 0 -or $Scope.Count -ne 1 -or $Scope[0] -cne $Arg) { throw 'Inventory scope not confirmed; stop' }
        $Components = @(& $Conf --homedir $Arg --list-components 2>$null)
        if ($LASTEXITCODE -ne 0) { throw 'Component inventory failed; stop' }
        $Socket = @(& $Conf --homedir $Arg --list-dirs agent-socket 2>$null)
        if ($LASTEXITCODE -ne 0 -or $Socket.Count -ne 1 -or -not $Socket[0]) { throw 'Socket inventory failed; stop' }
        [pscustomobject]@{
            decision = 'HOLD'; google_requests = 0; agent_launch_requested = $false
            keygen_attempts = 0; scope_confirmed = $true; candidates = @($Rows)
            agent_component_listed = [bool](@($Components | Where-Object { $_ -cmatch '^gpg-agent:' }).Count -eq 1)
            home_path_chars = $Arg.Length; agent_socket_chars = $Socket[0].Length
            socket_under_inventory_home = $Socket[0].StartsWith($Arg + '/', [StringComparison]::Ordinal)
        } | ConvertTo-Json -Depth 4
    } finally { $env:PATH = $SavePath }
}
```

## Efter D1-revision – agentinventering godkänd (2026-12-18)

[#1714](https://github.com/dahlinrobert-lgtm/Skog/pull/1714) mergad `2a5c82c30309af739bb4b2256712591fe8a27177`; [PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50337406827) och [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50337762806) success. Ägarrapporterad D1 JSON: HOLD, scope_confirmed=true, agent_component_listed=true, home 87 tecken/socket 99 tecken, socket_under_inventory_home=true, agent_launch_requested=false, keygen_attempts=0, Google GET=0. Observerade sibling-binärer: gpg-agent.exe 407954 byte SHA256 8f8a83e31c64eeb174a825d5fe39b4758a8ba61c2a36d6191d85ae0be964cc62; gpg-connect-agent.exe 125566 byte SHA256 1d70c77ef7e339937125e4df0472b2ec548d2679e952ede6f29f7106462dbe1b; pinentry.exe 77952 byte SHA256 1d6fceb369446c339419f2eb9c44e6b86622a6fb5a56e2329856303ecb864338; alla file_version null. Hashar är observerade identiteter, inte oberoende leverantörsattest. Ingen agentfunktion bevisad. D2 föreslår ett enda lokalt syntetiskt keygen med ny kort katalog, exakt scoped socket och konservativ experimentgrind <=80 UTF8-byte (inte fastställd plattformsgräns), explicit hashpinnat agentprogram, oförändrad algoritm/loopback/ingen dirmngr. GnuPG [agent-program](https://gnupg.org/documentation/manuals/gnupg26/gpg.1.html). Två variabler ändras (kortare sökväg och explicit agentval), alltså ingen entydig kausal slutsats även om det lyckas. Timed 30s anrop, scopekontroll igen före endast scoped gpgconf kill; rc0 är inte oberoende bevis att agenten avslutats. Ingen generell kill, nätkontakt, riktig metadata eller installation. Ny katalog bevaras även vid fel och får inte återanvändas: kan innehålla endast disponibel syntetisk testnyckel; ingen nyckelmaterialrapportering. Python AST-parse verifierad; PowerShell/Windows-runtime ej tillgänglig här. Ägarens manuella körning är nästa steg. Efter D2 granska resultat, sedan separat C2-short-bedömning, ingen automatisk retry. HOLD 0/3 Google GET, 0/8 browserfall.

### Steg D2 – kort isolerat syntetiskt agentprov

Kör på privata Windowsdatorn, frånkopplad från nätet under provet om möjligt. Kör en gång, inte C2 samtidigt. Agentstart och en syntetisk nyckelgenerering är avsiktliga endast i ny `AG2`-katalog; inget globalt agentstopp eller konfigurationsändring. Vid STOP, dela endast JSON eller STOP-text utan privata paths, inga retries. Katalogen bevaras; ingen riktig privat nyckel får läggas där. Inga nya hämtningar behövs.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Parent = Join-Path $env:LOCALAPPDATA 'Skogssikt'
    $Root = Join-Path $Parent 'ChromeMetadataPathFix-20261218'
    $GitBin = Join-Path $env:ProgramFiles 'Git\usr\bin'
    $Gpg = Join-Path $GitBin 'gpg.exe'
    $Conf = Join-Path $GitBin 'gpgconf.exe'
    $Agent = Join-Path $GitBin 'gpg-agent.exe'
    $Python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    $ProbeDir = Join-Path $Parent 'AG2'
    foreach ($Dir in @($env:LOCALAPPDATA, $Parent, $Root, $GitBin)) {
        $Item = Get-Item -LiteralPath $Dir
        if (-not $Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected directory type; stop' }
        if ([System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($Dir)).DriveType -ne [System.IO.DriveType]::Fixed) { throw 'Non-fixed drive; stop' }
    }
    $Pins = [ordered]@{}
    $Pins[$Gpg] = '14953ed8b4549020e185c0f7ab600bb9d0384457ea74da9d574e8d31139aff4f'
    $Pins[$Conf] = '5432e0f3363e7f2ba5c6322ab0888c901381f8c8e46cfa12fa7a50d8768d08ad'
    $Pins[$Agent] = '8f8a83e31c64eeb174a825d5fe39b4758a8ba61c2a36d6191d85ae0be964cc62'
    $Pins[(Join-Path $GitBin 'gpg-connect-agent.exe')] = '1d70c77ef7e339937125e4df0472b2ec548d2679e952ede6f29f7106462dbe1b'
    $Pins[(Join-Path $GitBin 'pinentry.exe')] = '1d6fceb369446c339419f2eb9c44e6b86622a6fb5a56e2329856303ecb864338'
    $Pins[$Python] = '4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a'
    $Pins[(Join-Path $Root 'chrome_metadata.py')] = 'd3776dc1245f7a793310584773c5929395c2abe252662a4a795fdbdd7cb1b376'
    foreach ($File in $Pins.Keys) {
        $Item = Get-Item -LiteralPath $File
        if ($Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected file type; stop' }
        if ((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Pins[$File]) { throw 'Identity changed; stop' }
    }
    if (Test-Path -LiteralPath $ProbeDir) { throw 'Probe directory already exists; stop' }
    New-Item -ItemType Directory -Path $ProbeDir | Out-Null
    $SavePath = $env:PATH
    $Code = @'
import json, pathlib, subprocess, sys
root, gpg, conf, agent, home = map(pathlib.Path, sys.argv[1:])
sys.path.insert(0, str(root))
import chrome_metadata as m
report = dict(decision="HOLD", google_requests=0, keygen_attempts=0,
              scope_confirmed=False, cleanup_state="not_attempted",
              keygen_returncode=None, stage="preflight")
def scope():
    arg = m.checked_home_arg(str(gpg), conf, home)
    r = m.run([str(conf), "--homedir", arg, "--list-dirs", "agent-socket"])
    socket = r.stdout.decode("utf-8", "strict").rstrip("\r\n")
    m.require(r.returncode == 0 and socket == arg + "/S.gpg-agent",
              "unexpected socket scope")
    m.require(len(socket.encode("utf-8")) <= 80, "short socket budget exceeded")
    return arg, socket
def classes(data):
    msg = (data or b"").decode("utf-8", "replace").lower()
    return [label for label, fragment in (
        ("missing_path", "no such file or directory"),
        ("agent_unavailable", "no agent running"),
        ("socket", "socket"), ("too_long", "too long"),
        ("pinentry", "pinentry"), ("permission", "permission denied"),
        ("agent_start", "failed to start"), ("ipc", "ipc"))
        if fragment in msg] or ["unclassified"]
try:
    arg, socket = scope()
    report.update(scope_confirmed=True, home_path_chars=len(arg),
                  socket_path_utf8_bytes=len(socket.encode("utf-8")),
                  stage="keygen")
    cmd = m.gpg_base(str(gpg), home) + [
        "--agent-program", m.gpg_file_arg(str(gpg), agent),
        "--pinentry-mode", "loopback", "--passphrase", "",
        "--quick-generate-key", "Synthetic metadata <synthetic@example.invalid>",
        "ed25519", "sign", "1d"]
    report["keygen_attempts"] = 1
    try:
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True,
                           timeout=30, check=False)
        report["keygen_returncode"] = r.returncode
        if r.returncode:
            report["diagnostic_classes"] = classes(r.stderr)
    except subprocess.TimeoutExpired as e:
        report["keygen_timeout"] = True
        report["diagnostic_classes"] = classes(e.stderr)
    except OSError:
        report["keygen_os_error"] = True
    finally:
        report["stage"] = "cleanup"
        report["cleanup_state"] = "not_confirmed"
        if scope() == (arg, socket):
            r = m.run([str(conf), "--homedir", arg, "--kill", "gpg-agent"])
            if r.returncode == 0:
                report["cleanup_state"] = "scoped_kill_rc0"
    report["stage"] = "finished"
except (m.Hold, OSError, UnicodeError, ValueError):
    report["stopped"] = True
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["stage"] == "finished" and
                 report["keygen_returncode"] == 0 and
                 report["cleanup_state"] == "scoped_kill_rc0" else 2)
'@
    Push-Location -LiteralPath $Root
    try {
        $env:PATH = "$GitBin;$env:SystemRoot\System32;$env:SystemRoot"
        $Code | & $Python -I -B - $Root $Gpg $Conf $Agent $ProbeDir
        if ($LASTEXITCODE -ne 0) { throw 'D2 probe not approved; stop' }
    } finally { $env:PATH = $SavePath; Pop-Location }
}
```

## Efter D2 – syntetisk keygen godkänd (2026-12-18)

[#1716](https://github.com/dahlinrobert-lgtm/Skog/pull/1716) mergad `5e03a30712961eb57c9dd65695ed4ab477eb97eb`; [PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50338393862) och [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50338584790) success. Ägarrapporterad D2 JSON: HOLD, Google GET=0, keygen_attempts=1, scope_confirmed=true, cleanup_state=scoped_kill_rc0, keygen_returncode=0, stage=finished, home_path_chars=42, socket_path_utf8_bytes=54. D2 visar fungerande syntetisk keygen med kombinationen kort home och explicit agentval; inte kausal isolering av en faktor, inte full signatur/tamper, inte oberoende attest av avslutad process. AG2 bevaras och återanvänds inte. Kodcommit `8fe39e60ed07a20f39eac1b95e570177bd76dfca`: Windows verifieraren tillämpar D2-kombinationen i alla GPG-anrop via gpg_base med explicit sibling-agent, kort `g-` temporär prefix, exact homedir och socket `arg + /S.gpg-agent` samt konservativ <=80 byte, omkontroll före scoped cleanup. Linux tidigare beteende utom ofarlig scope-omkontroll. Ägar-runbook E1/E2 pinnad till exakt kodcommit, ny scriptkatalog och kort AG3 scratch, samtliga verktygsidentiteter omhashas inklusive agent/connector/pinentry. Kodhashar de6e9723087b8b87058848a1e7e07e20f6b937d9606c01baf926dae1d62a9b88 (15284 byte), 3a9be238837a39f381c6d1e934af5d4c7f63a66b0837c4d049c26171b261b005 (10791 byte). Utökad testsvit 14 testfall inklusive två nya regressioner (explicit agent, ändrad scope före cleanup), utökade socketnegativfall. Lokal 13/14 godkända, verklig GPG-suite avsiktligt skip pga lokal socketbegränsning; CI måste köra 14/14 utan skip. Python ägar-wrapper AST godkänd, PowerShell/Windows ej verifierad. E1/E2 först efter merge och grön CI; max två GitHub GET, inget Google GET, inga installationspaket eller browserstart. Efter 14/14 Windows separat custody/runtime-bedömning före verklig metadata. HOLD 0/3 Google GET, 0/8 browserfall.

### Steg E1 – hämta reviderade repository-skript

Kör först efter PR merge och verifierad 14/14 CI utan skip. Två maximalt 16 KiB hashpinnade repository-GET, ingen Google-kontakt. Ny katalog, bevara tidigare skript.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Root = Join-Path $env:LOCALAPPDATA 'Skogssikt\ChromeMetadataShort-20261218'
    $Curl = Join-Path $env:SystemRoot 'System32\curl.exe'
    $ExpectedCurl = 'c1d74ce1185a4466c7da3bc0727f29f103e8c27b99df219720f58599bad33376'
    if ((Get-FileHash -LiteralPath $Curl -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedCurl) { throw 'Curl identity changed; stop' }
    $CurlVersion = & $Curl --disable --version
    if ($LASTEXITCODE -ne 0 -or -not ($CurlVersion[0] -match '^curl ([0-9]+\.[0-9]+\.[0-9]+) ')) { throw 'Curl runtime version unavailable; stop' }
    if ([version]$Matches[1] -lt [version]'8.4.0') { throw 'Curl below transfer-limit minimum; stop' }
    if (Test-Path -LiteralPath $Root) { throw 'Directory already exists; stop, do not overwrite' }
    $Parent = Get-Item -LiteralPath (Split-Path -Parent $Root)
    if (($Parent.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Parent reparse point; stop' }
    if ([System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($Root)).DriveType -ne [System.IO.DriveType]::Fixed) { throw 'Non-fixed drive; stop' }
    $Files = [ordered]@{
        'chrome_metadata.py' = 'de6e9723087b8b87058848a1e7e07e20f6b937d9606c01baf926dae1d62a9b88'
        'test_chrome_metadata.py' = '3a9be238837a39f381c6d1e934af5d4c7f63a66b0837c4d049c26171b261b005'
    }
    New-Item -ItemType Directory -Path $Root | Out-Null
    $Base = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/8fe39e60ed07a20f39eac1b95e570177bd76dfca/skogskoll/tests/browser/'
    foreach ($Name in $Files.Keys) {
        $Dest = Join-Path $Root $Name
        $Status = & $Curl --disable --proto '=https' --max-redirs 0 --noproxy '*' --retry 0 --max-time 30 --max-filesize 16384 --fail --silent --show-error --output $Dest --write-out '%{http_code}' ($Base + $Name)
        if ($LASTEXITCODE -ne 0 -or $Status -ne '200') { throw 'GitHub script retrieval failed; stop' }
        if ((Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Files[$Name]) { throw 'Script hash mismatch; stop' }
        Write-Output "$Name SHA256 OK"
    }
    Write-Output 'Two repository scripts verified; zero Google requests; no test executed.'
}
```

### Steg E2 – komplett lokalt syntetiskt kort-socket-test

Kör först efter E1 två SHA OK, på privat Windowsdator offline. Ny AG3 scratch, 14/14 utan skip krävs. Inga retries eller globala inställningar; rapportera endast resultat/sanerade felklasser (dela inte privata paths eller nyckelmaterial). Om scopegrind fallerar, STOP. Gamla AG2 och andra kataloger får inte återanvändas.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Root = Join-Path $env:LOCALAPPDATA 'Skogssikt\ChromeMetadataShort-20261218'
    $GitBin = Join-Path $env:ProgramFiles 'Git\usr\bin'
    $Gpg = Join-Path $GitBin 'gpg.exe'
    $Gpgconf = Join-Path $GitBin 'gpgconf.exe'
    $Python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    $Pins = [ordered]@{}
    $Pins[$Gpg] = '14953ed8b4549020e185c0f7ab600bb9d0384457ea74da9d574e8d31139aff4f'
    $Pins[$Gpgconf] = '5432e0f3363e7f2ba5c6322ab0888c901381f8c8e46cfa12fa7a50d8768d08ad'
    $Pins[(Join-Path $GitBin 'gpg-agent.exe')] = '8f8a83e31c64eeb174a825d5fe39b4758a8ba61c2a36d6191d85ae0be964cc62'
    $Pins[(Join-Path $GitBin 'gpg-connect-agent.exe')] = '1d70c77ef7e339937125e4df0472b2ec548d2679e952ede6f29f7106462dbe1b'
    $Pins[(Join-Path $GitBin 'pinentry.exe')] = '1d6fceb369446c339419f2eb9c44e6b86622a6fb5a56e2329856303ecb864338'
    $Pins[$Python] = '4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a'
    $Pins[(Join-Path $Root 'chrome_metadata.py')] = 'de6e9723087b8b87058848a1e7e07e20f6b937d9606c01baf926dae1d62a9b88'
    $Pins[(Join-Path $Root 'test_chrome_metadata.py')] = '3a9be238837a39f381c6d1e934af5d4c7f63a66b0837c4d049c26171b261b005'
    foreach ($File in $Pins.Keys) {
        $Item = Get-Item -LiteralPath $File
        if ($Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected file type; stop' }
        if ((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Pins[$File]) { throw 'Identity changed; stop' }
    }
    if ($env:SKOGSSIKT_TEST_SKIP_GPG_AGENT -eq '1') { throw 'Skip flag prohibits test; stop' }
    $Scratch = Join-Path $env:LOCALAPPDATA 'Skogssikt\AG3'
    foreach ($Dir in @($env:LOCALAPPDATA, (Split-Path -Parent $Scratch), $Root, $GitBin)) {
        $Item = Get-Item -LiteralPath $Dir
        if (-not $Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected directory type; stop' }
        if ([System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($Dir)).DriveType -ne [System.IO.DriveType]::Fixed) { throw 'Non-fixed drive; stop' }
    }
    if (Test-Path -LiteralPath $Scratch) { throw 'Scratch already exists; stop' }
    New-Item -ItemType Directory -Path $Scratch | Out-Null
    $SavePath = $env:PATH; $SaveTemp = $env:TEMP; $SaveTmp = $env:TMP; $SaveTmpDir = $env:TMPDIR
    $Code = @'
import pathlib, shutil, sys, unittest
root = pathlib.Path(sys.argv[1]).resolve()
expected = pathlib.Path(sys.argv[2]).resolve()
actual = shutil.which("gpg")
if not actual or not pathlib.Path(actual).samefile(expected):
    raise SystemExit("Unexpected GPG resolution; stop")
sys.path.insert(0, str(root))
suite = unittest.defaultTestLoader.discover(str(root), pattern="test_chrome_metadata.py")
result = unittest.TextTestRunner(verbosity=2).run(suite)
print(f"tests={result.testsRun} skipped={len(result.skipped)} success={result.wasSuccessful()}")
raise SystemExit(0 if result.testsRun == 14 and not result.skipped and result.wasSuccessful() else 2)
'@
    Push-Location -LiteralPath $Root
    try {
        $env:PATH = "$GitBin;$env:SystemRoot\System32;$env:SystemRoot"
        $env:TEMP = $Scratch; $env:TMP = $Scratch; $env:TMPDIR = $Scratch
        $Code | & $Python -I -B - $Root $Gpg
        if ($LASTEXITCODE -ne 0) { throw 'Synthetic test not approved; stop' }
    } finally {
        $env:PATH = $SavePath; $env:TEMP = $SaveTemp; $env:TMP = $SaveTmp; $env:TMPDIR = $SaveTmpDir
        Pop-Location
    }
    Write-Output 'Synthetic test complete; decision HOLD; zero Google requests.'
}
```

## Efter E1/E2 – Windows 14/14 godkänd (2026-12-18)

[#1721](https://github.com/dahlinrobert-lgtm/Skog/pull/1721) mergad `f5dc402b94fd131a3b5298c1574327be991c9557`. [PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50339321231) job 155287335139 och [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50339727701) job 155288738137 råloggar 122/122 Node 0 fail/skip, 3/3 boundary, 14/14 metadata utan skip (explicit env -u SKOGSSIKT_TEST_SKIP_GPG_AGENT), verklig signatur + manipulation OK. Ägarrapporterad E1 båda SHA OK, E2 14/14 alla OK, 0 skip, 11.597 s, success=True, HOLD, zero Google requests. Andra E2 stoppade före test/exekvering på `Scratch already exists; stop` (AG3 redan skapad); ingen ny testkörning eller fel i första resultatet. Bevara AG3, ingen retry. Syntetisk verifieringskedja nu godkänd på Windows och CI; inte full DLL-/leverantörsattest, inte bevis om verklig signerad Google-metadata eller aktuell browser. Officiell [Google Linux signing-key reference](https://www.google.com/linuxrepositories/) återkontrollerad, aktiv publicerad primärfingerprint matchar pin EB4C1BFD4F042F6DDDCCEC917721F63BD38B4796; [curl dokumentation](https://curl.se/docs/manpage.html) bekräftar transfer-limit pågående transfer från 8.4.0 (publicerad text, inga anrop till metadataendpoints). Tidigare ägargodkännande högst tre metadata-GET finns, men runtime-/custody-granskning och tillåten direkt HTTPS på privata host krävs före F2. F1: omhash av åtta E2-pinnar + curl; read-only namngiven begränsad DLL-inventory (observation, inte loaded-module/dynamisk dependency closure); versionskommandon för befintligt gpg med no-options, explicit kort isolerad home/no-autostart/disable-dirmngr, curl disable version, Python isolated version. Ny AG4, inga agentstarter avsiktligt, inga keygen eller nätanrop. Socket scope och <=80-byte experimentbudget som tidigare; UTC endast lokal klockobservation. F1 PowerShell ej Windows-körverifierad. Ägaren bekräftar efter F1 privat tillåten direkt HTTPS utan arbetsproxy/VPN, kända betrodda normala installationer samt rimlig synkroniserad klocka; därefter separat bedömning om tidigare tillstånd kan användas för F2. Ingen install, .deb, browserstart, Google GET eller kunddata. 0/3 Google GET, 0/8 browserfall, HOLD.

### Steg F1 – lokal custody- och runtime-preflight

Kör en gång på privata Windowsdatorn, gärna offline. Inga nya hämtningar behövs. Nya AG4 endast för explicit avgränsade versions-/listkommandon; ingen agentstart efterfrågas. Rapportera endast JSON eller STOP-text utan privata paths, inga retries. Namngivna DLL-hashar är observationer och inte en oberoende leverantörsattest eller komplett beroendeinventering. F2 (verklig metadata-only) får inte köras som del av detta steg.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Parent = Join-Path $env:LOCALAPPDATA 'Skogssikt'
    $Root = Join-Path $Parent 'ChromeMetadataShort-20261218'
    $GitBin = Join-Path $env:ProgramFiles 'Git\usr\bin'
    $Gpg = Join-Path $GitBin 'gpg.exe'
    $Gpgconf = Join-Path $GitBin 'gpgconf.exe'
    $Python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    $Curl = Join-Path $env:SystemRoot 'System32\curl.exe'
    $ProbeDir = Join-Path $Parent 'AG4'
    foreach ($Dir in @($env:LOCALAPPDATA, $Parent, $Root, $GitBin, (Split-Path -Parent $Python), (Split-Path -Parent $Curl))) {
        $Item = Get-Item -LiteralPath $Dir
        if (-not $Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected directory type; stop' }
        if ([System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($Dir)).DriveType -ne [System.IO.DriveType]::Fixed) { throw 'Non-fixed drive; stop' }
    }
    $Pins = [ordered]@{}
    $Pins[$Gpg] = '14953ed8b4549020e185c0f7ab600bb9d0384457ea74da9d574e8d31139aff4f'
    $Pins[$Gpgconf] = '5432e0f3363e7f2ba5c6322ab0888c901381f8c8e46cfa12fa7a50d8768d08ad'
    $Pins[(Join-Path $GitBin 'gpg-agent.exe')] = '8f8a83e31c64eeb174a825d5fe39b4758a8ba61c2a36d6191d85ae0be964cc62'
    $Pins[(Join-Path $GitBin 'gpg-connect-agent.exe')] = '1d70c77ef7e339937125e4df0472b2ec548d2679e952ede6f29f7106462dbe1b'
    $Pins[(Join-Path $GitBin 'pinentry.exe')] = '1d6fceb369446c339419f2eb9c44e6b86622a6fb5a56e2329856303ecb864338'
    $Pins[$Python] = '4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a'
    $Pins[(Join-Path $Root 'chrome_metadata.py')] = 'de6e9723087b8b87058848a1e7e07e20f6b937d9606c01baf926dae1d62a9b88'
    $Pins[(Join-Path $Root 'test_chrome_metadata.py')] = '3a9be238837a39f381c6d1e934af5d4c7f63a66b0837c4d049c26171b261b005'
    $Pins[$Curl] = 'c1d74ce1185a4466c7da3bc0727f29f103e8c27b99df219720f58599bad33376'
    foreach ($File in $Pins.Keys) {
        $Item = Get-Item -LiteralPath $File
        if ($Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected file type; stop' }
        if ((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Pins[$File]) { throw 'Identity changed; stop' }
    }
    $NamedDlls = [ordered]@{}
    foreach ($Name in @('msys-2.0.dll','msys-gcrypt-20.dll','msys-assuan-0.dll','msys-gpg-error-0.dll')) {
        $NamedDlls[$Name] = Join-Path $GitBin $Name
    }
    $NamedDlls['python312.dll'] = Join-Path (Split-Path -Parent $Python) 'python312.dll'
    $DllRows = foreach ($Name in $NamedDlls.Keys) {
        $File = $NamedDlls[$Name]
        if (-not (Test-Path -LiteralPath $File -PathType Leaf)) {
            [pscustomobject]@{ name = $Name; state = 'not_observed_at_expected_sibling_path' }
            continue
        }
        $Item = Get-Item -LiteralPath $File
        if ($Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected DLL type; stop' }
        [pscustomobject]@{ name = $Name; state = 'observed'; bytes = $Item.Length
            sha256 = (Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant() }
    }
    if (Test-Path -LiteralPath $ProbeDir) { throw 'Preflight directory already exists; stop' }
    if ($ProbeDir -notmatch '^[A-Za-z]:\\' -or ($ProbeDir.Substring(3) -match '[:*?<>|"]')) { throw 'Unexpected probe path; stop' }
    $Arg = '/' + $ProbeDir.Substring(0,1).ToLowerInvariant() + '/' + $ProbeDir.Substring(3).Replace('\','/')
    New-Item -ItemType Directory -Path $ProbeDir | Out-Null
    $SavePath = $env:PATH
    try {
        $env:PATH = "$GitBin;$env:SystemRoot\System32;$env:SystemRoot"
        $Scope = @(& $Gpgconf --homedir $Arg --list-dirs homedir 2>$null)
        if ($LASTEXITCODE -ne 0 -or $Scope.Count -ne 1 -or $Scope[0] -cne $Arg) { throw 'Preflight scope not confirmed; stop' }
        $Socket = @(& $Gpgconf --homedir $Arg --list-dirs agent-socket 2>$null)
        if ($LASTEXITCODE -ne 0 -or $Socket.Count -ne 1 -or $Socket[0] -cne ($Arg + '/S.gpg-agent') -or [Text.Encoding]::UTF8.GetByteCount($Socket[0]) -gt 80) { throw 'Preflight socket scope not confirmed; stop' }
        $Gv = @(& $Gpg --no-options --homedir $Arg --no-autostart --disable-dirmngr --version 2>$null)
        if ($LASTEXITCODE -ne 0 -or $Gv.Count -lt 1 -or $Gv[0] -notmatch '^gpg \(GnuPG\) ([0-9]+\.[0-9]+\.[0-9]+)$') { throw 'GPG version unavailable; stop' }
        $GpgVersion = $Matches[1]
        $Cv = @(& $Curl --disable --version 2>$null)
        if ($LASTEXITCODE -ne 0 -or $Cv.Count -lt 1 -or $Cv[0] -notmatch '^curl ([0-9]+\.[0-9]+\.[0-9]+) ') { throw 'Curl version unavailable; stop' }
        $CurlVersion = $Matches[1]
        if ([version]$CurlVersion -lt [version]'8.4.0') { throw 'Curl below transfer-limit minimum; stop' }
        $Pv = @(& $Python -I -B --version 2>$null)
        if ($LASTEXITCODE -ne 0 -or $Pv.Count -ne 1 -or $Pv[0] -notmatch '^Python ([0-9]+\.[0-9]+\.[0-9]+)$') { throw 'Python version unavailable; stop' }
        $PythonVersion = $Matches[1]
        [pscustomobject]@{
            decision = 'HOLD'; google_requests = 0; keygen_attempts = 0
            utc_observed = [DateTime]::UtcNow.ToString('o')
            pins_checked = $Pins.Count; scope_confirmed = $true
            gpg_version = $GpgVersion; curl_version = $CurlVersion; python_version = $PythonVersion
            socket_utf8_bytes = [Text.Encoding]::UTF8.GetByteCount($Socket[0])
            named_dll_observations = @($DllRows)
        } | ConvertTo-Json -Depth 4
    } finally { $env:PATH = $SavePath }
}
```


## 2026-12-18 – F1 owner evidence; F2 blocked by runtime support review

[#1724](https://github.com/dahlinrobert-lgtm/Skog/pull/1724) merged as `cf4e5b77e27e606f4eb2265c038fe5fe118268b8`. PR [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50340576881) and [main UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50340856497) report success (run-level status; raw logs not re-read here). Owner supplied the F1 JSON at 2026-12-18T16:41:51.9247593Z: nine pins checked, scope confirmed, 54 UTF-8 bytes socket, GnuPG 2.4.9, curl 8.23.0, Python 3.12.10; HOLD, 0 Google requests, 0 keygen attempts. F1 passes its offline preflight checks; the earlier 14/14 Windows synthetic test remains valid for the original pinned environment, not for a replacement.

Named sibling DLL observations (not publisher attestations or a complete dependency graph):

| DLL | Bytes | SHA256 / state |
|---|---:|---|
| msys-2.0.dll | 3373151 | `2a89b7c31b323c42e2fb37900af087aeb27417694e630a210bc75b0369410bc7` |
| msys-gcrypt-20.dll | 1066499 | `0d21151b0cd93a64187177a0913c5a7b5d88941baea504bb96a35dfbde9fc070` |
| msys-assuan-0.dll | — | not observed at expected sibling path; absence from the actual dependency graph is not established |
| msys-gpg-error-0.dll | 156385 | `a53ec385fd2133d39dd6074ee8262a6904d0c5f63ec30720e0d8acb1a75fd38c` |
| python312.dll | 6945272 | `9a0e3435aaa680d868150f87ab3e388ad2eebc22f87e036155c7b4eda8cd2120` |

### New hold before F2 (supersedes the previous F2 transition)

Reviewed official upstream publications on 2026-12-18:
- [GnuPG 2.5.22 announcement, 2026-08-31](https://lists.gnupg.org/pipermail/gnupg-announce/2026q3/000509.html): upstream 2.4 branch has reached end of life. No vendor-maintained security backport evidence for the observed Git for Windows build has been established.
- [Python 3.12.10 release](https://www.python.org/downloads/release/python-31210/) explicitly identifies 3.12.16 as superseding it; 3.12.10 predates subsequent security releases. [Python 3.14.11](https://www.python.org/downloads/release/python-31411/) is a current candidate, not an observed/pinned executable in this product environment.
- [curl CVE-2026-124335](https://curl.se/docs/CVE-2026-124335.html) identifies upstream 8.23.0 among versions affected by a Schannel session-cache-related defect; 8.24.0 fixes it. F1 does not identify the TLS backend, vendor backports or applicability of the advisory to this exact CLI invocation. Neither this nor the other version observations establishes compromise or exploitability of this workflow. Nevertheless, untrusted real data is disallowed pending positive support/provenance review.

Decision: HOLD (0/3 Google GET, 0/8 actual browser cases). No installation, downloads, real metadata requests, browser execution, customer data or F03 change authorized by this record. The previous bounded capture permission is not a permission to change runtimes or bypass this hold. Do not retry F1 or overwrite AG directories.

### F1R – selected separate Windows verifier environment (planning only)

Owner selected an up-to-date separate verifier environment on the private Windows PC, not an installation or cost authorization. Preserve Git for Windows, Python 3.12, F03 tools/venv/keys and existing evidence. No global PATH/GNUPGHOME or system curl replacement. Target a distinct local workspace and exact executable paths; stop if scope cannot be positively proven.

1. Prepare an acquisition/provenance manifest before any tool download: official distribution, exact currently supported build, Windows architecture, official URL, byte/time ceilings, authenticator (publisher certificate or independently anchored signing key), expected exact hash, dependency/runtime support review including TLS backend and trust store, and installation/extraction effects. Prefer existing separately verified supported tools where available. Hash observations alone are not proof of authenticity. Recheck support/advisories at approval time. Candidates: [GnuPG 2.5.25](https://lists.gnupg.org/pipermail/gnupg-announce/2026q4/000518.html) official Windows distribution or Gpg4win with verified supported engine; [Python 3.14.11](https://www.python.org/downloads/release/python-31411/) or current supported vendor build; curl 8.24.0 or a positively attested equivalent patched build. Exact distribution artifacts, signer and hashes are not yet selected. Review install scope/side effects and ask separately before downloading or installing anything. No F03 venv reuse or presumed availability of earlier F03 Python; no cost or Azure.
2. Stage a distinct native Windows GPG adapter if that runtime is selected; existing Git/MSYS adapter is not a drop-in for native GPG. Require explicit runtime mode and exact paired executables, no PATH fallback, exact isolated homedir/socket resolution and scoped cleanup (never shared/default agent), no key retrieval/dirmngr, fail closed on changed scope. Test unknown/mixed adapter, malformed/foreign socket, wrong paths, cleanup refusal, tampering and valid signature. Preserve existing Linux/Git MSYS tests. Native adapter implementation and verification are pending.
3. After separately approved acquisition and provenance verification, pin executable and relevant dependency identities in the new scope, record exact runtime versions/TLS backend and vendor security support, run the full synthetic suite (at least existing 14 tests, zero skips, plus all new adapter tests) offline. Reconfirm ownership, clock and permitted direct HTTPS; no Google requests at this stage.
4. Only after independent review of F1R evidence and separate owner-approved exact F2 command: original bounded metadata-only sequence (key candidate then signed Release then authenticated Packages index; stop on failed trust/scope/freshness/hash/limits); no browser package, browser execution or launch authorization. Existing reference and verification policy remain in force. F2 result itself remains HOLD.

Web-first forest v1 at skogssikt.se remains the product priority; wildlife/moose then nature conservation then traffic/wildlife collisions. Individual NVR collision release separate, module unassigned. The runtime track is a test-readiness gate, not a reason to block unrelated offline forest product work.

## 2026-12-18 – F1R distributionsmanifest staged after #1728

[#1728](https://github.com/dahlinrobert-lgtm/Skog/pull/1728) merged; PR/main UI CI success (run-level). [Separate Windows acquisition/provenance manifest](SKOGSSIKT_WINDOWS_VERIFIER_ACQUISITION_20261218.md) identifies standalone GnuPG 2.5.25, CPython 3.14.11 embeddable amd64 and curl 8.24.0_2 x64 candidates with bounded payload/signature references, publisher-hash evidence for Python/curl, independently unverified GnuPG SHA256 observation and explicit bootstrap/signature/runtime holds. No executable or archive fetched, none approved, native adapter/CA policy pending. F1R-A must select a positively attested independent current verifier and signer anchors before exact acquisition approval; read-only architecture observation invited. F2/actual browser remain 0/3 and 0/8 HOLD.

### 2026-12-23 – SAT-LASER-14F runner census #2, repeated HOLD and alternate runtime gate

Work-ID SAT-LASER-14F. Owner completed the existing manual read-only [browser runner inventory #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51436586216), workflow_dispatch on main `b2bff30d8b84048bd065c01a034692d15f778d63`, attempt 1, job 158942889530, completed success, all three steps success and 5/5 synthetic inventory tests. Re-read raw job logs of #2 and [#1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50324351978), job 155235204727. Parsed complete JSON object from each log (not the echoed Python source); all 16 top-level fields recursively identical, including every observed byte size/hash, mode and missing metadata state. Workflow source blob `69053a9d1ee8767211eb467bb85d7a541d69031e` identical to #1's main revision. #2173 merged and all three existing PR workflows succeeded (51434375725, 51434375588, 51434375640).

| Observation | Both runs |
|---|---|
| Runner image | ubuntu24 20261129.29.1, x86_64, nonroot, kernel 7.0.0-1020-azure |
| Chrome package | google-chrome-stable 158.0.8127.88-1 amd64, reported binary owned by package |
| Chrome executable | 309624136 bytes, same SHA256 4d7a44aee38b1a1aa1f8d52b13b76208c6230098dc9a29b47a65d3f3a9c42998 |
| Browser, launcher, sandbox and observed keyring | root owned but 0777 / group-or-world writable; all previously observed fingerprints unchanged |
| APT evidence | exact local origin candidate false; three Release/InRelease paths missing; keyring observation is not trusted reference |
| Namespace | unavailable_hold (reason unknown; no actual browser egress test) |
| Python distribution metadata | interpreter 3.12.3, Playwright null; not evidence about Node Playwright or every environment |
| Decision | HOLD, all six authority/verification flags false, 0 browser cases |

The second success certifies completion of the inventory only. Repeated fingerprints are identity observations, not authenticity, security currency, or race-free custody. No assertion of compromise; no claim about current upstream patch status. Reject the preinstalled browser route as observed. Do not chmod, disable sandbox, elevate, use uncontained fallback or repeat identical inventory automatically. Only reconsider if material image/provenance/isolation evidence changes. No third dispatch proposed on unchanged image.

Local `node tests/fixtures/sentinel-laser-pm035-joint-review.cjs --self-test` PASS; `node tests/fixtures/sentinel-laser-shared-review-browser.cjs --check` exit 2, Playwright present/default browser absent. Exact existing joint plan/HTML/runners remain unchanged. Current source/data/status and project instructions, PM035 selected font and newer design-system checkpoint, existing F1R browser/runbook/isolations and SEC-B2.3 security notes read. AI-review open prefix search zero, incoming prior draft/README; no new mandate. PM035 25-case plan remains bound to older map fixture, not the new component specimen; 3 satellite profile units, PM035 0/25 and F1R 0/8 actual cases separately held, no aggregation or release. Source Sans 3 choice does not authorize distribution.

Next alternative (recommendation for planning only): shared disposable Linux image/VM with a separately verified Node-compatible browser runtime; reuse existing F1R runtime review plan and its independent provenance and containment gates, not the rejected installed Chrome or an unverified mutable image tag. SEC-B3 runtime/package/container provenance is relevant joint dependency. Existing Python image candidate is not a verified Node runtime: exact platform/image digest, trusted distribution/signature or authenticated package chain, browser and Node/Playwright dependency closure, supported versions and independently reviewed custody must be established before choosing exact package. No artifact URL/digest or installed identity fabricated. Stage 1 is documentary review of candidates and available isolation/deadline/cleanup mechanisms, with cost bounds and no software acquisition. Stage 2 separate owner approval for exact metadata-only inventory/verification if needed; no implicit approval to pull images/install/download binary. Stage 3 separately approved synthetic isolation/sandbox/deadline rehearsal before browser execution: no shared credentials/host mounts, no automatic fallback/retry, independently observed OS no-egress, non-root sandbox and confirmed process-tree cleanup. Stage 4 exact one-shot browser approval on same verified package, separate contexts/reports for existing 3 satellite profiles and 25 PM035 cases; separate human visual/native zoom/screen-reader review and separately scoped new PM035 component cases. F1R's own 8 cases and Google metadata/signature holds unchanged. Do not add a new launcher/workflow until architecture and owner scope reviewed. Prefer avoiding extra paid infrastructure; cost and environment choice unknown. No cloud resource creation, owner PC run, provider connection, credential, raster, package, installation or deployment. Geographic pilot prep may proceed offline independently; actual catalog/rights/FTPS Windows provenance and isolation, acquisition, private archive and independent validation gates remain.

Publication preflight 24 observed open PR direct state/head/update and paginated file paths; REVIEW exit 2, no active holds/base overlaps, nine older handover-only overlap reviews (#1255/#1229/#1223/#1186/#1168/#1157/#1072/#839/#595). Unique append preserves existing documents, older PRs untouched; not proof of no future conflict. Documentation-only changes; no new broad test execution claimed, no workflow or production edits; owner review and green applicable checks before merge.

Renewed before publication after #2177 merged at `389cbab8c1dc7b510b223a209bf2cfa58674e39d`: compare from inventory revision shows only additive AI_HANDOVER and security CI review. Both runbooks unchanged, all previous handover retained, exact runner/fixture dependencies unaffected. SEC-B3 provenance now explicitly next security gate; coordinate runtime requirements without broadening its existing four-workflow scope or changing any workflow. 24 observed open PR heads/update times unchanged, previous direct/paginated census retained; renewed REVIEW exit 2, no active holds. Unique append after #2177 preserved, no auto-merge.

Renewed after #2142 and #2178 merged at `332598fea65ad0e659713c60ff97c96d2c06a2c2`: #2178 PR UI/source workflows 51437552652 and 51437552575 succeeded. Compare from #2177 shows only AI message batch and PM035 private font preflight/docs/backlog plus additive handover. All prior handover lines retained in order; both runbooks and exact joint browser dependencies unaffected. Re-read font status: private exact TTF/OFL check 63/63 cmap codepoints, no distribution/rendering, separate component/font matrix still prospective. 23 observed open PR heads/update times match previous direct/paginated evidence excluding merged #2142, no active holds; renewed REVIEW exit 2, nine older handover-only overlap reviews retained. Append preserves all latest changes. No actual browser run or new runtime acquisition.
