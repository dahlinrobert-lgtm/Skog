# Direkt inlämning av AI-granskningsrapporter – förberedd väg

**Uppdatering 2026-12-19:** Extern direktinlämning gäller nu endast [det isolerade granskningsrepot](https://github.com/dahlinrobert-lgtm/skogssikt-ai-reviews), inte Skog. [Syntetisk PR #2](https://github.com/dahlinrobert-lgtm/skogssikt-ai-reviews/pull/2) är verifierad som öppen med exakt ett incoming-filnamn, ingen merge; rapportinnehåll och filhash ej oberoende verifierade. För varje separat publiceringsklarerad rapport: exakt `incoming/<review-ID>.UTKAST.md`, branch `docs/<review-id i gemener>`, en PR mot main utan merge. Robert har godkänt exakt tidigare framtagna rapport 002 för denna väg. Main-regler och Actions-avstängning observerade via ägarbilder; separat negativtest och revokeringskontroll återstår. Stegen nedan beskriver tidigare kontrakt; ersätt dess repo och filpath enligt denna uppdatering. Inget ytterligare skrivmandat eller attesterad disposition följer automatiskt.

Ägarens val 2026-12-19: förbered en avgränsad GitHub-inlämning via separat PR/issue för Mistral och andra AI, men **ge ingen ny behörighet ännu**. Den första verkliga rapporten AI-REVIEW-20261219-001 levererades som Markdown i extern chatt; Robert lämnade den till huvud-AI och godkände exakt publicering. [Issue #1823](https://github.com/dahlinrobert-lgtm/Skog/issues/1823), [PR #1824](https://github.com/dahlinrobert-lgtm/Skog/pull/1824). Ingen direkt Mistral-skrivning utfördes.

## Vägar beroende på faktisk klientförmåga

| Väg | Hur rapporten kommer direkt till projektet | Status |
|---|---|---|
| AI med separat godkänd GitHub-skrivintegration | Lämna endast godkänd granskningsfil via en separat dokumentationsbranch/PR och länka befintligt intake-issue | Förberett kontrakt; klientstöd och faktisk behörighet ej verifierade eller aktiverade |
| AI utan skrivintegration men som kan skapa Markdown | Generera rapportfil; Robert överför filen hit till huvud-AI eller laddar upp genom GitHub-webbgränssnittet på separat branch/PR efter publiceringsklarering | Första manuella överföringen utförd |
| Privat alternativ | Kräver särskilt vald privat, åtkomstbegränsad uppladdningsplats och verifierad klientförmåga; dela inte en publik uppladdningslänk eller credentials | Ej aktiverat eller valt |

En skrivande GitHub-anslutning kan ha bredare repoåtkomst än detta uppdragskontrakt. Ett filpath/branchnamn i en prompt är inte tekniskt åtkomstskydd. Välj minsta nödvändiga tekniska behörighet, kontrollera branchskydd och faktiska rättigheter innan en extern AI får skriva. Om begränsningarna inte kan upprätthållas, använd manuell väg; ingen credential i chatt, inget kringgående genom att låna ägarens inloggning. Ingen repo- eller leverantörsåtkomst beviljas genom denna guide.

## Godkännandeflöde för framtida pilot

1. Robert väljer exakt modell/klient och verifierar dess faktiska förmåga att skapa PR eller lägga till fil. Åtkomstfunktioner kan variera mellan webbchatt, API och kodklient. Ingen specifik Mistral-funktion har verifierats här.
2. Avgränsa till en rapport, exakt review-ID, klarerad Markdown, repo `dahlinrobert-lgtm/Skog`, en unik branch (t.ex. `docs/ai-review-<review-id>`), exakt fil `docs/ai-reviews/incoming/<review-id>.UTKAST.md`, ett av Robert fastställt intake-issue, budget och giltighet. Inga data utanför scope; repo är publikt. Robert granskar rapporten innan publicering.
3. Separat beslut om teknisk identitet, autentisering, utförarens faktiska läs-/skrivrättigheter, revokering och observerad branchskydds-/PR-grind. Konsultmandatet är inte ett skrivmandat. Ingen ny credential, installation eller integration utan detta beslut.
4. Tillåt efter separat aktivering högst en ny fil/PR för just den godkända rapporten. Bascommit, filhash, ändrade filer, PR-head och issue-länk återlämnas; ingen merge, workflow, kommentar eller ytterligare skrivning genom uppdraget utan eget mandat. Huvud-AI verifierar exact readback och diff, oberoende granskare dispositionerar; Robert beslutar om merge och issue-avslut. Vid dubblett, fel revision, uteblivet verktyg eller åtkomstfel: stoppa och återlämna rapporten privat, inte upprepning.
5. Vid första pilot: endast syntetisk publiceringsklarerad rapport. Verifiera att tekniska grindar och revokering fungerar och att inga andra filer ändras. Ingen permanent uppgradering, automatisk verkställighet eller behörighetsökning följer av en lyckad leverans.

## Kort beställningsslut (utan ny åtkomst)

> Leverera en Markdownrapport märkt UTKAST enligt REVIEW_TEMPLATE.md. Om du saknar uttryckligt, separat skrivmandat eller lämpligt verktyg: returnera filen till Robert. Om ett sådant mandat senare ges, verifiera scope och lägsta tekniska rättigheter före skrivning. Lägg endast den uttryckligt publiceringsklarerade rapporten på fastställd branch/PR, länka intake-issue, återlämna exakta referenser. Ingen merge, main-skrivning, extra kostnad, verktygskörning eller ytterligare repoändring.

Se [inkorgen](README.md), [konsultmandat](../PROJECT_MANAGER_AI_CONSULTANT.md), [arbetsfördelning](../PROJECT_MANAGER_AI_TASK_ALLOCATION.md). Första externa direktleveransen är ännu ej verifierad; befintlig manuella väg fungerar utan ny integration.
