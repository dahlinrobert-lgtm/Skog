# PM-025-A – explicit paus och återaktivering (2026-12-25)

Work-ID PM-025-A-WATCH-LIFECYCLE-003. Robert bad fortsätta efter merge #2269, verifierad bas `1b047f429068fbfe55c4c6b16887e2a5e107f52b`. Befintlig P1/partial; ingen ny prioritet eller statusauktoritet.

## Ingång och gräns
Main AI_HANDOVER, SOURCE_STATUS, DATA_OVERVIEW, AGENTS, backlogg/regler/roadmap/beslut, V1-specifikation, web architecture, [A-kandidat](PM025_WATCH_AREA_LIFECYCLE_FIX_2026-12-25.md), relevanta källor och SQL lästa. #2269 PR/main job 160105457645 / 160137190878 success, rålogg UI 278/278, customer-view SQLite 31/31; source probe 51788914141 / 51798884745 success. AI-inkorg: 41 observerade öppna issues utan [AI-REVIEW], incoming README + AI-REVIEW-20261219-001; census ej komplett styrkt, ingen intake-mutation.
Befintlig schema.sql policy owners manage own watch areas: USING och WITH CHECK auth.uid() = user_id; 006 explicit grants authenticated CRUD och befintligt api-grants-rls.sql kontrollerar främmande UPDATE/DELETE. Ingen ändring/körning mot riktig DB, RLS, schema, auth-provider eller larm.

## Kandidat B
- Repository source/Pages: setEnabled(id, bool, expectedUserId). Validerar indata och verifierar aktuell getUser mot förväntat konto innan DB-anrop; patch endast {enabled}, explicit ID + user_id-filter, befintlig RLS förblir auktoritativ. Svar måste innehålla samma id, owner och önskat booleskt statusvärde. Ingen namn-/geometri-/ägarupdatering, vanlig edit bevarar status som i A. list(expectedUserId) verifierar session och filtrerar ägare när avsett konto anges.
- Native Pausa bevakning/Återaktivera bevakning-knappar för kända booleska statusar, namn i aria-label. Inga statusknappar för okänd status; Uppdatera bevakningar ger retry. Pending status låser ytterligare statusklick och sparad-listans handlingar, avvisar klick med föråldrat förväntat värde och rensar gamla lokala matchkort. Ingen optimistisk status. Efter bekräftat svar uppdateras endast status på befintlig rad; om rad saknas informeras ägaren. Vid oklart svar läses listan om; om även läsning misslyckas markeras berörd status null, visas okänd och exkluderas i båda matchlägen, med separat feedback. Legacy syntetiskt undefined hanteras som tidigare.
- Session revision för kontoändring inkl ut-/inloggning med samma konto, read revision för gamla samtidiga listanrop. Sent status-/list-svar får inte uppdatera en annan session eller låsa upp dess egen pending status. Kontobyte rensar bevakningslista, tidigare kontoeditor och lokala testresultat; ingen bred CRUD/auth- eller kartombyggnad. Fokus återställs till statusknapp (eller refresh) om rerender tappade fokus, men verklig fokus/touch-verifiering återstår. Bekräftat statusvärde är punktobservation, inte tvärklient-CAS/lås; senaste behöriga skrivning vinner.
- In-memory fixture utökad med två fasta syntetiska konton som delar en isolerad Map och simulerar ägarfiltrering; createClient() förblir separat per klient. Detta är inte verkligt RLS-bevis. Ingen nätverkstrafik, SDK eller verklig kundidentitet i testerna.

## Verifiering
Node 24.24.0, 21 nya + 64 befintliga (uppdaterade två tidigare harness/label-assertions) = 85/85 per Europe/Stockholm, America/Los_Angeles, Pacific/Auckland.
```sh
node --test skogskoll/tests/pm025-watch-area-status.test.mjs skogskoll/tests/pm025-watch-area-lifecycle.test.mjs skogskoll/tests/watch-area-preview.test.mjs skogskoll/tests/watch-area-repository.test.mjs skogskoll/tests/browser-fixture.test.mjs skogskoll/tests/pm021-history-ui.test.mjs skogskoll/tests/customer-ui.test.mjs
python -B skogskoll/tests/browser/offline_browser.py --boundary-only
```
Exakt source/Pages lifecycle parity och actual handlers i VM; två konton i gemensam testdatabas, foreign-ID denial åt båda håll, id/owner/payload/return validation, unauthenticated och stale expected owner, radius/polygon pause/resume, duplicate/stale click, unconfirmed write+read recovery, null exclusion mixed/legacy, old-account success och same-owner re-login failure, stale list/order. 7 mutationer avvisade/restaurerade (owner filter, expected owner, returned mutation confirmation, duplicate guard, session revision, read revision, unknown exclusion). Båda inline modules/test syntax PASS; mocked request-boundary 3/3, ingen runtime start. Full PR/main CI återstår.

## Mobilacceptans (NOT_RUN, ingen releaseauktoritet)
| Fall | Avsedd observation |
|---|---|
| 360/390px touch | Statusknappar, redigera/karta/delete och refresh ryms/kan användas |
| Keyboard/focus | Tab, Enter/Space, tydlig fokusåtergång utan fokusstöld |
| VoiceOver/TalkBack | Unikt områdesnamn/status, live feedback, disabled vid väntan |
| Paus/återaktivering | Båda geometrierna; visa status först efter bekräftelse; inga gamla testkort |
| Fel/timeout | Okänd status, refresh, inte falsk framgång eller match |
| Sessionskifte | Inga gamla områden/testkort eller statusbesked från tidigare konto |
| Request boundary | Isolerade syntetiska fixtures, inga verkliga provider-/auth-/dataanrop |
Alla fall NOT_RUN; gemensam browser host qualification och separat ägarbeslut kvar HOLD. PM025 partial. Inga verkliga data/provider/DB/workflow/release/kostnads- eller backloggändringar.

## Preflight
2026-12-25T14:29:55Z: 23 observerade öppna PR, REVIEW; nio äldre handover-only overlap #595, #839, #1072, #1157, #1168, #1186, #1223, #1229, #1255. Inga aktuella observerade överlapp, completeness ej styrkt. Teknisk bedömning: minimal avgränsad statusfunktion, unik append, ingen reservation. Ny kontroll direkt före PR och före merge. Nästa: verifierad merge/CI, därefter välj separat browser-/ägaracceptans på kvalificerad host eller annan befintlig mobiluppgift medan HOLD kvarstår.
