# PM-035 – separat offline Start-hierarkikandidat (2026-12-26)

Status: syntetisk kandidat, inte godkänd produktvy eller tillgänglig beta. Baserad på main `c5de3d1c5e51ed29986ca1b45ddc100e703cf2cd` (#2382). Följ [fyrvygranskningen](PM_035_BRAND_FOUR_VIEW_REVIEW_20261226.md) och [varumärkesbriefen](PM_035_BRAND_EXPERIENCE_20261226.md): naturnära kunskaps- och upptäckartjänst med hög teknisk trovärdighet.

## Avgränsning och jämförelse

A är befintlig integrerad layout, B befintlig status-app/webb, C ny separat app-härledd testkandidat. A och B lämnas oförändrade. C återanvänder A:s befintliga rubrik "Skogen i förändring" och introduktion "Följ förändringar i skogen och upptäck vad som händer nära dina områden." Den appliceras endast i B:s synliga overview (Start) efter syntetisk inloggning. C är inte en ny portalväg eller en webbläsarkörning.

- HTML: exakt fyra avgränsade ändringar relativt B app: syntetisk sidtitel, en lokal CSS-länk, en body-klass och intro före befintlig fotoreserv. Oförändrad logga, testmiljötext, CSP, shared handler, kontroll-ID:n, nav, kontoseparation och funktionell "Min översikt".
- CSS: döljer intro i normalläge; endast synligt workspace + results + aktiv overview får visa det. Befintliga färg-, typografi- och spacingtokens används. Neutral fotoreserv komprimeras i samma vy (6rem minhöjd, ingen låst bildratio); ingen faktisk bild eller slutlig fotoproportion. Inga nya externa resurser, typsnitt, slogans, färger, navigationsmål eller statussemantik.
- Befintliga lokala statuskontroller ligger kvar. Hypotes: välkomnande introduktion före teknisk status, utan att trycka undan handlingar. Faktisk fold, läsbarhet, kontrast, hierarki och känsla är ännu ej uppmätta. Inga anspråk på förbättrad retention.

## Offlinebevis

- Exakta GitHub-blobverifierade referenser från basen; manuell jämförelse `node --test skogskoll/tests/fixtures/pm035-brand-start-candidate.test.cjs`: 13/13 PASS (tre positiva kontrakt, tio mutationer avvisade). SHA-256-pinnar för A/B, statuslogik, shell och overlay i testet. Exakt HTML-delta, ID-/CSP-/scriptbevarande, deklarerad CSS-grind; inte en CSS-rendering.
- Befintlig `node --test skogskoll/tests/pm035-status-journey.test.mjs`: 14/14 PASS med original B; återkörd 14/14 PASS i separat disponibel lokal kopia där enbart B-appens test-HTML ersattes med C. Samma befintliga testmetoder, inklusive faktisk shared handler via syntetisk DOM, inte 28 oberoende metoder eller full suite. B web kvar i båda körningarna.
- Inget produktionsanrop, konto, foto, källdata, browser, deltagare, deploy, workflow-ändring eller ändring av rättigheter. Samtliga mänskliga BV01–BV08 förblir NOT_RUN. Ingen renderad WCAG-acceptans. Ingen fil i ordinarie portal/allowlist ändrad.

## Nästa steg

Efter granskad merge: kontrollera C som separat kandidat, inte vald produktdesign. Fortsätt med den avgränsade presentationen av läges-/händelsestatus och Min bevakning samt tydligare väg från Utforska till befintligt sökflöde, med oförändrade status-/åtkomstgrindar. Faktisk visuell A/B/C-granskning på kvalificerad host och foto/font kräver tidigare definierade separata grindar och ägarbeslut. PM025:s käll-/försöks-/complete-/rättighetsevidens kvalificeras separat; inget källstatus- eller prioriteringsbeslut i denna kandidat.


Reconciliation after #2383 verified merged: refreshed main `bdb3538faa0b6aaf76d846352bd30b18b008432d`. Compared with `c5de3d1c5e51ed29986ca1b45ddc100e703cf2cd`, only separate PM036 rehearsal/docs and shared handover append changed; all PM035 candidate/test inputs unchanged. Original candidate branch retained. #2383 handover preserved in full. Reran 13/13 manual comparison, 14/14 baseline and 14/14 C substitution offline on identical inputs. No browser, user review or runtime activity.
