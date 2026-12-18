# Skogssikt – syntetiskt prestationsregister för AI-kollegor

## Syfte och gräns

Efter #1715 skapas ett **offline-rehearsal av append-only granskningsbevis**, inte ett aktivt register, en extern AI-integration eller behörighetsmotor. ChatGPT förblir huvud-AI och Robert ensam projektägare. Claude/Mistral/andra förblir inaktiva. Inga verkliga modeller, uppdrag, data, kostnader eller credentials registreras. Ingen verklig kvalificeringspoäng skapas.

## Dataflöde

1. En betrodd caller förhandsregistrerar en syntetisk uppgift: unikt event-/case-ID, exakt modellversion, scope, ansvarsnivå, syntetisk typ, hash för input respektive bedömningsgrund, samt källcommit.
2. En separat granskning binds till den exakta förhandsregistreringens record-hash. Den innehåller granskar-ID, oberoendeattest, utfall (passed, failed, disputed, critical), output- och evidenshash samt valfri resursmätning.
3. En senare incidentreferens får läggas till utan att radera tidigare granskningsresultat. Kritisk granskning eller incident sätter en sticky **hold för hela övningskedjan**; inga fler case/review tillåts. Incidentrapporter får fortfarande föras in. Ingen clear/recovery har införts.
4. En deterministisk sammanställning visar registrerade och granskade fall, godkända, underkända och omtvistade, samt hold. Ett historiskt godkänt fall kan finnas kvar vid hold men får inte ge mandat. Ingen sammanställning skapar Review/Grant eller promotion_evidence.

## Integritet och replay

`scripts/project_manager_ai_evidence.py` använder en tuple av immutabla bytes, kanonisk JSON med schema/version, sekvens och föregående SHA-256. Max 256 records, 16 KiB per record. `verify(records, trusted_head)` verifierar hela ordnade kedjan mot separat bibehållet count+SHA-256; `append` returnerar en ny kandidatkedja och ett kandidat-head, utan att ändra ursprunget. Inga filer/databaser, Git-write, nätverk eller API-anrop i modulen.

Exakt schema, typning, unika event-/case-ID, input-hash och output-hash (konservativa återspelsgrindar i övningen), exakt case-bindning och högst en review per case. Samma incidentbevis för samma case kan inte upprepas. En review med self-ID eller utan oberoendeattest får inte godkännas. Oenighet dokumenteras som disputed, inte röstas bort. Malformerad, avkortad, omordnad eller modifierad kedja avvisas mot betrodd head. En identisk eller omhashad alternativ kedja kan annars se giltig ut; därför är oberoende bibehållet head obligatoriskt. SHA-256 är **inte** signatur eller autentisering. Identitetssträngar och booleska flaggor är fixture/caller-attester, inte bevis om verkliga personer eller modeller. Ingen faktisk förhandsregistrerings- eller write-atomicitet, ägargodkännande eller fullständig custody bevisas. Den här modulen ska aldrig exponeras som en direkt parser för obetrodda modellpayloads eller användas som ett säkerhetsgränssnitt.

## Resurser och kostnad

Valfria observerade input-/outputtokens, elapsed_ms och cost_micros (miljondelar av angiven valutakod), med separat evidenshash. Null betyder okänt, aldrig noll; observerat noll är tillåtet. Kostnad kräver en valutakod med tre versaler som formatkontroll, inte verifierad valutakurs/valuta. Ingen summering över valutor, uppskattad kostnad förväxlas inte med uppmätt kostnad, inget pris eller budgetbeslut. Eventuell verklig källa till usage/cost måste verifieras separat. Ingen tokenförbrukning, kreditbesparing eller effektivitet för någon verklig modell har mätts.

## Arkitekturpassning

Återanvänder [ansvarspolicy](PROJECT_MANAGER_AI_RESPONSIBILITY.md), [övningsmodell](PROJECT_MANAGER_AI_EVALUATION.md), projektets GitHub-styrning och befintligt project-manager-testworkflow med oförändrade permissions. Historikmodulen för PM-inventeringar hanterar runs/manifest, inte modellgranskningar och incidenter; därför ett separat rent evidensformat, men ingen ny levande sanningskälla. Inga käll-/kund-/data-/Azure-/F03-gränser ändras.

Nästa: verifiera ny CI och bygg en syntetisk, förhandsregistrerad kvalificeringsrunda med verifierad scope/version, oberoende bedömning, incident-/replaykontroll och skyddad head-kandidat. Före någon verklig attest eller ranking krävs beslut om autentisering, signerad attest, extern custody/atomisk head/recovery och privat uppgiftspool; verklig provning och kostnad kräver separat ägarbeslut. Ingen direkt koppling till promotion_eligible från detta rehearsal.

## Syntetisk kvalificeringsrunda (2026-12-18)

Se [provflöde och plan-/head-bindning](PROJECT_MANAGER_AI_QUALIFICATION.md). Återanvänder detta evidensformat, förhandsregistrerar hela rundan, provar sekventiell oberoende granskning, budget-hold och separat ägarfixture. Ingen faktisk kvalificeringspoäng eller aktiv delegation.
