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

## Hosted rehearsal 2026-12-20

[#2017](https://github.com/dahlinrobert-lgtm/Skog/pull/2017) mergad `fbc37f160de2040e2e895f002bed5c89c4c29e23`. Snapshot och kund-UI PR-runs success; 11/11 lokal reservation återkörd. Robert godkände en testgren enbart syntetisk JSON, högst tre testcommits och två konkurrerande icke-forcerade ref-uppdateringar, ingen merge/main/permission-ändring; behåll testgren. Externa webhooks är inte verifierbara via connector. Read-only inventering: 292 workflowfiler på main, alla tre aktiva rulesets lästa (default branch, project-manager-history och regional-monitor-history). Inget av deras angivna branchmönster träffar testnamnet; direkt grenspecifik rules endpoint nekades av connector, legacy skydd okända. Inga bypass, ingen force. GitHub [workflow-dokumentation](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflows) beskriver val från associerad commit/ref; testträd innehåller bara en JSON-fil och inga workflows. Seed branch initialt saknades i branch search; main oförändrad före test. Alla tre tree/parent-verifieringar PASS. Testgren [test-ci-reservation-cas-rehearsal-20261220](https://github.com/dahlinrobert-lgtm/Skog/tree/test-ci-reservation-cas-rehearsal-20261220) får aldrig mergas; tree avsiktligt helt syntetiskt, inte produktkod.

| Testobjekt | Commit | JSON blob | Resultat |
|---|---|---|---|
| Seed | `bf818f2f1f0bb7a75fdd3fd3af9c13733912b17a` | `ef1896a102b002416238e493978c6542060ddbe9` | skapad ref/readback |
| A | `1f8440bd03873a0159c8f40d513677b5c206badf` | `0b29513c1d44fad51329e27b0fb26216669320f8` | nekad, generiskt UNKNOWN |
| B | `fc5faf666b28e0194c10e9ac5a50d7388a47d67c` | `c8644c93747dde12b95b0c0716a6569b6dd876c9` | success, slut-head |

A/B är direkta syskon med samma seed-parent och varsin reservation av samma syntetiska fil. Två verktygsanrop initierade parallellt 2026-12-20T17:53:46.991Z till 2026-12-20T17:53:50.998Z UTC, båda expected_sha=seed, force=false. Exakt en success och en generisk failure (inte verifierad HTTP-status eller exakt orsak). Inga retries eller extra mutationer. Readback head exakt B, blob exakt B, JSON version 1 med en held synthetic-b/lease-b för synthetic/file.txt; tidsvärden och bas-SHA syntetiska (ej real lease/clock). Main readback `fbc37f160de2040e2e895f002bed5c89c4c29e23` oförändrad. Sex event/commit-frågor (push/create för tre SHAs) gav 0 observerade Actions-runs direkt efter test; ingen garanti för senare events eller externa webhooks. Separat syntetisk ref kvar som bevis. Observerad single-winner är avgränsad evidens, inte ett bevis att connectorns UNKNOWN var stale-head, att servern faktiskt exekverade samtidigt eller att alla klienter använder protokollet; ej autentiserings-, clock-, release-, expiry- eller disjoint remote-test.

Aktuell preflight för dokumentationen: 48 observerade öppna PR, 34 överlapp (33 äldre + #2018), HOLD; fullständighet ej verifierad. Kandidatgren endast. Ingen aktivering. Nästa: ny kontroll efter #2018, ägargranskning av dokumentation; därefter utreda trusted identity/clock, skydd och driftgränser innan separat explicit opt-in/pilot. Inga nya testref-mutationer utan ägarbeslut.

## Omkontroll efter #2018

#2018 mergad till db854d5c5b57d002dfc7016f290d6ca08268c9bd. 47 observerade öppna PR med verifierade filnamn, 33 äldre överlapp endast central handover, ingen aktuell överlappning. REVIEW (auktoritativ census ej verifierad). Dokumentation ombaserad på ny main, endast tillägg. Det syntetiska testträdet får aldrig jämföras för merge till main; enbart denna dokumentations-PR är avsedd för ägargranskning. Ingen ny testmutation, ingen aktivering.

## Omkontroll efter #2019

Ny #2019 överlappade central handover före publicering; väntade tills merge till 60393c06c831cf59d9d904d75308a45f66bcb0cc. 47 observerade öppna PR med verifierade filnamn, 33 äldre överlapp endast central handover, ingen aktuell överlappning. REVIEW (auktoritativ census ej verifierad). Endast tillägg på färsk main; ägargranskning och ny kontroll före merge. Ingen ny testmutation eller aktivering.

## Identitet och pilotval 2026-12-20

[#2020](https://github.com/dahlinrobert-lgtm/Skog/pull/2020) mergad till `8374a7945162a23c7b9428a502c8cf763cf74611`; kund-UI PR success. Read-only connector get_user_login: samma publika GitHub-login/id som repo owner; repository permissions push/admin true; collaborator permission admin. Detta styrker ansluten kontoidentitet och rapporterad repo-roll, inte individuell chattidentitet, installationsscopes, effektiv branchbehörighet eller att en specifik människa initierat ett anrop. Övriga chattars identitet har inte inventerats. Tre aktiva owner-rulesets lästa (Protect main: deletion, non_fast_forward, pull_request; två history: deletion, non_fast_forward); tom bypass och avgränsade refvillkor. Äldre branch protection och externa webhooks ej verifierade. Befintlig syntetisk ref oförändrad på B. Ingen aktiv reservation och inga nya testmutationer.

| Pilotmodell | Plus | Minus / kvarvarande risk |
|---|---|---|
| Rådgivande opt-in, gemensamt konto | låg friktion, inga nya identitetsresurser för samordning, fortsatt ägarstyrd merge | arbets-ID är självrapporterat; skrivbehörig aktör kan ignorera protokoll eller kopiera ID, ingen säkerhetsgräns. Säker tid/färskhet och granskning vid expiry fortfarande behövs. |
| Separat autentiserad principal | möjlig starkare attribution och avgränsade rättigheter efter verifiering | betydligt större komplexitet, kräver identity binding, trusted clock, scoped writer, policy/permission tests samt separat ägarmandat. Ingen sådan lösning finns i detta steg. |

Rekommendation: för första pilot endast rådgivande opt-in efter explicit ägarval och separat godkännande av exakt scope; två avgränsade chattar, pseudonyma task-ID, max 30 min, ingen automatisk frigörelse/övertagning, ingen release/revoke från annan uppgift utan ägarstyrd samordning. Inget skydd mot aktör med samma auth/skrivbehörighet påstås. Kontrollera åter main, aktiv PR, faktisk mergeability och statuschecks; reserve/check får aldrig utöka mandat. Ingen publicering när evidens är stale eller ofullständig utan uttrycklig bedömning. Ingen automatiserad bakgrundsbevakning. Separat stark identity-lösning är framtida alternativ för AI-kollegor. Robert frågade efter plus/minus; ännu inget pilotbeslut eller godkänd live-aktivering.

6 nya `tests/test_pr_reservation_trust_boundary.py` verifierar uttryckligen modellbegränsningar: duplicerad actor-input är indistinguishable, release med kopierat actor-ID, mock owner_review ej autentisering, återspelad caller timestamp kan matcha utgången lease i modellen, match övertrumfar inte PR-överlapp eller stale main. Testerna är characterization av offlinekontraktet (inte godkänd säkerhetsmekanism). Kör `python -m unittest discover -s tests -p 'test_pr*.py' -v`: **27/27** (6 nya + 11 reservation + 10 preflight), compile PASS. Inga nätverksanrop från tester. Inget runtime-beteende ändrat. Preflight: 47 observerade öppna PR, 33 äldre överlapp central handover, noll aktuella; REVIEW (census ej verifierat komplett). Ägargranskning före merge. Nästa: ägarval och avgränsad pilotdesign; ingen live-registry/permission mutation utan uttryckligt godkännande.

## Ägarval: rådgivande pilot 2026-12-20

Robert valde alternativ 1, två chattar (denna CI-chatt och en annan ägarvald utvecklingschatt), endast reservation av docs/AI_HANDOVER.md i publiceringsfasen. [Pilotrunbook](PR_ADVISORY_PILOT_RUNBOOK.md) och offline-planerare: 12 nya tester + 27 tidigare = 39/39 och compile PASS. Exakt scope fastlåst, 30 min per lease, högst två deltagare, ingen auto-release/renew/revoke/merge; max två timmar pilotfönster, 2 min observation. Detta är inte ett säkerhetslås eller live-adapter. Pilotstart, exakt andra chatt, UTC-fönster och initiering av separat ref avvaktar ägargranskning. Preflight efter #2022: 47 observerade öppna PR, 33 äldre överlapp endast handover, noll aktuella, REVIEW (census ej verifierad komplett). Ingen operativ reservation, rättighets- eller workflowändring.
