# Runbook – lokal reservhämtning av Skogsstyrelsens avverkningslager

## Syfte

Skapa en daterad, create-only OneDrive-kopia av Skogsstyrelsens nationella ZIP-leveranser för:
1. avverkningsanmälningar (planerade anmälningar),
2. utförda avverkningar (separat kompletterande observationslager).

Original-ZIP-filerna bevaras oförändrade. Manifestet innehåller hämtningstid, URL, HTTP-/filmetadata, SHA-256 och aggregerad GeoPackage-metadata. Inga feature-ID:n, attributvärden eller geometrier exporteras till manifestet.

Detta är en manuell reservhämtning från en Windows-dator. Den är inte en produktionsfallback och ändrar inte GitHub-arkivet, monitoreringen eller kunddata.

## Varför lokal Windows?

GitHub-hosted Ubuntu och Windows har tidigare misslyckats med TCP 443 till `geodpags.skogsstyrelsen.se`. Lokal Windows lyckades 2026-12-11 med REST, XML och en begränsad ZIP Range-förfrågan. Range-kontrollen läste bara en byte; den bevisar inte att en fullständig nedladdning fungerar. Båda ZIP-adresserna ligger på samma host som REST och är därför inte en host-oberoende reserv.

## Körning

Förutsätter Python 3.10+ och en OneDrive-synkroniserad katalog. Verktyget använder endast Python-standardbiblioteket.

Kör från repo-roten i PowerShell:

```powershell
python scripts\download_skogsstyrelsen_harvest_backups.py --output-dir "$env:OneDrive\Skogskoll\Skogsstyrelsen\harvest-backups"
```

Verktyget skapar en ny katalog med UTC-tidsstämpel:
`skogsstyrelsen-harvest-backup-YYYYMMDDTHHMMSSZ`.

Det skriver aldrig över en befintlig katalog. Om en källa misslyckas sparas manifestet med `status=partial` och exit code 2; en sådan katalog får inte betraktas som en komplett backup. En lyckad körning ger `status=complete` och exit code 0.

## Kontroller som körs

- Endast HTTPS och samma host tillåts, även vid redirect.
- Storleksgränser: 256 MiB för anmälnings-ZIP och 4 GiB för utförd-avverkning-ZIP.
- ZIP måste innehålla exakt en GeoPackage; sökvägs-traversering avvisas.
- ZIP CRC testas.
- GeoPackage kopieras till en temporär katalog och öppnas strikt read-only.
- SQLite `PRAGMA integrity_check` måste ge `ok`.
- Feature-tabeller måste finnas och ha minst en post.
- Varje feature-tabells CRS måste deklarera EPSG:3006.
- Manifestet sparar lager-/tabellnamn, fältnamn, featureantal, geometriuppgifter och extent samt ZIP- och GPKG-SHA-256.

**Nationell täckning är inte bevisad enbart av feedens etikett eller ett nationellt utseende på extent.** Manifestet markerar därför täckningsbedömningen som ej bevisad. Jämför gärna antal och ObjectID-inventering med REST separat när källans REST-väg är tillgänglig. Mismatch får inte tolkas som borttagning eller avbokning.

## Efter körning

1. Kontrollera att terminalstatus är `complete`.
2. Öppna manifestet och kontrollera båda källorna har `status=verified`.
3. Kontrollera att OneDrive har synkroniserat både ZIP-filerna och manifestet till molnet.
4. Ladda vid behov ned filerna från OneDrive-webben till en separat temporär katalog och verifiera SHA-256 mot manifestet innan backupen markeras som molnverifierad.
5. Behåll tidigare timestamp-kataloger. Ingen overwrite eller gallring ingår.

## Källor och kvarstående osäkerhet

- Officiell nedladdningssida: https://www.skogsstyrelsen.se/laddanergeodata
- Officiell feed-visare för utförda avverkningar: https://geodpags.skogsstyrelsen.se/geodataport/feeds/atom-visare.html?url=UtfordAvverk.xml
- Anmälnings-ZIP: `https://geodpags.skogsstyrelsen.se/geodataport/data/sksAvverkAnm_gpkg.zip` – direktfilens fullständiga innehåll och aktuella metadata ska verifieras av körningen.
- Utförd-ZIP: `https://geodpags.skogsstyrelsen.se/geodataport/data/sksUtfordAvverk_gpkg.zip` – feed-visaren listar filnamnet, nationell GeoPackage och EPSG:3006; själva ZIP-bytes måste verifieras.

Ingen körning eller backup skapas automatiskt av detta runbook. Kadens på 1–3 veckor är ett senare beslut efter att första fullständiga backupen och OneDrive-readback har verifierats.
