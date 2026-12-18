# Skogssikt – syntetisk jämförelse mellan två AI-kandidater

## Syfte och gräns

Efter #1723 jämför vi två helt påhittade kandidatversioner i separata pinnade planer och evidenskedjor. ChatGPT förblir huvud-AI och Robert ensam projektägare; Claude/Mistral/andra förblir inaktiva. Resultatet är en övning, inte en jämförelse av verkliga leverantörer, en kostnadsprognos, rekommendation, kvalificeringspoäng eller delegation.

## Jämförbarhet och resursredovisning

`scripts/project_manager_ai_comparison.py` återanvänder kvalificeringsrundans plan-, kedje-, budget- och incidentkontroller. Båda rundorna verifieras mot respektive bibehållen planhash och head. Exakt olika modell-ID/rund-ID, men samma scope/nivå/target, källcommit, reviewer/owner, ordnade case-ID/input-/rubrikhashar, token-/kostnadstak och valuta krävs. Exakt samma svar kan vara korrekt för båda; reviewer-/usage-evidensreferenser måste däremot vara åtskilda per attest i denna konservativa fixture. Inga verkliga facit, autentisering eller provider usage-bevis.

| Resultat | Hantering |
|---|---|
| Inkomplett, ojämförbar plan, återanvänt bevis | Ingen ranking |
| Failed/disputed eller kritisk incident | Hold; historiska resultat bevaras |
| Överskriden syntetisk budget | Hold |
| Okänd token-/kostnad-/tid eller annan valuta | Ingen ranking, null ej noll |
| Komplett, samma fall och alla godkända | Jämför total tokens, cost_micros och summan av elapsed_ms per fall |

En jämförelse kräver **alla** fall godkända i båda rundorna och status owner_review_required; det är inte ett ägargodkännande. Ingen viktad poäng eller automatisk ranking. Om en kandidat är minst lika resurssnål för alla tre mått och strikt bättre i minst ett visas *observerad resursdominans*. Vid lika värden visas lika, vid kompromiss visas tradeoff utan vinnare. Både kostnad per godkänt fall och resursåtgång kan jämföras via totalsummor eftersom antalet godkända fall är exakt samma. Elapsed_ms är summan över fallen, inte väggklocktid för en parallell runda. Modellberoende tokenisering, cache, prismodell, mätkälla, miljö och faktisk kvalitet/kostnad måste harmoniseras och verifieras separat i verklig provning. Den här prototypen har ingen verifierad faktisk kandidatprestanda, viktning eller tilldelningspolicy.

## Konkurrerande head-kandidater

`HeadFixture` binder en separat plan/pin och innehar oföränderliga records/head i en instans. Ett lokalt lås serialiserar expected-head-kontroll, exakt en append, planvalidering och ny head i samma kritiska sektion. Två samtidiga kandidater mot samma head kan båda passera den rena formkontrollen från #1723, men exakt en får uppdatera denna instans. Föregående prefix kvarstår; stale/replay/unplanned/cross-round avvisas, ingen automatisk omkörning. Detta bevisar endast in-process-simulering, inte multiprocess-/durable-/remote-CAS, signerad attest, extern custody eller krasch-/rollback-säkerhet. Inga verkliga kostnader, data, API, credentials, lagring, production eller F03-ändringar.

## Arkitekturpassning och vidare utveckling

Återanvänder [kvalificeringsrunda](PROJECT_MANAGER_AI_QUALIFICATION.md), [evidensformat](PROJECT_MANAGER_AI_EVIDENCE.md) och det befintliga projektledartestworkflowet med oförändrade permissions. Ny isolerad jämförelsemodul behövs för att bedöma två separata rundor utan att mutera ansvarspolicyn. Ingen ny operativ sanningskälla.

Nästa: verifiera ny PR-CI; bygg syntetisk uppdragsfördelnings-/kostnadsgrind med per-uppdrag budgetreservation, oberoende granskningskrav och hold vid bristande jämförbarhet. Ingen verklig modellaktivering före separat ägarbeslut om modellversion, scope, data, credential/API, budget, privata fall och autentiserad attest/custody.

## Syntetisk uppdrags- och budgetgrind (2026-12-18)

Se [uppdragsfördelning och reservation](PROJECT_MANAGER_AI_ROUTING.md). Den återanvänder jämförelsen och ansvarspolicyn men kräver separat syntetisk ägarattest, godkänd dataklass, oberoende granskning och budget. Ingen faktisk uppgift startas.
