# Skogskoll – Supabase Auth och testmiljö

## Syfte och avgränsning

Kundsidans autentisering och CRUD för bevakningsområden använder det separata Supabase-projektet `skogskoll-test`. Funktionen omfattar endast konto, session och användarägda rader i `public.watch_areas`.

Detta aktiverar inte datainläsning, matchnings-RPC, historik, kundvisning av avverkningsanmälningar eller e-post-/pushaviseringar.

## Klientkonfiguration

Den statiska GitHub Pages-klienten använder projektets URL och en Supabase publishable key. Publishable-nyckeln är en publik klientidentifierare, inte en hemlighet. Den får endast användas tillsammans med korrekt RLS och begränsade API-grants. En `service_role`-nyckel får aldrig förekomma i webbläsarkod, GitHub Pages eller klientkonfiguration.

Supabase JS laddas från en versionspinnad ESM-distribution (`@supabase/supabase-js@2.86.0`). Om CDN eller nätverksåtkomst blockeras fungerar inte inloggning; detta påverkar inte worker-flödena.

## Dashboardinställningar – manuellt verifierade 2026-11-30

Följande inställningar har kontrollerats visuellt i Supabase Dashboard för projektet `skogskoll-test`:

### Authentication → Sign In / Providers

- Email-provider: enabled.
- Allow new users to sign up: enabled.
- Confirm email: enabled.
- Allow manual linking: disabled.
- Allow anonymous sign-ins: disabled.
- Secure email change: enabled.
- Minimum password length: 8 characters.
- Enable magic links and email OTP: enabled.

### Authentication → URL Configuration

- Site URL: `https://dahlinrobert-lgtm.github.io/Skog/skogskoll/`
- Redirect URL allowlist innehåller samma exakta URL.

Detta verifierar Dashboard-värdena som visades i skärmbilderna den 2026-11-30. Det verifierar inte att ett bekräftelsemejl faktiskt levereras eller att länken slutför ett liveflöde i webbläsaren.

### Återstår att verifiera

1. Kontrollera att migration 006 är installerad och att `watch_areas` har ägar-RLS-policyn från schema/migrationerna.
2. Genomför live signup, e-postbekräftelse, login, session restore och logout.
3. Genomför faktisk list/create/update/delete mot `skogskoll-test`.
4. Testa två separata konton och verifiera att användare A inte kan läsa, uppdatera eller ta bort användare B:s områden (och omvänt).
5. Kontrollera e-postleveransens begränsningar innan externa användare bjuds in; Dashboard-värdena är inte i sig ett bevis på produktionsklar e-postleverans.

## Säkerhetsmodell

- Klienten använder endast publishable key.
- `user_id` sätts från `auth.getUser()`, aldrig från formulär eller localStorage.
- CRUD skickas till `watch_areas`; RLS är den auktoritativa ägargränsen.
- Uppdatering och borttagning filtreras på radens UUID; RLS kontrollerar dessutom ägarskap.
- Ingen anonym databasåtkomst för bevakningsområden.
- Lokal syntetisk matchningspreview och lokala aviseringspreferenser är separata från databasen.

## Verifiering

Enhetstester använder en mockad Supabase-klient och verifierar auth-krav, användar-ID från sessionen, CRUD-anrop och GeoJSON-mappning. De bekräftar inte live-auth, e-postleverans, Dashboard-inställningar eller RLS i den hostade miljön. Dessa måste testas med två separata testkonton innan kundpilot.


## Registreringsfel – klientvalidering tillagd

Efter publiceringen av Auth-formuläret rapporterades feltexten `Anonymous sign-ins are disabled` vid klick på Skapa konto. Skärmbilden visade tomma e-post- och lösenordsfält. I den tidigare implementationen låg fälten utanför ett `form`-element; HTML-attributen `required` stoppade därför inte knappens JavaScript-handler från att anropa Supabase.

Klienten validerar nu e-postadress och lösenord (minst 8 tecken) före både signup och login. Saknade eller ogiltiga värden stoppas lokalt och skickas inte till Supabase. Anonym inloggning ska fortsatt vara avstängd.

Detta är en kodbaserad förebyggande korrigering. Den bevisar inte i sig att live-registrering, mejlleverans eller Supabase-konfiguration fungerar; det måste verifieras efter publicering med ifyllda testuppgifter.


## PR #835 mergad – verifierad CI och publicering

PR #835 (`fix: validate Skogskoll auth inputs before Supabase calls`) mergades 2026-11-30 i commit `d1329318e3cce233349b2ecb16a5780f96a5f0be`.

Efter merge passerade:
- Customer UI tests #643.
- Skogskoll source probe #327.
- GitHub Pages build/deployment.

Kundsidans validering stoppar tom/ogiltig e-post och tomt lösenord eller lösenord kortare än 8 tecken innan Supabase Auth anropas. Anonym inloggning ska fortsatt vara avstängd.

Dessa CI- och deployresultat är inte ett liveprov av Supabase. Kvar att verifiera med användarens testadress är registrering, bekräftelsemejl, bekräftelselänk, login/session, bevakningsområdenas CRUD och tvåkontos-RLS.


## Första liveprov – 2026-11-30

Användaren har rapporterat att registrering och inloggning lyckades i den publicerade kundsidan. Skärmbilder visar att Supabase Auth skickade bekräftelsemeddelandet från `noreply@mail.app.supabase.io` och att kundsidan därefter visar en inloggad session. Detta är ett lyckat första liveprov av registrering, e-postbekräftelse och login i testprojektet.

Kvar att testa:
1. Session restore efter omladdning och ny webbläsarsession.
2. Skapa, lista, uppdatera och ta bort bevakningsområden i databasen.
3. Tvåkontos-RLS: konto A får inte läsa, uppdatera eller ta bort konto B:s rader.

## Produktionsavsändare för Auth-mejl

Supabase standardavsändare `noreply@mail.app.supabase.io` är acceptabel för det här avgränsade testet men ska inte användas som slutlig avsändare för Skogssikt.

Inför extern pilot/produktion ska Supabase Auth konfigureras med en egen SMTP-leverantör och en verifierad avsändare på `skogssikt.se`, exempelvis:

- Visningsnamn: `Skogssikt`
- From: `service@skogssikt.se`
- Reply-To: en bemannad kontaktadress, när sådan finns.

Supabase kräver SMTP-uppgifter från en leverantör som stöder SMTP. Domänen ska verifieras hos leverantören och dess DNS-instruktioner för SPF och DKIM ska följas; publicera även en lämplig DMARC-policy. Behåll Auth-utskick separerade från marknadsföringsutskick och använd inte en personlig användarbrevlåda som standard för systemmeddelanden.

Google Workspace Business Starter är valt som framtida lösning för mänsklig e-post, men ska inte aktiveras förrän v1.0 närmar sig lansering. Det beslutet låser inte valet av separat transaktionell SMTP-leverantör. Lämna DNS/MX orörda tills leverantör och lanseringstidpunkt är bestämda.

Supabase standard-SMTP är begränsad och avsedd för test: den skickar endast till förhandsgodkända adresser och har en låg gräns (för närvarande 2 mejl/timme enligt Supabase dokumentation). Därför krävs custom SMTP före extern användning.


## Första liveprov av bevakningsområden – skapa och lista

2026-11-30 skapade användaren ett cirkulärt bevakningsområde efter inloggning i den publicerade Skogskoll-kundsidan. Skärmbilden visar området i listan "Mina bevakningsområden" och att listan hämtas från kontots testdatabas. Testposten heter `dfgfd`, med radie 5 km och koordinater cirka 63.74646, 19.66455.

Detta verifierar första liveanropet för skapa och lista i testprojektet.

Kvar att verifiera:
1. Omladdning/ny session – posten ska finnas kvar.
2. Uppdatering av namn/område.
3. Borttagning.
4. Tvåkontos-RLS – konto B ska inte kunna läsa, ändra eller ta bort konto A:s post.


## Redigering och kundkarta implementerade – PR #840 (2026-11-30)

PR [#840](https://github.com/dahlinrobert-lgtm/Skog/pull/840) är mergad till main (merge commit `d1054d5734859079a5cb113a92372b55ab624418`).

- Redigeringsläge med "Spara ändringar" och "Avbryt redigering".
- Leaflet-kundkarta med OpenStreetMap-underlag för cirklar och GeoJSON Polygon/MultiPolygon.
- Kartan visas i kundsidan och öppnar inte interna Skog-sidor.
- UI-tester för redigeringsflöde och kartvisning.

GitHub Actions på PR-head: Customer UI tests #654 och source probe #331 = success.

**Detta är kod- och CI-verifiering, inte liveverifiering.** Efter Pages-publicering ska uppdatering, persistens, faktisk kartladdning/-visning och borttagning testas. Tvåkontos-RLS återstår.



## Liveprov – uppdatering och namnvalidering (2026-11-30)

Efter PR #840 har användaren testat redigering av ett befintligt bevakningsområde. Formuläret gick in i redigeringsläge med befintliga värden och knappen "Spara ändringar". Användaren ändrade namnet till `ändrad område`; listan visade därefter det nya namnet och kundsidan bekräftade "Ändringarna har sparats i ditt konto." Detta verifierar ett lyckat liveprov av uppdatering.

Användaren testade också att spara utan namn och med enbart blanksteg. Båda fallen avvisades med meddelandet "Kunde inte spara bevakningen: Ange ett namn på bevakningen." Detta verifierar att tomma/blankstegsvärden stoppas i kundflödet.

Kvar att testa:
1. Att det uppdaterade namnet finns kvar efter sidomladdning.
2. Faktisk kartladdning och visning av område.
3. Slutförd borttagning.
4. Tvåkontos-RLS-isolering.


## Kundkarta – Leaflet-initiering korrigerad i PR #843 (2026-11-30)

PR [#843](https://github.com/dahlinrobert-lgtm/Skog/pull/843) är mergad till main (merge commit `8a420bf64d934739c1c572c04984e3bff44edff5`).

Livefelet var `can't access property "layerPointToLatLng", this._map is undefined`. Korrigeringen byter Leaflet-laddning från ESM via esm.sh till officiellt Leaflet 1.9.4 UMD-script och initierar kartan med center/zoom innan geometri- och tilelager läggs till.

CI på PR-head: Customer UI tests #660 och source probe #333 = success.

**Inte ännu live-verifierat:** upprepa "Visa i kartan" efter GitHub Pages-publicering. Bekräfta att kartunderlag och cirkel/polygon visas. Slutförd borttagning och tvåkontos-RLS återstår.
Efter PR #840 rapporterade användaren felet `can't access property "layerPointToLatLng", this._map is undefined` vid "Visa i kartan". Kodgranskning visar att Leaflet importerades via esm.sh och kartan skapades utan initial `setView` innan kartlager tillfördes. Korrigeringen i branch `fix/skogskoll-leaflet-map-initialization` byter till officiellt Leaflet UMD-script, initierar kartan med ett initialt center/zoom och därefter lägger till cirkel/polygon. Detta är en sannolik rotorsaksåtgärd, inte ännu live-verifierad.

Efter CI och Pages-publicering behöver användaren upprepa karttestet. Kartvisning är ännu inte verifierad.

## Liveverifiering – kundkartan fungerar (2026-11-30)

Användaren har efter PR #843 testat "Visa i kartan" för `ändrad område`. Skärmbilden visar OpenStreetMap-kartunderlag, Leaflet-kontroller och bevakningsområdet som en cirkel. Statusraden visar `Visar: ändrad område. Kartunderlag © OpenStreetMap.`

Kundkartan är därmed live-verifierad för cirkulärt bevakningsområde efter korrigeringen i PR #843. Polygonvisning är inte live-verifierad i denna testomgång.

Kvar att testa:
1. Att det uppdaterade namnet finns kvar efter sidomladdning.
2. Slutförd borttagning och att posten försvinner ur kontots lista.
3. Tvåkontos-RLS: konto B får inte läsa, ändra eller ta bort konto A:s bevakningsområden.


## Kundkarta uppdateras vid borttagning – PR under arbete

Kundklienten håller reda på ID:t för det bevakningsområde som visas i Leaflet-lagret. När borttagningen i Supabase lyckas tas just det områdets lager bort om det är det som visas på kartan. Om ett annat område visas lämnas kartlagret orört. Kartans statusrad bekräftar att kartan har uppdaterats. Om databasborttagningen misslyckas behålls kartan; om listuppdateringen därefter misslyckas anges separat att posten redan har tagits bort.

Detta är en klientbaserad UX-uppdatering och ändrar inte RLS, databasmodell eller käll-/kundvisningsrättigheter. Regressionstest kontrollerar att både källsidan och publicerad Pages-sida innehåller borttagningskopplingen. Liveverifiering efter Pages-publicering återstår.

## 2026-12-20 – Nästa avgränsade Auth-grind (HOLD)

Se [separat testmiljöplan](SKOGSSIKT_V1_AUTH_TEST_ENVIRONMENT_PLAN_2026-12-20.md). Tidigare testprojekt och liveprov är historiska; ingen ny kontakt eller projektändring. Exakt katalog-only kontroll kräver separat ägargodkännande, verkliga Auth/feed-prov i första hand i ny disponibel lokal stack. Ingen återanvändning av befintliga testkundidentiteter eller rådata utan eget beslut.
