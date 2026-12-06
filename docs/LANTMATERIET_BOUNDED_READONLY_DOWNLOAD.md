# Lantmäteriet – avgränsad read-only ZIP-hämtning

**Status:** Implementerad som separat, ännu ej CI-verifierad adapter. Standardläget är planering utan nätverksanrop. Ingen körning mot Lantmäteriets asset-URL:er har gjorts.

## Flöde

1. Läs en komplett STAC item-inventering sparad som JSON från den befintliga discoverymodulen. Inventeringen måste ha `status=complete`, rätt `item_count`, exakt täckning mot SCB:s 290 kommunkoder och inga dubbletter/okända ID:n.
2. Välj uttryckligen en eller två kommunkoder. Item-ID används som kommunkod endast eftersom den befintliga coverage-auditen redan verifierar exakt fyra-siffriga item-ID:n mot SCB-registret.
3. Välj den enda asset som har `key=data` och rollen `data`. Asset måste ha MIME-typ `application/zip`, positiv `file:size`, HTTPS-href och en explicit allowlistad host.
4. Planen begränsas av max 64 MiB per paket och 128 MiB totalt som standard. Överskridande, saknad storlek, flera assets, saknad kommun eller ofullständig inventering stoppar körningen.
5. Standardläget skriver endast en plan och gör noll nätverksanrop. Faktisk GET kräver både `--download` och `--confirm-authorized-download`, explicit `--allowed-host` och uttryckliga kommunval.
6. Hämtningen använder endast HTTPS GET, ingen STAC Basic-auth eller Azure-credential skickas till assetservern. Redirect till annan origin, annan port än 443, fel storlek eller avvikande stödd SHA-256-checksumma avvisas.
7. Paket skrivs exklusivt i en temporär katalog, skickas till befintlig `validate_archive()`, och katalogen tas bort när körningen avslutas. Inga beständiga paket, Azure writes, aktiva versioner eller kunddata skapas.

## Viktiga begränsningar

- Adapter antar inte en asset-host. Host måste anges explicit och får inte härledas från godtycklig STAC-href.
- Endast STAC checksumformat SHA-256 hex, `sha256:<hex>` eller multihash `1220<hex>` stöds. Om checksumma finns i annat format stoppar adaptern hellre än att ignorera den.
- Valideraren kontrollerar ZIP CRC, GeoPackage SQLite-integritet, schema och outrett-relation. Geometrisk giltighet/semantik är fortsatt separat QA.
- Den befintliga STAC item-inventeringen skriver i dag inte href till sin konsolrapport. Adapterinmatningen måste därför vara den kompletta discovery-resultat-JSON:en, inte den avidentifierade konsolutskriften.
- En lyckad teknisk GET är inte ett nytt rättighetsbeslut. `--confirm-authorized-download` är en operatörsgrind, inte ett automatiskt bevis på rättslig grund, retention eller bolagsövergång.

## Körning

Planering utan nätverksanrop:

```bash
python -m scripts.lantmateriet_bounded_readonly_download \
  --inventory stac-inventory.json \
  --municipality-code 2580 --municipality-code 2582 \
  --allowed-host <verifierad-asset-host>
```

Faktisk hämtning får inte göras förrän asset-host, ändamål, villkor och ephemeral retention har verifierats och uttryckligen godkänts:

```bash
python -m scripts.lantmateriet_bounded_readonly_download \
  --inventory stac-inventory.json \
  --municipality-code 2580 --municipality-code 2582 \
  --allowed-host <verifierad-asset-host> \
  --download --confirm-authorized-download
```

Ingen workflow eller schemaläggning aktiveras av denna adapter. Den använder inte Azure. Nästa steg efter CI är att testa planeringsläget med en sparad, komplett STAC-inventering och därefter bedöma om en uttryckligt godkänd tvåkommuners ephemeral download ska köras.
