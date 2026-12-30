# Förebyggande PR-publiceringskontroll för parallella utvecklingschattar

Task CI-CONFLICT-002 — kandidat efter verifierad #2010. Robert beskriver att flera chattar arbetar samtidigt och kan öppna PR nästan samtidigt. Målet är att bevara parallell utveckling, men samordna publiceringen av ändringar som träffar samma fil eller semantiskt sammanhängande säkerhetsgrind.

## Vad som ska pausas

- **HOLD**: pausa bara den nya berörda PR-publiceringen (eller rekommenderad merge) vid en nyligen uppdaterad annan PR som överlappar minst en planerad fil; vid flyttad main, stale bas/snapshot eller saknad känd PR-fillista. Fortsätt lokala tester och avgränsat oberoende arbete. Ingen befintlig PR avbryts, stängs eller modifieras.
- **REVIEW**: äldre överlapp eller ofullständigt auktoritativt inventeringsunderlag kräver en uttrycklig mänsklig/teknisk bedömning, inklusive eventuell owner-koordination. En gammal PR är inte automatiskt inaktiv eller säker att bortse från. Om det finns oklarhet, håll publiceringen; vid dokumenterat oberoende ändringar kan ägaren välja att gå vidare efter ny kontroll.
- **READY_FOR_REVIEW**: färsk, komplett, samma main, inga observerade överlapp. Det är en rekommendation att gå vidare till granskning, aldrig merge-/publiceringsmandat.

PR-överlapp är inte bevis om Git-konflikt. 48 timmar sedan PR-uppdatering är en konservativ första prioriteringsheuristik, inte ett autentiserat aktivitetsbesked. Färskhetsgräns fem minuter; fasta tidsgränser utvärderas efter erfarenhet. Hög-risk shared files märks i resultatet (handover/statusfiler, workflows, GeoPackage profiler). CI-körningar kan överlappa tidsmässigt utan att skapa Git-konflikter; avbryt dem inte för denna anledning.

## Rutin per chatt

1. Vid start: läs obligatoriska aktuella main-dokument, notera task ID, repo, bas-SHA och planerade exakta filer. Avgränsa arbetet; om annan aktiv uppgift äger samma fil, samordna ordningen tidigt.
2. Före PR: hämta main SHA, full lista över öppna PR om möjligt, verifiera direkt PR state/head/updated_at och paginerade ändrade filnamn. Kontrollera main SHA igen. Om inte listan kan verifieras komplett, ange false; om fillistan för känd PR saknas, ange null. Om bas != main, hämta ändrade filer sedan bas (inklusive både gamla och nya filnamn vid rename) och bygg om kandidaten mot färsk main innan ny publicering. För redan öppnad kandidat: exkludera endast exakt egen PR efter verifierad head/identitet, aldrig andra PR:er.
3. Kör offline preflight och dokumentera beslut; om HOLD, vänta tills relevant tidigare PR mergats/stängts eller samordning löst överlapp, hämta om main och allt berört underlag. Välj inte automatiskt ours/theirs. Vid handover, uppdatera rätt arbetsområdesfil enligt [stabilt index](AI_HANDOVER.md) och [migrations-/legacy-regler](handover/MIGRATION.md), inte det centrala indexet rutinmässigt. Vid andra gemensamma centrala dokument, använd unik workstream-sektion och kort länk till detaljerad uppgiftsdoc, inga samtidiga prepends eller helfilsersättningar.
4. Upprepa omedelbart före PR-publicering, kontrollera även faktisk PR-mergeability efter öppning och igen före merge tillsammans med aktuella gröna checks. Vid två separata chattar som planerar samma fil innan någon PR öppnas finns ett race: observationen är inte en reservation eller ett atomärt lås. Samordna i chatten/med ägaren, i första hand tidigare öppnad aktiv PR först; vid beroenden avgörs ordningen sakligt. Överväg separat synlig scope-reservation först om detta fortfarande inte räcker, efter ägarbeslut om lease, timeout, upphävande och skilda behörigheter. Inga automatiska GitHub-mutationer här.
5. Ingen extra GitHub Actions-trigger i detta steg. Stäng inte äldre PR:er eller ändra branch rules/required checks. Om workflow-körningar i framtiden ska avbrytas för resursbesparing, separat analys endast för obsoleta körningar på samma PR och skydd för pågående gates; inte lösning på mergekonflikt.

## Offlineverktyg

`python scripts/pr_conflict_preflight.py snapshot.json`

Input är en **lokalt insamlad** JSON (ingen nätverkstrafik, inga tokens). Exempel (syntetiskt, använd verkliga UTC-tider och SHA):

```json
{
  "repository": "dahlinrobert-lgtm/Skog",
  "captured_at": "2026-12-20T17:00:00Z",
  "main_before": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "main_after": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "base_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "base_changed_paths": [],
  "candidate_paths": ["docs/AI_HANDOVER.md"],
  "inventory_complete": true,
  "open_prs": [{
    "number": 123,
    "state": "open",
    "head_sha": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "updated_at": "2026-12-20T16:59:00Z",
    "files": ["docs/AI_HANDOVER.md"]
  }]
}
```

Exit 0 = READY_FOR_REVIEW, 2 = REVIEW, 3 = HOLD (även malformed evidence). `--at UTC` endast reproducerbart offline replay; använd default clock för aktiv preflight. Evidence is advisory: inventory completeness måste bedömas av insamlaren, metadata är inte autentiserad attest, och en upprepad sökning är ingen atomär snapshot. Connector search output without total/pagination cannot establish an authoritative complete enumeration; mark false. No data uploads or mutation.

## Verifiering

10/10 local tests: `python -m unittest discover -s tests -p test_pr_conflict_preflight.py -v`; compile PASS. Testar disjoint work, aktivt/äldre överlapp, stale base, main drift, snapshot freshness, partiell inventory, saknad fillista, 48h boundary och 14 malformed mutations. Överlapp rapporteras, exakt konflikt mäts inte; separata och samtidiga hunks kan ha olika Git-resultat. Verkligt read-only connector-exempel efter #2010: 48 observerade open PR, full direct metadata/file list för de observerade, men ej verifierbart totalantal. #2012 uppstod under arbetet och berör docs/AI_HANDOVER.md; kandidat HOLD pr_2012_recent_overlap plus 33 äldre overlap reviews. Därför ingen PR publicerad ännu; kandidatbranch endast. Ny kontroll efter #2012 och aktuell main.

Nästa: efter kvalificering och merge av denna kandidat, mät prospective overlap/hold/reconciliation i begränsad period. Därefter collision-safe workstream handover conventions och separat CI scope-manifest-design (ingen minskning av digest/identity guards).

## Omkontroll efter #2013

Robert valde att vänta på #2013 och inte dela den centrala överlämningsfilen nu. Efter merge till b48157a94d956310c6d03e71efe23ab2d4f76249: 47 observerade öppna PR (direkt metadata och paginerade filnamn), 33 äldre överlapp enbart i docs/AI_HANDOVER.md, noll aktuella överlapp och ingen saknad känd fillista. Offlineverktyg REVIEW (ej verifierbar auktoritativ census, äldre överlapp). Föreslagen ändring av AI_HANDOVER är endast ett unikt tillägg på uppdaterad main, inga befintliga rader ersätts. Ingen faktisk konflikt med de äldre PR:erna påstås verifierad; de får inte stängas eller behandlas som inaktiva automatiskt. Ägargranskning och ny kontroll före merge. 10/10 verifierade igen, compile PASS. Inga CI-workflows ändrade. Ursprunglig kandidat bevarad som historik, ny basgren för granskning.

## Omkontroll efter #2014

Ny #2014 överlappade central handover före publicering och höll kandidaten tills merge. Efter merge till be19e4171fac5cf1b9465bc03368f96e56d7cab0: 47 observerade öppna PR, 33 äldre överlapp enbart i docs/AI_HANDOVER.md, noll aktuella överlapp. REVIEW (census ej auktoritativt komplett). Robert bad fortsätta; föreslagen unik tilläggssektion på färsk main, inga befintliga rader ersätts, ingen auto-merge. 10/10 testmetoder och compile PASS igen. Ingen uppdelning av central fil och inga workflowändringar. Ägargranskning och ny kontroll före merge.

## CI-CONFLICT-007 – incident #2179/#2180 och kontroll efter publicering (2026-12-23)

Verifierad offentlig tidslinje (UTC): lokal sparad preflight-snapshot 21:13:21, #2179 öppnad 21:14:15, #2180 öppnad 21:14:29, #2179 mergad 21:15:08; 14 s mellan öppningarna. Bas 332598fea65ad0e659713c60ff97c96d2c06a2c2, ny main f4f1cebaa6126070bee0d55fe5dade690c9afc4c; gemensam ändring docs/AI_HANDOVER.md. Ursprunglig REVIEW (23 observerade PR, nio äldre överlapp, census ej bevisad komplett) är inte ett lås. Sökning/observation kan missa nya PR; exakt orsak till att #2179 inte syntes vid sista omkontroll ej verifierad. #2180 löstes med vanlig tvåförälders merge utan force; inget arbete förlorat. Detta är inte bevis för en GitHub-API-defekt.

Ny separat offlinekontroll `python -m scripts.pr_post_publication_review packet.json` återanvänder befintliga preflight-regler utan att ändra äldre CLI eller kontrakt. Paketet har exakt `expected` (number, head_sha, base_sha, candidate_paths, created_at från separat sparat publiceringskvitto) och `snapshot` (ordinarie färsk preflight med även egen öppna PR). Hämta efter PR-creation och före rekommendation till ägare; ingen automatisk omkörning. Egen PR exkluderas endast vid exakt verifierad nummer/head/fillista och matchad bas/scope/tid; fel/saknad oprövad identitet -> HOLD, inga andra PR exkluderas. Freshness och stale main gäller fortsatt, partiell census ger REVIEW, aktuellt överlapp HOLD. Alla resultat rådgivande, `publication_authorized=false`, `merge_authorized=false`, faktisk Git-mergeability ej mätt. Inget atomiskt lås, autentiserad receipt, liveadapter, automatisk publicering, registry eller ändring av workflow/rulesets. Vid HOLD: rapportera till Robert, samordna berörd publicering/merge, låt övrigt arbete fortsätta. Vid REVIEW: redovisa exakt överlapp/inventeringsbegränsning, invänta bedömning; aldrig godkännande automatiskt. Upprepa före merge.

15 nya tester inklusive minimal, uttryckligen partiell rekonstruerad #2179/#2180-tidslinje: ursprunglig REVIEW, konkurrerande öppnad PR -> HOLD, main flyttad -> HOLD; egen PR saknas/revision/filer/receipt/pre-publication/stale avvisas, oberoende scope och komplett census för review, dubblett- och JSON-nyckelkontroller. 54/54 lokala testmetoder (15 nya + 39 tidigare) och compile PASS. Faktiska livehändelser lästa separat; inga verkliga writes/reservationer/testdispatch. Nästa: oberoende granskning, därefter kvalificera separat begränsad rådgivande reservationspilot; inga nya scopes/aktiveringar utan nytt ägarbeslut.

Publiceringspreflight efter verifierad merge #2181: bas `c4dfcdaf24a73ffb2ce0389242fbde0b1d142fb5`, sju befintliga kod-/testblobbar byteidentiska, 54/54 återkört. 23 observerade öppna PR med direkt state/head/filvägar, nio äldre överlapp endast central handover, ingen observerad aktuell överlapp eller saknad känd fillista; census ej auktoritativt komplett. REVIEW exit 2, ingen HOLD. Unik append bevarar tidigare dokumentation; ägare granskar PR, ingen auto-merge. Kontrollera direkt igen efter PR-creation.
