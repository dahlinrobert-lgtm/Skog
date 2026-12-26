# PM-035 – öppningsbar offlinegranskning (022)

#2443 merged verifierad. Ursprunglig main `efd2c9231941dba1dce18f908152ca02592ff519`, färsk bas `d05f99bdf4c03ec1e138c0f623d1e45ec8abd2c7`: parallella dokument/private-artifact och snapshot-tillägg bevarade; 59 lokala ärvda blobbar matchade. Ägaren ville se renderbar HTML i browsern, inte GitHub-källfil. Originalportalen är fortsatt dokumenterad som ej hosted beta; aktuell Pages-tillgänglighet kunde inte verifieras via verktyget, ingen ny URL påstås.

## Levererade användarfiler

- `Skogssikt-PM035-interaktiv-forhandsvisning.html`: 390-profil genererad från `pm035-journey-selection-candidate.cjs` (SHA-256 d7c67c90c78d37b47a9dd8bd7e7c77eaebddb0c84c0c6cb516135e2adffd2861). 141129 bytes, SHA-256 809718079b89fab69d5b02c7bf75650aecd3a06df49a912c582a327cef10a274. Självständig inline-HTML av fiktiv fyrvy; ladda ned och öppna i vanlig browser, ingen avsedd server eller extern hämtning. Faktisk rendering ej verifierad.
- `Skogssikt-PM035-portal-offline.zip`: 18 historiska exakta assets enligt `pm035-entry-acceptance-assets.json`, plus `LAS-MIG.txt` med instruktion för lokal loopback-server om ägarens aktuella dator tillåter det. Portal, app och webb är den tidigare pinnade revisionen, inte senaste fyrvy. Tre modulblobbar i manifestet avviker från aktuell main (supabase-fixture, watch-area-preview och watch-area-repository); därför användes exakt historiska Git-blobbar för alla 18, inte obemärkt ny/äldre kombination. Ingen server startad. Inga privata data, release eller hosting. Inga leveransfiler tillförs publik repo.

## Reproduktion och verifiering

```sh
node --test skogskoll/tests/fixtures/pm035-*.test.cjs
node skogskoll/tests/fixtures/pm035-journey-selection-candidate.cjs 390 > /tmp/skogssikt-selection-390.html
python -B skogskoll/tests/fixtures/pm035-offline-review-delivery.test.py
python -B skogskoll/tests/fixtures/pm035-offline-review-delivery.py --verify-preview /tmp/skogssikt-selection-390.html
python -B skogskoll/tests/fixtures/pm035-offline-review-delivery.py --verify-portal /path/to/owner-portal.zip
```

Ny separat Python-verifierare läser enbart explicit angiven fil inom bytegräns, manifestets exakta hash och roster, validerar alla 18 historiska storlekar, SHA-256 och Git-blobhash, förkastar saknade, extra, dubbletter, symlink/unsupported och för stora entries. README närvaro/bounds/UTF-8, inte innehållsattest. Ingen extraktion, server, browser, nätverk eller skrivning. 10/10 syntetiska Python-testmetoder PASS; verkliga lokala leveransfilers bytekontroll PASS (18/18 assets och preview). 178/178 Node PASS för tidigare källa. Inga visuella/hjälpmedels-/användarresultat från detta; byteintegritet är inte visningsgaranti.

## Nästa
Ägaren testar den självständiga filen lokalt och återkopplar, därefter separat godkänd browser-/AT-/mänsklig granskning. Privat portalhosting och faktisk beta kräver separata befintliga grindar 0/8 real gates, 0/45 actual browser cases, ingen kostnads-/budget-/workflow-/produkt-/källändring eller privat repoåtgärd.

Preflight 2026-12-26T18:53:06Z: 23 observerade öppna PR, komplett paginerad observation, nio äldre handover-only REVIEW, inga aktiva HOLD; unik append, ägargranskning, ingen auto-merge.


**Omprövning efter #2449/#2451:** båda merges verifierade; färsk main `62a5d59ba0ac0e726129ca4e14bd353ab7773b4e`. Tidigare kandidat `aaffb4a5d4f66a4eeb3915b3d9698dec29d683c3` bevaras. Parallella snapshot-/betadokument och privata kvalificeringsgrindar bevarade; 59 ärvda blobbar matchade. 178/178 Node + 10/10 Python omkörda PASS, båda leveransfilerna verifierade (18/18 portalassets och exakt preview). Ingen hosting/browser/AT, privat repo eller aktiveringsåtgärd. Färsk preflight 2026-12-26T19:08:49Z: 24 observerade öppna, nio äldre handover-only REVIEW, inga aktiva HOLD.
