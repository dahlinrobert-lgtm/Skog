# Skogssikt P0.1 – gemensam isolerad fält-/behandlingsinspektor (2026-12-28)

**Lokal syntetisk PASS; all faktisk behandling, auktoritet och release HOLD.** [P0 #2612](https://github.com/dahlinrobert-lgtm/Skog/pull/2612) verifierad mergad vid `051c97700c356566722829cd3fe8cf8fc2413be2`; [P0 dokument](SKOGSSIKT_SHARED_FIELD_PRIVACY_P0_20261228.md) och [JSON](SKOGSSIKT_SHARED_FIELD_PRIVACY_P0_V1.json) oförändrade. #2611 terminal och dess tidigare överlapp med AI_HANDOVER avslutat. Nytt isolerat prov, inte ett juridiskt beslut, ny rättighet eller driftsatt kontroll.

## Gemensam komponent

- [Inspektor](../scripts/shared_field_privacy_rehearsal.py) tar endast två exakta, begränsade projektdokument (bytes, högst 64 KiB vardera) och strikt typad **syntetisk** granskningsmetadata. P0 SHA-256 `b5720e94288907c9cff3d5673eb3c74386e57682c7cd7128e883b83f60844793`, Git blob `2431de407cc02862792fb3e2b3b86a6a7058191d`. Återanvänder P1b:s befintliga `decode` med exakt bytepin och dokumentär schema/struktur; ingen andra fältregisterdefinition eller källspecifik runtime-policy.
- Matchar P0:s 51 exakta vy/fält/lane-förekomster, 7 kandidatklasser (10/20/7/4/3/6/1), två andra produktprofiler med tre **dokumentära exempelgrupper vardera**, inte faktisk kolumninventering. De sex grupperna är uttryckligen bundna till syntetisk vy `documentary_category`; får inte tolkas som fältbevis. Refererade historiska evidensblobbar binds som historiska deklarationer, inte som ny aktuell källrättighetsverifiering.
- En gemensam avgränsad granskningsnyckel: källa, produktversion, vy, fält, ändamål, operation och mottagare/yta. Samma inspektor används för diariets kontextfält och Skogsstyrelsens dokumentära exempelgrupp; fastighetsindelningens läges-/ID-grupp avvisas enligt samma regel. Direkt/OAPIF är en annan produkt och avvisas. Ingen wildcardmatchning/ärvd rättighet.
- `review_use` granskar en separat angiven förväntad syntetisk kontext och kandidat, båda inklusive exakt policyhash och version `fixture-v1`, enda yta `synthetic_internal`, ett minimerat metadatafält, uttrycklig kandidatklass och ändamål. Exakt 11 ordnade unika syntetiska digestkvitton, artificiella klockticks för retention/review och aktuell kontextmatchning; varken digester eller likhet verifierar autentisk evidens, juridisk grund, oberoende granskare eller verklig klocka. Klockan är inparameter, ingen automatisk uppdatering. Inga verkliga retentiondagar eller rättslig grund bestäms. Ingen inputpayload eller faktiska personuppgifter behandlas av provet.

## Fail-closed och begränsningar

| Scenario | Provutfall |
|---|---|
| Korrekt minimerad syntetisk kontext för `collect/persist/derive` | `synthetic_use_metadata_consistent`, beslut **HOLD** och alla authority-flaggor false |
| Saknat/ändrat fält, policy, källa, version, mottagare, ändamål, receipt eller okänd riskklass | `unverified`, HOLD |
| Identitet, fria rubriker, hel container/URL, geografisk kopplingsrisk eller restriktiv detaljkontext | HOLD (positiv kandidat endast scoped_context; övriga lanes ännu ej implementerade för syntetisk positiv kontroll) |
| Mer än ett fält, opak/rå payload, join | HOLD; kräver separat minimerings-/kombinationsgranskning |
| Kundvisning, export, logg, backup/restore, rättelse/radering, AI-träning eller annan operation | HOLD; separata användningsgrindar ej implementerade |
| Retention/review saknas, föråldras, ändras, bool/typförväxling eller annan aktuell kontext | HOLD |
| Till synes komplett evidens | Ingen faktisk behörighet; alltid HOLD |

Ingen modell här tolkar P0 som en legal policy, gör riskbedömning av verkligt innehåll, granskar faktisk källpayload, utför minimering av en riktig rad eller lagrar/korrigerar/raderar någonting. Resultat är fasta reason codes och booleska false-flaggor, utan råinput, fältvärden eller receiptinnehåll. P0.1 har ingen klient, transport, fil-I/O i inspektorn, klockläsning, effektiva grants eller production import. Tests läser endast två redan publika dokumentära fixtures. Den befintliga separata gemensamma acquisition-rehearsal testas oförändrad; detta steg kopplar *inte* samman den med en runtime-grind.

## Verifiering

Python 3.12.16 i lokal disponibel katalog, sex ärvda Git-blobbar matchade exakt: två JSON-dokument, två moduler och två tidigare testfiler. 26 nya enhetsmetoder + 12 P1b-regression + 20 acquisition-regression = **58/58 PASS**, compileall PASS. Inga nya myndighetsanrop, hemligheter, privat data, faktiska personuppgifter, workflow, schema, datalager eller kundyta använd/ändrad. Ingen hosted full-suite eller CI-verifiering ännu.

- Modul SHA-256 `16d95cf98c55b46aea004627ff0e8e8a28797bb68780b800b6f622d3df2db96d`
- Test SHA-256 `d453886686ffedb19f4a776623397f00e044ef174a76be98587e68c14fd834da`

301/301 workflowblobidentiteter matchar [D2.2e.4-census](LANSSTYRELSEN_DIARY_PAUSE_TRIGGER_CENSUS_D2_2E4_2026-12-28.json); de 15 namngivna relevanta snapshot/source-registry/source-probe/customer-UI/diary/form/geokodnings/nature-workflow-filerna lästa vid preflight. Generisk snapshot `tests/**` och customer-UI `AI_HANDOVER.md` PR/push testväg granskad (full checkout unittest/isolade tests, ingen avsiktlig myndighetshämtning); de granskade direkta geokodnings-/diarie-/Life2Taiga-triggerfiltren matchar inte dessa nya filer. Ingen workflow ändras eller manuellt startas; detta är begränsad triggerinspektion, inte global live-paus eller full transitive runtime proof. Ny PR kan starta befintliga CI-kontroller.

## Nästa steg

1. **P0.2** – gemensam dokumentär ändamåls-/behandlings- och laglig-grundbedömning: komponent per exakt behandling/mottagare med nödvändighet, alternativ, samkörningsrisk, dokumenterad (ej påhittad) grund/icke-personuppgiftsbedömning, transparens och behov av konsekvensbedömning. Förbered beslutsunderlag, inte juridiskt avgörande. D2.2e.5a är nu dokumenterad genom #2614; återanvänd dess avgränsade [fält-/metodkandidat](LANSSTYRELSEN_DIARY_FIELD_METHOD_D2_2E5A_2026-12-28.md) i P0.2 och D2.2e.5b, inga nya källanrop.
2. **P0.3** – retention/korrigerings-/gallringslivscykel med isolerade syntetiska spärrar även för index/härledningar/logg/cache/backup/restore; ingen data får tas bort bara för att ett ärende saknas i ofullständig observation. Ingen faktisk radering/retention innan separat godkännande.
3. **P0.4/P0.5** – samkörningsrisk/återidentifiering och oberoende minimerad kundprojektion; senare koppling till faktiskt host/consumer först efter godkända rättigheter och separata integrationstester.
4. **P0.6** – verklig pilot efter källspecifik rutt, rättslig grund/privat custody, säkerhets- och ägargrindar. D2.2e.5 aktiv pause/CI isolation, actual source, D2.5b1/P1c/G3/G4, privat AIV/custody och kundrelease fortsatt HOLD. Life2Taiga separat pausat. D2.2f.7 real preview plan separat efter fältbeslut.

## Publiceringspreflight

Ursprunglig bas `051c97700c356566722829cd3fe8cf8fc2413be2`, färsk main `947ea435cface7222c5cfb3d84fcceae6e646cfb`: två oberoende dokumentvägar (GD9.6e6f.2b4 och additiv handover), inga ärvda test-/kod-/policy- eller workflowändringar. Tre centrala main-dokument återlästa, full tidigare överlämning bevaras. 23 observerade öppna PR-filuppsättningar, nio äldre centrala endast för separat REVIEW, ingen aktiv ny målfilöverlapp observerad; detta är inte en global reservation. Inga befintliga data-PR ändras. Source/data overview status oförändrad; tidigare uppskjutna P0-hänvisningen kompletteras i AI_HANDOVER. Granskning, ny preflight och ingen auto-merge.

**Slutlig preflight:** #2614 (D2.2e.5a) mergad i `de7f54b6b619a4678ded8093aab2dc8203feecad`. Tre dokumentfiler ändrade sedan föregående bas; endast additiv central handover överlappar P0.1. Inga ärvda kod-/test-/policy-/workflowändringar. Tre centrala main-dokument återlästa, full #2614-text bevarad. Ny branch från färsk main; ursprunglig opublicerad kandidatbranch lämnas orörd, ingen auto-merge. 23 observerade öppna PR-ID/update timestamps oförändrade. D2.2e.5b och P0.2 samordnas i nästa steg; inga verkliga behörigheter.

**Ytterligare preflight:** #2615 mergad i `275ec907743c4a683e58bad4855e8d708ec63c89`; en oberoende infrastrukturdokumentation samt additiv central uppdatering, inga kod-/test-/policy-/workflowändringar. Tre centrala dokument återlästa, ny branch från exakt main med full tidigare handover bevarad. Tidigare kandidatbrancher lämnas orörda.
