# Lantmäteriet – reproducerbart stratifierat 50-paketsurval

**Datum:** 2026-12-05  
**Bas:** GitHub `main` commit `f19207bdce289098e15bfcb64c3b771095a9dce4`  
**Källmanifest:** `data/lantmateriet/lantmateriet_municipal_rotation_groups_v1.csv` (blob SHA `6b31b137ad91e0ac2769718e6da36efef7e8a33e`)  
**Urvalsfil:** `data/lantmateriet/lantmateriet_50_package_stratified_sample_v1.csv`

## Omfattning

50 unika kommunpaket: de 21 tidigare granskade behålls och 29 nya tillkommer. Urvalet täcker 21 tvåsiffriga kommunkodsprefix och 24 av 27 rotationsgrupper.

## Deterministisk urvalsregel

1. Behåll de 21 tidigare granskade koderna: 0114, 0187, 0461, 0480, 0488, 0584, 0586, 1284, 1421, 1472, 1473, 1480, 2029, 2080, 2082, 2326, 2380, 2514, 2580, 2581, 2582.
2. Gruppera återstående kommuner efter kommunkodens två första siffror. Detta är endast en regional spridningsproxy.
3. Välj en kommun per förekommande prefix: medianpaketet sorterat på ZIP-storlek stigande, med kommunkod som tie-break.
4. Välj ytterligare åtta från de åtta prefix som har flest återstående kommuner (tie-break: prefix stigande). Välj minsta ZIP-paket i första, tredje, femte och sjunde prefixet; största i andra, fjärde, sjätte och åttonde.
5. Sortera slutmanifestet efter kommunkod. Ingen slumpmässighet används.

## Stratifiering och begränsningar

- De tidigare 21 paketen behåller kända grannrelationer och delade identitetsfall från tidigare audit.
- ZIP-storlek ger en storleksstratifiering men är inte verifierad proxy för geometri- eller PostGIS-belastning.
- Tvåsiffrigt kommunkodsprefix ger regional spridning men bevisar inte geografiskt grannskap eller representativitet.
- Ingen verifierad nationell kommungräns-/adjacensdata användes. Nya kommuner anges därför inte som grannar. När auktoritativ geometri finns ska urvalet kompletteras med verifierade angränsande paket.
- Paketstorlekar är planeringsmetadata. SHA-256 och faktisk nedladdningsstatus ska verifieras mot aktuellt download_manifest innan audit.

## Avgränsning

Endast urvalsmanifest. Ingen ZIP hämtas, inget GeoPackage öppnas, ingen data ändras, ingen deduplicering, import, Azure-write, gallring, publicering eller schemaläggning utförs. Alla tidigare observationer och all proveniens ska bevaras.
