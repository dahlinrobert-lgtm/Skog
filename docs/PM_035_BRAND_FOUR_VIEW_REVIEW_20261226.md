# PM-035 – Fyrvygranskning mot varumärkesupplevelsen

Work-ID PM-035-BRAND-REVIEW-002 · 2026-12-26. Statisk granskning och befintlig syntetisk regression. Inte visuell, browser-, användar- eller releaseacceptans.

## 1. Bas och återanvändning

#2376 verified merged on `fe9841e44449378eaf6a17b86ed64eb4850c35a3`; main customer-ui-tests/build success, report-build-status/deploy queued vid kontroll. [Varumärkesupplevelsen](PM_035_BRAND_EXPERIENCE_20261226.md) är styrande för denna granskning. [Grafisk riktning](PM_035_VISUAL_DIRECTION_20261223.md), [gemensam acceptansplan](PM021_PM028_PM035_JOINT_ACCEPTANCE_2026-12-25.md) och designagentens regler kvar. Inga nya målgrupper eller releasegrindar.

Två redan existerande, separata testdomäner granskas. De får inte förväxlas med samma app eller behandlas som faktiskt publicerad produkt.

| Underlag (relativt repo) | Git-blob | Roll |
| --- | --- | --- |
| [Integrerat fyrvyprov](../skogskoll/tests/fixtures/pm035-integrated-layout.html) | 43a16ff3852dc8f6fa7580952da277f6d2202279 | A: självständig design-/kart-/fotoplaceholderfixture, syntetiska exempelområden, ingen auth. |
| [Layoutöverlägg](../skogskoll/tests/fixtures/pm035-integrated-layout.css) | d41d250315d7b15c2063b067e77ee06f7b984d78 | A: responsiva deklarationer, ej uppmätt rendering. |
| [Status-app](../skogskoll/tests/browser/customer-journey/pm035-status-app-candidate.html) | 1e8962da1d6158f576639727b31be6826a44271d | B: modell-/kundresefixture med påhittade testkonton och styrd bevakningsstatus. |
| [Status-webb](../skogskoll/tests/browser/customer-journey/pm035-status-web-candidate.html) | cd59a83bf818c9e20e066db6448bb4fc4656a869 | B: samma status-UI med webbskal, inte separat funktionell modell. |
| [Status-UI](../skogskoll/tests/browser/customer-journey/pm035-status-ui.mjs) | b9e1cba31b412f1bd7007a4f02c3345fb87371bc | B: befintliga labels, datumval, status, detalj och interaktioner. |
| [Designsystem](../skogskoll/tests/fixtures/pm035-design-system.css) / [pixelträd](../skogskoll/tests/fixtures/pm035-pixel-tree-reference.svg) | 6b90b63bdbbbec1230b61fde9b79074a92c3c560 / 613fe5d504734cd0a0ae279f997ecf27863a817e | Befintlig form/36 tokens. Ingen ny font, bild, ikon eller token. |

## 2. Granskning av fyra huvuddestinationer

Fynd baseras på HTML/CSS/JS och syntetisk DOM, inte på faktiska visade pixlar. Testlägesetiketter, testkonto, fiktiva koordinater, simulerad rättighetsåterkallelse och andra provkontroller är avsiktliga i testobjekten; de är inte ett bedömt fel i en liveprodukt och får inte tas bort för att ett test ska kännas mer verkligt.

| Vy | Observerade styrkor | Gap / föreslagen förbättring |
| --- | --- | --- |
| Start | A: “Skogen i förändring”, kort intro, reserverat naturfotokort med separat figcaption och två händelser, väg till Flöde. B: fotoreserv endast i overview enligt CSS, dag-/bevakningsval, karta/flöde/historik enligt befintlig state, testkonto före workspace. | A:s lugna intro och tydliga nav har potential som upplevelsemönster för B. B har titel “Min översikt” och primärt uppgiftsinnehåll; pröva samma varma men funktionella titel/intro och kompakt foto/flöde-hierarki **utan att dölja status/val**. Ingen verklig foto- eller above-the-fold-evidens ännu. |
| Flöde | A: tre typer med textetiketter, filter, väg till kartprov, explicit fiktiv historikplaceholder. B: händelse-ID och typ, dagval UTC, status, detalj med label/ID/dag/syntetisk punkt, delad modellparitet. | A saknar faktiskt observationsdatum i korten (ej fabricera). B:s tekniska kort-/detaljtexter saknar exakt källa/observationstid och eventuell senast komplett. Visa dessa först genom kvalificerat befintligt PM025-kontrakt; föreslå neutral copy utan att uppgradera data. |
| Min bevakning | A: tydligt tomläge, väg till Utforska, lägg till/ta bort i prov. B: fastighetskatalog och manuella områden, status active/paused/unknown, bekräftelse, uppdatering och separat avisering. | B:s kontrollsteg är viktiga men dominerar text och yta. Föreslå tydlig informationshierarki: egna områden och status före skapandekontroller, utan att förlora åtgärd, rättighets- eller bekräftelsegrind. Ändra inte DOM-ordning/fokus utan separat prov. |
| Sök / Utforska | A: egen sökfilterväg, text och olika symbol-/linjemönster för lager, detalj och väg till bevakning. B: schematisk karta, instruktion att söka testfastighet under Min bevakning. | B:s navigationsnamn Utforska och sökväg via Min bevakning kan vara svåra att förstå; pröva tydlig väg/etikett till befintlig sökfunktion, ingen ny karttjänst eller duplicerad sökning. B får inte beskrivas som riktig karta. |

## 3. BV01–BV08 – framtida kvalitativ matris

Varje mänskligt fall har faktiskt status **NOT_RUN**. “Finns i källan” är dokumentär observation, “syntetisk regression” är kodbevis, inte en upplevelsebedömning. Använd A och B separat vid framtida kvalificerad granskning, samma exakta revision och tillåten host. Ingen privat data, foto eller faktisk rekrytering här.

| Fall | Kandidat och konkret kontroll | Dokumentär förberedelse / gap | Human status |
| --- | --- | --- | --- |
| BV01 | A Start; senare B overview efter syntetiskt testkonto, separat från test-login | Titel/intro/fotoreserverad yta finns i A; B har annan titel och testmiljö. Verkligt första intryck ej undersökt. | NOT_RUN |
| BV02 | A Start → Flöde/Utforska/Min bevakning; B motsvarande huvudnav | Fyra destinationer, vald aria-current, A:s väg till hela flödet, B:s explicita controls. Synlighet vid mobil/fold okänd. | NOT_RUN |
| BV03 | A Flöde → områdesdetalj; B Flöde → detalj | A:s statusord och fiktiv källtext i detalj, B:s dag/label/type. Exakt käll-/observationsfält saknas, ej produktbevis. | NOT_RUN |
| BV04 | B baseline/partial/empty/paused/unknown; separat framtida PM025 attempt vs complete | B skiljer unavailable och empty, bevarar tyst baslinje och rensar gamla projektioner. B har inte verifierad attempt/last-complete redovisning; PM025 separat kvalificering krävs. | NOT_RUN |
| BV05 | A Start photo-mode reserve/credit/profile → Flöde → Start; B reserve | A:s figcaption och syntetiskt creditläge finns, B ingen faktisk kredit. Ingen verklig produktbild eller rättighetsgodkänd publicering. | NOT_RUN |
| BV06 | A Utforska → lägg till/ta bort område; B Min bevakning → skapa/pausa/återaktivera/uppdatera | A enkel provkontroll, B uttryckliga status- och bekräftelsegrindar. Faktisk begriplighet och tangentbord kvar. | NOT_RUN |
| BV07 | A säsongs-/ikonprov; B gemensam app/webb-symbol | 22 kvadrater, fyra säsonger i A; B samma symbol som tidigare respektive skal. Text/mönster i A kartlegend; renderad ikon-/statuskontrast ej verifierad. | NOT_RUN |
| BV08 | Fråga efter avslutade uppgifter i A eller B enligt brief | Ingen data om känsla, vilja återkomma, förtroende eller retention. Neutrala frågor kvar. | NOT_RUN |

Inga nya mätetal eller procentuella acceptansgränser. Vid kommande kvalificerat mänskligt prov: återanvänd BV01–BV08-frågor ordagrant från brandbrief; dokumentera observationer, inte påhittad poäng. Bevara ordinarie säkerhets-/accessibility-/rättighetsgrindar och separat miljöbeslut.

## 4. Rekommenderad förbättringsordning inom befintlig PM-035

| Ordning inom denna designgranskning (inte backlog-prioritet) | Nästa kandidat | Bevarande / kontroll |
| --- | --- | --- |
| 1 | Avgränsad offline Start-copy-/hierarkijämförelse, med A:s redan befintliga “Skogen i förändring” och kort introduktion som referens för B. | Ingen ny logga/slogan, foto/font, nav/state, schema, status, rättighetsbeslut eller runtimeåtgärd. Befintlig B förblir referens; separat härledd testkandidat med exakt bytepinnar och oförändrad funktion. |
| 2 | Kompakt presentation av läges-/händelsestatus och Min bevakning; väg från Utforska till befintligt sökflöde. | Bevara explicit status, förhandsvisning/bekräftelse, kontoseparation och felåterställning. Ingen händelse får låta mer säker än underlaget. |
| 3 | Verifierad käll-/datum-/observationsredovisning i kort/detaljer efter PM025:s egen evidens- och rättighetsgrind. | Källdatum, försök, complete och faktisk rights separat; ingen dold härledning eller SLA. |
| 4 | Faktisk foto-/flödesproportion, läsbarhet, första intryck och användarobservation. | Befintliga PM035 foto/font-/hostgrindar; separat ägarbeslut före browser, ny asset eller deltagare. |

Ingen UI-ändring i denna PR; börja efter granskad merge med **en** separat offline Start-hierarkikandidat, inte en total redesign. Om endast rubrik/intro ändras ska status- och rättighets-/syntetiska etiketter vara kvar. Faktiska typografi-, foto-, kontrast-/layout- och känsloeffekter kräver senare evidens.

## 5. Verifiering

- 30 exakta main-filer (inklusive preflight script) hämtade genom GitHub och lokalt Git-blobverifierade. Node 24.24.0.
- `node skogskoll/tests/fixtures/pm035-integrated-layout.test.cjs`: PASS, 36 kanoniska tokens, 22 färgrollsalias, 12/12 mutationer avvisade; tidigare syntetiska map/navigation regression återanvänd oförändrad. 23 deklarerade kontrastpar PASS, ingen renderad WCAG-acceptans. 22 kvadrater/fyra säsonger, nav/val/filter/foto-/oberoende kartlager verifierade i syntetisk DOM. Faktiska browserkörningar 0.
- `node --test skogskoll/tests/pm035-status-journey.test.mjs`: 14/14 befintliga metoder PASS, status/åtkomst/paus/resume, fail-closed, fördröjt svar, app/webb-paritet och syntetisk DOM-handler. Ingen full-suite, produktionsstatus eller användartest claim.
- Dokumentärt: fyra huvudvyer och åtta unika BV-fall; alla human NOT_RUN. Inga nya kodtester, CI-workflows, molnresurser, ny data, källstatus, rättigheter, prioritet eller ny slogan. AI-REVIEW title search 0 öppna issues; två main incoming-filer, separat reviewrepo ej fullt inventerat. Ingen intake-mutation.


Reconciliation: refreshed candidate base `13a078ed768e958d8ed53c90eff04425b002064d` advanced only through disjoint Samråd producer-handoff files; all reviewed PM035 input blobs unchanged by compare. No change to prior local results or human NOT_RUN statuses.


Reconciliation: #2377 verified merged; refreshed main `50ab616f48743b3ae8e74751c4724013bbd57d63`. Compared with `13a078ed768e958d8ed53c90eff04425b002064d`, only separate PM036 and Samråd journal changes including handover append; all PM035 test/fixture inputs unchanged. Original candidate branch retained; #2377 handover preserved in full. Prior 30 exact blobs and local regression results remain applicable to identical inputs; no new browser/user tests.


Reconciliation: #2380 verified merged; refreshed main `9f7a597cc938dd086ab5611ebd52ff4bb3774dc4`. Compared with `50ab616f48743b3ae8e74751c4724013bbd57d63`, only separate PM036 documentation and handover append; all PM035 test/fixture inputs unchanged. Original candidate branches retained; #2380 handover preserved in full. Prior local results apply to identical inputs; no new tests or browser/user activity.
