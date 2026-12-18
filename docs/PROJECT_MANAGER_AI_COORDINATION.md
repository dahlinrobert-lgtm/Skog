# Skogssikt – syntetisk samordning av AI-uppgifter

## Mandat och syfte

ChatGPT förblir huvud-AI/projektledare, Robert projektägare; andra AI-kollegor är inaktiva. Provmodellen efter #1730 delar upp ett syntetiskt uppdrag i upp till 32 förregistrerade deluppgifter. Två olika fixturemodeller kan föreslås för olika deluppgifter utan att huvudrollen byts. Tunga deterministiska beräkningar hör fortsatt till verifierbar kod/compute. Inga verkliga modeller, API, credentials, data, krediter eller kostnader används.

## Plan, routing och överlämning

- Ordna noder topologiskt i en fryst Plan med rund-ID, ägar-ID, gemensamt budgettak, valuta och källcommit. Varje nod binder Task, grundinput, ordnade beroenden med förväntade outputhashar, eget förväntat outputhash och exakt routing-approval-hash (inklusive modell och båda jämförelseplanernas/headarnas pins).
- Hasha grundinput och ordnade beroenden även för rötter. Kräv unika task/input/approval-pins, synthetic/cleared, exakt källcommit/valuta, skilda ägar- och reviewer-ID; avvisa självberoende, cykler, saknade eller framåtriktade beroenden. Förväntade resultat är kända fixturevärden, inte en generell metod för att förutsäga AI-svar.
- En separat PlanApproval binder hela grafen och ägaren; per uppgift kvarstår #1730:s kompetens-/scope-/Grant-/jämförelse-/owner-grind. Alla beroenden måste ha godkänd överlämning innan reservation. Ingen automatisk fallback, uppgiftsstart, retry eller befordran.
- Terminal Settlement använder befintlig BudgetFixture och bevarar kostnads-/tokenutfall. Separat Handoff binder plan, uppgift, routingapproval, settlement-evidens, output och exakt oberoende reviewer; endast syntetiskt godkänd settlement med exakt förväntad output kan öppna barn. En bunden avvikande output blir globalt incident-hold; felaktig bindning/replay avvisas innan mutation. En annan modell kan inte attestera sitt eget resultat.

## En gemensam budget och stoppgrind

En CoordinationFixture äger en enda BudgetFixture; ett lokalt lås serialiserar koordinering, reservation, settlement, handoff och incident. Parallella rötter delar budgeten; redan reserverad uppgift får redovisas också under hold. Okänd usage/valuta, överdrag och kritisk jämförelse/review ger sticky global hold via budgeten. Failed/disputed är terminal review_hold och blockerar beroende men inte orelaterade uppgifter. En separat incidentfixture från planens ägare eller uppgiftens reviewer binder redan reserverad uppgift, plan och unik evidens; den kan stoppa hela rundan även efter tidigare syntetisk completion. Historik bevaras i instansens snapshots, ingen reset eller återkallelse av bokförd usage.

Status: incomplete, review_hold, global_hold eller synthetic_complete (samtliga noder med accepterad handoff, utan hold). Snapshot visar gemensam spent/held/available och terminala reviewstatusar. Execution_allowed och promotion_evidence är alltid False. Inga produktions-, data-, käll-, Azure- eller F03-gränser ändras.

## Verifiering och nästa steg

11 nya tester: två modeller och join med exakt budget, plan-/grafmanipulation, separata ägar-/routinggrindar, review-/handoff-manipulation och replay, avvikande output, failed/disputed, global usage/critical/overrun-hold, sen incident, samtidig reservation, unplanned/duplicate samt kritisk jämförelse. Befintliga 115 + 11 = 126 lokalt med Python 3.12. GitHub CI tillkommer via project-manager.yml med oförändrade permissions.

Begränsning: endast in-process, betrodda syntetiska identitets- och attestobjekt, inga signerade eller färska externa identiteter, ingen durable custody, processövergripande CAS, recovery eller verifierad faktisk usage. Även hashbindningarna är övningsbevis; de autentiserar inte en verklig person eller modell. Nästa: verifiera CI; förbered en separat offline aktiverings-/säkerhetsgrind med explicita readiness-krav, ägarbeslutets exakta scope/modellversion/budget/data/identitet och fail-closed kontroll av saknade eller återkallade bevis. Verklig aktivering kräver separat ägarbeslut och verifierad driftarkitektur.

Fortsättning: [offline readiness- och aktiveringsgrind för nivå 0](PROJECT_MANAGER_AI_ACTIVATION.md) binder exakt samordningsplan/snapshot, separata readiness-attester och tidsbegränsad ownerfixture. Ingen faktisk aktivering.
