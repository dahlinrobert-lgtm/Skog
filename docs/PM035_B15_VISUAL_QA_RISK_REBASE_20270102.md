# PM-035 – riskbaserad omplanering av grafiktest och paus av lokal VM (2027-01-02)

Bas `3db5ff6ca2cd274c846d37f6d9162275aaaa7be7`; [#2848](https://github.com/dahlinrobert-lgtm/Skog/pull/2848) verifierad mergad. Ägaren ifrågasatte behovet av omfattande test av privat hemdator för grafikuppdraget och godkände att fortsätta enligt rekommendationen att pausa detta spår och ompröva testordningen. **LOCAL_VM_PAUSED / SOURCE_REGRESSION_PASS / ACTUAL_ACCEPTANCE_HOLD.** Ingen WHP-aktivering, installation, nedladdning av runtime, hostprobe, molnresurs eller tillkommande utlägg. D4.1 8/8 ägarrapporterat, D5.1 DISABLED och dokumentationen bevaras; inget omtest eller ändrad faktisk status. Återuppta endast vid separat ägarbeslut för definierat behov. Detta är inte godkännande av ändrad säkerhetsgrind, testexekvering i browser, studie, release eller extern AI-överföring.

## 1. Korrigera arbetsordningen, inte evidensen

B15b är nio ägargodkända, offentliga SVG-kandidater i isolerad statisk syntetisk fixture. [D1](PM035_B15C2D_STATIC_BROWSER_DESIGN_20270101.md) dokumenterar exakt HTML + nio SVG (10 filer, 160083 bytes; 16 placeringar; inte runtime/scratch), systemfont, fiktiva statusar och ingen live-geodata, privat profil, extern font eller verklig kund. [B15c.1](PM035_B15C1_SYMBOL_ACCEPTANCE_20270101.md) planerar 30 faktiska fall, varav inga körda. Den riskbilden är inte densamma som anskaffning av browser, verklig kundsession, produktionsdata, identitet eller personlig data. Äldre [hostreview](PM_035_GITHUB_HOST_CAPABILITY_REVIEW_B2B2B5D_20261230.md) gäller den omfattande tidigare acquisition-/isoleringsdesignen; HOLD är brist på tillräcklig evidens, inte bevis att GitHub generellt är oanvändbart för QA.

Huvud-AI:s tidigare rekommendation om privat VM blandade samman visuell förbättring/utformningsfeedback med oberoende runtime-/releaseattest. Den lokala VM-spåret pausas; samtliga historiska ställningstaganden, R01–R09/N01–N03, B2b.2/B2b.3/B3/C/D/E och faktiskt B15c.2-HOLD bevaras. Gör ingen saknad attest till PASS och flytta inga mock-/reviewresultat till faktiska browserfall. En ny riskdifferentierad faktisk acceptansväg måste uttryckligen beslutas av ägaren med motivering, risker, bevis och releasevillkor innan den får användas; ingen genväg via vanlig browser, CI, Cloud Shell eller annan miljö under befintlig HOLD.

## 2. Risk- och bevisnivåer (förslag)

| Nivå | Material och mål | Kontroll och gräns |
|---|---|---|
| Q0 – källregression | Exakta offentliga SVG/HTML, syntetiska testplaner; kontrollera bytes, struktur, kategori, text, storlek och modeller | Befintlig stdlib-test på 19 verifierade källor. Ingen browser/runtimeanskaffning, konto eller extern data. PASS gäller testmetoder, ej rendering. |
| Q1 – begränsad visuell förhandsgranskning (ännu inte godkänd) | Endast exakt 10 offentliga renderingsfiler; bedöma läsbarhet, motiv, hierarki, responsivitet | Föreslagen separat visuell UX-feedback, ej B15c.2-certifiering, ingen live-data eller produktionssida. Ingen ny runtimeanskaffning, privat browserprofil, credentials, geodata, extern font, auth, deploy, verklig nätverksdestination eller automatisk extern delning. Exakt godkänd renderingsmetod och miljö, provenance, minsta behörighet, avgränsad terminering, outputs och kostnad måste beslutas före faktisk rendering. Om det inte kan styrkas kvarstår NOT_RUN, inget antaget PASS. |
| Q2 – formell faktisk browser-/releaseacceptans | 30 B15c.2-fall, äldre 25+10 separata | Befintliga 12 faktiska grindar HOLD. En eventuell ny proportionerad modell kräver explicit separat omprövning per kontrollmål, inte ett Q1-godkännande. Full tillgänglighet, font, rättigheter, korrekthet och faktisk browser/device-acceptans kvar. |
| Q3 – kundresa, auth, data, AI-åtkomst | verklig kund/session, käll- och kommersiella rättigheter, geodata/PII, produktionsresurser | Egna SEC/F03/P0/PM-036 m.fl. oförändrade, ingen lättnad från grafikspåret. Ingen sådan workload i Q0/Q1. |

Q1 kan generera riktiga designobservationer om den senare godkänns, men de märks `VISUAL_FEEDBACK_ONLY`, källa/revision, metod/profil och vad som inte bedömts. De får inte märkas `B15c.2 PASS`, `HOST_PASS`, `NO_EGRESS_PASS` eller användas som enda underlag för release. Inga skärmbilder skapade här. B15c.4-M Mistral 004 kräver fortsatt kvalificerade faktiska captures och separat exakt klarering; om en tidigare rådgivande kritik önskas krävs separat mandat/underlag och får inte omdöpas till 004. Ingen överföring nu.

## 3. Praktisk regression och återanvändning av befintligt CI

Läste [.github/workflows/skogskoll-customer-ui-tests.yml](../.github/workflows/skogskoll-customer-ui-tests.yml) blob 64884c0b40cf1ff0a2b74ce1e63ac8dd44afae70 på main. Den befintliga PR/push-triggern omfattar `skogskoll/tests/**`, använder read-only contents, sparse checkout med revision/coverage-verifiering och checkout utan persist-credentials, Node 22 för kundtester och Python för syntetiska modeller. Den kör `offline_browser.py --boundary-only` och syntetiska metadata-/provenienstester; **inte** en faktisk browser med den flaggan. Ingen explicit B15b 50-testentrypoint i aktuell YAML. Ingen ny Actions dispatch, ändrad workflow eller runnerinställning här. [skogssikt-browser-runner-inventory.yml](../.github/workflows/skogssikt-browser-runner-inventory.yml) är separat explicit inventory, inte browserapproval; behåll oförändrad och kör inte om för denna uppgift. De två äldre browseradaptrarna riktar sig mot andra fixtures och förväntar redan godkänd blank page; ingen launcher eller B15b-mätadapter.

Praktiskt utfört: hämtade 19 exakta offentliga källfiler från denna main (17 i B15b-katalogen inkl assets + två äldre pinnade adapters), verifierade 19/19 Git blob SHA-1 mot hämtade UTF-8 bytes i avgränsad lokal agent-scratch. Körde redan befintliga, granskade stdlib-tester i kopierad fixture utan browserstart, programanskaffning eller ny data:

```text
python -B -m unittest -v test_fixture.py test_acceptance_plan.py test_recognition_plan.py test_recognition_plan_r.py
50 tests; OK (11 + 15 + 14 + 10)
```

Resultat 50/50 PASS mot aktuell main; inkluderar ändrade/saknade pinnar, strukturella SVG-mutationer, felkategori/källa/size/status, extern referens, saknad/dubbel/okänd assignment, neutral ordning/critical confusion samt fortsatt explicit mock-HOLD. 0 verkliga browserfall, 0 verkliga observationer, inga faktiska security-/runtimebevis. Ingen produktionskod eller grafik ändrad. Scratch endast temporär för befintligt test.

**Nästa konkret föreslagen PR (Q0-CI):** efter separat ägarbeslut, lägg till exakt ett stdlib-regressionssteg i befintliga `customer-ui-tests`-jobbet, med `working-directory: skogskoll/tests/fixtures/pm035-b15b-symbols` och samma fyra testmoduler som ovan, utan nya jobb, runners, actions, dependencies, install, nätverksanrop från teststeg, secrets eller ändrad trigger. Redovisa lokal regression, YAML/diff/revision-verifiering samt ordinarie PR-check om utlöst; ingen manuell dispatch. Ordinarie CI kan ha resurs-/kostnadsutfall, ingen garanti om faktisk billing; ingen ny betald resurs eller tillkommande utlägg utan separat beslut. Inte en ändring av säkerhetsgrind eller en browser-PR. Om workflowändring inte önskas, behåll dokumenterat lokalt Q0-PASS och prioritera Q1-designplan/protokoll.

## 4. Reviderad kritisk väg

| Ordning | Steg | Status och exit |
|---|---|---|
| 1 | D4/D5 lokal VM | PAUSED; bevara WHP DISABLED/HOLD; inget mer ägararbete eller PC-test. |
| 2 | Q0 source regression | 19/19 blobmatch, 50/50 PASS nytt på aktuell main. Q0-CI separat ett steg efter ägarbeslut. |
| 3 | Q1 visuell QA-förberedelse | Förbered exakt artifact/metod och profiler; föreslagen UX-scope separat godkännande före render, ingen releaseordning ändrad. |
| 4 | B15c.3b mänsklig igenkänning | [Protokoll](PM035_B15C3B_RECOGNITION_PROTOCOL_20270101.md) kandidat; föreslå konkret neutral studie och avgränsade material, beslut om samtycke, custody, roller/rekrytering före användare. 0 deltagare. |
| 5 | B15c.2 faktisk acceptans | Befintliga 30 NOT_RUN, äldre 0/45/HOLD. Besluta faktiskt kontroll-/evidensscope innan körning; inget kringgående. |
| 6 | B15c.4-M Mistral 004 | Kvalificerade faktiska mobil-/desktop-captures + separat exakt klarering. |
| 7 | B15d/B16 | Samlad ägarbeslut med visuell/teknisk acceptans, rättigheter, font, accessibility och befintliga beta-/securitygrindar. Ingen automatisk release. |

Ägarens nästa val: godkänn Q0-CI (rekommenderat: ett befintligt jobbsteg, ingen ny runtime) eller prioritera Q1 dokumentär scope/UX och B15c.3b utan faktisk presentation. Riskomprövning är ett förslag och syftar till mindre dubbelarbete, inte mindre evidens för formell acceptans. Alla 12 actual HOLD, 0/30 och äldre 0/45; PM-036 activation, beta/produktion och intake #2825 oförändrade. Inga nya kostnader initierade; faktisk billing ej mätt. Endast ny doc och design-handover.
