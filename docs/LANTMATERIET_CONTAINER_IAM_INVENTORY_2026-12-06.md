# Lantmäteriet – container IAM-inventering

## 2026-12-06 – IAM-inventering på Lantmäteriets container

Azure Portal-bilden visar **stskogkolldata → Behållare → lantmateriet-fastighetsdata → Åtkomstkontroll (IAM) → Rolltilldelningar** med filtret Alla.

### Observerat i container-scope

Två rolltilldelningar visas i vyn:

1. **Ägare (1):** användaren Robert Dahlin, rollen Ägare, scope Prenumeration (Ärvd).
2. **Storage Blob Data-deltagare (1):** tjänstens huvudnamn `skogskoll-github-actions`, rollen Storage Blob Data-deltagare, scope Överordnad resurs (Ärvd).

Den nya identiteten `skogskoll-lantmateriet` / Service Principal Object ID `ef30cf06-9d72-49f9-b3f1-256882a442ba` visas inte bland dessa två tilldelningar. Ingen container-scope-roll har ännu tilldelats den nya identiteten.

### Säkerhetsbedömning

- Den befintliga `skogskoll-github-actions`-identiteten har en ärvd Storage Blob Data Contributor-tilldelning från en överordnad resurs. Den är inte begränsad till Lantmäteriets container i den visade effektiva behörighetsvyn; den kan omfatta fler lagringsresurser inom rolltilldelningens faktiska scope.
- Detta är en befintlig identitet som används av andra workflows. Ändra eller ta inte bort dess roll innan beroenden, faktisk scope och påverkan har inventerats.
- Den nya `skogskoll-lantmateriet`-identiteten har ännu ingen synlig rolltilldelning på denna container. Detta är önskat nuläge före en avsiktlig least-privilege-tilldelning.
- Bilden visar container-vyns effektiva tilldelningar, men inte tillräckligt för att fastställa hela prenumerationens rollmodell eller eventuella deny assignments/ABAC-villkor. Granska den överordnade rolltilldelningens detaljvy för exakt scope och villkor innan slutsats om full räckvidd.
- Ingen roll har lagts till, ändrats eller tagits bort.

### Nästa steg

1. Öppna den ärvda `Storage Blob Data-deltagare`-tilldelningen för `skogskoll-github-actions` och dokumentera exakt scope, villkor och tilldelningens principal-ID.
2. Inventera om denna breda befintliga tilldelning används av andra Skog-workflows; planera eventuell framtida nedgradering/flytt separat och endast efter tester.
3. Bestäm vilka operationer Lantmäteriets import faktiskt behöver. Om original/releaser aldrig ska raderas bör vi inte ge generell Contributor med delete-rättighet. Utred inbyggd roll som täcker write utan delete eller en anpassad data-plane-roll.
4. Tilldela den nya Service Principal endast på container-scope `lantmateriet-fastighetsdata` när rollens behörigheter är fastställda.
5. Testa positiv åtkomst till denna container och nekad åtkomst till andra containrar.

Ingen RBAC-ändring, workflowändring eller datauppladdning har gjorts. OAPIF hålls separat.

---

