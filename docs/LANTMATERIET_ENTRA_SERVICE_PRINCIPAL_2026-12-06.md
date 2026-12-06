# Lantmäteriet – Service Principal

## 2026-12-06 – Service Principal verifierad för Lantmäteriet

Azure Portal-bilderna **Företagsprogram → Alla program** och **skogskoll-lantmateriet → Egenskaper** visar att företagsprogrammet/service principal finns och är aktiverat.

### Verifierade identifierare

| Fält | Värde |
|---|---|
| Namn | `skogskoll-lantmateriet` |
| Program-ID / Application (client) ID | `785588a0-e338-4040-a18f-3631fd2be2ba` |
| Service Principal Object ID (företagsprogrammets Objekt-ID) | `ef30cf06-9d72-49f9-b3f1-256882a442ba` |
| Tenant ID | `1aca8cf3-88c0-4883-8e34-7ef391fec619` |
| Aktiveringsstatus | Aktiverat |
| Användarinloggning | Ja |
| Krävs tilldelning | Nej |
| Synlig för användare | Nej |

**Viktig skillnad mellan Object ID:** Appregistreringens Object ID är `2ab7c171-e2b6-4f63-8cd8-c176c8c2f72b`. Företagsprogrammets/service principal Object ID är `ef30cf06-9d72-49f9-b3f1-256882a442ba`. Det senare är principal-ID:t som ska användas som mottagare vid Azure RBAC-tilldelning.

### Nästa steg – inventera container-RBAC före tilldelning

Öppna Storage Account `stskogkolldata` → Behållare → `lantmateriet-fastighetsdata` → **Åtkomstkontroll (IAM)** → **Rolltilldelningar**. Kontrollera befintliga tilldelningar och scope innan någon ny roll läggs till.

Målet är en data-plane-roll med minsta nödvändiga rättigheter på enbart container-scope. Välj inte automatiskt `Storage Blob Data Contributor`: den rollen omfattar bland annat läsning, skrivning och borttagning. Utred om pipelinen behöver radera blobs; om inte, bedöm en anpassad roll utan delete-behörighet eller separata reader/writer-principals. Azure RBAC tillåter inte en explicit deny via en smalare roll, så bredare behörigheter som ärvs från konto-/prenumerationsscope måste också inventeras.

Ingen RBAC-roll har tilldelats och inga befintliga tilldelningar har ändrats. OIDC-credentialen är skapad men tokenutväxling/workflow är ännu inte testad. Ingen blobdata har laddats upp. Fastighetsindelning Direkt/OAPIF har fortsatt separat behörighetsprövning.

---

