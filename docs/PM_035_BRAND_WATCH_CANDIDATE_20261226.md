# PM-035 – separat offline Min bevakning-/Utforska-kandidat (2026-12-26)

Work-ID PM-035-BRAND-WATCH-001. Bas main `ff160709306f58772cbc3e328dcceedffec3e44d` (#2397 merge, probe/customer-ui-tests success). Syntetisk designkandidat E härledd från [D händelsekort](PM_035_BRAND_EVENT_CANDIDATE_20261226.md). Inte vald produktdesign eller tillgänglig beta.

## Design och funktionell gräns

- Min bevakning får befintliga testbevakningar först, med vald status, paus/återaktivering, uppdatering, feedback och borttagning tillsammans. Befintligt sök-/förhandsvisnings-/bekräftelseformulär är byteidentiskt. Manuellt område/namnbyte behåller befintlig gemensam namninmatning, men etiketten förklarar dubbel användning. Inga ändrade destinationsnamn, actions för befintliga kontroller eller statusord.
- En separat, lokal CSS använder befintliga tokens för kontrollhöjd, kortgräns, fokus (ärvt), neutral status/paus och genom text synlig Aktiv/Status okänd med befintliga notice/uncertain tokens. Endast presentation; inga nya färger, symboler, foton, fontfiler eller externa tillgångar.
- Ny knapp i befintlig kartskiss (Start och Utforska): Gå till sökning i Min bevakning. Den anropar enbart befintlig model.navigate("watch") genom befintlig run; ingen sökning, skrivning, bekräftelse eller privilegieändring. Inaktiverad under pending, utloggning och denied. Fokus till befintligt sökfält endast vid samma konto/epoch, synlig watch och ej denied, om fokus kvar vid trigger/body; ingen fokusåterställning efter avbruten session. Inga nya data-view-värden, modell-/workspace-/repositoryändringar eller portalvägar.
- E:s separata handler härleds exakt från D genom två avgränsade tillägg: projektion av befintlig watch-status och route. D:s eventList och alla befintliga writes/rendergrindar lämnas orörda. Dubbletten är en provfil, inte ny produktionsarkitektur. Ingen integration av parallellt pixelmotivbibliotek nu.
- Avsedd upplevelse: personlig kontroll och mindre teknisk friktion. Det finns ännu inga användarobservationer som bekräftar hypotesen.

## Offlineevidens

32 exakta main-inputblobbar hämtade från GitHub och lokalt Git-blobverifierade. Ny manuell `node --test skogskoll/tests/fixtures/pm035-brand-watch-candidate.test.cjs` 12/12 PASS (exakta pinnar, befintliga ID/CSP/nav/knappar och orörd property-form, två handler-deltan, nio mutationer avvisade, ett faktiskt E-handlerprov via syntetisk DOM). Testar aktiv/paus/resume/fokus, route-only, ingen förhandssökning, explicit sök/preview, ändrad buffert blockerar bekräftelse, giltig bekräftelse, logout under route, nytt konto, denied. Unknown-projektionen täcks statiskt/mutation och tidigare modellprov, inte ny injicerad E-transportstörning. Syntaxcheck PASS.

Befintliga D 13/13, C 13/13 och B 14/14 PASS separat; kombinerat med E 52/52 PASS vid `node --test --test-concurrency=1` med de fyra explicita testfilerna (brand-watch, brand-events, brand-start fixtures och pm035-status-journey). Första parallella körningen visade E:s för korta pollinggräns (loading); E:s väntan korrigerades till max 2 s med 5 ms intervall, inte funktionell kod. En parallell omkörning visade befintligt D:s loading/ready timingfel; D ändrades inte. Separata och serialiserade omkörningar PASS, parallell stress och bred full suite ej godkända. Ingen browser-, tillgänglighets- eller faktisk visuell acceptans; samtliga BV01–BV08 NOT_RUN. Inga riktiga kundkonton, källor, foton, data, leverantörsanrop, workflow, deploy, rättighets- eller releasebeslut.

## Nästa efter granskad merge

Samordna D/E och parallella symbolförslag dokumentärt mot befintliga PM025 evidens-/rättighetsgrindar: visa endast typ, källa och relevanta datum där exakt kvalificerad betydelse finns (försök vs komplett, observation vs publicering, anmälan vs utförande). Ingen automatisk ikon-/källdata-integration eller ny funktion. Därefter separat kvalificerad visuell och mänsklig granskning av fyrvyerna samt foto/font.

Reconciliation: main advanced to `c3c8b06b7f55d6496ab5e567b03636463a7892ab` solely through separate Samråd and PM036 files plus append to shared handover. All PM035 test/input paths unchanged. Prior handover preserved in full; same local test evidence. No new runtime action.
