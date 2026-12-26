# PM-035 – källkodsgranskning av sammanhållen kundresa (020)

Bas `f29cd21b3a15fa2a8ae68ca7f6d76fe107f2ee07`; #2439 verifierad merged. Återanvänd samma offlinegenerator, transitive pins och etablerade separat-granskare (PM-035 integrated/browser/component acceptance). Tidigare adapters gäller andra fixture-identiteter; denna källa har egen granskningsroster men ingen ny browseradapter, server eller produktarkitektur.

## Verifierat source-only
- SHA-256 `b2ad138b3383b5fc11b277930a44c6f4b77965bccf2fe66608d6369a8431c8fa` för pm035-integrated-journey.cjs; 54 ärvda lokala blobbar matchar main.
- 167/167 Node PASS (12 nya). Faktisk inbäddad JavaScript körs med mock-DOM; testkedjan Start → Flöde → Utforska → Min bevakning → ofullständig läsning → restore, samma X03. Ingen faktisk browser startad.
- 11 uttryckligen valda textfärgpar per bredd, beräknade från nominella RGB-värden. Min 5,80:1 (footer), max 12,30:1 (header), primärknapp 8,33:1, bevisstatus 7,24:1, kartetikett 11,37:1. Alla över granskningsmålet 4,5:1. Detta är inte uppmätt computed style, pixelkontrast, grafik-/fokuskontrast eller generell tillgänglighetscertifiering.
- Genererad markup: 7 unika marker-knappar vid vardera 320/390. Nominell 86×52 CSS-pixel om kartan visas vid generatorns avsedda bredd och höjd; inom 269-pixel kartfält, inga positiva rektangelöverlapp. Inte uppmätt verklig träffyta, textpassning eller responsiv skala.
- **Fynd Q01:** vald kartmarkör har visuell selection men ingen aria-pressed på marker-knappen. Kandidatens listkort har attribut endast när markerat. Rekommendation: separat avgränsad semantikkandidat för konsekvent valt/ej valt på marker/listknappar och verifierad fokusförflyttning inklusive clear/partial/restore. Inte en uppmätt AT-brist; kräver kontroll i browser/AT. Ändra inte originalgrafiken eller datakontraktet.

## 24 planerade nya browserfall (0 körda)
Tre profiler: 320×640, 390×844, 390×844 med 2× textstress; åtta fall per profil. Exakta fall och NOT_RUN från source-only CLI. Granska header och hierarki, flöde/evidens, kartträffytor, watch-roundtrip, partial/restore, keyboard/focus, färg/typografi, mänsklig förstaintrycksgranskning. Textstress är en föreslagen testprofil, ingen implementerad zoom eller uppmätt layout. Detta är en ny separat plan; befintlig privat beta 0/45 actual browser cases, 0/8 real gates oförändrade. Om en ny körning godkänns ska faktisk miljö, exakta bytes, no-egress, deadline, custody och ägarmandat kvalificeras innan test.

## Kvalitativ studie – föreslagen, inte genomförd
Mål: en naturnära kunskaps- och upptäckartjänst med hög teknisk trovärdighet. Designarbetet ska inte efterlikna konkurrenters visuella uttryck. Förslag: 5–7 representativa deltagare (skogsägare och naturintresserade, olika vana; urval och rekrytering separat godkännande). Visa samma fiktiva startvy först, utan slogan-instruktion eller förväntade svar från moderatorn utöver det som faktiskt visas i gränssnittet; växla mellan deltagare ordningen på efterföljande uppgifter där den inte är beroende av ett tidigare steg.

1. Vad tror du tjänsten gör? Vilka tre ord beskriver första intrycket?
2. Hitta en satellitobservation. Vad är känt? Vad är inte känt?
3. Öppna samma objekt på kartan och lägg till det i provbevakning. Vad förväntar du dig händer?
4. Visa en simulerad ofullständig läsning. Betyder det att inga förändringar har skett? Vad hände med det sparade objektet?
5. Jämför kartans ljusa, mörka och mono-lägen. Vilka motiv förstår du utan hjälp?
6. Vilket grafiskt element minns du? Känns det mer som en kunskapstjänst, ett spel, ett myndighetsverktyg eller något annat? Varför?

Efter öppna svar, frivilliga 1–5 skattningar för naturnärhet, nyfikenhet, lugn, tydlighet och trovärdighet med ankare 1 låg / 5 hög, och motivering. Notera uppgiftsutfall, tvekan, fel och hjälpnivå; rapportera anonymiserade aggregat och kvalitativa teman, inte personuppgifter eller inspelningar. Urvalet ger kvalitativ vägledning, inte representativa procenttal. Kritisk missuppfattning av anmälan/observation som bevis, ofullständighet som noll förändringar, eller provbevakning som skickat larm ska föranleda iteration före acceptans. Bild/säsong B endast i separat verifierat komplett tomt läge; utanför denna kandidat. Granskningen är inte gjord; inga deltagare rekryterade, ingen data insamlad.

## Reproduktion
```sh
node --test skogskoll/tests/fixtures/pm035-*.test.cjs
node skogskoll/tests/fixtures/pm035-journey-quality-review.cjs --preflight
```
CLI är source-only och avvisar andra argument. Inga browser-, privata resurser, provider-, workflow- eller driftåtgärder. Ingen ändring av källstatus, dataöversikt, tidigare grafik eller produktkod. Nästa: Q01 separat reversibel kandidat + ny kvalificerad browsergranskning, därefter användarstudie och ägarens designbeslut.

Preflight 2026-12-26T18:21:06Z: 23 observerade öppna PR, komplett paginerad observation, nio äldre handover-only REVIEW, inga aktiva HOLD. Unik append, ägargranskning, ingen auto-merge.
