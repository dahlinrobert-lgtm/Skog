# Skogssikt – syntetisk separat anchor- och intent-custody

## Syfte och mandat

Robert är projektägare; ChatGPT förblir huvud-AI/projektledare. Efter #1744 tillkommer en separat lokal SQLite-kontrollhistorik för readiness-filens Head/Pending. Inga verkliga modeller, API, credentials, data, kostnader, grants eller nya operativa behörigheter. Alla bedömningsresultat är fortsatt inerta.

## Två lokala filer och separat witness

- Readiness-filen bevarar de högst nio syntetiska besluts-/attest-/revocation-posterna enligt #1744.
- Anchor-filen är en separat, exklusivt initialiserad SQLite-fil, endast vid exakt tom readiness-genesis. Avvisa samma path/hardlink vid konstruktion. Ingen auto-create på öppning. En domänseparerad genesis binder manifestpin. Max 18 generationsposter, max 34816 bytes per post (hex för exakt readiness-record, plus schema). Canonical JSON, generation, previous SHA-256, type och payload; full replay ger stable Head eller retained Pending, utan att ta auktoritet från readiness-filen.
- En separat, oberoende caller måste behålla Witness(generation,sha256) för den senaste anchor-generationen. Varje läsning/skrivning kräver exakt witness. Två lokala filer kan återställas samtidigt och upptäcks **mot en korrekt aktuell extern witness**. Test visar också att samtidigt rollback av båda filer och witness inte kan upptäckas. Lokala filer är inte oberoende fysiska trustdomäner.

## Protokoll och omstart

1. stage(stable witness,event) låser anchor (BEGIN IMMEDIATE, DELETE journal, FULL), verifierar hela anchor och readiness mot stable Head, beräknar exakt Pending och appendar en generation. Caller måste behålla den nya witness separat innan nästa steg. Nytt stage när pending finns nekas.
2. commit(pending witness) verifierar exakt anchor och behållen intent, committar readiness med #1744:s CAS. Anchor förblir pending; assess ger pending_hold även när readiness har committats.
3. acknowledge(pending witness) verifierar exakt committed predecessor/successor i readiness via finalize, appendar en ny ack-generation bunden till pending-generationens hash och candidate Head. Caller behåller den nya witness innan stable assessment. Inget auto-ack, reset, förnyelse, discard eller adoption från disk.
4. Vid restart med pending: före readiness-commit explicit retry av exakt intent; efter readiness-commit explicit ack, ingen dubbel commit. Vid anchor- eller ack-commit före separat witness-retention nekas den tidigare witness (anchor_hold); ingen automatisk recovery, ny witness får inte hämtas ur filen. Vid krasch innan första anchor-commit är ändringen inte bevarad; tidigare stable witness kan fortfarande läsas. För att även fånga förlorad **påbörjad** intent krävs en oberoende persistent reservation före stage, inte införd här.
5. Monoton generation, två writers med samma witness exakt en stage. Läsning håller anchor-transaktion under readiness-assessment; lock order anchor -> readiness. Ingen atomisk distributed transaction, ingen exklusiv kontroll över direkta readiness-anrop; det krävs en betrodd caller som endast använder samordnad väg. Bedömning av stabil kedja recheckar alltid readiness inklusive expiry och live coordination. Revocation sticky för aktuell verifierad kedja.

## Begränsningar och nästa steg

Endast syntetisk lokal trusted-directory fixture; witness hålls i testföräldern, inte i en verklig oberoende beständig monoton tjänst. Ingen faktisk signerare, autentisering, fjärrlagring, skydd mot OS-/path-race/symlink-angrepp, power-loss/fsync-hårdvarugaranti, trusted clock eller säker atomisk multi-domain recovery verifierad. Om witness förloras, är stale eller inte matchar filen -> håll, inte automatisk återställning. Inga riktiga mandat får härledas ur synthetic_ready.

16 nya testfall: full historik/reopen/revocation, pending och explicit ack, process-exit före/efter anchor/ledger/ack-commit, konkurrerande stage, stale/missing witness, missing DB, manipulerad anchor, dubbel lokal rollback med aktuell witness samt explicit triple-rollback-begränsning, readiness-only rollback, expiry/incident, init på nonempty. 156 befintliga + 16 = 172/172 lokalt Python 3.12. Workflow permissions oförändrade.

Nästa: verifiera ny CI; förbered en separat syntetisk witness-auktoritet med exakt förhandsreservation före stage, conditional monotonic generation, oberoende freshness/lineage och fail-closed vid förlorad witness/ack. Pröva kontrollerad signed witness/remote custody-kandidat först offline; verklig extern lagring, identitet, credentials, budget eller aktivering kräver separat ägarbeslut.

Fortsättning: [syntetisk witness-auktoritet med förhandsreservation](PROJECT_MANAGER_AI_WITNESS_AUTHORITY.md) bevarar exakt intent och förutsagda stage-/ack-witness i en tredje lokal provfil innan anchor-stage. Separat verklig monoton auktoritet och signerad freshness återstår.
