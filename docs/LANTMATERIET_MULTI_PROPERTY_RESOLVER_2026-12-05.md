# Lantmäteriet 2026.12 – multi-property resolver interface

**Status:** read-only CLI/JSON-prototyp; inte HTTP-server, produktions-API eller kundfunktion.  
**Bygger på:** `scripts/resolve_lantmateriet_property.py` och dess manifest-/ZIP-verifiering.  
**Rättighetsgrind:** teknisk åtkomst ger inte i sig rätt till kommersiell vidareförädling eller kundvisning. Beslut LM2026/171968 gäller den beskrivna Nedladdning, vektor-produkten; andra åtkomstvägar kräver separat prövning.

## Kontrakt

Indata är ett JSON-objekt med:
- `municipality_codes`: obligatorisk, explicit, unik lista av paketkoder som ska ingå i varje fråga.
- `requests`: obligatorisk lista med en post per fastighetsfråga.
- Varje post har `id` (valfritt), `designation` med exakt `kommunkod`, `trakt`, `block`, heltalsfältet `enhet`, och valfritt `selected_reference`.

Ingen fri textbeteckning parsas. Ingen normalisering görs. Om den officiella 2026.12-beteckningsgrammatiken verifieras senare kan en separat inmatningsadapter läggas till utan att ändra källresolvern.

Exempel:
```json
{
  "municipality_codes": ["2580", "2582"],
  "requests": [
    {"id": "property-1", "designation": {"kommunkod": "2580", "trakt": "TEST", "block": "1", "enhet": 7}},
    {"id": "property-2", "designation": {"kommunkod": "2580", "trakt": "ANNAN", "block": "2", "enhet": 8}}
  ]
}
```

Körning:
```bash
python -m scripts.resolve_lantmateriet_properties --input requests.json --manifest download_manifest.csv --archives-dir ./archives --output result.json
```

## Statusmodell

Radstatus:
- `resolved`, `selected`, `ambiguous`, `not_found`, `missing_reference`: frågan kunde behandlas; kandidat-/referensstatusen kommer från den befintliga resolvern.
- `invalid_input`: felaktiga eller ofullständiga strukturerade fält.
- `package_unavailable`: paket saknas i manifestet, har ej status downloaded eller arkivfilen saknas/kan inte läsas.
- `package_invalid`: storlek, SHA-256, ZIP CRC, GeoPackage-schema eller annan verifierad paketintegritetskontroll fallerar.
- `failed`: gemensam manifest-/scopekonfiguration är ogiltig eller ett oväntat fel inträffar; felet redovisas och blir aldrig `not_found`.
- Ett explicit `selected_reference` som inte finns bland kandidaterna klassificeras som `invalid_input`, inte som paketfel.
- Klassificeringen bygger på separata undantagstyper, inte på textmatchning i felmeddelanden. Generiska `ValueError` och andra okända fel blir `failed`, inte automatiskt `package_invalid`.

Batchstatus:
- `complete`: samtliga rader behandlades, även om en fastighet fick `not_found` eller `ambiguous`.
- `partial`: minst en rad behandlades och minst en rad hade indata-/paket-/tekniskt fel.
- `failed`: ingen rad kunde behandlas eller batchens gemensamma scope/JSON-kontrakt är ogiltigt.

Ett tekniskt fel blir aldrig `not_found`. Varje rad innehåller sitt eget resultat eller fel. Samtliga frågor använder samma explicit angivna paketmängd och den befintliga resolvern verifierar hela mängden innan ett radresultat skapas. Kandidater och alla polygon-, punkt- och linjerepresentationer behålls; etiketter och attribut förblir exakta. Proveniens med paketkod, arkivhash, lager och FID bevaras. Ingen feature slås ihop eller dedupliceras.

## Avgränsningar

- Ingen HTTP-server, databasmodell eller ny lagringsarkitektur.
- Ingen geometri läses eller ändras.
- Ingen import, Azure-write, gallring, kundpublicering eller kommersiell aktivering.
- Ingen officiell beteckningsparser eller nationell unikhetsgaranti.
- Ingen grannrelationsberäkning och inget juridiskt gräns-/ägandepåstående.
- Outrett-objekt utan matchande strukturerade komponenter kan inte lösas genom denna inmatningsmodell och redovisas inte genom gissning.

## Tester

Syntetiska tester täcker flera frågor, resolved/not_found, ambiguous och explicit val, invalid_input, package_unavailable/package_invalid, partiell batch, gemensamt scope, felaktigt explicit referensval, okända resolverfel, ogiltig manifestkonfiguration och oförändrad indata. Integration med riktiga kommunpaket är fortsatt samma ansvar och verifieringskrav som i den underliggande resolverpiloten.

Statusklassificeringen har separata undantagstyper i resolvermodulen. Manifest-/scopefel blir `failed`, otillgängliga paket blir `package_unavailable`, verifierade integritetsfel blir `package_invalid` och felaktigt explicit kandidatval blir `invalid_input`. Okända undantag klassificeras inte som paketkorruption.
