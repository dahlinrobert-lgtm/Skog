# Skogskoll – Supabase Auth och testmiljö

## Syfte och avgränsning

Kundsidans autentisering och CRUD för bevakningsområden använder det separata Supabase-projektet `skogskoll-test`. Funktionen omfattar endast konto, session och användarägda rader i `public.watch_areas`.

Detta aktiverar inte datainläsning, matchnings-RPC, historik, kundvisning av avverkningsanmälningar eller e-post-/pushaviseringar.

## Klientkonfiguration

Den statiska GitHub Pages-klienten använder projektets URL och en Supabase publishable key. Publishable-nyckeln är en publik klientidentifierare, inte en hemlighet. Den får endast användas tillsammans med korrekt RLS och begränsade API-grants. En `service_role`-nyckel får aldrig förekomma i webbläsarkod, GitHub Pages eller klientkonfiguration.

Supabase JS laddas från en versionspinnad ESM-distribution (`@supabase/supabase-js@2.86.0`). Om CDN eller nätverksåtkomst blockeras fungerar inte inloggning; detta påverkar inte worker-flödena.

## Dashboardinställningar som måste verifieras

I Supabase Dashboard för `skogskoll-test`:

1. Authentication → Sign In / Providers: verifiera att Email är aktiverat och att signup är tillåtet.
2. Authentication → URL Configuration: sätt Site URL till den publicerade kundsidans exakta GitHub Pages-origin/sökväg och lägg till den som tillåten redirect URL.
3. Bestäm om e-postbekräftelse ska vara aktiverad. Om den är aktiverad visar klienten att användaren behöver bekräfta e-post innan inloggning.
4. Kontrollera att migration 006 är installerad och att `watch_areas` har ägar-RLS-policyn från schema/migrationerna.

Dashboardinställningarna har inte kunnat läsas eller ändras av denna kodändring och kräver manuell verifiering.

## Säkerhetsmodell

- Klienten använder endast publishable key.
- `user_id` sätts från `auth.getUser()`, aldrig från formulär eller localStorage.
- CRUD skickas till `watch_areas`; RLS är den auktoritativa ägargränsen.
- Uppdatering och borttagning filtreras på radens UUID; RLS kontrollerar dessutom ägarskap.
- Ingen anonym databasåtkomst för bevakningsområden.
- Lokal syntetisk matchningspreview och lokala aviseringspreferenser är separata från databasen.

## Verifiering

Enhetstester använder en mockad Supabase-klient och verifierar auth-krav, användar-ID från sessionen, CRUD-anrop och GeoJSON-mappning. De bekräftar inte live-auth, e-postleverans, Dashboard-inställningar eller RLS i den hostade miljön. Dessa måste testas med två separata testkonton innan kundpilot.
