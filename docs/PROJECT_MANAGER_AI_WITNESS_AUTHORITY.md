# Skogssikt – syntetisk witness-auktoritet med persistent förhandsreservation

## Mandat och syfte

Robert förblir projektägare; ChatGPT förblir huvud-AI/projektledare. Efter #1748 provas en tredje, lokal SQLite-fil som bevarar exakt reservation innan anchor-stage får mutera de två tidigare filerna. Ingen verklig auktoritet, modell, data, API, credentials, kostnad eller operativ behörighet; alla resultat förblir inerta.

## Protokoll

1. Explicit exclusive initialize endast för exakt tom anchor + readiness; domänseparerad manifestgenesis. Separat trusted-directory path (sammanfallande/hardlink nekas vid konstruktion). Manifest, canonical JSON, sequence, previous SHA-256 och exakt oberoende AuthorityHead krävs vid varje operation. Högst 18 generationsposter, max 34816 bytes per post. Full replay kontrollerar exakt readiness-head/anchor-lineage och förutsagd pending/ack; ingen auto-create eller adoption från disk.
2. reserve(current authority head,event,now): verifiera stable anchor och readiness; beräkna exakt Pending, förväntad staged witness och förväntad acknowledged witness. Appenda reservationen atomiskt i authority först. Caller behåller returnerad AuthorityHead separat. Vid bedömning ger både gammal head (anchor mismatch) och ny reserverad head hold; en redan committad reservation spärrar även innan anchor-stage.
3. stage(reserved head,now): rekonstruera event och timestamp från den behållna exakta canonical readiness-posten. Anchor kontrollerar expected_pending före mutation; inga fria ersättningsevent. commit och acknowledge kräver exakt förregistrerad staged witness. seal kräver exakt förregistrerad ack witness och readiness candidate Head, appendar explicit avslut bunden till reservationshashen. Ingen automatisk reset/discard/rollback/ack.
4. Conditional monotonic generations-CAS via SQLite DELETE/FULL/BEGIN IMMEDIATE, lock order authority -> anchor -> readiness. Två samtidiga reservationsförsök med samma head: exakt en accept. Endast en reservation åt gången. Efter reserve, även om anchor-stage kraschar före commit, består pending-hold. Om stage/ack har committats men svaret förlorats kan caller explicit genomföra nästa korrekta steg mot förhandsregistrerad exakt witness; inte hämta okänd aktuell head från lokal fil. Förlorad authority-reserve/seal-head innebär hold, inte automatisk recovery. Krasch innan första authority-reserve har committats kan lämna tidigare stable state.
5. Fem minuters syntetisk reservationsgräns (300 s, explicit now); operationer kräver reserved_at <= now < expires_at. Ny reservation/bedömning kan inte gå bakåt mot senaste registrerade tid. Owner expiry kontrolleras även före stage/commit. Utgången/otillgänglig reservation håller utan automatisk förlängning eller avbokning, även revocation; ingen verklig aktivering. Klockan är fixtureinput, inte äkta monotont verifierad tid; inga beständiga tidsmarkörer för varje mellanoperation. Vid stable assess kontrolleras alltid befintlig readiness/expiry/live coordination.

## Gränser

Detta är en tredje lokal provfil, inte fysisk eller administrativt oberoende trust-domän. Skydd mot återställning av alla tre lokala filer förutsätter separat **aktuell AuthorityHead**; om också denna återställs kan äldre godkänd syntetisk historik accepteras (explicit test). Caller måste själv behålla head och endast använda samordnad väg, inget skydd mot direkta anrop till underliggande API, OS-/path-race/symlink-angrepp eller fullständig trust-root rollback. Ingen verifierad signatur, autentisering, fjärrlagring, riktig klocka, power-loss/fsync-hårdvarugaranti eller atomisk distributed transaction. Execution/grant/promotion alltid False, inget verkligt mandat skapas.

## Verifiering och nästa steg

16 nya tester: full roundtrip/revocation, pre-stage håll, process-exit vid anchor stage/ack och authority reserve/seal, explicit exact recovery, förlorad pin, freshness/owner expiry, stale/missing head och klockrollback, substitution/bypass, samtidiga processer, tre-filrollback med aktuell head och explicit begränsning om även head återställs, tamper, fel ordning/init. 172 befintliga + 16 = 188/188 lokalt Python 3.12. Workflow permissions oförändrade.

Nästa: verifiera ny CI och bygg en syntetisk signerad witness-/freshness-verifierare med exakt trust-root pin, domänseparerad challenge, generation/lineage, expiry, replay och key-revocation-hold. Separat oberoende monoton service och skyddad recovery kräver senare arkitekturval och ägarbeslut; ingen extern tjänst, verklig identity eller kostnad aktiveras här.
