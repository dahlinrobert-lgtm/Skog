# PM-036-PCP-REAL-REVIEW-001 — föreslaget första verkliga kodgranskningsuppdrag för denna transport

Datum: 2026-12-24. #2199 verifierad mergad på
`6ae7a7debff89d9dffe4358320c7da1ae7f83989`. Båda PR-kontrollerna
Snapshot och kund-UI success; main kund-UI och Pages success, Snapshot
ännu pågående vid dokumentationskontrollen. 27/27 tidigare lokala kod-/
test-/preflight-/fixture-blobbar matchar exakt main. 201/201 riktade
offline-tester återkörda (Python 3.12.16 Linux, 6.923 s). Ingen kodändring.

**Beslutsläge: UTKAST / inväntar separat uttryckligt ägarbeslut.**
PR-publicering av detta ofarliga beställningsförslag är inte klarering
för en extern modell, nya anrop, faktisk kostnad, direkt PR-skrivning
eller promotion. 0 nya externa modelluppdrag utförda.

## 1. Återanvändning och faktiska klientförmågor

Återanvänd etablerad [kommunikationspilot](COMMUNICATION_PILOT.md),
[granskningsinkorg](README.md), [granskningsmall](REVIEW_TEMPLATE.md),
[ägarmedierad kontinuitet](../PROJECT_MANAGER_AI_CONTINUITY.md) och
[avgränsad direktinlämning](DIRECT_SUBMISSION.md). #2199 har nu en
fungerande syntetisk lokal read/receipt-seam; den får inte göras till en
verklig provideradapter genom denna uppgift. Befintliga broker/journal/
witness är test-only, inte konkurrerande auktoritativa register.

| Observerad väg | Status och begränsning |
|---|---|
| ChatGPT GitHub-integration | Faktiskt läst aktuell main, exakt kod/blob och PR/CI. Detta är inte en attest av tjänsteidentitet för ett separat klientanrop. |
| Mistral i tidigare ägarmedierade prov | Rapporterad textläsning, två matchande sexfältsreceipts i den andra piloten tillsammans med ChatGPT, ingen oberoende verifierad originalbyte-/identitetsevidens. Ingen proveniens från ny modellsession ännu. |
| Isolerade granskningsrepot | 5 öppna PR #2–6, två kommunikationsfrågor (#5/#6), tre reviewutkast. #5/#6:s exakta filer/head observerade. Äldre manuella returer är dokumenterade; direkt ny Mistral-skrivning eller teknisk scope/revocation är inte verifierad. |
| Faktisk automatisk API/POST från båda | Ej verifierad. Ingen API-nyckel, kostnadsgräns, tjänsteidentitet, skyddad witness eller extern drift aktiverad. |

Inkorg på main: inga observerade öppna AI-REVIEW-issues på lästa sidor,
en incoming-rapport (plus README), inga nya review-dispositioner. Ingen
ny issue eller extern PR skapas. Den etablerade ägarmedierade vägen är
redan användbar för ett riktigt rådgivande uppdrag; nu går vi från
metadataeko till en konkret kodgranskning. Direkt skrivning fortsatt HOLD.
Ingen ny databas, registrering, workflow, providerkontakt eller källstatus.

## 2. Föreslagen exakt uppgift

| Parameter | Förslag |
|---|---|
| Work-ID | PM-036-PCP-REAL-REVIEW-001 |
| Fråga / svar | PM-036-PCP-REAL-REVIEW-001-Q1 / PM-036-PCP-REAL-REVIEW-001-R1 |
| Mål | Granska faktisk ny syntetisk transportkod för robusthet vid avbrott och osäker kvittens; föreslå högst två risker och ett riktat regressionstest. |
| Leverantör/klient | Mistral AI, Roberts befintliga användarsession. Robert väljer och bekräftar faktisk modell/version eller unknown. |
| Enda tillåtna indata | En offentlig syntetisk källfil, exakt bascommit nedan och den kopierbara frågan (ej andra repo-/tests-/chatfiler); fokus funktionerna _exchange, _record, rehearse, rad 171–325. |
| Tid/anropsbudget | Ett manuellt uppdrag, högst ett fil-läsförsök, ett svar på högst 450 ord, max 5 min, inga omförsök. 0 SEK extra kostnad; ingen ny betald API- eller abonnemangsåtgärd. Robert verifierar att befintlig session kan användas utan extra debitering. Uppmätt kostnad/usage/version unknown om ej redovisad. |
| Tillåtna operationer | Läs och analysera enbart den angivna filen. Inga kod-/testkörningar, verktyg utöver läsförsöket, repo-skrivningar, credential-/API-/nätverksprober, andra länkar, underdelegeringar eller uppladdningar. |
| Retur | Ett privat UTKAST i Mistral-chatten till Robert, som förmedlar det tillbaka hit. Inget direkt GitHub-svar, ingen publicering utan särskild exakt klarering. |
| Oberoende granskare | ChatGPT jämför rapportens källhänvisningar och resonemang med exakt kod/test. Robert beslutar om eventuell nyttig åtgärd och eventuell publicering. |

Källcommit: `6ae7a7debff89d9dffe4358320c7da1ae7f83989`.
Fil: `scripts/project_manager_ai_message_local_exchange.py`.
Git blob: `a7457643e30d614be07a5258b13605e2661e355d`.
Verifierat hos huvud-AI: 13087 bytes, SHA-256
`d0dd822a54e50f7fd613d8c10d77d97dfedd9bda343cde5cf111214d1683c714`.
Mistral får inte kopiera referenshash som egen beräkning; ingen hash krävs
för detta textgranskningsuppdrag. Före utskick kontrollera att pinnad
revision och aktuell main fortfarande matchar den avsedda koden; vid
relevant förändring HOLD och ny avstämning. En fil kan visas som extraherad
text: det räcker för rådgivande kodanalys, inte byte-/identitetsproveniens.

## 3. Kopierbar beställning till Mistral — endast efter Roberts godkännande

```text
Du är tillfällig rådgivande AI-konsult åt Robert i Skogssikt.
Work-ID: PM-036-PCP-REAL-REVIEW-001
Meddelande-ID: PM-036-PCP-REAL-REVIEW-001-Q1
Läs endast den här redan offentliga, syntetiska källfilen, en gång:
https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/6ae7a7debff89d9dffe4358320c7da1ae7f83989/scripts/project_manager_ai_message_local_exchange.py

Granska särskilt _exchange, _record och rehearse (rad 171–325).
Uppgiften är riktig kodgranskning av ett lokalt test, inte produktionsdrift.
A. Förklara vad som händer om ett barn avslutas/fallerar före ett giltigt
   svar eller efter en commit men innan den separata observationen sparats.
B. Identifiera högst två konkreta risker eller kunskapsluckor i koden
   (t.ex. felhantering, resursstädning, tidsgräns eller kvittenslogik).
   Skilj faktisk kodobservation från hypotes; inga påstådda körresultat.
C. Föreslå ett enda riktat syntetiskt regressionstest med förväntat utfall.
   Skriv inte kodpatch, kör ingenting och ändra inga filer.

Returnera högst 450 ord. Använd följande fält:
status: UTKAST (HOLD om filen inte kan läsas)
work_id: PM-036-PCP-REAL-REVIEW-001
message_id: PM-036-PCP-REAL-REVIEW-001-R1
in_reply_to: PM-036-PCP-REAL-REVIEW-001-Q1
source_commit: 6ae7a7debff89d9dffe4358320c7da1ae7f83989
provider/model_version: redovisat eller unknown
actual_read: faktiskt läst fil/avsnitt och metod; text_only_or_summary
             eller unknown; inga verifierade originalbytes utan evidens
answer_A: kort svar med källfunktioner/rader om tillgängliga
observations_B: högst två, källfunktion, konsekvens, hypotes eller observation
proposed_test_C: scenario och förväntat utfall (ej kört)
limitations: vad som inte lästs eller verifierats
elapsed_seconds/usage/cost: faktisk uppgift eller unknown

Ingen vidare länk, fler läsförsök, repo-skrivning, testexekvering,
API-anrop, andra tjänster, underdelegering eller ny kostnad. Max fem
minuter. Returnera endast svaret privat till Robert. Inga behörigheter,
produktionsåtgärder eller beslut följer av detta uppdrag.
```

## 4. Gransknings- och stoppgrind

Huvud-AI verifierar Q1/R1, faktisk läsrapport, exakt källa/revision,
fält, scope och avvikande/okänd information innan sakgranskning.
Även korrekt ID eller revision från prompten är metadataeko, inte
autentisering eller bevis på läsning. Oberoende granskning av A–C görs
mot verklig kod och lokala testbevis, inte mot en i förväg publicerad
facitlista eller AI-omröstning. Endast tydligt verifierbara risker/testidéer
kan bli rekommenderad ändring; inga automatiska prioriteringsändringar.
Om åtkomst saknas, svar missar scope, faktiska kostnader är oklara eller
fel källrevision, stoppa som HOLD/okänt; ingen retry/fallback. En ny fråga
eller patch kräver ny ägaravstämning. Privat svarstext och usage publiceras
inte utan separat klarering; sanerad metadata/observation kan senare
registreras via befintlig issue/PR-rutin efter ägarbeslut.

För automatiserad verklig tvåvägstransport krävs fortfarande ett separat
beslut om verifierad faktisk klient/identitet, teknisk least privilege,
möjlighet att avgränsa exakta skrivoperationer, oberoende skyddad witness,
budget och stopp/revocation. Ingen faktisk tjänsteaktivering, ny
produktion eller PCP följer av denna manuella pilot.

## 5. Publiceringskontroll

23 observerade öppna PR på paginerad lista, direkt state/head/filer, nio
äldre överlapp endast AI_HANDOVER.md. Ingen ny observerad överlapp eller
saknad känd fillista. REVIEW exit 2, ingen HOLD, unik append på färsk
main; ingen auto-merge. Kontrollera direkt igen före/efter PR-publicering.
