# Privat fastighetsindex – samlad arkitekturbedömning 2026-12-14

Status: **syntetisk arkitekturrekommendation, inget produktionsbeslut**. Underlag: main-versioner av `scripts/private_property_versioned_index.py`, `scripts/private_property_sqlite_selective_probe.py`, `scripts/private_property_streaming_probe.py`, `scripts/private_property_streaming_benchmark.py` samt tester och GitHub Actions-logg från [PR #1457](https://github.com/dahlinrobert-lgtm/Skog/pull/1457), [CI 49348369177](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49348369177). PR #1457 är mergad i main (merge SHA `2bf24bc78067381ae77cb8324b46548e93c11215`). Detta dokument är en analys av redan verifierade körningar och kod; inga nya tester genomfördes för dokumentationsändringen.

## Resultat och mätdefinitioner

`python -m unittest -v tests.test_private_property_streaming_probe`: **24/24 OK** enligt jobbloggen. Benchmarken körde **200 000 syntetiska rader totalt**, 100 000 vardera i kommun 2580 och 2582. Fyra separata läsarprocesser i följden JSON/SQLite/SQLite/JSON, med tre sökfall tre gånger per process och paritet för fyra kärnresultatfält i alla nio sökningar. Medelvärden nedan är medel av **två processvärden per metod**, inte konfidensintervall eller oberoende produktionslastprov.

| Mått | JSON | SQLite |
|---|---:|---:|
| Peak VmHWM, MiB (process 1 / 2) | 548.500 / 548.473 | 31.074 / 31.031 |
| Peak VmHWM, MiB (medel) | 548.4865 | 31.0525 |
| Samtliga sökningar median, ms (process 1 / 2) | 1522.483 / 1481.261 | 995.482 / 992.711 |
| Medianmedel, ms | 1501.872 | 994.0965 |
| Första sökning, ms (process 1 / 2) | 1545.652 / 1561.330 | 1006.068 / 994.493 |
| Originalkatalog | 101 067 119 byte | Originalet bevaras |
| Experimentell SQLite-projektion | – | 174 268 416 byte |

I detta prov är minnespeak cirka **94,3 % lägre** och medianmedel cirka **33,8 % lägre** för SQLite. Dessa är metodspecifika, färska subprocesser, inte samlokaliserad RSS. SQLite-mätningen inkluderar varje gång strömmande SHA-256, privat snapshotkopiering, snapshot-hash, SQL integrity_check, census och proveniens. Byggandet av projektionen och `freeze()` exkluderas från läsarmätningen. OS-cache okontrollerad, endast två processer per metod och nio sökningar/process; rapportens p95 är i praktiken max för n=9. Det finns ingen fullständig API-kontraktsparitet, concurrency-, flerkommun-, autentiserings- eller produktionsevidens.

## Kodobservation och arkitekturval

**Nuvarande JSON-läsare:** `SyntheticIndexStore.current()` läser pekare, manifest och hela katalogen, kontrollerar hash, avkodar hela JSON och validerar scope, release, census och proveniens vid varje sökning. Detta förklarar högt minnesbehov och en återkommande O(N)-kostnad i det syntetiska experimentet; den är samtidigt den nuvarande kompletta valideringsgrinden.

**Experimentell SQLite-läsare:** separat projektion med `lookup_key(code,tract,block,unit)` och `lookup_reference(ref,ordinal)` ger selektiv sökning men verifierar fortfarande *hela* originalkatalogens bytes via strömmande SHA-256 vid varje sökning. Dessutom hashkontrolleras hela SQLite-källan, snapshot kopieras och verifieras, och SQLite integrity_check/census/proveniens körs. Alltså är dagens förbättring främst minnestopp, inte en O(1)- eller ren indexlookup-latens. Vid 200k är nästan 1 sekund per anrop fortfarande dyrt. SQLite-derivatets extra diskåtgång och prestanda vid flera samtidiga läsare är ej utredd.

**Rekommendation:** behåll JSON-katalogen som versionsbundet original/auktoritativt historiskt underlag. Välj den *isolerade SQLite-projektionen som kandidat* för ett framtida serving-index, **inte som beslutad produktionslösning**. Ingen automatisk migrering eller ändring av nuvarande `SyntheticIndexStore` eller kund-API. Varken Azure Functions/Container Apps, cache, minnesklass eller kundvisning beslutas nu.

## Öppna säkerhetsgrindar före produktionsbeslut

1. **Autentiserad rot och versionsbindning.** `freeze()` skapar en tuple med fem digests/version från en betrodd syntetisk byggare. Det är ingen fristående autentiserad trust root eller rättighetsauktoritet. Fastställ skyddad versionspekare/manifest, verifierbar derivatbindning, rättigheter och en fullständig atomic release-/revocation-policy innan optimeringar. En lokalt omräknad hash eller seal duger inte. Ingen automatisk fail-open vid saknad/motsägande metadata.
2. **Full paritet och fullständighet.** Testa komplett privat API-kontrakt, all status-/reason-semantik, tvärkommunreferenser, olösta features, mångrepresentation, truncation/limits, partiellt eller utgånget scope, frånvarande kommun och negativa svar. En ofullständig körning får aldrig tolkas som borttagning eller negativt sakresultat; första baslinjen får inte ge historiska larm.
3. **Snapshot- och samtidighetsgräns.** Demonstrera säker återanvändning av exakt verifierad, privat, skrivskyddad snapshot med bunden aktiv version; parallella läsare; källbyte mitt i sökning; processkrasch/rollback; manipulation med samma identitet och WAL/hårda länkar/symlinks enligt hotmodell. Invalidera vid versionsbyte och rättighetsåterkallelse. `immutable=1` på privat kopia är inte bevis på skydd mot en process med samma skrividentitet.
4. **Prestanda och ekonomi.** Jämför kall start, verifiering och snapshotbyggnad *inklusive byggaren*, varm återanvändning, minne och disk under flera kommuner/samtidiga användare, indexbyggtid, I/O och 95:e percentilen på upprepade identiska frågor. Håll OS-cache och processordning kontrollerade. Uppmätt syntetisk peak på cirka 31 MiB får inte översättas direkt till en Azure-SKU.
5. **Källdata och kommersiell gräns.** Syntetisk lokal fixture säger inget om nationell täckning, verklig fastighetsdatarätt, autentiserad kundåtkomst eller produktion. Lantmäteriets tekniska tillgång ska hållas åtskild från tillåtna användningar och kundvisning. Ingen riktig fastighetsdata, molnskrivning eller kundpublicering i denna fas.

## Nästa konkreta arbetssteg

Efter att detta dokument granskats och mergats: gör på separat testbranch **en begränsad syntetisk offline-design/proof för återanvändbar verifierad snapshot och version-invalidation**, med negativtester för versionsväxling, ändrat original/SQLite, avbruten byggnad, nekad åtkomst före IO och samtidiga läsare. Mät både engångskostnad och varm lookup separat. Kräv uttryckligt nytt beslut inför produktionsintegration, Azure, riktig data eller ny behörighetsmodell. Dokumentera utfallet i `docs/AI_HANDOVER.md` och relevant prestandaprotokoll; verifiera CI innan påstående om fungerande implementation.
