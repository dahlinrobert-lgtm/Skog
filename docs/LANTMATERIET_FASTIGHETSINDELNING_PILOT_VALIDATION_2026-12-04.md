# Lantmäteriet Fastighetsindelning – pilot efterkontroll 2026-12-04

## Omfattning
Read-only kontroll av de uppladdade kommunpaketen för Luleå (2580) och Boden (2582). Ingen import, Azure-skrivning, Supabase-ändring eller kundpublicering genomfördes.

## Resultat

| Kontroll | Luleå 2580 | Boden 2582 |
|---|---:|---:|
| ZIP CRC | Godkänd | Godkänd |
| GeoPackage-filer i ZIP | 1 | 1 |
| SQLite integrity_check | ok | ok |
| Lager | 7/7 | 7/7 |
| Lager-/geometrimetadata | Godkänd | Godkänd |
| Totalt antal lagerposter | 208 930 | 113 839 |
| Outrett-rader kopplade till polygon | 713/713 | 501/501 |
| Orphan-referenser | 0 | 0 |
| Nullreferenspolygoner utan outrett-relation | 0 | 0 |

## Viktig verifieringsgräns
Detta var en oberoende read-only kontroll som återger validatorns centrala ZIP-/SQLite-/relationskontroller. Det mergade repository-scriptet `scripts/validate_lantmateriet_fastighetsindelning_gpkg.py` kördes inte direkt mot paketen. Tidigare manuella kontroller har separat verifierat fältordning/datatyper och geometri-validitet. Denna kontroll säger inget om topologisk eller juridisk gränsriktighet.

## Nästa steg
1. Kör repository-scriptet direkt mot båda ZIP-filerna.
2. Bygg syntetiska tester för atomisk kommunvis publicering, ofullständigt paket och rollback till senaste godkända version.
3. Fortsätt hålla Azure-write, nationell import och kundpublicering avstängda tills rättighets- och GDPR-grindarna är beslutade.
