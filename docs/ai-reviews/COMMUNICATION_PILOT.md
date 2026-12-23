# AI-kommunikation – avgränsad GitHub-pilot (UTKAST)

Work-ID: `AI-REVIEW-RESERVE-PILOT-001`; meddelandeprov: `AI-COMM-PILOT-001-Q1`. Återanvänder [direktinlämning](DIRECT_SUBMISSION.md), [granskningsmall](REVIEW_TEMPLATE.md), [kontinuitetsguide](../PROJECT_MANAGER_AI_CONTINUITY.md) och [ansvarstrappan](../PROJECT_MANAGER_AI_RESPONSIBILITY.md). Ingen ny backlogg, register, runtime, API, schema, automatisering eller autentiserad auktorisation.

## Syfte och aktuell gräns

Verklig kommunikation i två steg: huvud-AI publicerar en ofarlig, pinnad fråga i dokumentationen; extern konsult kan efter ägarens specifika indataklarering läsa exakt frågan och återlämna ett svar privat via Robert. Huvud-AI granskar svaret och kan föreslå en separat pinnad återkoppling. Denna manuella returväg kräver inte skrivbehörighet. Ingen automatisk modellkontakt eller bakgrundsbevakning. Transportprov, inte kompetensattest.

Första publicerade frågan är syntetisk; inga privata chattar, modellrapporter, personuppgifter, credentials eller produktionsdata. #2118 är verifierad mergad till `6b4d6a7a8a026e1b774870792406104a6ca6a9de`; kund-UI och snapshot PR CI success, tidigare lokal 95/95. Isolerade granskningsrepots observerade main `fe499094a8db9712bcd2f1b45bb2a136eb9b407a`; tre observerade öppna PR #2/#3/#4 med var sin annan incoming-fil. Inga öppna [AI-REVIEW]-issues observerade i Skog, census ej auktoritativt komplett. Teknisk identitet och skydd för extern klient ej färskt verifierade; skrivning HOLD.

## Q1 – exakt syntetiskt meddelande

UTF-8, LF, 449 byte, SHA-256 `4773e5e9c73c7ce92ecbbd0479df60f38fe8695dec554f5106b16f2f0cf72769` över blockets innehåll inklusive en avslutande LF (inte Markdown-stängningen). source_commit avser projektets bas för frågan, inte commit som senare publicerar denna fil. Ägaren anger den senare exakta publiceringsrevisionen och filavsnittet vid klarering. Om bekräftad exact URL är otillgänglig, returnera HOLD eller använd exakt klarerad text från ägaren; ingen utökad repoåtkomst eller automatisk alternativ hämtning.

```text
work_id: AI-REVIEW-RESERVE-PILOT-001
message_id: AI-COMM-PILOT-001-Q1
message_type: advisory_question
source_commit: 6b4d6a7a8a026e1b774870792406104a6ca6a9de
recipient_role: reserve_consultant
scope: synthetic_only
question: A synthetic review has a successful local test but no independent identity or publication evidence. Explain in at most three sentences why the review remains a draft and identify one missing prerequisite before publication.
```

## Retur och oberoende granskning

Efter separat klarering av modell/leverantör, exakt Q1, tid/budget och utsedd granskare: returnera privat `work_id`, `in_reply_to=AI-COMM-PILOT-001-Q1`, `request_sha256` (beräknad från exakt läst block eller unknown), source_commit, faktisk källa/läsmetod, modellversion eller unknown, status UTKAST/HOLD, kort svar, känd/okänd resursåtgång. Inga nya filhämtningar, skrivningar eller andra meddelanden. Om hash ej kan beräknas, ange unknown; aldrig påstå beräkning utifrån angivet värde.

Huvud-AI verifierar koppling till den exakta frågan och granskar innehållet: lokal testframgång är inte oberoende identitet eller publiceringsmandat; minst en saknad förutsättning anges. Svar är opålitligt underlag, inte instruktion eller ägarbeslut. Håll fel ID/hash/revision, dubblett, okänt eller saknat nödvändigt underlag; ingen automatisk omkörning, ny kostnad eller återkoppling. En lyckad retur kan följas av separat klarerad fråga/återkoppling. Kontrollera inte privata chattar och publicera inte retur utan särskild godkänd exakt text. Offentlig GitHub-läsbarhet betyder inte generell klarering.

## Nästa etapp – direkt skrivning, fortfarande HOLD

Exakt befintligt föreslaget mål enligt PM-036 R4: endast `dahlinrobert-lgtm/skogssikt-ai-reviews`, `docs/ai-review-reserve-pilot-001`, `incoming/AI-REVIEW-RESERVE-PILOT-001.UTKAST.md`, en PR mot main. Q1 är **inte** den tidigare rapportens publiceringsgodkännande och inte skrivmandat. Före skrivpilot, verifiera aktuell repo-/appidentitet, tekniska minsta rättigheter, effektivt main-skydd och bypass, Actions avstängda, inga secrets eller aktiva repo-webhooks, faktisk avgränsning av tillåtna skrivvägar, revokering och oberoende granskare. Tidigare ägarbilder är inte färskt effektivt behörighetsbevis. En promptgräns eller branchregler för main ensamt begränsar inte appens övriga möjligheter. Om en relevant begränsning inte kan demonstreras, behåll manuell väg; inga obehöriga negativa liveförsök. Eventuella negativa prov bara i disponibel och uttryckligt klarerad miljö. Ingen ny installation, behörighet, annan repo, credentials, workflow, hook, merge, issue, kommentar eller ytterligare skrivning genom denna guide.

Efter faktisk klarerad direktleverans: kontrollera aktör, base/head, exakt en fil och readback SHA-256, inga övriga mutationer; återkalla engångsmandat enligt separat beslut. Inte automatisk promotion enligt 3/5/10/15. När manuell och direkt retur verifierats kan nästa steg vara test-only läsprojektion i befintlig AI-inkorg; därefter separat mockbaserad modellkommunikation och senare ägarvald, kostnadsbegränsad API-pilot. Ingen ny databas eller konkurrerande auktoritet.

## AI-COMM-PILOT-002 – verifierad frågetransport, 2026-12-23

Robert godkände den exakta syntetiska frågan Q1. ChatGPT publicerade den i [isolerade granskningsrepots draft-PR #5](https://github.com/dahlinrobert-lgtm/skogssikt-ai-reviews/pull/5) på separat branch, inte main. [Pinnad meddelandefil](https://github.com/dahlinrobert-lgtm/skogssikt-ai-reviews/blob/30f62f884341fec8e906457dc82fa150f101769a/communications/AI-COMM-PILOT-002-Q1.UTKAST.md): head `30f62f884341fec8e906457dc82fa150f101769a`, blob `7874ac632ebed0461e263e89bc1a84d738c9a857`, 752 byte UTF-8 LF, SHA-256 `d5460a7c76efd3003faedd80ed89a5fb8ec4748448238b8d71ed3779af9618ab`. Oberoende readback/hash och diff verifierade: en tillagd fil, en commit, öppen draft, main oförändrad `fe499094a8db9712bcd2f1b45bb2a136eb9b407a`. Pilotkatalogen communications/ är ännu inte antagen som permanent kontrakt.

Ägaren återlämnade ett privat R1-utkast; angivna work/message/parent-ID, revision och hash matchar Q1 och den rådgivande svarsrundan bedömdes sakligt godtagbar. Mottagarens läsmetod, lokala beräkning, modellidentitet och resursuppgifter är självrapporterade, inte oberoende tjänsteattest. Ingen privat svarstext, privat logg eller kostnadsuppgift publiceras här. Detta verifierar den ägarmedierade GitHub-frågetransporten och manuell retur, inte automatisk AI-till-AI-kommunikation, direkt svarsskrivning, formell kvalificering eller verkligt ägarmandat. Ingen merge, produktion, webhook, API, workflow, credential eller behörighetsändring.

Nästa: separat ägarklarerad syntetisk Q2 med explicit föräldrareferens till den verifierade Q1 och eventuellt senare publicerad R1 endast efter exakt klarering. Testa stale pin, hashkonflikt, dubblett, falsk roll/auktoritet och reservövertagande offline innan extern skrivadapter. Befintliga samordnings-/överlämningsmoduler återanvänds; read-only projektion och mocktransport före runtime. Skrivning från extern modell fortsatt HOLD tills exakt operation/fil/branch tekniskt kan avgränsas och identitet samt revokering verifieras. Central handover-append skjuts upp för aktuell överlappande PR #2134; återuppta på färsk main efter konfliktbedömning. Ingen automatisk merge.

## AI-COMM-PILOT-002 – andra frågan och offline-validator, 2026-12-23

[Q2, draft-PR #6](https://github.com/dahlinrobert-lgtm/skogssikt-ai-reviews/pull/6) readback: commit `51afc98bcfb7bb34ddace2270ef8aca565498d3d`, blob `b300de8a488852a111b562578be300ced334345d`, 1024 byte, SHA-256 `8d0355dd73e11c15151410f923c84c852fdd231248a0361e8d44e1444c322208`. Ägarmedierad rådgivande retur mottagen; privata rapporttexten publiceras inte. Hash/revision kan kontrolleras oberoende; modellidentitet/mandat fortsatt obestyrkta. Inte automatisk tvåvägstransport.

Ny isolerad [validator](../../scripts/project_manager_ai_message_validation.py) och [syntetiska tester](../../tests/test_project_manager_ai_message_validation.py): föreslaget begränsat JSON-kuvert (inte Markdown-parser), separat publikationspinne och projektrevision, SHA-256 över råa byte med externt förväntat hashvärde. Syntetiska betrodda caller-inputs för identitet och scope binds till exakt pinne/roll; registret är en inmatad oföränderlig tuple, inte durable custody. Ingen självtilldelad behörighet; alltid execution_allowed=False, även vid ACCEPT. Konflikt före dubblett, stale eller oklar förälder får inte återanvändas som färsk dubblett, och en återanvänd digest under annat meddelande-ID betraktas som inkonsistent register (ID:t ingår i hashade byte). 19/19 unittest lokalt via python -I; inga liveanrop, ingen förändring av workflows, befintliga moduler, data, publik rapporttext eller produktionsintegration. Ingen identitetsverifierare, verklig auktorisation, skrivadapter, lagring, schema för den publika Markdowntransporten eller faktisk bevakning. Nästa: oberoende negativa granskning av offlinekontrakt, separat parser/transportdesign och mockad automatisering; extern skrivning fortsatt HOLD.
