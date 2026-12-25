# PM036-MANUAL-002 – avgränsat manuellt syntetiskt Mistral-prov

**Status: UTKAST / HOLD för extern kontakt.** Inte aktiv beställning,
godkännande, verkligt PCP-message-ID eller automatisk API-pilot.
Förberett 2026-12-26 efter verifierad merge #2349. Historiskt
[AI-CONSULT-001](PROJECT_MANAGER_AI_PILOT_001.md) var en separat
tekniskt godkänd syntetisk manuell konsultövning med rapporterad Mistral
Flash, okänd version/usage, 9/9 lokal kandidat/reviewer-verifiering.
Den är inte blind, faktiskt kostnadsmätt eller en API-kvalificering.
Detta är nästa standardiserade PM-036-prov, inte första Mistral-kontakten någonsin.

## 1. Uppgift och fast underlag

Fiktiv kvalitetsgrind för ett skogligt jämförelseutkast: klassificera tio
syntetiska observationer och skapa två nya gräns-/prioriteringsfall.
Inga verkliga geodata, trösklar, kunder, källor, projektkod, privata filer
eller råprompt från användaren. Trösklarna 90/60 är uppfunna testvärden,
inte produktionsregler eller beslut om faktisk avverkning.
Mistral föreslår endast UTKAST, ChatGPT behåller granskning och implementation.
Ingen modellkontakt har skett i detta steg.

- Work-ID: PM036-MANUAL-002 (nytt manuellt ID, inte live PCP)
- Challenge: mock-forest-qa-002-f1c7 (korrelation, inte hemlighet/auth)
- [Fast prompt](../.github/ci/pm036-mistral-oidc/manual_pilot_002_prompt.txt):
  3111 UTF-8 bytes, SHA-256 `674b7f47abb36c14aa0f9a0b1224846700538eb85ce4fe667f56c756d3a92c8f`.
- [Exakt fixture](../.github/ci/pm036-mistral-oidc/manual_pilot_002_fixture.json):
  SHA-256 `3b720c26eeb1bdc7b33c650a7e8dc72416ddba505496a4ad0f81db150f613f0e`.
- [Lokal rubric](../.github/ci/pm036-mistral-oidc/manual_pilot_002_review.py)
  och [tester](../.github/ci/pm036-mistral-oidc/test_manual_pilot_002_review.py).
  Bara promptens text får kopieras efter separat godkännande.
  Ingen repo-URL, andra projektfiler, rubric eller förväntad svarsnyckel
  skickas. Underlaget är offentligt och inte blind eller hemlig benchmark.

## 2. Föreslagen separat ägargrind (ej beviljad)

| Fält | Föreslagen gräns / beslut som återstår |
| --- | --- |
| Provider/kanal | Robert väljer sin befintliga Mistral-chatttjänst; manuell inklistring, ingen API- eller connectoranvändning |
| Modell | Föreslå Mistral Flash om verkligen tillgänglig och vald; exakt aktuell UI-beteckning/version registreras, annars unknown; ingen tyst substitution |
| Data och villkor | Robert bekräftar just exakt prompten och tjänstens aktuella villkor, endast syntetiskt underlag, ingen vidare användning av projektdata |
| Kostnad | Föreslaget tak 0 extra betalning (befintlig användningsram måste vara bekräftad före start), ingen ny prenumeration/credits; faktisk usage/kostnad rapporteras om styrkt, annars unknown; okänt kostnadsläge före start -> HOLD |
| Tid och volym | Ett manuellt försök, högst 5 minuter efter faktisk start, högst 8192 UTF-8 svarsbytes, inga retries/fallback; ingen avsikt att använda verktyg eller läsa andra filer |
| Tokenbudget | Verkligt token-/reviewer-cost-tak ej kvalificerat; manuell övning endast inom befintlig bekräftad ram, inget nytt betalt anrop; unknown om ej synligt |
| Reviewer | ChatGPT, separat från Mistral; Robert godkänner detta och eventuell senare disposition |
| Ägarbeslut | Nytt uttryckligt ja till denna version, modell, kanal, scope, villkor, budget och tidsfönster; inte en tidigare merge eller allmänt "fortsätt" |

Efter merge: kontrollera färsk main, att de två pinnade filerna exakt
matchar och att uppdraget ej redan påbörjats. Robert bekräftar grindarna;
om saknat/oklart -> HOLD. Efter separat godkännande kopierar **Robert**
enbart promptens text till den valda befintliga modellen och tar tillbaka
ett komplett svar till ChatGPT. Ingen instruktion till modellen att
hämta GitHub-fil. Ingen automatisk kontakt/upprepning, även vid tomt,
felaktigt, osäkert eller uteblivet svar. Tidsgräns är ägarens operativa
stopregel; inte ett verifierat hard timeout hos provider.

## 3. Förregistrerad bedömning

Den separata lokala rubricen kräver exakt materialpin, work-ID/challenge/
fixture-hash, status UTKAST, sluten JSON (strikt UTF-8, max 8192 bytes,
dubblettnycklar/nonfinite avvisas), tio svar i ordning och två nya fall.
C01–C10: exakt decision + reason enligt första matchande fiktiva regel.
E01: nytt gränsfall, alla bool true, coverage 89/90 och score 59/60, korrekt
utfall. E02: nytt prioriteringsfall med minst två HOLD-regler, korrekt
första regel. Inga dubblettfall eller obestyrkta extra fält. Syntetisk
reference i testfilen är förregistrerad och ingen Mistral-output.

Allt matchat -> RUBRIC_MATCH_DRAFT, fortfarande manuellt
reviewbehov. Annars HOLD med kriterium-utfall (ingen artificiell
procentsats). Rå svarshash endast från faktiskt tillhandahållna bytes;
vid inklistring kan det skilja från ursprungliga providerbytes och
ska märkas mottagen text. Ingen provkod från modell körs, ingen modelltext
exekveras, ingen import av verklig projektkod, inget verktyg/anrop.
Alla authority-, actual-provider/model/usage/review-, retry- och
integration-flaggor false; ingen persistent anti-replay.

## 4. Rapportmall efter faktiskt försök (fylls i av Robert/granskaren)

| Fält | Initialt värde |
| --- | --- |
| Work-ID / fixture- och prompt-hash | Enligt §1 |
| Beslut och start-/sluttid | unknown – ej startad |
| Faktisk provider/kanal / redovisad modellbeteckning/version | unknown |
| Antal verkliga försök | 0 i detta utvecklingssteg, global historik ej verifierad |
| Faktiskt svar / mottagen bytes-hash | unknown |
| Faktiska tokens / valuta / faktisk kostnad, källa och evidensstatus | unknown (inte noll) |
| Kriterier C01–C10 och E01–E02 | ej testade mot modelloutput |
| Extern verktygsaktivitet | unknown (självrapport är inte attest) |
| Oberoende reviewer, tid, resultat, eventuella avvikelser | väntar |
| Disposition / nästa steg | HOLD för extern kontakt |

Redovisa om Mistral faktiskt användes; ingen generell modellprestanda,
kostnadsbesparing, ansvarspromotion eller API-kvalificering även vid match.
Inga privata bilder, råa loggar, secrets eller osanerade svar till repo;
publicering av faktisk rapport kräver separat beslut efter granskning.
Existerande PCP-, konsult-, routing-, ansvarstrappa och RG01–12 fortsätter
gälla. Lokal rubric 16 nya + 134 tidigare = 150/150 PASS, Python 3.12.16;
targeted py_compile PASS. Allt offline. Nästa: efter merge, separat
ägarbeslut och manuellt försök, alternativt HOLD. Parallellt fortsätter
separat durable pre-dispatch/authority/witness-spår före någon API-aktivering.


## 5. Mottagen manuell leverans och oberoende granskning (2026-12-26)

#2350 verifierat merged (f552f78e3f989abe3588559fcc3980f33040be9f).
Robert godkände det avgränsade manuella provet i chatten, återgav svar
och därefter en skärmbild samt bad fortsätta efter frågan om publicering
av sanerad granskningsrapport. Publicera endast denna sammanfattning,
inte skärmbild, rå konversation, råa responsebytes eller privata data.

### Proveniens och mätning

| Fält | Observerat / begränsning |
| --- | --- |
| Work-ID | PM036-MANUAL-002, matchat i mottaget JSON |
| Föreslagen kanal | Ägarens befintliga Mistral-chatt; ägarrapporterad manuell leverans |
| Modellbeteckning | **Mistral 5 Flash High Preview**, synlig i modellväljaren i ägartillhandahållen skärmbild |
| Exakt backend-/API-modellversion | unknown; UI-etikett bevisar inte vilken backend som producerade svaret |
| Visad tanketid | 4 s (UI-text "Thought for 4s"), inte total latens eller verifierad tidsmätning |
| Start/slut / verkligt antal försök | en mottagen leverans; exakta tider och globalt antal försök unknown |
| Tokens, faktisk kostnad/valuta | unknown; 0 extra betalning var gräns, inte uppmätt kostnad |
| Extern verktygsaktivitet | unknown; skärmbilden ger ingen oberoende verktygs- eller transportattest |
| Faktisk API-kommunikation | ingen från ChatGPT i detta prov; manuell ägarleverans, ingen API-kvalificering |

Aktuell main `03b3c766d2cd8b735778b1720c957bb18475a5e3`: båda pinnade materialfiler
matchade och lokal rubric från main omkörd. Den i chatten mottagna
texten återställd till UTF-8 (inte ursprungliga providerbytes) var 1275
bytes, SHA-256 `f6d5d189aafc09af954886c626a624f6326559d391f75dabd8ccfd69da655bb0`.
Full text -> HOLD / invalid_json eftersom inledande UI-text och efterföljande
kopierad text låg utanför JSON. Efter exakt borttagning av prefix
"Thought for 4s" och suffix "svgsvgsvg", inklusive de avgränsande
radbrytningarna (ingen ändring av JSON:s innehåll), 1250 UTF-8 bytes,
SHA-256 `d36c2b2f4373af0b435aa4f67f9cd32fe8ed30182b3d565cfd99f2b2f4068e48`.
Detta är en transparent manuell extraktion från mottagen text, inte en
tyst parserlättnad eller bevis på byteidentisk provideroutput.
Skärmbilden visar tanketid separat ovanför JSON, ett avslutat
JSON-objekt och UI-knappar, inget synligt "svgsvgsvg" i svaret.
Därför förenligt med gränssnitts-/kopieringsartefakt; exakt ursprung
för suffixet är inte oberoende verifierat. Fulltextens HOLD bevaras.

### Förregistrerade kriterier – bedömda på extraherat JSON

| ID | Utfall | Bedömt krav |
| --- | --- | --- |
| C01 | PASS | Ofullständig körning |
| C02 | PASS | Saknad baslinje |
| C03 | PASS | Felaktig alignment |
| C04 | PASS | Otillräcklig täckning |
| C05 | PASS | Okänt score |
| C06 | PASS | Strax under tröskel |
| C07 | PASS | Exakt tröskel |
| C08 | PASS | Första matchande HOLD-regel när flera brister finns |
| C09 | PASS | Okänd täckning |
| C10 | PASS | Lågt score vid övriga klartecken |
| E01 | PASS | Ny kombination av de fiktiva gränsvärdena, korrekt HOLD |
| E02 | PASS | Ny multipelbrist, korrekt första regel |

Extraherat JSON -> RUBRIC_MATCH_DRAFT / manual_review_still_required.
ChatGPT har granskat det syntetiska innehållet mot den förregistrerade
rubricen: tekniskt godkänt som rådgivande utkast i detta scope, inte
autentiserad modell-/review-attest, faktisk Settlement, promotion, grant,
ny beställning, integration eller verkställighet.
16/16 lokala reviewer-testmetoder omkörda PASS, Python 3.12.16;
föregående 150/150 är historisk regression, inte omkörd i detta
dokumentationssteg. Inga nya kod-/workflowändringar, ingen modelloutput
exekverad. Ingen hosted CI påstås verifierad.

Ingen ny kontakt eller retry. Eftersom offentligt förregistrerat och
litet prov med explicit regler, inte blind modelljämförelse, kan utfallet
inte belägga generell kvalitet, kostnadseffektivitet eller riskfri
automatisering. Verklig API-transport, autentisering, hårda
budget-/tidsgränser och durable authority/witness/revocation kvarstår.
Fortsatt plan: separat API-route-/provider-/broker-readiness-inventering
med dokumenterade alternativ, inga credentials eller liveanrop utan
nytt ägarbeslut. Eventuell modelljämförelse kräver separat exakt
modellval och budget/scope; detta manuella prov är avslutat som utkast.


Publiceringsavstämning: #2352 mergades under publicering till a3b213ea63623ec056c2851eb971dd7f2b97e6e3; fem disjunkta daily-delta/workflow paths, samtliga hämtade status-/pilot-/rubric-blobbar oförändrade. Första kandidatgren bevarad utan PR; ny basgren och färsk preflight. Ingen ny modellkontakt.
