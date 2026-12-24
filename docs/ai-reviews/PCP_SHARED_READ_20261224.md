# PM-036-PCP-SHARED-001 – gemensamt syntetiskt läsprov (UTKAST, 2026-12-24)

## Utgångsläge och avgränsning

Robert meddelade #2191 mergad och bad fortsätta. Direkt verifierad merge/main `d654379579562f800758bdb029e4d20df519dca6`; [Snapshot CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51467685930) och [kund-UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51467685888) success. De tre obligatoriska main-statusdokumenten och relevanta projekt-/PR-regler lästa. AI-inkorg: 0 observerade öppna prefixissues med komplett söksvar, 1 incoming-utkast, 5 öppna PR i separat reviewsrepo (3 rapporter, 2 kommunikationsfrågor). Inget nytt svar behandlat eller uppdrag aktiverat.

[Mockkontraktet](PCP_MOCK_ADAPTER_20261224.md) har granskats mot aktuell kod av huvud-AI; separat testfil använder fast fil och referensvärden, oberoende av befintlig testgenerator. Detta är inte granskning av en annan aktör. Ingen ändring av adapter/validator, GitHub-reader, inbox, produktionskod, workflows, backlogg eller källstatus. Skog main förblir enda projektstatuskälla; detta är en ren testfixture, inte meddelanderegistry. Befintlig Q1/Q2-pilot och dess repo-/writegränser oförändrade.

## Exakt artefakt för granskning

En fil med helt påhittad text, inga kund-/projektdata, personuppgifter eller secrets. Repo metadata visar public; publicering i PR gör testdata offentliga och återkallning av redan kopierat material kan inte garanteras.

- Relativ sökväg: [fixtures/mock-shared-read-001.json](fixtures/mock-shared-read-001.json)
- Artefaktens work-ID: `PM-036-PCP-MOCK-001` (återanvänder befintligt mockkontrakt); meddelande-ID `mock-shared-read-001`.
- Exakt 287 UTF-8 bytes inklusive LF, SHA-256 `9f8d2351247b690e43f7b1114b05bc9bd958d5a976da7e1f533cffca227eb37a`.
- Git blob-SHA-1 `e4919dbdce4c31448e1b814d9c8b364897dcb55d`, separat från SHA-256.
- Fiktiv roll main_ai, parent null, 40 ettor som testrevision, inte verklig Git-revision eller verifierad avsändare. Verklig publiceringscommit fastställs och filens blob/digest kontrolleras på nytt efter merge; använd aldrig rörlig main-länk i pilotbeställningen.
- Referensvärden från lokal sha256sum/wc/git hash-object, separat behållna i testkoden, inte hämtade från filens egna påståenden. Digest är offentlig i kontrollmaterialet men lämnas inte i aktörernas uppdrag; ingen hemlig challenge eller bevisad oberoende mätning enbart från ett korrekt svar.

## Lokal kontroll

14/14 befintliga kod-/test-/preflightblobbar byteidentiska mot aktuell main; basregression 105/105 PASS. [Separat test](../../tests/test_project_manager_ai_message_shared_fixture.py) 7 nya testmetoder: exakt fil/pin, två lokalt separata reads (ny invocation, ingen beständig dedup), sammanfattning/str/receipt utan bytes, semantiskt likvärdig JSON/UTF-8/radbrytning, samma längd med nytt innehåll och likvärdig whitespace, saknad read. Python 3.12.16: `python3 -I -m unittest discover -s tests -p 'test_project_manager_ai_message_*.py' -q`: 112/112 PASS; `python3 -I -m compileall -q scripts tests`: PASS. Mockresultat alltid HOLD, execution/identity/provenance false. Exakt bytehash kan upptäcka avvikande återgivning men kan inte urskilja exakt återskapade bytes, verifiera aktör, råhämtning, källa eller oberoende beräkning. Två lokala reads är inte två modellreads.

## Nästa manuella pilot – förslag, ännu inte ägargodkänd

Efter merge: huvud-AI verifierar filens exakta blob och bytes på mergecommit. En direkt GitHub raw URL till just den revisionen/filen, ingen länk till repoöversikt, testkod eller förväntad digest. Föreslå separat ägarval av ChatGPT och Mistral (exakt modell/klient väljs av Robert), en manuell läsbeställning per aktör, högst 5 minuter per aktör, inga extra betalda API-anrop/abonnemang, inga tokens eller skrivbehörigheter, inga andra fil-/URL-hämtningar, ingen retry. Om klienten inte stöder råbyte eller SHA-256-beräkning, lämna unknown; ingen gissning, ingen automatisk fallback eller utökning av scope. Ägaren jämför faktisk tidsåtgång och antal manuella kopieringar separat, utan att publicera privata konversationer eller kostnad. Detta är en operatörsgräns, inte tekniskt framtvingad klientnätverksgräns.

Föreslagen kort beställning till båda (exakt länk först efter verifierad merge och ägarval):

> Läs endast det angivna revisionspinnade offentliga syntetiska artefakt-URL:et en gång, utan inloggningsuppgifter, skrivning, vidare länkar eller rekonstruktion av sammanfattad text. Returnera UTKAST med work_id, message_id, mottagningssätt (raw_bytes / text_only_or_summary / unknown), faktiskt självberäknad SHA-256 och byte_count eller unknown, metod/verktyg eller unknown och eventuellt saknad evidens. Returnera inget av body, andra data eller instruktioner. Om du saknar byte- eller beräkningsstöd, stoppa och svara unknown; ingen ny hämtning.

Granskare jämför varje separat svar med de behållna värdena. Matchande självrapporterat digest och byteantal är en kandidatobservation, inte oberoende verifierad provideridentitet eller nätverksproveniens. Endast text/sammanfattning, okänd/motsägande metod, fel digest/antal/revision/ID eller otillgänglig fil: HOLD/unknown för byteevidens, inget upprepat försök. Actual observed actors 0/2; inga uppdrag skickade. Ingen automatisk transport eller livepilot av PCP. GitHub static raw-läsning av publikt fixtureförslag är inte en tekniskt återkallbar privat testyta, garanterad no-store, källa med verifierad aktör eller streaminggräns; inte en lösning för verkliga projektdata. Säker isolering, expiry/revocation, teknisk read-only/bytegräns, durable history, broker, identity, replay/custody och separat owner approval kvar inför riktig integration. PCP production HOLD.

## Publiceringskontroll

Färsk main ovan, 23 observerade öppna PR (sida 2 tom); direkta state/head/fullständiga fillistor, nio äldre överlapp endast i AI_HANDOVER, inga aktuella överlapp eller saknad fillista, main oförändrad. Preflight REVIEW exit 2: unikt append, övrig data/arkitektur orörd. Äldre PR får inte hanteras som inaktiva automatiskt; aktuell ny kontroll före/efter publicering och före merge. Ingen auto-merge.
