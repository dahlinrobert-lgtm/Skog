# NVR – read-only flerdagars frånvarokontroll

## Syfte och gräns

`scripts/audit_nvr_multiday_absence.py` analyserar lokalt tillgängliga, arkiverade NVR-dagobservationer och räknar hur många kompletta, jämförbara observationer ett tidigare observerat `DjurID` saknas i. Verktyget är diagnostik, inte en produktionspipeline.

- Läser endast `daily-observation/runs`.
- Ändrar inte råexporter, djurpostexporter, manifest, historiska checkpoints eller produktionsdata.
- Skapar en separat JSON-rapport.
- Skapar aldrig `MISSING`, borttagningshändelser, kundaviseringar eller produktionsimport.
- Frånvaro betyder endast att ID:t inte fanns i ett visst godkänt uttag. Det bevisar inte radering, avbokning, avslutad olycka eller orsak.

## Godkännandegrind per körning

En körning räknas endast om verktyget kan verifiera allt följande:

1. Exakt en djurpostmanifestfil och en råmanifestfil hittas i körningens förväntade mappstruktur.
2. `audit/comparison.json` anger `status=identical`, `comparison.byte_identical=true`, `read_only=true` och `production_import_performed=false`. Fältet `byte_identical` ligger i objektet `comparison`, inte på JSON-filens rotnivå.
3. Båda manifesten anger HTTP 200, fullständig valideringsräknare, kolumner, filnamn, byteantal och SHA-256.
4. Rå- och djurpostmanifesten har samma källa, år, filter, kolumnschema, radantal och SHA-256.
5. Båda CSV-filerna finns, har rätt byteantal och SHA-256, och filerna är byte-identiska.
6. Djurpost-CSV avkodas som UTF-8 med BOM eller Windows-1252. En unik avgränsare måste ge manifestets exakta kolumnordning. Ett avslutande tomfält accepteras endast om både rubrik och varje datarad har exakt samma enda tomma slutfält. Antal fält per rad, förväntat radantal samt icke-tomma och unika `DjurID` kontrolleras.

Körningar som inte passerar grinden avvisas och redovisas i `rejected_runs`. De får inte öka eller nollställa frånvarostreaken. Scope-byte startar en ny baslinje; ID-frånvaro i den nya scopen räknas inte innan ID:t har observerats där.

## Klassificering

- `PRESENT`: ID:t finns i komplett observation.
- `FIRST_ABSENCE`: första godkända frånvaron efter en observation där ID:t fanns.
- `PERSISTENT_ABSENCE`: minst 3 godkända frånvaroobservationer efter senaste närvaro.
- `LONG_TERM_ABSENCE`: minst 7 godkända frånvaroobservationer efter senaste närvaro.
- `RETURNED`: ID:t återkommer efter en aktiv frånvaroperiod; den avslutade perioden bevaras i `closed_episodes`.
- `UNANCHORED_ABSENCE`: ID:t saknas men ingen tidigare närvaro finns i godkänd jämförbar historik.
- `UNANCHORED_SCOPE_BASELINE`: första observationen i en ny scope saknar ID:t; ingen frånvarostreak startas.

Streaken räknar godkända observationer, inte kalenderdagar. En avvisad körning mellan två godkända observationer ökar inte räknaren. Trösklarna är diagnostiska och innebär inte att en olycka är avslutad.

## Körning

Synka/kopiera OneDrive-arkivet lokalt och ange katalogen `daily-observation/runs`:

```powershell
python scripts/audit_nvr_multiday_absence.py `
  --runs-root "C:\path\to\Skogskoll\viltolycka_NVR\daily-observation\runs" `
  --djurid 793921 `
  --output "C:\path\to\NVR-analysis\djurid-793921-absence-report.json"
```

Rapporten innehåller använda kompletta observationer, avvisade körningar med orsak, tidslinje, aktiv frånvaroperiod och bevarade avslutade perioder. CSV-tolkningen anpassas till manifestet; godtyckliga extra fält tas inte bort. Använd inte rapporten som produktionsinput.

## Tester och avgränsningar

Regressionstester finns i `tests/test_audit_nvr_multiday_absence.py` och körs i `.github/workflows/police-nvr-matching-tests.yml`. De täcker frånvaroklassificering, tyst baslinje, återkomst, scope-byte, avvisad körning, checksumma, UTF-8/Windows-1252, avgränsardetektering samt konsekvent respektive inkonsekvent avslutande tomfält.

Verktyget är avsiktligt lokalt och läser inte OneDrive API direkt. En användare måste först synka eller kopiera arkivet. Det publicerar inga NVR-rådata till GitHub.
