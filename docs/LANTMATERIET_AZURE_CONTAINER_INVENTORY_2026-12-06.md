# Azure-behållarinventering för Lantmäteriets fastighetsdata

**Datum:** 2026-12-06  
**Storage Account:** `stskogkolldata`  
**Underlag:** användarens Azure Portal-skärmbild av listan Behållare.

## Behållarinventering 2026-12-06 – Azure Portal

Användarens skärmbild av `stskogkolldata` → Behållare visar nio befintliga behållare. Samtliga visas med anonym åtkomstnivå **Privat** och läget **Tillgängligt**:

| Behållare | Senast ändrad (portalbild) | Anonym åtkomst |
|---|---|---|
| `logs` | 2026-11-04 20:31:50 | Privat |
| `kungjort-changes` | 2026-11-04 20:34:21 | Privat |
| `kungjort-raw` | 2026-11-04 20:34:10 | Privat |
| `metadata` | 2026-11-04 20:34:30 | Privat |
| `national-algdata` | 2026-11-18 22:35:04 | Privat |
| `police-events` | 2026-11-11 15:39:38 | Privat |
| `project-manager` | 2026-11-21 20:28:13 | Privat |
| `skogsstyrelsen-national-harvest` | 2026-11-28 20:36:54 | Privat |
| `viltdata-kill-statistics` | 2026-11-18 22:28:18 | Privat |

Ingen av de nio synliga behållarna är tydligt avsedd för Lantmäteriets Fastighetsindelning Nedladdning, vektor. `metadata` är generisk och ska inte återanvändas för GeoPackage-original eller nationella fastighetsreleaser utan uttryckligt arkitekturbeslut. Övriga behållare har separata namngivna ändamål.

### Rekommendation

Skapa en separat behållare med föreslaget namn `lantmateriet-fastighetsdata` för den beviljade nedladdningsprodukten LM2026/171968. Namnet är ett förslag, inte en redan skapad resurs. Behållare ska vara privat; anonym åtkomst ska inte aktiveras.

Innan skapande eller uppladdning ska vi:
1. fastställa avsedd uppdelning mellan originalpaket, staging, manifest och godkända kommun-/nationella releaser;
2. granska data-plane RBAC/ACL och ge minsta nödvändiga åtkomst till rätt arbetslaster;
3. kontrollera GitHub Actions OIDC-rollens principal och scope samt att befintliga workflows inte påverkas;
4. besluta om retention/versionering/immutability utifrån beslutet LM2026/171968 och GDPR-minimering.

Ingen behållare har skapats och inga befintliga behållare, behörigheter eller data har ändrats. Skärmbilden visar namn, senast ändrad, anonym åtkomst och status, men inte innehåll, RBAC/ACL, brandväggsregler eller fullständiga ändamål. OAPIF/Fastighetsindelning Direkt är fortsatt separat och omfattas inte av detta beslut.


## Komplettering 2026-12-06 – efterföljande containerprovisionering

Den ursprungliga tabellen ovan är en ögonblicksbild före skapandet och ska inte användas som aktuell containerlista. En senare Azure Portal-vy dokumenterad i `LANTMATERIET_AZURE_CONTAINER_DESIGN_2026-12-06.md` visar totalt tio containrar och att `lantmateriet-fastighetsdata` skapades 2026-12-06 11:13:56. Den nya containern visas som **Privat** och innehöll 0 objekt vid kontrollen.

Efterföljande IAM-vy dokumenterad i `LANTMATERIET_CONTAINER_IAM_INVENTORY_2026-12-06.md` visar två ärvda tilldelningar: prenumerationsägare och `skogskoll-github-actions` med Storage Blob Data Contributor från överordnad resurs. Den separata service principalen `skogskoll-lantmateriet` saknar ännu egen synlig container-scope-tilldelning. Detta behöver verifieras på nytt före RBAC-ändring eller testupload.

Ingen blobdata laddades upp genom containerprovisioneringen. Ingen custom role har tilldelats.
