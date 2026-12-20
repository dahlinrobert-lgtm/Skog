# Privat inventeringsöverlämning – offline kandidat

Task PROPERTY-INVENTORY-PRIVATE-HANDOFF-CANDIDATE, 2026-12-21. Efter verifierad #2051. OD-10/PC-02 och schema 2.1 förblir enda inventeringskälla.

## Kontrakt

Den befintliga projiceraren ger `status-candidate-1`. Konsumenten tar endast redan projicerad UTF-8 JSON (max 8192 byte), inte hela inventeringen. Exakt tre alias: `boden_property`, `planned_harvest`, `completed_harvest`. Strikt allowlist för fält, värden, orsaker, typer och kombinationer; dubbletter och okända fält avvisas globalt. Färskhet räknas vid läsning från uttryckligt tillhandahållen UTC-referenstid; 36 timmar inklusivt, ingen omskrivning av observationstid. Positiv hint är inte bevis om fysisk lokal tillgänglighet. Null/0 i candidate_count betyder okänt/ej observerat inom uppgiven scope, aldrig fysisk frånvaro. Saknad, ogiltig eller stale rapport producerar tre unknown-rader med fast blockerare. Ingen feltext eller rådata ekas.

Output `inventory-handoff-candidate-1` är en härledd läsvy, inte en ny inventering eller input till producenten. Alla proof/read/pilot-flaggor false. Ingen verifierad signatur, autentiserad avsändare, betrodd klocka, transport eller verifiering av att samma fil fortfarande finns. Ingen extern AI-delning.

## Repetition

`python -m unittest discover -s tests -p test_inventory_status_handoff.py -v` (9/9 lokalt Python 3.12.16); compile PASS. Offline CLI tar endast bytes från stdin med explicit UTC som enda argument. Inga filargument, nätverksoperationer, clock I/O eller datahämtning. CLI kräver EOF eller bounded bytegräns, ingen hård timeout. Befintlig Windows CI testar dessutom tre syntetiska replays från avgränsad native fixture. Ingen faktisk rapport för detta arbete använd. Ingen ny workflow eller schedule.

## Nästa grind

1. Grön CI och merge; kontroll av exakt revision.
2. Ägaren väljer privat, redan godkänd transport/åtkomst och explicit retention/scope. Ingen publicering i GitHub, ingen generell ny åtkomst.
3. Verifiera genom ny behörig utvecklingschatt att en faktisk, färsk sanerad statusrapport kan läsas och korrekt tolkas, efter separat beslut om lokal opt-in/integration. Oklart = unknown.
4. Separat beslut om faktisk Boden P0a (planerade) respektive P0b (utförda), med alla existerande custody-, rättighets-, F03- och resursgrindar. Azure rotation HOLD.

## CI-korrigering #2053

Första Windows-körningen 50694976773: ordinarie regression, nio Python-testmetoder, 11 parserfall, 3 native observationer och 13 adapterfall godkända; positiv cross-runtime replay stannade i sammanslagen schema-/timestamp-/count-assertion. Exakt delorsak ej visad i loggen. Kandidatkorrigering: explicit UTF-8 native stdin, separat kontroll av ready-reason/count/färskhetsgräns, exakt timestamp-token i Python-utdata före eventuell PowerShell date-coercion; fasta diagnostiska stopporsaker utan rå payload. Ny CLI-subprocessregression för CRLF, native-lika metadata, exakt sjunde decimal, stale och legacy. Konsumentens allowlist, tidsgräns, schema och behörighetsflaggor oförändrade. Hosted Windows omtest krävs.

Uppföljande Windows-körning 50695605535: producer/regression samt 10 Python-testmetoder PASS; ny diagnostik visar uttryckligen handoff_invalid_payload i positiv replay. Exakt underorsak ännu okänd. Nästa korrigering ersätter PowerShell native textpipeline med direkt no-BOM UTF-8 byteöverföring via redirected child stdin, explicit EOF, fixture child waitbudget och säkra strukturkontroller på producerad JSON före dispatch. Ingen ändring av Python-konsumentens validering. Ny Windows-körning krävs.

Windows 50695900105: till och med producer top-level/row shape PASS, men fortfarande handoff_invalid_payload. Ytterligare avgränsad fixture-korrigering: verifiera fasta timestamps, alias, status/orsaker och false flags före transport, temporär no-BOM Console.InputEncoding vid child-start och återställning omedelbart, tillåt endast loggning av exakt validerat syntetiskt fixture-JSON vid avvisning för offline reproduktion. Ingen riktig rapport, privat identitet eller produktionslogg används. Konsument oförändrad.
