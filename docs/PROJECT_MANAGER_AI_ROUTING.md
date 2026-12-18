# Skogssikt – syntetisk uppdragsfördelning och budgetreservation

## Syfte och gräns

Efter #1729 provas nästa steg: en uppdragsgrind mellan jämförelse och tänkt delegering. ChatGPT förblir huvud-AI/projektledare och Robert ensam projektägare; Claude/Mistral/andra är inaktiva. Inga verkliga modeller, uppgifter, behörigheter, API, credentials, externa data eller kostnader används. Alla beslut har execution_allowed=False. Ingen uppgift startas. Deterministiska, tunga beräkningar hör fortsatt till verifierbar kod/compute, inte LLM som räknemaskin.

## Syntetiskt uppdragsflöde

`scripts/project_manager_ai_routing.py` återanvänder ansvarspolicyn och recomputar jämförelsen från två separata betrodda fixture-plan-/ledgerpins. Task binder unikt ID/input-hash, scope, capability, data klass (endast synthetic), källcommit, reviewer, indataklarering, valuta och reserverade hela tokens/kostnadsmikroenheter för uppgift inklusive granskning. Uppskattningarna är externa fixturevärden, inte kostnadsprognoser. Endast jämförbar resursdominans får ge förslag; lika/tradeoff/ofullständighet/inkomparabilitet ger hold, kritisk jämförelse sätter sticky hold i instansen.

En separat aktiv syntetisk Grant måste redan finnas, med exakt vald modellversion/scope och nivå som den jämförda planens aktuella nivå; may_propose kontrollerar capability. Jämförelse, uppgradering eller ownerfixture skapar aldrig en Grant. Nivå 4 saknar jämförbar nästa-nivå-runda i nuvarande planformat och kan därför inte användas i denna provgrind. Task måste matcha scope, källcommit, reviewer och valuta; granskaren får inte vara kandidaten. En separat ApprovalFixture krävs med ägar-ID, taskhash, vald modell och båda plan-/headpins, approved=True. Inget automatiskt fallback till en annan modell. Betrodda pins, identiteter och booleska fixtureattester är **inte verifierad autentisering**.

## Budget och terminal redovisning

`BudgetFixture` låser hela reserve/settle och redovisar budgettak, reserverat, spent och återstående tokens/kostnad separat. En uppgift eller input-hash får inte återanvändas (konservativ övningsregel); max 256 uppgifter per instans. Två samtidiga reservationer kan inte överskrida taket i samma instans. Inga permanenta poster, transaktioner mellan processer, dynamiska prislistor, kreditkonverteringar eller faktisk budget.

Terminal Settlement kräver exakt uppgifts-ID, approvals hash, planerad oberoende reviewer (ej modell), granskningsutfall, uppmätta tokens/kostnad/valuta och unikt evidenshash. Om känt och jämförbart bokförs hela faktiska förbrukningen, även failed/disputed och överdrag; eventuell oanvänd reservation återgår. Vid okänd delmätning/fel valuta behålls hela reservationen, rå fixtureposten med kända delvärden bevaras, inga ofullständiga summor redovisas som spent; sticky global hold. Vid överdrag eller kritisk incident sticky hold, även negativ tillgänglighet synlig. Failed/disputed är terminal review_hold för uppgiften, ingen automatisk omkörning eller release av osäkra reservationer. Felaktig/replay terminalpost avvisas innan mutation. Ingen clear/cancel/recovery eller ny verklig behörighet; tidigare reservationer kan fortfarande redovisas efter hold.

## Arkitekturpassning och vidare utveckling

Återanvänder [ansvarspolicy](PROJECT_MANAGER_AI_RESPONSIBILITY.md), [kandidatjämförelse](PROJECT_MANAGER_AI_COMPARISON.md), kvalificerings- och evidensmoduler samt befintligt project-manager-testworkflow med oförändrade permissions. Ny isolerad budgetfixture behövs för att prova reservation/redovisning utan att skapa duplicerad operativ sanningskälla. Inga käll-/kund-/data-/Azure-/F03-gränser ändras.

Nästa: verifiera ny CI och bygg en syntetisk samordningsrunda med flera uppgifter, beroende/handoff, separat gransknings- och resursredovisning samt global hold vid incident. Innan verklig integration krävs betrodd färsk head/plan/owner-/review-attest, signerad identitet, privat provpool, atomisk durable custody/recovery, verifierad usage/kostnad samt separat ägarbeslut om modellversion, scope, datavillkor, credentials/API och verkliga kostnadstak. Ingen faktisk modellkvalificering, optimeringsvinst eller aktivering är verifierad.

Fortsättning: [syntetisk samordningsrunda](PROJECT_MANAGER_AI_COORDINATION.md) återanvänder exakt en BudgetFixture för en förregistrerad uppgiftsgraf med hashbundna handoffs och global incidentgrind. Ändrar inte routingens mandat.

Tillfälliga manuella rådgivande uppdrag har en separat [syntetisk konsultfixture](PROJECT_MANAGER_AI_CONSULTANT.md) utan jämförelse eller aktiv Grant; ingen fallback eller kringgång av denna routinggrind. Ingen verklig dispatch eller delad operativ budget.
