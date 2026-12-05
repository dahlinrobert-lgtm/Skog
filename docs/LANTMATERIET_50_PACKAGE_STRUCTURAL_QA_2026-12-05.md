# Lantmäteriet – strukturell QA av 50 kommunpaket

Datum: 2026-12-05  
Schema: v1  
PR som korrigerar outrett-relationsregeln: [#979](https://github.com/dahlinrobert-lgtm/Skog/pull/979), mergad i commit `9d194c75b00e3efe890b8e5df96176fc5e68dd46`.

## Resultat

| Kontroll | Resultat |
|---|---:|
| ZIP-paket i urvalet | 50 |
| Storlek matchar manifest | 50/50 |
| SHA-256 matchar manifest | 50/50 |
| ZIP CRC | 50/50 |
| Exakt ett GeoPackage i arkivroten | 50/50 |
| SQLite integrity_check | 50/50 `ok` |
| Schema v1 / sju lager | 50/50 |
| Paket med strukturell status `complete` | 50/50 |
| Totalt antal lagerrader | 5 930 912 |
| Orphan-rader i outrett-information | 0 |
| Outrett-polygoner utan relation | 0 |
| En-till-en-avvikelser | 0 |

KN0684 passerar nu. Den null-refererade `fiskesamfällighet`-polygonen kräver inte outrett-relation; relationstvånget gäller de två explicita outrett-objekttyperna.

## Urval

Paketkoder: 0114, 0123, 0183, 0187, 0331, 0461, 0480, 0482, 0488, 0582, 0584, 0586, 0680, 0684, 0765, 0834, 0840, 0980, 1082, 1276, 1280, 1284, 1380, 1421, 1444, 1461, 1472, 1473, 1480, 1780, 1783, 1880, 1884, 1904, 2029, 2034, 2080, 2082, 2182, 2282, 2309, 2326, 2380, 2409, 2418, 2506, 2514, 2580, 2581, 2582.

## Metod och reproducerbarhet

ZIP-filerna hämtades read-only via Microsoft Graph med drive/item-identiteter från OneDrive-listningen. Originalfilerna ändrades inte. Manifestet innehåller 290 kommunposter; kontrollen matchade de 50 filer som faktiskt låg i `validation-sample`.

Filstorlek och SHA-256 jämfördes mot manifestet. Varje ZIP testades med CRC och GeoPackage extraherades till en temporär katalog. SQLite öppnades read-only och kontrollerades med `PRAGMA integrity_check`. Lageruppsättning, kolumnordning/-typer, GeoPackage-geometri-/SRS-metadata och outrett-relationer kontrollerades mot schema v1 och reglerna i den hämtade main-versionen av `scripts/validate_lantmateriet_fastighetsindelning_gpkg.py`.

**Viktig begränsning:** denna körning använde en isolerad lokal runner som reproducerade validatorns kontrollogik från den hämtade main-källfilen och schemat. Det var inte en byte-identisk Git-checkout eller en direkt import/körning av repo-modulen. Det är därför en lokal strukturell QA med tydlig källkoppling, inte en CI-körning av de 50 dataleveranserna. Full reproducerbar omkörning med exakt checkout återstår.

## Geometrisk QA

Inte utförd i denna körning. Den tillgängliga Python-miljön hade NumPy 2.3.5 och Shapely 2.1.2; projektets pin är NumPy 2.3.5 och Shapely 2.2.0. Geometrisk QA ska vänta tills rätt miljö har verifierats.

## Ändringar och säkerhetsgränser

Ingen källdata eller OneDrive-originalfil ändrades. Ingen geometri reparerades, unionerades eller förenklades. Ingen deduplicering, import, Azure-skrivning, gallring eller kundpublicering utfördes.
