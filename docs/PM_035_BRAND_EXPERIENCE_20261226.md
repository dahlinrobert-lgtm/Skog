# PM-035 – Varumärkesupplevelse och emotionell designriktning

Work-ID: PM-035-BRAND-EXPERIENCE-001 · 2026-12-26. Ägarbekräftad inriktning, konkretiserad som granskningsunderlag. Inga nya produktionsfiler eller releasebeslut.

## 1. Positionering

**Skogssikt ska vara en naturnära kunskaps- och upptäckartjänst med hög teknisk trovärdighet.**

Robert bekräftade denna riktning och bad fortsätta enligt rekommendationen efter den publika omvärldsgranskningen. Den är en intern produkt- och designprincip, inte en låst extern slogan. Den tidigare föreslagna huvudsloganen ”Se skogen med nya ögon” har fortsatt förslagsstatus.

Mål: upplevelsen ska väcka nyfikenhet och ge användaren närhet till skogen, förståelse för förändring och kontroll över sin egen bevakning. Tekniken gör insikten möjlig utan att dominera hela gränssnittet. Tjänsten ska vara lika trovärdig som praktisk; lugn är inte liktydigt med att tona ned viktig information.

Målgruppen för V1 är fortsatt beslutad privat skogsägare. Ett tilltal som också kan förstås av andra naturintresserade är önskvärt, men innebär ingen utökad målgrupp, ny produktfunktion, prioritet eller behörighet. [Befintlig omvärldsanalys](SKOGSSIKT_SKOGSRADAR_COMPETITIVE_REVIEW_2026-12-26.md) är en daterad referens. Inga konkurrentbilder, texter, gränssnitt, ikoner eller spekulativa konkurrensanspråk återges här. Grafisk självständighet och upplevelsehypotes, inte påstående om juridisk ensamrätt eller uppmätt marknadsunikhet.

## 2. Sex vägledande principer

| Princip | Konkret konsekvens | Undvik |
| --- | --- | --- |
| Naturen först | Verkligt, rättighetsgranskat naturfoto på Start, separat kredit, ingen obligatorisk text över bilden. Kort förändringsflöde synligt i rimlig närhet. | Bilden som enbart dekorativ säljbakgrund; bild som tränger undan huvuduppgiften. |
| Väck nyfikenhet | Geografi, tid och händelse framgår i korten. Tydlig väg från Start till Flöde, Min bevakning och Sök/Utforska. | En komplicerad GIS-panel som första möte, dolda centrala funktioner. |
| Transparens skapar trygghet | Visa begripligt vad som observerats, källa, relevant datum, status och osäkerhet. Länk till fördjupning först när tillåten information finns. | Likställa senaste försök med senast komplett, datum som inte är belagda, falska nollresultat, falsk precision. |
| Följ skogens rytm | Bevara den fastställda pixelträdformen; säsongsvariation i färg och rättighetsgranskad fotoredaktion kan ge igenkänning och variation. Historik följer faktiska observationer. | Säsongstema som ändrar en statusfärgs betydelse; konstgjorda nyheter eller engagemangskrav. |
| Mänskligt och tillgängligt | Korta begripliga ord, tydliga kontroller, rimlig textstorlek, synlig fokus, stöd för zoom, tangentbord och skärmläsare. | Jargong utan förklaring, överdrivet säljtryck, ornamentell text som inte hjälper användaren. |
| Oberoende och sakligt | Händelser förmedlas neutralt, fakta, indikation och osäkerhet hålls isär. Kritisk information är tydlig. | Moraliserande eller värderande status, panikord, färg som ensam bärare av betydelse, myndighetsliknande avsändare. |

## 3. Befintliga identitetsankare

Återanvänd [PM-035 grafisk riktning](PM_035_VISUAL_DIRECTION_20261223.md), [designsystemkandidat](../skogskoll/tests/fixtures/pm035-design-system.css) och [pixelträdets master](../skogskoll/tests/fixtures/pm035-pixel-tree-reference.svg).

- Mjuk nordisk riktning A, Source Sans 3 och 22 strikt kvadratiska celler med samma fastställda grundgeometri. Fyra säsongsvarianter byter palett, inte form; ingen ny palett eller ikon fastställs här.
- Befintliga kandidattokens: djup skog #102F22, grön #204B36, varm ljus #F6F7F2, vald yta #E1EBDF och begränsad varm accent #D7AD67. Ingen färg-/font-/spacingändring; detta är designkandidater, inte verifierad produktion.
- Fotografi har egen redaktionell roll och synlig fotografkredit. Tillåtna öppet licensierade fotografier kan användas först efter exakt rättighets- och publiceringskontroll; direkta samarbeten hanteras separat. Ingen ny fotoanskaffning, kontakt, licens eller publicering.
- Fyra huvuddestinationer kvar: Start, Flöde, Min bevakning, Sök/Utforska. Samma betydelse för status och händelse i karta, flöde och historik. Konto/inställningar fortsatt tydligt tillgängliga.
- Separera den lugna grundpaletten från semantiska färger, mönster och text. Fullständig läsbarhet, rättigheter, kontrast, faktisk font- och browseracceptans kvarstår.

## 4. Tonalitet: arbetsformuleringar, inte publicerad copy

| Situation | Lämpligt arbetsutkast | Undvik |
| --- | --- | --- |
| Anmälan | Avverkningsanmälan registrerad. Utförande är inte verifierat. | Avverkning pågår (om endast anmälan finns). |
| Indikation | Möjlig förändring i skogen. Underlaget är ännu inte bekräftat. | Bekräftad avverkning! (utan oberoende stöd). |
| Försenad/partiell hämtning | Senaste kompletta observation: [verifierat datum]. Nyare underlag är ofullständigt. | Uppdaterad idag (om endast ett försök gjorts). |
| Saknad komplett observation | Aktualiteten kan inte verifieras ännu. | Inga förändringar. |
| Verifierad tom jämförbar observation | Inga nya registrerade händelser i det kontrollerade urvalet. | Ingenting har hänt i skogen. |
| Bevakning | Lägg till ett område du vill följa. | Missa inte vad som händer – slå på alla larm! |

Exemplen är endast textutkast, inte nya fakta, API-fält, aviseringar, process- eller rättighetsbeslut. Faktiska kundtexter får endast bygga på kvalificerad källa och rättighetsgrind. PM-025:s befintliga syntetiska källa-/attempt-/complete-prov och separata snapshotverifiering fortsätter oförändrat.

## 5. Första-intryck- och mjuka värden-prov (planerat)

Återanvänd befintlig designagent och [gemensam PM021/PM028/PM035 acceptansplan](PM021_PM028_PM035_JOINT_ACCEPTANCE_2026-12-25.md). Detta kompletterar framtida mänsklig designgranskning, ersätter inte funktionella, säkerhets-, tillgänglighets- eller rättighetsgrindar och är inte en ny CI/releasegrind. Varje fall NOT_RUN. Designkandidat/revision och tillåten testmiljö ska pinnas först; faktisk browseraktivitet och privat foto/font kräver respektive redan etablerade beslut och kontroll.

| ID | Neutral uppgift/fråga | Önskad observation (hypotes) |
| --- | --- | --- |
| BV01 | Visa Start ca 5 sekunder utan introduktion. Dölj den: Vad tror du tjänsten gör? Vilka tre ord beskriver känslan? | Spontan association till skog, upptäckande/kunskap/förändring; lugn, tillit eller närhet. Registrera även oväntade associationer. |
| BV02 | Visa Start igen. Vad skulle du vilja göra först, och varför? | Hittar meningsfull väg vidare till flöde, bevakning eller utforskning; naturbild stöttar upplevelsen utan att dölja uppgiften. |
| BV03 | Hitta en ny händelse, dess källa och observationstid. Berätta vad du uppfattar att den betyder. | Förstår status, datum, källa och skillnad mellan anmälan/indikation/utförd åtgärd. Ingen hjälp innan första försöket registrerats. |
| BV04 | Visa ett syntetiskt scenario med äldre komplett och senare misslyckat försök, samt saknad komplett. Vad vet du om området? | Ingen tolkning att frånvaro av data betyder inga förändringar, inga falska påståenden om aktualitet. |
| BV05 | Hitta fotografens namn och gå vidare till Flöde; återgå till Start. | Kredit och uppgift båda synliga, ingen förväxling med data-/myndighetskälla. Använd neutral reserv om rättighetsgodkänt foto saknas. |
| BV06 | Hitta ett område och förklara vad Min bevakning gör. | Upplevd kontroll över vad som följs; ingen sammanblandning med köpkrav eller påtvingade aviseringar. |
| BV07 | Visa kvadratisk ikon i befintliga småskaliga formprov och flera säsonger. Vad känner du igen? | Samma form uppfattas konsekvent. Inga betydelsebyten i semantiska statusfärger. |
| BV08 | Fråga efter avslutad uppgift: Vad skulle få dig att återkomma? Vad skapade förtroende eller osäkerhet? | Oväntade och negativa svar fångas lika noggrant som önskade; avsikt att återkomma är inte faktisk retention. |

Föreslagen första kvalitativa omgång: 5–8 frivilliga representativa V1-användare, mobil och dator i den mån godkänd miljö tillåter. Urval, eventuell rekrytering/kontakt, faktisk teststart och foto-/fontanvändning kräver separat ägarbeslut. Ingen statistik om marknaden eller konvertering från ett sådant litet urval. Ingen styrande presentation av nyckelorden före spontansvaren; ingen jämförelse som förutsätter tillgång till konkurrentkonto.

Per deltagare: pseudonymt löpnummer, enhetskategori, exakt kandidat/revision, fall, faktiskt genomfört/ej genomfört, neutral sammanfattning av spontan uppfattning, uppgiftsutfall utan hjälp/med hjälp/ej klar, missförstånd, vad som uppskattades och vad som behöver ändras. Ingen personuppgift, privat fastighet, identifierande råcitat eller skärmbild lagras i publikt repo. Redovisa antal bedömda och faktiskt observerade svar, inklusive avvikande; ingen sammanvägd poäng innan metod separat godkänts. Missförstådd komplett-/rättighetsstatus, feltolkad händelse eller otillgänglig central kontroll prioriteras för åtgärd enligt ordinarie grindar. Övrig grafisk feedback bedöms av ägaren; inga påhittade PASS, inga nya låsta trösklar.

## 6. Nästa arbetssteg

1. Efter merge: översätt BV01–BV08 till en liten **offline granskningsmatris** på de redan existerande PM-035 Start/Flöde/Min bevakning/Utforska-prototyperna, utan att ändra status eller skapa parallell kundresa. Identitetsankare, tonalitet och data-status bedöms separat från verklig rendering.
2. Vid kvalificerat mandat: jämför avgränsade alternativ för foto-/flödeshierarki och granska verkligt första intryck, läsbarhet och uppgiftsutfall. Inga nya bilder/fontprogram, browserstarter eller kostnader i detta steg.
3. Efter faktiska användarobservationer: besluta om eventuella små grafiska förbättringar och senare samlad varumärkesmanual. Behåll källhistorikspårets nästa steg oberoende.

## 7. Verifieringsgräns

Dokumentär designutveckling. Ingen UI-kod, stylesheet, källstatus, data, rättigheter, prioritet, deltagarrekrytering, runtime, browser eller CI-workflow ändrad. Ingen ny sloganstatus, ingen publicerad kundprodukt eller varumärkesklarering. Existerande PM-035 A–C kvar enligt backlogg; PM-025, PM-033 och övriga blockerande V1-grindar oförändrade. Ägarens riktning dokumenteras; framtida acceptans är fortfarande NOT_RUN.

Static documentary check at refreshed base `6a1356434b485306d1e5dd5780b71ebd5bd052d0`: BV01–BV08 unique (8/8), five cited candidate palette colors match existing CSS, SVG contains 22 square tree cells plus background, existing linked inputs fetched. Main advance from ea4792c4439b434231368602ae258bdf5fcdf8c1 only added separate Samråd custody documentation; relevant blobs unchanged. No new code tests, actual browser or user tests performed.


Reconciliation: #2374 verified merged; refreshed main `de757fbc74d0df6056636ed32f6a84b890062c28`. Compared with `6a1356434b485306d1e5dd5780b71ebd5bd052d0`, only separate PM-036 additions including the shared handover changed; relevant design/portfolio inputs unchanged. Original candidate branch preserved; new append preserves #2374 in full. No user/browser tests or code changes.
