# Gemensam acceptansförberedelse – PM-021 / PM-028 / PM-035

Work-ID: PM-021-C-D-JOINT-ACCEPTANCE-001. Bas `0d2cb0fb0d57ec057b8eeecdb160d91345b41cb3`, 2026-12-25. Ägarens fortsättning från mobil; **förberedelse, inte exekveringsmandat**. Ingen status-/prioritetsändring i backloggen. Browser/release HOLD.

## Verifierat ingångsläge

#2264 mergad på basen ovan. PR/main UI [51781438245](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51781438245) / [51782021634](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51782021634), job 160081601211 / 160083425533: råloggar huvudsvit 255/255 och SQLite kundvy 31/31 (nya fall 26–31 PASS), fail 0 båda. Source probe 51781438234 / 51782021633 success. CI är funktionell regression, inte faktisk browseracceptans. Backloggens PM-021-B/C/D partial, PM-028-B/C/D unknown och PM-035-A/B/C planned behålls; inget nytt delmåls-ID i backlogg.

## Exakta separata testobjekt

Alla filer sökvägsrelativa till `skogskoll/tests/fixtures/` på ovan bas. GitHub-blob samt UTF-8 bytes + SHA-256 kontrollerade via hämtad fil. Pinna ny revision före faktiskt test; driftsätt inte filerna.

| Testobjekt | Byte | SHA-256 |
|---|---:|---|
| `pm021-customer-view-preview.html` | 20878 | `d8f4c60aa5af948e59082330b0710148e5d318d47693d7e0f00862629ae11e9b` |
| `pm028-feed-mobile-preview.html` | 10769 | `8d7eec2a96c9ddb4cdcfcfe322be72b17e5edf45749f6a9cf3d2a61e618b4552` |
| `pm028-feed-acceptance.cjs` | 13428 | `6507acabfc41fe902f0809518e2699aa25069b871d4b93809ba83a4a85840251` |
| `pm035-entry-acceptance.cjs` | 10152 | `06dec00dde69363b6ffd63f62b9a248a05bfd9efc82bd77f46dd603c49a96dcc` |
| `pm035-portal-pilot-qualification.cjs` | 5334 | `cc8edc5b44b62ee3e57ab9259f56ba9724095823af320129506cef59508c86ac` |
| `pm035-entry-acceptance-assets.json` | 4190 | `2d1c98521ad94fbfc16514a3808a86dca3af02ac8d3358156c79ce599fa6faa5` |

PM035 manifestets 18/18 assets matchade alla deklarerade Git-blobbar, längder och SHA-256. PM035:s fulla assetlista är fortsatt manifestet, inte denna tabell. PM021 handlar om dataset från SQLite-fixture och selection-coordinator; PM028 test av den separata frånkopplade flödesvyns datumhanterare; PM035 separat syntetisk portal och app-/webbmodell. Ingen delning av state eller event-ID mellan dessa tre artefakter förutsätts. PM021 selected day är UTC upptäcktsdag, PM028 datumkontroller har egen lokal initiering och UTC civil day stepping. Samma begrepp är inte bevis för samma produktionskomponent. Inget PM035 originalfoto/font, faktisk karttjänst eller private/kunddata ingår.

## PM021 kompletterande föreslagna acceptansfall (C01–C10)

Alla startar NOT_RUN. C01–C04 ägarens mobila minimum; C05–C10 kräver avgränsad separat miljö/medgivande. Vid filvisare som visar kod eller blockerar JS: BLOCKED, inte UI FAIL. Ingen installation, uppladdning eller policyändring för att kringgå filöppning.

| ID | Föreslagen miljö | Handling | Förväntad observation | Status |
|---|---|---|---|---|
| C01 | Mobil | Öppna exakt nedladdad fil, helst offline; inga andra flikar interageras med. | Tre paneler, område A och 2026-01-02; två händelser och ingen vald detalj; syntetisk etikett. | NOT_RUN |
| C02 | Mobil | Välj markör 2, flödeskortsval 1, historikkort 2 i följd. | Samma markerade event i alla tre efter varje val, detaljens test-ID följer event; schematisk karta. | NOT_RUN |
| C03 | Mobil | Byt dag till 2026-01-01. Välj sedan 2026-01-03 och område B, välj enda händelsen. | Först är alla tomma och detaljen rensad; B har en händelse, detaljen visar B; ingen gammal markering. | NOT_RUN |
| C04 | Mobil | I B simulera otillgängliga data, sedan återställ. | Okänt, inga paneldata eller detalj; återställ ger en händelse men ingen vald detalj. Ej falsk noll. | NOT_RUN |
| C05 | Isolerad browser | 360 och 390 CSS-px, normal zoom; utför C01–C04 i båda profilerna. | Ingen överlappning, klippning, oavsiktlig horisontell sidskroll; kontroller/markörer nåbara, markering tydlig. | NOT_RUN |
| C06 | Isolerad browser | Faktisk 200% browserzoom, logga CSS-viewport före/efter. Upprepa val, scope, otillgänglig/återställ. | Innehåll och funktion finns kvar utan klippning; root textstress är inte browserzoom. | NOT_RUN |
| C07 | Isolerad browser / tillåten ägardator | Tangentbord Tab/Shift+Tab, Enter/Space på knappar och native select; följ fokus efter rerender. | Synlig fokus, begriplig ordning, ingen fälla eller förlust som omöjliggör nästa steg; samma event. | NOT_RUN |
| C08 | Redan tillgänglig godkänd skärmläsare | Läs etiketter, markerade knappar, status och detalj efter scope/val. | Begripliga namn, korrekt vald/avvald, ändring kan uppfattas; rapportera exakt kombination. | NOT_RUN |
| C09 | Isolerad browser | Mät faktiska färgpar, markerad/omarkerad och fokus, zoom/visuell läsbarhet. | Text- och fokuskontrast bedömd, ej automatisk certifiering; gradient/okänt lämnas REVIEW. | NOT_RUN |
| C10 | Isolerad browser | Verifierat OS no-egress + dokumentrequestlogg, under separat godkännande. | Inga externa requests/oväntade navigeringar, extra page eller pageerror; CSP-block räknas avvikelse. | NOT_RUN |

## Samordnad körordning och bevarande av befintliga kontrakt

| Spår | Oförändrade fall / objekt | Nu | Nästa steg |
|---|---|---|---|
| PM028 ägarprov | M01–M04 i [feed review](PM028_FEED_UX_REVIEW_2026-12-25.md) | 0/4 | Om ägaren separat väljer att öppna lokal fil, prova skottdag, årsskifte, tomt datum och okänd status |
| PM021 ägarprov | C01–C04 ovan | 0/4 | Samma ägarenhet om möjligt, separat fil och observationsprotokoll |
| PM035 portal | 7 portalprofiler i befintlig kvalificeringsplan: mobile-320, mobile-390, desktop-1024, desktop-1440, text-stress-390, edge-640, edge-641 | 0/7 | Första tekniska portalpilot endast efter åtta kvalificeringskvitton, oberoende granskning och nytt exakt beslut |
| PM028 teknisk mätning | 11 collectorfall under `pm028-feed-acceptance.cjs`; ursprungliga R01/R02/A01–A03/N01 förblir separata | 0/11 faktiskt körda | Nytt beslut på kvalificerad host, inga påståenden om touch/zoom/kontrast/AT från mock |
| PM021 teknisk/human acceptans | C05–C10, ingen ny collector eller launcher | 0/6 | Samordna metod och host; automatisera först separat godkänd diagnos, resterande faktisk human observation |
| PM035 layout | 14 befintliga app/web-layoutfall (6 app, 8 webb) | 0/14 | Efter portalkvalificering och separat beslut |
| PM035 journey/parity | 12 befintliga app-journey/web-journey/cross-parityfall, 16 kontexter | 0/12 | Efter layout, befintlig 18-assetmodell och separat beslut |

PM028 10 ursprungliga acceptansfall (M01–M04, R01–R02, A01–A03, N01) är alla NOT_RUN; 11 collectorfall är mätningar, inte ersättande godkännande. PM035 exakt 33 rader = 7+14+12, alla verkliga browserfall NOT_RUN; 33/33 förberedda collectorfall. F1R:s egna 8 fall fortsatt separat 0/8, inte inräknade här; äldre PM035 25-case kartfixture och satellitens tre profiler separata. Inga summerade procenttal eller dubbelräknade acceptansfall.

**Enhetsmatris:** mobil lämpar sig för C01–C04/M01–M04, visuell läsbarhet och ägarbeslut; jobbdator kan granska repo och rapporter, men endast använda lokala testfiler om arbetsgivarens regelverk och ägarens uttryckliga val tillåter det (ingen installation/privat data/credential). Ägarens hemdator är inte ett krav för planering. PM035 ESM kan blockeras file://; inte en publik portal. Ägarvald isolerad GitHub-miljö för PM035 är ännu ej kvalificerad; tidigare preinstallerad Chrome-väg avvisad. Se [runtime-/F1R-grind](SKOGSSIKT_OFFLINE_BROWSER_FIXTURE_2026-12-18.md) och [PM035 grafisk riktning](PM_035_VISUAL_DIRECTION_20261223.md).

## Gemensamma stopp- och evidensregler

- Före verklig aktivitet: separat beslut för exakt artefakt/revision, host, operation, tids-/kostnadstak, rapportcustody; kontrollera aktuell main, pin och relevanta säkerhets-/rättighetsgrindar. Ingen implicit överföring av det tidigare 34-testers offline-metadata-mandatet till browser. PM035:s åtta kvalificeringskvitton för runtime, dependency lock, disposable host, sandbox/OS egress, deadline/cleanup, route ownership, report custody och separat ägarbeslut är MISSING/ej kvalificerade. Dess föreslagna 1 körning, 900 s, 7 contexts och max 65536 rapportbytes gäller bara sjufallspilot och är inte ett mandat eller budget för gemensam körning.
- Ingen runtimehämtning/installation/fallback, live URL, provider eller backend, ingen produktion, auth, foto/font, publicering, workflowdispatch eller ny extra kostnad. OS-no-egress och route-interception oberoende, browserns interna trafik skiljs från dokumentrequests. Stoppa på pin-drift, otillåten request (även blockerad), oväntad page/navigation, fel eller timeout; ingen automatisk omkörning. Vid avbrott redovisa återstående NOT_RUN och aktuell HOLD.
- Separera PASS/FAIL/BLOCKED/NOT_RUN för faktisk observation från CHECK_PASS/CHECK_FAIL/REVIEW/NOT_RUN för collector samt mock/CI. PASS kräver faktiskt genomfört fall på exakt testobjekt; okänt eller saknad evidens aldrig PASS. Rapportera per fall `work_id, fixture_path, revision, sha256, case_id, device_category, browser_version_or_unknown, css_viewport_or_unknown, zoom_or_unknown, observation_kind, result, sanitized_note`. Ingen användarprofil, riktiga event-ID, personuppgift, osanerad requestlogg eller skärmbild med annat innehåll. Ingen automatisk statusändring.
- För privat ägargranskning efter nytt klartecken: hämta de två enskilda HTML-filerna via GitHub-filer på ovan revision, ladda ned innan offline och öppna lokalt. Ingen länk till skarp app/Pages. Om filen inte fungerar i befintlig filvisare, rapportera BLOCKED; alternativa hostval kräver separat beslut.
- Nästa tekniska steg: efter merge, verifiera dokument/CI; föreslå gemensam offline-only mätinsamlarplan för PM021 C05/C07/C09/C10 med samma injicerade blank-page och avgränsade diagnostik som PM028, inga runtime-launchers. Alternativt ägarens separata enkla prov. Faktisk 200% zoom, touch, visuell acceptans, AT, säkerhets- och publiceringsgrindar kvar.

## Verifiering av denna förberedelse

Endast dokumentation. Sex exakta testobjekt lästa och SHA-256 räknade på UTF-8 bytes, 18/18 PM035 manifestposter jämförda mot hämtade filer (blob + längd + hash). Kontrollerat 10 unika C-ID, 10 tidigare M/R/A/N-ID och PM035 7+14+12 från befintlig plan, alla NOT_RUN, inga omklassningar. Inga nya browser-/DOM-/produktkörningar eller nya tester av implementation; CI-resultat avser #2264. 

Preflight REVIEW: 23 observerade öppna PR, nio äldre handover-only overlap, inga aktuella observerade överlapp; census ej auktoritativt komplett. Unikt appendix och ny separat fil, inga tidigare rader ändras. Ingen faktisk konflikt med äldre PR påstås verifierad, de lämnas orörda. Ägargranskning och ny kontroll före merge.
