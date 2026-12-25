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
