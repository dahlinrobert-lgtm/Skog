# Skogssikt – syntetisk beständig readiness- och återkallelsehistorik

## Mandat och avgränsning

Robert är projektägare; ChatGPT förblir huvud-AI/projektledare. Efter #1740 provas lokal SQLite-custody för nivå 0:s sju readiness-attester, separat ownerdecision och eventuell sticky revocation. Alla poster är syntetiska. Även vid synthetic_ready är execution_allowed, grant_allowed och promotion_evidence False. Ingen koppling till riktiga modeller, credentials, data, API, kostnader, Azure, F03 eller operativa behörigheter.

## Format och transaktion

En SQLite-fil i en betrodd lokal katalog, enbart skapad via explicit exclusive initialization (O_EXCL; ingen auto-create på öppning). Manifestpin i metadata, högst nio ordnade poster (7 attester, 1 ownerdecision, 1 revocation), max 16 KiB per post. Domänseparerad genesis för exakt manifest; canonical JSON, sequence, previous SHA-256, type och payload. Hela kedjan spelas upp på varje läsning mot separat förväntat Head(count,sha256); kontrollera storlek/typ/schema/följd/manifest och exakt head. Återanvänd ReadinessFixture för attester och revocation, gemensam historisk evidence-/owner-kontroll för decision. Ny ownerdecision kontrolleras även mot aktuell samordning vid prepare/commit; historisk replay förutsätter inte att gammal koordinationsstatus fortfarande är positiv. Ny assessment kontrollerar aktuell koordinationssnapshot och utgångstid igen.

SQLite rollback journal (DELETE), synchronous=FULL, BEGIN IMMEDIATE runt exakt compare-and-append; transaktionen är inte en distribuerad transaktion. Läsning i read-only mode med konsekvent transaktion; saknade/korrupta/avvikande filer, felaktig pin, låsfel eller journalmode-fel ger hold eller schema/storagefel. Ingen uppdatering eller borttagning av historiska poster via API. En databaskopia eller en omhashad fil får aldrig på egen hand bestämma current head.

## Separat retained anchor och pending-protokoll

1. prepare(stable Head, event) verifierar exakt gammal kedja och beräknar ett Pending(previous Head, candidate Head, canonical record); ingen skrivning.
2. En **extern, oberoende och betrodd caller** måste persist:a exakt Pending innan commit. Ingen bedömning får använda tidigare stable Head efter det steget; Pending ger alltid pending_hold.
3. commit(Pending) kontroll av exakt predecessor/candidate/payload och full replay inne i SQLite-transaktionen, lägg till exakt en post. Resultatet är en kandidat, inte en stable anchor.
4. finalize(Pending) är uttrycklig kontroll av exakt committed successor och predecessor. När caller själv har behållit den returnerade nya stable Head kan assess använda den. Ingen automatisk head adoption/recovery/reset.
5. Vid processkrasch före commit är intent pending; explicit finalize avvisas, exakt pending kan försöka commit efter SQLite-rollback. Vid krasch efter commit är intent också pending; en stale stable head avvisas, duplicerad commit nekas, exakt separat pending kan uttryckligen verifieras/finalize. Saknad eller tvetydig separat anchor måste hålla, aldrig välj en head från databasen.
6. Revocation är permanent inom verifierad historik även efter processomstart; gammalt ownerbeslut bevaras men kan inte göra en återkallad kedja redo. Ingen ersättning av attester eller förnyelse av beslut inom samma pilot.

**Viktig tillitsgräns:** den oberoende monotona anchor-/intent-custodyn är ännu inte implementerad i denna modul. Testföräldern behåller pins/intents separat från den kraschande subprocessen. API:t kan inte verifiera att caller faktiskt persist:at rätt anchor eller hindra en caller som ersätter både DB och anchor med matchande äldre kopior; detta fall demonstreras uttryckligen i test. Ingen osignerad lokal kopia är ett verkligt auktoritetsbevis. Ingen skyddad katalog/OS-integritet, power-loss/fsync-hårdvarugaranti, betrodd klocka eller atomicitet över SQLite, extern anchor och live coordination har verifierats. SQLite-write är endast syntetisk lokal tempfile i tester, ingen live registermigration.

## Prov och nästa steg

16 nya tester: full roundtrip och reopen, revocation och gammal kopia, missing DB, pending före/efter commit, verklig subprocess-exit före/efter commit, två processer med samma predecessor exakt en commit, muterad pending/manifest/payload och omhashning, saknade/omordnade/överstora poster, saknad/utgången owner och live incident, historisk replay kontra live hold, stale CAS och terminal revocation. 140 befintliga + 16 = 156/156 lokalt Python 3.12. CI utökad med oförändrade permissions.

Nästa: verifiera CI; separat syntetisk monotont framåtskridande anchor-/intent-custody med persistent pending, explicit acknowledgment, konkurrerande writers, förlorad anchor/rollback och återstartsprotokoll. Inga verkliga modeller eller credentials innan verklig identitets-, data-, kostnads-, drift- och ägargrind.

Fortsättning: [syntetisk separat anchor-/intent-custody](PROJECT_MANAGER_AI_ANCHOR_CUSTODY.md) bevarar pending och ack-generationer i en andra lokal SQLite-fil, med oberoende caller-retained witness. Dubbel lokal rollback upptäcks mot aktuell witness; beständig oberoende witness-auktoritet återstår.
