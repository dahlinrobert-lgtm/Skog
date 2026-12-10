# Lantmäteriet – grupp 1 avgränsad read-only torrkörning

**Status:** Implementerad på separat PR-branch; inte körd mot Lantmäteriets asset-URL:er.  
**Omfattning:** Grupp 1 i `data/lantmateriet/lantmateriet_municipal_rotation_groups_v1.csv` (10 hela kommunpaket).

## Säkerhetsgräns

Körningen hämtar en färsk komplett STAC-inventering och väljer exakt de tio kommunkoderna i gruppmanifestets grupp 1. Den använder HTTPS GET mot den uttryckligt tillåtna asset-host som redan används av den godkända Luleå/Boden-piloten. Paket hämtas till en temporär katalog, ZIP-/GeoPackage-valideras och genomgår read-only geometrisk QA. Katalogen tas bort när processen avslutas.

- Högst 80 MiB per paket och 192 MiB sammanlagt.
- Exakt 10 kommunkoder från gruppmanifestet; inga manuella kodlistor.
- Inventeringen måste ha exakt täckning mot SCB:s 290 kommunkoder.
- Samtliga tio paket måste passera strukturell och geometrisk QA för totalstatus `complete`.
- Rapporten innehåller endast kommunvisa aggregat, storlek, SHA-256 och sanerade QA-fält; inga asset-URL:er, lokala sökvägar, feature-ID:n eller källidentiteter.
- Ingen artifact-upload, beständig lokal fil, Azure-write, kommunpekare, databasimport, arkivändring eller kundpublicering.
- Fel stoppar körningen. Tidigare kommunversioner påverkas inte.

## Manuell körning

GitHub Actions → **Lantmäteriet group-1 bounded read-only dry-run** → branch `main` efter merge → `confirm_download=true`.

Denna input är en operatörsgrind för en enstaka nedladdning och QA. Den är inte ett nytt rättighetsbeslut. Innan körning måste ändamål, Lantmäteriets villkor och att enbart temporär bearbetning utan beständig lagring är tillåten vara bekräftade.

## Resultat och nästa steg

En lyckad körning ska rapportera tio validerade kommunpaket och noll beständiga filer/Azure-skrivningar/aktiva versionsändringar. Därefter kan gruppbelastning jämföras med ZIP-planeringen: total hämtningstid, faktisk nedladdad storlek, GeoPackage-radantal och QA-tid. Rapporten är inte en produktionsrelease.

Efter grupp-1-piloten utvärderas resterande 26 grupper separat. Lagring, retention, gallring, kommersiella rättigheter och kundvisning måste vara klarlagda innan någon beständig import eller kommunversionsrotation aktiveras.
