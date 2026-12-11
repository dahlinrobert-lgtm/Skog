## 2026-12-11 – Offlineåterställning: CLI-importfel i PR #1281 och korrigering

End-to-end-körningen [#48888927173](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48888927173) i PR [#1281](https://github.com/dahlinrobert-lgtm/Skog/pull/1281) nådde återställningssteget efter att arkivrevision, enhetstester och benchmark passerat. Direkt CLI-körning misslyckades dock eftersom Python satte sys.path[0] till scripts/, så paketimporten scripts.audit_national_archive inte hittades. Ingen full export skapades och återställningen är inte verifierad mot hela payloadkedjan ännu.

En separat fix-branch lägger till reporoten explicit i importvägen före interna paketimporter och ett subprocess-regressionstest som kör CLI-filen direkt. Testet kräver att importen fungerar och att en tom syntetisk arkivkatalog ger ett strukturerat failed_closed-JSON-resultat i stället för ett importfel. Inga produktionsdata, snapshots, Azure/OneDrive eller kundvisning ändras.

**Nästa steg:** kör PR-CI för importfixen; när den är grön, kör om end-to-end-steget och verifiera faktisk export med 133 809 poster och canonical SHA-256 9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325.

---

## Status efter PR #1280 (2026-12-11)

Återställarskriptet och dess enhetstester är mergade i [PR #1280](https://github.com/dahlinrobert-lgtm/Skog/pull/1280). PR-CI [#48888028265](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48888028265) passerade enhetstesterna och den separata read-only-arkivrevisionen. Det bekräftar integriteten i arkivkedjan och återställarens isolerade logik, men körningen anropade ännu inte själva fulla exportfunktionen mot payloads.

En uppföljningsändring lägger till full offlineexport i temporär runnerkatalog, med kontroll av rapportstatus, filskapande, postantal och canonical SHA-256. Endast rapporten ska sparas i artifact; den fullständiga JSON-exporten ska inte publiceras eller långtidslagras av workflowet.

# Nationell offlineåterställning av planerade avverkningsanmälningar

## Syfte

Återställ ett fullständigt, lokalt analysunderlag från den befintliga daterade full-/deltakedjan när Skogsstyrelsens live-tjänst inte kan nås. Funktionen är fristående från produktionsmonitorn och skapar inga larm, snapshots eller kundpubliceringar.

## Körning

Från repots rot:

```bash
python scripts/restore_national_archive.py \
  --data-dir data/national \
  --output /tmp/skog-national-restore-20261202.json
```

På Windows kan en valfri lokal analyskatalog användas som output. Exportfilen får inte ligga under `data/national`. Befintlig outputfil skyddas; `--overwrite` krävs uttryckligen för att ersätta den.

## Kontrollkedja

1. Kör befintlig `audit_national_archive.audit_archive`, inklusive manifestets gzip-byteantal/SHA-256 och full-/deltakedjans återspelning.
2. Återspela arkivet med `monitor_national.read_archive_rows`; ingen parallell snapshotmotor introduceras.
3. Kontrollera att manifestet är `complete`, anger nationell scope och pekar på exakt återspelad kedje-head.
4. Kontrollera `latest_complete_state`-pekare, canonical SHA-256 och postantal.
5. Skriv först därefter en atomisk JSON-export utanför källarkivet.

Vid fel avbryter verktyget fail-closed. Det hoppar inte över skadade snapshots eller delta och skriver aldrig tillbaka till arkivet.

## Avgränsning och evidens

Arkivets dokumenterade senaste kompletta observation är snapshot `20261202T180727Z`, med 133 809 poster. Det är en observation från 2026-12-02, inte en livebild från dagens datum. Verktyget läser de data som finns i den checkout som körs; det hämtar inte Skogsstyrelsen, OneDrive eller Azure.

`prepare_national_harvest_event_pilot.py` är fortsatt en separat avgränsad Luleå/Boden-pilot. Den nya återställaren exporterar hela rekonstruerade tillståndet och ändrar inte pilotens urvalsregler.

## Säkerhetsgränser

- Ingen nätverksåtkomst eller källhämtning.
- Inga ändringar av `data/national/`, snapshots eller manifest.
- Inga Azure-/OneDrive-skrivningar.
- Ingen larmgenerering, historikändring eller kundpublicering.
- Exporten är ett analysderivat; originalarkivet är fortsatt auktoritativt.
