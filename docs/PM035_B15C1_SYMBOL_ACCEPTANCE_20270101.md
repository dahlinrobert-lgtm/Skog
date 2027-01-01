# PM-035 B15c.1 – acceptansplan för symbolfamiljen

Status: **OFFLINE PLAN / faktisk acceptans HOLD**. Bas: `d178cfad8a8edb8406397a09ce7c05980c3b59f3`. B15b [#2834](https://github.com/dahlinrobert-lgtm/Skog/pull/2834) mergad. Ägarens tidigare godkännande gäller de nio exakta SVG-filerna i isolerad testfixture, inte faktisk browserkörning, extern delning, beta eller produktion.

## Underlag och körning

- [B15b-fixture](../skogskoll/tests/fixtures/pm035-b15b-symbols/index.html) och [B15b-regression](../skogskoll/tests/fixtures/pm035-b15b-symbols/test_fixture.py).
- [B15c.1 source-only-plan](../skogskoll/tests/fixtures/pm035-b15b-symbols/acceptance_plan.py) och [test](../skogskoll/tests/fixtures/pm035-b15b-symbols/test_acceptance_plan.py). Kör enbart lokalt från fixturens katalog: `python -B -m unittest -v test_fixture.py test_acceptance_plan.py`; `python -B acceptance_plan.py` skriver planen som JSON, utan webbläsare eller nätverk.
- SHA-256-pin av nio offentligt klarerade SVG-filer, HTML och tidigare test, plus två befintliga browser-/fontadapterfiler (13 källor). Äldre browser-matris 25 case och font/component-matris 10 enheter kvar oförändrade. B15c.1 ersätter inte dessa och får inte räknas som godkännande av dem.
- 11/11 tidigare testmetoder och 15/15 nya testmetoder passerade lokalt. Mock-klassificerare accepterar bara komplett, unik syntetisk matris; även alla MOCK_PASS ger actual-host/release HOLD. Den är inte en framtida attestationsmotor.

## B15c.2 – faktiskt browserprov, planerat

Fem profiler följer de befintliga profilnamnen. DPR är ett nytt föreslaget explicit mätvärde för **denna** symbolmatris; det ersätter inte textskalning. Testa enbart den statiska B15b-fixturen, inte ordinarie kundresa eller en live-karta.

| Profil | CSS viewport | Textskala | DPR | Förväntad layout |
|---|---:|---:|---:|---|
| mobile-320 | 320 × 640 | 1 | 1 | En kolumn |
| mobile-390 | 390 × 844 | 1 | 2 | En kolumn |
| tablet-768 | 768 × 1024 | 1 | 1 | Två kolumner |
| desktop-1440 | 1440 × 900 | 1 | 1 | Två kolumner |
| text-stress-390 | 390 × 844 | 2 | 2 | En kolumn |

Sex kontroller per profil (30 fall), alla NOT_RUN:

| Kontroll | Godkännandeförslag / mätunderlag |
|---|---|
| Viewport och reflow | Ingen horisontell överströmning över 1 CSS-px; förväntat kolumnantal; vertikal scroll når alla rader utan klippning/överlapp. |
| Bildladdning och storlek | 16 faktiska img-placeringar, naturlig 36×24, CSS 36×24/72×48 enligt fallet, rätt relativ källfil, pixelated; logga faktisk DPR och storlek. |
| Kategori och etikett | Sju händelsemotiven i flöde och legend, två beskrivande trädslag separat; synlig etikett, dekorativ tom alt och kontrollerad uppläsningsordning. |
| Källstatus / geometri | Alla 16 texter synliga och rätt, osäkerhet visas explicit; fristående fiktiv geometri/villkor, ingen tolkning som faktisk gräns. |
| Textskala / kontrast | Verifiera faktiskt applicerad textskala särskilt vid 2×, inte bara DPR; mät renderade textkontraster, inga avklippta etiketter. Dokumentera partiell mätning; full tillgänglighetsbedömning separat. |
| Isoleringsspår | Fullständigt request- och konsolspår, exakt lokal fixture + nio filer enda tillåtna laster. Ingen off-scope URL eller produktionsåtkomst; saknat spår, laddningsfel eller CSP-fel ger inte PASS. |

Utförande kräver separat ägarbeslut för exakt revision, disponibel godkänd testvärd, verifierad browserproveniens, externt genomdriven no-egress och avgränsad lokal transport, processdeadline och resursgräns, godkänt insamlingsunderlag utan verkliga data. B2b.2b.5d actual-host HOLD kvarstår tills löst enligt befintligt mandat. En godkänd källa eller ett självrapporterat flaggvärde är inte faktisk isoleringsattest. Källfixturen har CSP-deklaration men faktisk browserenforcement är inte bevisad. Ingen runtime, server, browser, installation, foto- eller fontdistribution, workflowändring eller testdispatch i denna PR.

## B15c.3 – mänsklig igenkänning och tillgänglighet, planerat separat

Nio motiv × två nominella storlekar (36×24 / 72×48 CSS-px) × fyra presentationer (vit, ljus mark, vattenfärg, gråskala) = 72 **stimulusceller**, inte 72 personer eller genomförda tester. Gråskala en framtida presentationsvariant, aldrig modifiering av klarerad SVG. Separat exakt variant-/testklarering före faktisk visning. Visa först motiv utan förklarande etikett i ett kontrollerat designprov, därefter etikett/källstatus och fråga om misstolkning. Beakta A3/B1, C2/I2, D2 som aktiv brand, E2 som bekräftad förändring, F2/G2 som trädslag (inte händelse), H4 som verklig gräns. Rapportera kategoriförväxling och oläsbarhet separat, inte bara ett genomsnitt; mät, gissa inte. Antal deltagare, samtycke, anonymiserad dokumentation och beslutströskel fastställs av ägaren före test. Faktisk tillgänglighet, Source Sans 3 och rättighets-/särprägelbedömning kvarstår.

## B15d – betaägargate

30 browserfall NOT_RUN; 72 stimulusceller NOT_RUN; noll nya faktiska browserpass och mänskliga observationer. 26 lokala testmetoder är enbart käll-/kontrakts- och mockevidens. Mänskliga svar, faktisk browser-/enhetsacceptans, teknisk/kommersiell rättighetsbedömning och övriga projektgrindar krävs. Även komplett mockutfall är HOLD. Ingen automatisk releaseförmåga, beta/produktionsaktivering eller publicering av privat granskningsmaterial.
