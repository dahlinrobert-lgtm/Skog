# Azure-verifiering för Lantmäteriets fastighetsdata

**Datum för portalbild:** 2026-12-05 23:19 (filnamnets tidsstämpel).  
**Storage Account:** `stskogkolldata`  
**Syfte:** jämföra Azure-miljön med den beviljade ansökan för Fastighetsindelning Nedladdning, vektor, LM2026/171968.

## Sammanfattning

Tre centrala ansökningsvärden bekräftas visuellt i Azure Portal:

| Krav | Observerat värde | Status |
|---|---|---|
| Kontotyp | StorageV2 (general purpose v2) | Bekräftat |
| Region | `swedencentral` / Sweden Central | Bekräftat |
| Redundans | LRS / lokalt redundant lagring | Bekräftat |

Ytterligare observerade inställningar:

- Anonym blobåtkomst: inaktiverad.
- Blobversionering: aktiverad.
- Blob soft delete: 14 dagar.
- Container soft delete: 14 dagar.
- TLS minimum: 1.2.
- Secure transfer required: aktiverad.
- Offentlig nätverksåtkomst: aktiverad, åtkomst från alla nätverk.
- Storage account key access: aktiverad.
- Infrastrukturkryptering: inaktiverad.
- Privata slutpunktsanslutningar: 0.
- HNS: inaktiverat.

## Tolkning

StorageV2, Sweden Central och LRS motsvarar de tre uttryckliga infrastrukturvärden som dokumenterats i den beviljade ansökan. Bilden visar också att anonym blobåtkomst är avstängd.

Bilden visar däremot inte att fastighetsmaterialets behållare har separat och begränsad åtkomst. Kontots nätverksåtkomst är öppen för alla nätverk, även om anonym blobåtkomst är avstängd. Åtkomst med lagringskontonyckel är aktiverad. Detta är inte i sig bevis på obehörig åtkomst eller offentlig läsning, men det kräver en separat säkerhetsgranskning.

## Vad som ännu inte är verifierat

1. Vilka behållare som finns och om en särskild fastighetsbehållare redan har skapats.
2. Behållarspecifika RBAC-tilldelningar och eventuella ACL:er.
3. GitHub Actions OIDC-identitetens aktuella principal, roll och scope.
4. Vilka befintliga workflows som är beroende av publik nätverksåtkomst eller Shared Key.
5. Azure-avtalspart och relevanta underbiträden i förhållande till villkoren.
6. Faktisk uppladdning, versionskedja och återställning av fastighetsdata.

## Rekommenderad åtgärdsordning

1. Läs/inventera behållare och behörigheter utan skrivåtgärder.
2. Identifiera eller planera separat behållare för Fastighetsindelning Nedladdning, vektor.
3. Kartlägg minsta nödvändiga åtkomst för GitHub Actions och framtida backend.
4. Bedöm nätverksbegränsning och Shared Key-avstängning först efter beroendeanalys.
5. Utforma immutable original, kommunvisa versioner, manifest, SHA-256 och fail-closed publicering.
6. Testa restore och åtkomst i en avgränsad icke-produktionsmiljö innan någon nationell payload laddas upp.

**Ändringsspärr:** inga Azure-inställningar, RBAC-roller, nycklar, nätverksregler eller befintliga behållare ändras som del av denna verifiering.

## Rättighetsavgränsning

Detta underlag gäller endast den tekniska miljön för den beviljade nedladdningsprodukten LM2026/171968. Fastighetsindelning Direkt (OAPIF) är en separat produkt och dess behörighets-/rättighetsprövning påverkas inte av denna kontroll.
