# CI-CONFLICT-003 – gemensam arbetsreservation, lokal syntetisk kandidat

Efter [#2015](https://github.com/dahlinrobert-lgtm/Skog/pull/2015) (mergad `3b509cedf1fbd71e742580f346928fdcb7b5b6e0`). Robert godkände lokal testmodell med **30 minuter**. Det här är inte ett aktivt register, mandat eller åtkomstskydd.

## Avsikt och föreslagen rutin

- Läs alltid aktuell main, AGENTS och obligatoriska statusdokument. Redovisa task-ID, avsedda exakta filvägar, bascommit och pseudonymt arbets-ID. Reservera endast konkret redigeringsscope, aldrig hela repot. Centrala överlämningsfiler reserveras först under kort publiceringsfas, inte under hela utvecklingen. Om scope ändras: ny bedömning före arbete/publicering.
- Flera oberoende scope får finnas samtidigt. Krock vid exakt fil, case-alias eller fil/katalog-överlapp. Semantiska beroenden över skilda filnamn kräver fortfarande mänsklig kontroll; reservation ersätter inte ordinarie PR-preflight.
- Förslag: 30 min från accepterad reservation, förnya före utgång endast efter ny kontroll på samma bas och exakt scope; efter basändring frisläpp och gör nytt försök. Frigör när arbetet är klart. Vid utgång kan den tidigare innehavaren inte publicera med den reservationen. Kolliderande ny reservation väntar tills innehavaren frisläpper eller Robert beslutar upphävande efter kontroll av aktiva PR och arbete. Ingen automatisk övertagning, stängning eller avbrytning.
- Ingen rättighet följer av strängen actor, task-ID eller registrerad reservation. Syntetisk owner_review-flagga är enbart testmodell, inte autentiserad attest. En framtida live-adapter måste verifiera identitet, mandat, skydd och färsk huvudref; den får inte lita på dessa självrapporterade värden.
- Vid tveksam/otillgänglig/ändrad eller utgången reservation: HOLD på berörd publicering. Inga automatiska omförsök eller force-push. Avgränsade oberoende chattar/tester fortsätter. Vid publicering används dessutom redan mergad [PR-preflight](PR_PUBLICATION_PREFLIGHT.md), actual PR mergeability och ägarstyrd merge.

## Teknisk kandidat för senare separat godkännande

Separat Git-ref med append-only commit-historik, inte main. Ett begränsat ledger snapshot per commit, med versionsnummer och tombstones för reservation-ID (max 1000 poster; ingen automatisk städning eller rollover). En klient läser exakt head, validerar snapshot, beräknar ett nytt tillstånd med exakt scope och skapar en ny direkt syskoncommit. Förslag till uppdatering: expected_sha = läst head, force = false; endast ny direkt descendant av detta head. Två samtidiga kandidater på samma head får aldrig båda accepteras som nya head. Förlust kräver ny läsning/bedömning; inga blind retries. Avsikten är att serialisera korta registerskrivningar, inte utvecklingen.

[GitHub REST Git refs](https://docs.github.com/en/rest/git/refs#update-a-reference) dokumenterar fast-forward med force=false. Connector deklarerar expected_sha men har inte använts för register. Lokal Git update-ref med expected-old bevisar lokal atomisk uppdatering, inte connectorns faktiska remote-semantik. Undersök först exakt branch/permissions/ruleset, trusted identity, tid/clock, read-after-write och stale write rejection, oavsiktliga push-workflows och sanering av publika metadata. Inget personligt chattinnehåll, secrets, kunddata eller privata uppgifter i register. Inga ändrade skyddsregler eller nya resurser. Även med CAS återstår race mot chattar som inte använder protokollet; inte ett lås över PR eller filskrivning. Verklig reservation måste opt-in efter nytt ägarbeslut.

## Verifiering

Python `scripts/pr_scope_reservation.py` är endast offline-funktioner, ingen GitHub-adapter. `tests/test_pr_scope_reservation.py` testade acquire, disjoint/overlap inklusive case/path-prefix, exakt id/scope/base, expiry, no auto-takeover, release, replay, renewal, owner-review mock, stale version/clock och malformed state. Lokalt bare Git-repo i tempfile: två parallella update-ref med samma expected-old och olika commits; en lyckas, en nekas; överlapp nekas efter omplanering, oberoende scope kan därefter committas. 11/11 nya testmetoder, 10/10 tidigare preflight, compile PASS, Python 3.12.16/Git 2.56.1. Inga nätverksanrop från testerna. Kör:
```sh
python -m unittest discover -s tests -p test_pr_scope_reservation.py -v
python -m unittest discover -s tests -p test_pr_conflict_preflight.py -v
python -m compileall -q scripts/pr_scope_reservation.py tests/test_pr_scope_reservation.py
```

GitHub Merge Queue: [officiell dokumentation](https://docs.github.com/en/pull-requests/concepts/deploying-code) anger organisationsägda publika repo eller privata repo hos Enterprise Cloud-organisationer. Connector observerade owner.type=User, visibility=public, allow_auto_merge=false. Därför inte en direkt tillgänglig kandidat för Skog i nuvarande ägarform. Ingen migration till organisation, regeländring eller aktivering av automatisk merge föreslås i detta steg.

PR-preflight på ovanstående fyra filer (inkl AI_HANDOVER): 48 observerade öppna PR, 34 överlapp endast central handover, varav aktuell #2016. HOLD, census ej verifierat komplett. Kandidatgren endast; ny kontroll efter merge av #2016. Nästa: granska och merga kodkandidaten efter gröna kontroller, därefter separat beslut för isolerad hosted syntetisk CAS-rehearsal (inte ett nytt operativt arbetsregister). Ingen produktions- eller CI-ändring.

## Omkontroll efter #2016

#2016 mergad till 617fdab5b54720e9744c6584f9db43c41d30f631. 47 observerade öppna PR med verifierade paginerade filnamn för dessa; 33 äldre överlapp enbart AI_HANDOVER, inga aktuella överlapp. REVIEW (auktoritativ census ej verifierad, äldre överlapp kräver bedömning). Robert bad fortsätta efter #2016. Ny unik tilläggssektion på aktuell main; inga tidigare rader ersatta. 11/11 och 10/10 tester återkörda från kandidatens och mains exakta innehåll, compile PASS. Kodgranskning och ny preflight före ägarmerge; ingen ändring av operativ policy, workflow eller behörighet. Live-register och hosted test inte godkända/körda.
