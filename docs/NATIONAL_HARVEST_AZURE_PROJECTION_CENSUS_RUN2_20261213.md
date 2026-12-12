# Verifierad nationell Azure-projektionscensus #2 – 2026-12-13

## Bevis

- [PR #1350](https://github.com/dahlinrobert-lgtm/Skog/pull/1350) mergad, merge commit `a6b3fa839b6e18c186f58af87ed65806a57b2179`.
- Manuell [National harvest Azure projection census #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49036415814), run ID `49036415814`, på samma merge-SHA: `completed/success`. Syntetiska tester, dedikerad reader-login, read-only Azure-nedladdning, fryst snapshot-/manifest-/hashkontroll, experimentell census och enbart aggregerad artifactuppladdning passerade.
- Faktisk resultatartifakt [#16644415170](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49036415814/artifacts/16644415170) hämtad och avläst. GitHub rapporterar ZIP-digest `sha256:343074abaf1bde4f202cd2f5c2fa471b6facbcb33ebc70e874b67241a08c9d68`; artifaktens retention 1 dag (angivet utgångsdatum 2026-12-13).

## Aggregerat resultat

Fryst source snapshot `20261202T180727Z`, export-SHA256 `b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2`. `record_count=133809`; `unique_source_id_count=133809`; `projected=133799`, `invalid_source=8`, `other_rejected=2`. Invaliditetsorsaker: `Self-intersection=6`, `Nested shells=1`, `Hole lies outside shell=1`. **Båda tidigare ospecificerade avvisningarna har kod `invalid_projected_geometry=2`** (`diagnostic_version=projection-rejections/v1`). Areakvot projicerad/geodetisk min `0.9991721491950173`, max `1.0034055619324649`.

Kodens `invalid_projected_geometry` avser en kombinerad efterkontroll: tom projicerad geometri, `not is_valid`, icke-finita bounds eller icke-positiv projicerad area. **Detta resultat isolerar inte vilken av dessa som slog till.** Historisk original-CRS är inte oberoende verifierad: `source_crs_assumption=EPSG:4326`, `historical_crs_verified=false`, `serving_approved=false`. Ingen automatisk lagning, benchmark-approval, produktionsmonitor, larm, kundvisning eller Azure-skrivning.

## Nästa konkreta arbetssteg

Inför en separat och strikt sanerad **experimentell** underklassificering av `invalid_projected_geometry` med fasta kodvärden och explicit prioritet, utan rå geometridata, koordinater, identifierare eller undantagsmeddelanden i rapport eller logg. Låt existerande projektion, fail-closed-grind och `serving_approved=false` vara oförändrade. Lägg syntetiska tester för alla efterkontroller, kontrollsummering och hemliga testvärden. Kör sedan samma manuellt bekräftade read-only-workflow på fryst snapshot igen och verifiera 133809/133799/8/2 och den aggregerade orsaksfördelningen.

Parallellt måste historisk export- och respons-CRS styrkas med oberoende proveniens. **Ingen** härledd meterrutebenchmark eller fastighetsserving får aktiveras enbart utifrån rimliga areakvoter. Samordna uppdatering av `AI_HANDOVER.md`, `SKOGSKOLL_SOURCE_STATUS.md` och `SKOGSKOLL_DATA_OVERVIEW.md` separat för att undvika parallella dokumentkonflikter.
