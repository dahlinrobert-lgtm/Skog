# Föreslagen insamlingspolicy – Länsstyrelsens webbdiarium

**Version:** 0.1 – policyförslag, 2026-12-07  
**Status:** Dokumenterad designprincip. Inte ett tillstånd från Länsstyrelsen och inte implementerad driftkonfiguration.  
**Källa:** Skriftligt besked från Länsstyrelsen, sammanfattat i `docs/LANSSTYRELSEN_DIARY_REUSE_CLARIFICATION_2026-12-07.md`.

## 1. Syfte och grundprincip

Skogskoll behöver dels skapa en första historisk inventering av offentligt synliga diarieförda uppgifter, dels upptäcka nytillkomna eller förändrade ärenden över tid.

Länsstyrelsen har bekräftat att offentliga uppgifter får sparas och bearbetas lokalt för jämförelser över tid och att inga särskilda avtalsvillkor ställs för kommersiellt vidareutnyttjande. Samtidigt har myndigheten betonat stor återhållsamhet och varnat för automatisering, scraping och upprepade belastande anrop.

Policyn ska därför minimera onödiga anrop och belastning. Den får inte användas för att kringgå tekniska skydd eller tolkas som att automatiserad hämtning är godkänd. Om myndigheten invänder, skyddsmekanismer aktiveras eller tjänstens stabilitet påverkas ska insamlingen stoppas.

## 2. Två separata insamlingsfaser

### A. Första inventering – begränsad historisk återblick

Arbetsantagandet för planeringen är att webbdiariets sökbara uppgifter normalt täcker ungefär de senaste sex månaderna. Den exakta tidsgränsen, eventuella undantag och om den gäller alla sökfält/län måste verifieras mot tjänstens faktiska beteende; Länsstyrelsens skriftliga svar anger inte en sexmånadersregel.

- Avgränsa inventeringen till ett definierat län, en begränsad ärendekategori och ett tydligt datumintervall åt gången.
- Dela upp historikperioden i mindre, icke överlappande datumintervall när gränssnittet och valideringen medger det.
- Kör inte en stor nationell inventering parallellt eller som en tät serie automatiska anrop.
- Låt varje delintervall avslutas och kvalitetskontrolleras innan nästa del startas.
- Registrera både nollresultat och fel/okända totaler separat.
- Markera inventeringen som ofullständig om någon sida, något intervall eller någon länsdel inte kan verifieras.
- Spara råa sökresultat, sökparametrar, observationsdatum, län, sökfras, datumintervall, sidantal, källans totalantal och valideringsstatus.

Sex månader är ett planeringsfönster, inte en garanti för att alla relevanta ärenden kan hittas. Sökfraser och publiceringsurval kan göra att inventeringen missar poster även inom tidsfönstret.

### B. Löpande bevakning – upptäck nytillkomna poster

Efter den första inventeringen ska löpande bevakning vara smalare än den historiska inventeringen.

- Prioritera korta, aktuella datumfönster och de sökfraser/län som faktiskt behövs för produktens ändamål.
- Fördela län och sökfraskombinationer över en roterande kö i stället för att upprepa en full nationell sökning vid varje tillfälle.
- Gör högst en aktiv insamlingssession mot webbdiariet åt gången; undvik parallella workflows och samtidiga webbläsarsessioner.
- Lägg in tydliga väntetider mellan separata sökningar och sprid schemaläggningen över olika tidpunkter. Slumpmässig jitter kan användas för att undvika synkroniserade toppar, men får aldrig användas för att efterlikna mänskligt beteende eller kringgå skydd.
- Kör endast om en kombination när dess planerade observationsfönster har nåtts eller när ett dokumenterat behov finns.
- Behåll en separat lågvolymspolicy för detalj-/handlingshistorik; öppna inte varje ärendes detaljsida i onödan.

Ingen bestämd anropsfrekvens eller minsta väntetid fastställs i denna policy. Länsstyrelsen har inte angett numeriska gränsvärden. Frekvens och omfattning måste därför hållas konservativa, utvärderas mot faktisk tjänsterespons och inte ökas utan ny bedömning.

## 3. Belastningsskydd och stoppregler

- Ingen parallell hämtning mot webbdiariet.
- Väntetid mellan sökningar och sidbyten; inga aggressiva retries.
- Vid HTTP 429, 403, 5xx, CAPTCHA, blockering, oväntad omdirigering, tydligt försämrad svarstid eller ändrat gränssnitt: avbryt aktuell session och sätt källan i pausläge.
- Efter fel ska ingen automatisk tät retry-loop starta. Återupptag kräver separat bedömning och längre paus.
- Ofullständiga sökningar får inte persisteras som kompletta inventeringar.
- Om Länsstyrelsen ber oss minska eller upphöra med automatiserad åtkomst ska insamlingen pausas och frågan hanteras med myndigheten.
- Försök inte kringgå tekniska skydd, CAPTCHA, sessionsbegränsningar eller åtkomstkontroller.

## 4. Historik, identitet och frånvaro

- Bevara tidigare observationer append-only och med källproveniens.
- Använd stabilt ärende-/diarienummer tillsammans med län/diarieetikett som identitet där källan medger det.
- Skilj mellan `first_seen`, `observed_again`, `source_changed`, `not_returned` och `collection_incomplete`.
- Ett ärende som inte återkommer i en senare sökning får inte klassas som borttaget, avslutat eller ogiltigt enbart på den grunden. Det kan ha fallit utanför webbdiariets sökbara period, inte matchat sökfrasen eller saknats i en ofullständig sökning.
- En sexmånadersgräns i källans sökbarhet får aldrig bli en sexmånadersgräns för Skogskolls egen historik.

## 5. Nuläge i GitHub som måste beaktas

Vid kontroll av `main` 2026-12-07 finns redan schemalagda flöden:

- `.github/workflows/lansstyrelsen-diary-search.yml`: daglig körning kl. 04:17 UTC med sökning över alla län och två standardfraser i schemalagt läge.
- `.github/workflows/lansstyrelsen-case-handling-history.yml`: daglig körning kl. 05:43 UTC; standardgränsen i manuell dispatch är 50 ärenden, medan schemakörningens input saknas och skriptets standard måste kontrolleras separat.
- `.github/workflows/lansstyrelsen-monthly-snapshots.yml`: manuell månadssnapshot, inte schemalagd.

Dessa befintliga scheman är inte bevis på att Länsstyrelsen godkänt automatisering. De behöver bedömas mot denna policy. Den dagliga all-länsökningen är bredare än den föreslagna roterande lågvolymbevakningen. Ändra inte scheman utan separat granskning av beroenden, historik och konsekvenser.

## 6. Föreslagen införandeordning

1. Dokumentera policyn och myndighetens skriftliga besked.
2. Inventera exakt vilka requests, sökfraser, län och ärendedetaljer varje befintligt workflow gör.
3. Beräkna faktisk belastning per körning och dygn från workflowloggar utan att göra nya liveanrop.
4. Utforma en roterande lågvolymkö och stopp-/pauslogik; föreslå frekvens först efter denna mätning.
5. Testa kö, deduplicering, ofullständiga körningar, backoff och historikbevarande med syntetiska data.
6. Granska om schemaläggningen behöver ändras och genomför i separat PR efter uttryckligt beslut.
7. Om möjligt, stäm av den tänkta metoden med Länsstyrelsen innan återkommande automatiserad drift.

## 7. Status och beslut som återstår

- **Verifierat:** Länsstyrelsens skriftliga besked om offentlighet, lokal lagring/bearbetning, kommersiellt vidareutnyttjande samt varning för automatisering och belastande anrop.
- **Användarens planeringspremiss, ej bekräftad i myndighetssvaret:** cirka sex månaders sökbar historik.
- **Verifierat i kodkonfiguration:** befintliga dagliga scheman 04:17 UTC och 05:43 UTC samt manuell månadssnapshot.
- **Inte beslutat:** exakta väntetider, rotationsordning, intervall mellan återbesök eller produktionsfrekvens.
- **Inte implementerat:** ingen workflow- eller schemakonfiguration ändras av detta dokument.
