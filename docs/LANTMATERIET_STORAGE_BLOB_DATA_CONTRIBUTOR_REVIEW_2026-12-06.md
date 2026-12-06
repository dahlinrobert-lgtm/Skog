# Granskning av Storage Blob Data-deltagare

## 2026-12-06 – granskning av rolldefinitionen Storage Blob Data-deltagare

Användarens Azure Portal-bild visar rollens **definition** (inbyggd roll), inte den enskilda rolltilldelningens detaljvy.

### Vad bilden visar

- Roll: `Storage Blob Data-deltagare` (inbyggd roll).
- Beskrivning: tillåter läs-, skriv- och borttagningsåtkomst till alla Azure Storage Blob-containrar och data.
- Fliken/behörighetstypen **Åtgärder** är vald. Sex kontrollplansåtgärder visas:
  - `Generate a user delegation key`
  - `Patch blob container`
  - `Delete blob container`
  - `Get blob container`
  - `List of blob containers`
  - `Put blob container`
- Alternativet **DataActions** är inte valt i bilden. Därför dokumenterar denna skärmbild inte den fullständiga listan över blob-dataåtgärder.

### Vad bilden inte visar

Bilden fastställer inte den befintliga rolltilldelningens:
- exakta scope (prenumeration, resursgrupp, lagringskonto eller annan överordnad resurs),
- villkor/ABAC,
- tilldelningens principal-ID,
- eventuella andra tilldelningar.

Den tidigare container-IAM-bilden visar att `skogskoll-github-actions` har rollen ärvd från **Överordnad resurs**, men exakt scope är ännu inte verifierat.

### Säkerhetsbeslut

Ändra eller ta inte bort den befintliga rollen. Den tillhör en delad identitet som används av befintliga workflows. För Lantmäteriets separata identitet ska vi fortsätta med minsta privilegium och inte automatiskt återanvända Contributor.

### Nästa kontroll

Gå tillbaka till `lantmateriet-fastighetsdata` → IAM → Rolltilldelningar. Öppna den konkreta tilldelningen för principalen `skogskoll-github-actions` (klicka på principalnamnet eller tilldelningens meny/detaljvy, inte på rollnamnet som öppnar rolldefinitionen). Läs av exakt scope, villkor och principal-ID. Om rollens dataåtgärder behöver granskas separat, välj **DataActions** i rolldefinitionsvyn.

Ingen RBAC-tilldelning har ändrats. Ingen data har laddats upp. OAPIF hålls separat.

---

