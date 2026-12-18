# Skogssikt F1R – separat Windows-verifierare: distributionsmanifest och bootstrapgrind

2026-12-18. Bas: [#1728](https://github.com/dahlinrobert-lgtm/Skog/pull/1728), mergad `634b85802b0649c29a16ba7358005b8cb410bb2e`. [PR UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50342255243) och [main UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50348372318) success (run-status; rålogg ej återläst). Detta steg är offentligt distributionsunderlag, inte ett nedladdnings-, installations- eller F2-tillstånd. Ingen binärfil eller Google-metadata har hämtats till ägarmiljö eller repo. Endast offentliga produkt-/signeringssidor, katalogmetadata och curl checksum-/signaturtext granskades. Windows x64 är föreslagen kandidatarkitektur, inte verifierad fysisk CPU-arkitektur (tidigare 64-bitarsprocess räcker inte för att utesluta ARM64).

## 1. Valda kandidater (ej godkända artefakter)

| Roll | Exakt kandidat | Publicerat/observerat underlag | Status |
|---|---|---|---|
| OpenPGP, native Windows | GnuPG 2.5.25, `gnupg-w32-2.5.25_20261209.exe` | [Release](https://lists.gnupg.org/pipermail/gnupg-announce/2026q4/000518.html), [katalog](https://gnupg.org/ftp/gcrypt/binary/) | HOLD: verifierarens bootstrap, signerare, SHA256 och installationseffekter återstår |
| Python | CPython 3.14.11 x64 embeddable, `python-3.14.11-embed-amd64.zip` | [Release](https://www.python.org/downloads/release/python-31411/), [katalog](https://www.python.org/ftp/python/3.14.11/) | HOLD: Sigstore-verifiering och dependency-/runtimeprov |
| HTTPS | curl 8.24.0_2 official x64, `curl-8.24.0_2-win64-mingw.zip` | [Windows builds](https://curl.se/windows/), [exakt checksumfil](https://curl.se/windows/dl-8.24.0_2/curl-8.24.0_2-win64-mingw.zip.txt) | HOLD: PGP-signatur, TLS backend/CA och dependency review |

Gpg4win 5.1.2 är inte vald: [förändringshistoriken](https://gpg4win.org/change-history.html) visar GnuPG-motor 2.5.24 och ytterligare GUI/integrationskomponenter. Standalone 2.5.25 har mindre funktionsyta, men installerns effekter är ännu inte verifierade; den får inte ersätta befintliga Git-/GPG-installationer. Python embeddable och curl ZIP undviker normalt installer/registrering. Enligt [Python Windows-dokumentationen](https://docs.python.org/3.14/using/windows.html) innehåller embed-varianten standardbiblioteket men inte pip/Tk; faktisk unittest, ssl, zlib, subprocess och isolerad import måste provas, inte antas. Inga pip-paket avses i metadata-verifieraren.

## 2. Pinned candidate acquisition ledger

URL:er nedan är kandidatreferenser från release/katalog eller exakt versionerad checksum-/signaturväg; ingen binary GET eller HTTP-status för binärfiler verifierades. Inga flytande latest-länkar. Vid ändring krävs ny manifestrevision och ägarbeslut.

### GnuPG

- Payload: `https://gnupg.org/ftp/gcrypt/binary/gnupg-w32-2.5.25_20261209.exe` — listad 5 826 968 byte; föreslaget tak 8 MiB.
- Detached signature: `https://gnupg.org/ftp/gcrypt/binary/gnupg-w32-2.5.25_20261209.exe.sig` — listad 147 byte; tak 16 KiB.
- SHA256: **inte officiellt fastställd**. [Officiell integrity-sida](https://gnupg.org/download/integrity_check.html) visar vid granskningen fortfarande 2.5.24; releaseannonsen anger SHA1 för nya filen. SHA1 är inte vår godkännandegrund. [Fossies filmetadata](https://fossies.org/windows/misc/gnupg-w32-2.5.25_20261209.exe/) publicerar `2924fd01ae92803a8bea9a0ee5ea3b04b92bf099666e8f40de326515872cdc04`; enbart jämförelseobservation, inte betrodd pin. Före exekvering krävs officiellt verifierad signerad artefakt och dess beräknade SHA256, oberoende granskad och pinnad i ny revision. Om officiell SHA256 blir tillgänglig ska den också matcha.
- Authenticator: exakt aktuell release-signering enligt [releaseannonsens nyckellista](https://lists.gnupg.org/pipermail/gnupg-announce/2026q4/000518.html) och [leverantörens nyckelsida](https://gnupg.org/signature_key.html); välja och oberoende ankra faktisk signerande fullfingerprint innan kontroll. Varken UID, kort key-ID, nyckelserver eller enbart `GOODSIG` accepteras. Windows PE Authenticode som extra kontroll om leverantören dokumenterar förväntad signerare; giltig okänd signerare räcker inte. Ingen användning av EOL Git-GPG för att behandla ännu obetrodda release-signaturer.
- Installern är native Windows; inte MSYS-adapter. Ingen silent eller admin-install, register-/PATH-ändring eller installer-exekvering i detta steg.

### Python

- Payload: `https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip` — listad 12 663 205 byte; tak 16 MiB.
- SHA256 (release-tabellens två delar sammanfogade): `52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964`.
- Sigstore bundle: `https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip.sigstore` — listad 7 130 byte; tak 64 KiB.
- [CPython signeringspolicy](https://www.python.org/downloads/metadata/sigstore/): release manager för 3.14 är `hugo@python.org`, OIDC-issuer `https://github.com/login/oauth`. Verifiera med oberoende betrodd Sigstore-klient, pinnade trust roots och korrekt verifierad bundle/transparency evidence. Ingen ny pip-installation eller trust-root-hämtning implicit tillåten. Ingen användning av PGP-signaturer för 3.14.
- Arkivets hela filuppsättning och DLLs hashkontrolleras efter godkänd extraktion. Inget globalt Python-byte, ingen launcher-/file-association-ändring, ingen F03-venv.

### curl

- Payload-kandidat (exakt versionskatalog härledd från leverantörens checksumfil): `https://curl.se/windows/dl-8.24.0_2/curl-8.24.0_2-win64-mingw.zip` — publicerat 8,4 MB, exakt byteantal ej verifierat; tak 12 MiB.
- SHA256: `a64b340e124b881fed43ee6609db8b7b9c6ac55b85edf240c9be71805beb2792`. Exakt checksumfil innehåller detta filnamn och hash. Äldre indexerad _1-build angav annan hash; får aldrig blandas. Den nyare _2-builden är explicit vald.
- Detached signature: `https://curl.se/windows/dl-8.24.0_2/curl-8.24.0_2-win64-mingw.zip.asc` (officiell textlänk granskad; tak 16 KiB).
- [curl-for-win verifieringsanvisning](https://github.com/curl/curl-for-win) publicerar PGP4-fingerprint `EBA078940BD50EFA4E5375F2E4B104AE5C1DC392`; kandidat för oberoende ankare, inte bevis att just den här signaturen är giltig. Kontrollera korrekt signerare/subkey, tid, giltighet, återkallelse och full signaturstatus.
- Officiell build-tabell för _2 anger statisk LibreSSL 4.4.1 samt andra inbyggda beroenden (brotli, libpsl, libssh2, nghttp2/3, ngtcp2, zlibng, zstd m.fl.). Aktuell support-/advisorygranskning av faktiskt buildinnehåll krävs. Schannel-beteende från system-curl får inte antas. [CA-dokumentation](https://curl.se/docs/sslcerts.html): säkerställ verifierad CA-källa, explicit och scoped, inga miljövariabel-/cwd-baserade fallbackar; `--insecure` förbjudet. Inga ändringar av systemets CA-store eller systemcurl. Befintliga capture-funktionen saknar explicit CA-argument; ändring/test separat innan F2.

## 3. Avgränsning och stängda grindar

Föreslagen framtida acquisition (inte kommandon): högst sex payload/signature GET, payloadtak totalt 36 MiB, signaturtak totalt 96 KiB; max 120 s per payload, 30 s per signatur, max 450 s total monotont; inga omdirigeringar, proxy, credentials, retry, latest eller överskrivning. Nycklar/trust roots/verifierarverktyg, eventuella CA-/SBOM-filer och certifikatstatusnätverk ingår inte; separat exakt förhandsgodkänt manifest för dessa. Stopp på första avvikelse och kvarhåll original i karantän. Trusted transport för bootstrap måste väljas före någon GET; befintlig systemcurl är fortfarande HOLD. Inget nedladdningskommando är staged. TLS-policy och tak ska verkställas och testas i nästa implementation, inte antas genom denna dokumentation.

- F1R-A: välj en oberoende, redan betrodd och aktuell verifierarkontext med styrkt leverantörs-/paketproveniens, kapabel till OpenPGP och Sigstore (ej kandidatens egen binär, ej EOL Git GPG, ej implicit CI-runner trust). Välj exakt trust-root/signer fingerprints för alla artefakter, autentiserad import, skydd mot substitution och kontroll av aktuella advisory/beroenden. Om ingen sådan verifierare är tillgänglig: fortsatt HOLD och föreslå separat godkännande av avgränsad bootstrap; inga extra installationer som genväg. Ny separat uttrycklig ägarapproval för exakt acquisition, transporter och bootstrap måste föreligga. Observera att samma privata Windowsdator är avsedd för den resulterande testmiljön; oberoende provenancekontroll kan kräva annat betrott kontrollplan, ännu ej valt.
- F1R-B: karantän per ny manifestrevision under ny fast lokal katalog, ej F03/AG/Git. Hash + verifierad signatur före extraktion/installer; hash, signatur och byteantal i bevarad evidens. Isolerad, privilegiefri extraktion av ZIP endast efter separat scope review: canonical destinations; inga traversal/absolute/device/ADS/case collision, länkar/reparse, duplicate names eller unbounded decompression; högst 256 MiB uppackat per ZIP och högst 1024 entries som preliminära tak, validera faktiska arkivmetadatan före extraktion. Installerns faktiska skrivytor och installationsalternativ måste verifieras separat; avbryt om systemwide integrations eller påverkan på befintlig GPG inte kan undvikas.
- F1R-C: separat native adapter (explicit runtime selector + pinned tool pair/path; ingen MSYS fallback), GPG home/sockets/agent isolation and scoped kill; no auto key retrieval; CA trust and CLI subprocess scope. Fullständig offline-testsvit (minst samma 14, inga skips + nya adapter/CA/mixed mode/tamper tests) och actual Windows run. Rehash installer/archive and runtime before every actual capture; drift -> HOLD.
- F2 är fortsatt låst: 0/3 Google GET och 0/8 verkliga browserfall. Förnyad review av kandidater och bevis samt separat owner godkännande av original avgränsade metadatafasen. Inga .deb, Chrome execution, production, Azure, F03 eller kunddata. Skogssikt v1 forest-first oförändrad.

## 4. Nästa konkreta, små ägarsteget (read-only)

För validering av x64-kandidat, ägaren kan rapportera denna rad från befintlig PowerShell utan att köra nya program eller skapa filer. Det är bara miljömetadata, inte en fullständig maskin-/arkitekturattest (WOW64-variabel kan saknas):

```powershell
[pscustomobject]@{ process_arch = $env:PROCESSOR_ARCHITECTURE; native_arch_if_wow64 = $env:PROCESSOR_ARCHITEW6432; process_64bit = [Environment]::Is64BitProcess; os_64bit = [Environment]::Is64BitOperatingSystem; decision = 'HOLD' } | ConvertTo-Json
```

Ägarens output och oberoende verifierarval återstår; inga signaler om installation godkänd. Om ARM64 eller okänd arkitektur, byt inte automatiskt till annan fil. Nästa tekniska PR: konkret bootstrap/provenance-kontrakt med explicit verifierar- och ankareidentitet och fail-closed kontroll innan någon hämtning godkänns. 
