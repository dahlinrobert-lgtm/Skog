# Skogssikt – syntetisk kvalificeringsrunda för AI-kollegor

## Syfte

Efter #1719 kopplas övningskedjans steg ihop i en ren offline-simulering. ChatGPT förblir huvud-AI och Robert ensam projektägare; Claude/Mistral/andra är fortsatt inaktiva. Inga verkliga modeller eller kvalificeringsuppgifter används, ingen promotion-evidence eller Grant skapas, ingen extern sändning eller kostnad. Detta är inte ett autentiserat behörighetssystem.

## Simulerat flöde

1. En oföränderlig Plan binder rund-ID, exakt modellversion, scope, aktuell nivå, nästa nivå, källcommit, separata reviewer-/owner-ID, exakt uppsättning case-ID/input-/rubrikhashar och uttryckliga syntetiska token-/kostnadstak/valuta. Använder MIN_CASES från ansvarspolicyn: 3/5/10/15 fall för målnivå 1/2/3/4. Inga nivåhopp, inga extra eller duplicerade fall.
2. En separat betrodd planhash krävs. Hela case-prefixet förhandsregistreras före review; event-ID innehåller planhashen för att även binda rund-ID och förhindra omspel mellan olika planer, även vid samma uppgifter.
3. Befintlig evidensmodul används för append-only review och incidenter. Bedömning kräver exakt förhandsregistreringsprefix, ordnade reviews, planerad granskare, exakt case-hash, verifierad kedja mot bibehållen head. En annan modellversion, scope eller källcommit innebär annan plan. Inget nytt case efter förhandsregistrering. Ingen majoritetsomröstning, dubblett eller ersättning av underkända resultat.
4. `extend_candidate` kontrollerar exakt en append mot en bibehållen prefix-/head-kandidat. Det är en syntetisk CAS-formkontroll, inte en transaktion eller ett skyddat register; två konkurrerande kandidater kan båda passera mot samma pin. Framtida atomisk head-publicering och oberoende custody krävs.
5. Resultat är rådgivande fixture-status. Kritisk incident överstyr allt; failed/disputed ger review_hold. Okända usage/kostnad eller fel valuta ger budget_unknown; observerad överskridning ger budget_exceeded även före komplett runda. Tokens = input + output; endast fullständiga, enhetliga rundvärden summeras för visning, null ej noll. Syntetiska budgettak är testvariabler, inga verkliga kostnadsbeslut. Ett komplett utfall med samtliga godkända fall kräver separat ägarfixture: exakt owner-ID, planhash, slutlig retained head, målnivå och boolesk approved=True. Saknas ägarfixture -> owner_review_required; fel fixture -> owner_hold; match -> synthetic_ready. Historisk incident kan fortfarande inträffa och lägger då hold.
6. Ingen status aktiverar, ändrar eller beviljar något mandat. Samtliga resultat har promotion_evidence=False; de kan inte användas som Review i befintliga promotion_eligible.

## Provgräns

Syntetiska case-ID och hashvärden samt granskar-/ägarattester är **fixture-data** – inget verkligt facit-, identitets-, usage- eller autentiseringsbevis. En riktig privat uppgiftspool och fem kvalitetskriterier måste valideras av oberoende granskare och bindas till signerade attestbevis före verklig kvalificering. Även valid hashkedja kan omhashas om den bibehållna kontrollpunkten ersätts; plan/head måste behållas utanför kandidatens kontroll. Ingen fil-/databaslagring, nätverk, Git-write, signeringsnyckel, API, production eller F03-ändring.

## Arkitekturpassning och vidare utveckling

Återanvänder [ansvarspolicy](PROJECT_MANAGER_AI_RESPONSIBILITY.md), [övningsmodell](PROJECT_MANAGER_AI_EVALUATION.md), [evidensformat](PROJECT_MANAGER_AI_EVIDENCE.md) och det befintliga project-manager-testworkflowet med oförändrade permissions. Ny orkestreringsmodul separerar provrundans beslut från lagrings- och mandatgränser. Ingen duplicerad operativ sanningskälla.

Nästa: verifiera ny PR-CI och gör syntetisk två-kandidatjämförelse med åtskild plan/ledger, komplett resurs-/kvalitetstäckning (ingen ranking vid okända eller ojämförbara data), samt test av konkurrerande head-kandidater. Före verklig provning behöver ägaren separat godkänna leverantör, modellversion, scope, kostnad och data; signatur/autentisering, pre-registered privat uppgiftspool, verifierad oberoende attest och skyddad atomisk custody/recovery återstår.

## Syntetisk två-kandidatjämförelse (2026-12-18)

Se [jämförelse och lokal head-CAS rehearsal](PROJECT_MANAGER_AI_COMPARISON.md). Separata planer och evidenskedjor med samma uppgifter, villkor och komplett resurs-/kvalitetstäckning krävs. Ingen viktad ranking, automatisk uppdragstilldelning eller verklig kvalificering.
