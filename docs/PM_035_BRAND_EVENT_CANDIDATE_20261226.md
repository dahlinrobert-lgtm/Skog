# PM-035 – separat offline händelsekorts- och statuskandidat (2026-12-26)

Work-ID PM-035-BRAND-EVENT-001. Bas main `d16c6a16b18c9da403d2169b7c1fe44f469b04da` (#2385 verifierad merge). Syntetisk designkandidat D, inte vald produktdesign, tillgänglig beta eller käll-/rättighetsbevis. Utgår från [C Start-kandidat](PM_035_BRAND_START_CANDIDATE_20261226.md), [fyrvygranskning](PM_035_BRAND_FOUR_VIEW_REVIEW_20261226.md) och [varumärkesbrief](PM_035_BRAND_EXPERIENCE_20261226.md).

## 1. Avgränsad förändring

- D är en separat app-härledd HTML med exakt fyra förändringar relativt C: testtitel, ny lokal CSS-länk, ytterligare body-klass, separat D-handler. C:s introduktion och fotoreserv, syntetisk etikett, logga, nav, CSP, kontroll-ID:n och övrigt markup bevaras.
- Separat D-handler kopierar den befintliga B-handlern med exakt en presentationsändring i eventList. Samma enskilda knapp, händelse-ID och openDetail-action; tre textspann ersätter sammanfogad händelseetikett och teknisk typkod. Ingen ny action, permissionslogik, state, schema eller model/workspace. B/C och webbkandidat lämnas orörda. Ingen portal-/allowliständring. Dubbletten är endast en avgränsad provfil; en framtida ev. gemensam komponent kräver separat granskning, inte två parallella produktlogiker.
- Visuellt: label i djup skogsgrön text, typ och testsnapshot i dämpad text, yta och gräns från befintliga tokens, samma minsta kontrollhöjd och befintligt fokus. Inga nya färger, fotografi, dekorativ ikon, grafik, typografi, extern resurs eller CSS-genererad text. Ingen färgkodning som påstår vad som skett geografiskt.
- Status i results: unknown får existerande osäkerhetstokens; baseline, empty, paused, loading och choose-area får neutral reservpalett. Ready, unavailable och denied behåller befintliga shell-regler och alla statusmeddelanden behålls ordagrant. Ingen viktig status döljs.

| Befintlig modelltyp | D text | Semantisk gräns |
| --- | --- | --- |
| first_seen | Först registrerad i testjämförelsen | Inte nytt utförande, första verkliga händelse eller källdatum |
| changed | Ändrad i testjämförelsen | Inte verifierad avverkning, orsak eller verklig observation |
| annan | Okänd händelsetyp i testunderlaget | Ingen konvertering till bekräftad typ |

Testsnapshot (UTC) visas från befintligt event.day, som i modellen avser syntetisk snapshotdag. Det är inte observations-, publicerings- eller leverantörstid. Ingen källa, färskhet, licens eller attempt/complete-värde gissas; PM025 kvalificeras separat. Händelsetyptext återanvänds i samma eventList för Flöde/Start/Historik; karta, detalj och aviseringar oförändrade. D ändrar inte nav eller Min bevakning i detta steg.

## 2. Offlineverifiering

Exakta GitHub-blobverifierade inputs från aktuell bas. `node --test skogskoll/tests/fixtures/pm035-brand-events-candidate.test.cjs`: 13/13 PASS (exakta pinnar/delta, fem deklarerade textkontrastpar minst 4.5:1, tio mutationer avvisade inklusive falsk datum-/typclaim, statusbortfall och extern asset, en faktisk D-handler replay i syntetisk DOM med två event, Start/Flöde/Historik/Karta-paritet, event ID/detail, tyst baseline, partial/unavailable, paus/resume, denied, logout, andra kontot och tomt resultat). D:s handler syntax check PASS. Kontrastberäkning är endast deklarerade tokenpar, inte renderad WCAG-acceptans. Kartskiss bevarar identitet, inte ny karttjänst.

Befintlig `node --test skogskoll/tests/fixtures/pm035-brand-start-candidate.test.cjs` 13/13 PASS, befintlig `node --test skogskoll/tests/pm035-status-journey.test.mjs` 14/14 PASS. Deras originalinput kvar i båda fallen; D:s nya handler prövas separat i det nya testet. Ingen bred full suite eller verklig browserkörning, ny data, liveanrop, foto/font, rekrytering, privata uppgifter, deployment, workflow eller käll-/rättighetsbeslut. Samtliga mänskliga BV01–BV08 NOT_RUN. Faktisk begriplighet, känsla, responsiv layout och tillgänglighet återstår.

## 3. Nästa efter granskad merge

En avgränsad separat kandidat för kompakt Min bevakning och begriplig väg från Utforska till det befintliga testfastighetssöket. Bevara konto-/status-/bekräftelse-/felåterställningsgrindar och ge ingen ny access eller data. Därefter verifierad käll-/datum-/observationsredovisning först efter separat PM025-evidens och tidigare etablerade rättighetsgrindar. Faktisk visuell A/B/C/D-granskning och mänskliga BV-fall efter separat kvalificerad host-/ägargrind.

Reconciliation: main advanced to `7ce27a2187a8e15ba049abb12114b6e0527c372d` with only two separate Samråd workflow/journal files; no PM035 input or handover changes. Identical offline inputs; combined targeted suite 40/40 PASS. #2385 checks probe and customer-ui-tests success. No new runtime activity in PM035.


Reconciliation after #2387 verified merged: refreshed main `dbaf208733d507a9fef8e860039d1a328b156a4c`. Compared with `7ce27a2187a8e15ba049abb12114b6e0527c372d`, separate PM036 blinded-review and PM035 symbol/design documents/standalone fixtures plus shared handover append and release roadmap changed; D's dependency paths unchanged. Prior candidate branch retained; #2387 handover prefix preserved. 28 current-main input blobs plus four candidate code/test blobs locally Git-blob verified, 40/40 targeted rerun PASS. Existing symbol candidates remain distinct and untouched; no symbol integration or design approval inferred. No browser, user review or runtime activity.
