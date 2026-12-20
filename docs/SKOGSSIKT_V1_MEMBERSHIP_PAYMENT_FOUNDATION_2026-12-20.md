# Skogssikt v1 – kundregister, medlemskap och betalningsgräns

2026-12-20. **HOLD – syntetiskt förberedelsearbete, inte produktionsbetalning.**
Robert efterfrågade kund-/medlemsregister, login, separat utrymme för betalande
kund, vidarebefordran till betalningslösning och tillbaka, med verifierad
betalningsbekräftelse före åtkomst. Återanvänder tidigare
[produktåtkomstmodell](SKOGSSIKT_PRODUCT_ACCESS_MODEL.md),
[entitlement-/API-design](SKOGSSIKT_ENTITLEMENT_API_DESIGN.md) och
[Auth-runbook](SKOGSKOLL_SUPABASE_AUTH_SETUP.md). Befintlig schema har
auth.users-ägda watch_areas, alert/push och källtabeller, inte dessa
nya kund-/betalregister. Ingen SQL/migration, produktionskod eller
resurs ändras här. Historiskt skogskoll-test lämnas orört.

## 1. Logiskt kundregister, inte en extra lösenordsdatabas

| Logisk relation | Minsta föreslagna data och ägarskap |
| --- | --- |
| auth.users | Befintlig identitetskälla; verifierad session + e-post; aldrig duplicera lösenord |
| customer_profiles | user_id (unik FK auth.users), skapad, kontostatus; endast erforderliga profilfält |
| billing_customers | user_id, provider, external_customer_id; unik provider+extern ID, privat |
| checkout_intents | intern opaque ID, user_id, plan_key, servervalda externa referenser, giltighet, status; unik per godkänt försök |
| subscriptions | enligt tidigare design: user_id, plan, provider/ref, status, period, verifieringsrevision |
| subscription_items + entitlement_grants | stabila produkt-/funktions-ID, provenance, giltighet, återkallning |
| payment_event_receipts | provider+event_id unik, hash, status/attempt, policy- och avstämningsrevision; minimal audit |

Logisk modell för granskning; inte beslut om faktiska SQL-tabellnamn eller
lifecycle/retention. En användarbaserad basplan i MVP; organisationskonto
senare. Ingen kortdata, bankinformation, lösenord eller betalningshemlighet
i Skogssikts kundregister. Betaltjänsten får bara nödvändiga referenser och
uppgifter för köpet, aldrig kundens bevakningsområden/fastighetsdata.
Separat beslut om uppgifter, retention, personuppgiftsbehandling,
fakturering, konsumentvillkor, accepterade planer/priser/valuta/moms.
Inga riktiga kundposter skapade.

## 2. Föreslagen kundresa

1. Registrera/inlogga och verifiera e-post/session via befintlig Auth.
   Servern skapar/upsertar kundprofil idempotent med auth.uid(), inte e-post
   eller klientlämnat user_id som betalningsbindning.
2. Kunden ser **Mitt medlemskap**: registrerad, bekräftelse väntar, betald,
   utgången, uppsagd, återbetald/under utredning, okänd.
3. Kunden väljer godkänt erbjudande (ej beslutat). Servern låser intern
   plan/pris och skapar exakt checkout-intent, spårbar kund-/abonnemangsref.
   Klient får endast validerad provider-hostad checkout-URL för godkänt
   test-/live-realm; inga godtyckliga pris-/customer-ID/return URL-parametrar.
4. Betalning sker i providergränssnittet. App/webb återgår till en fast,
   tillåten return-route. App/deep-link och betalningsregler för ev native
   app granskas separat innan appintegration. Browser return visar väntande
   eller hämtar aktuell egen serverstatus – **den är aldrig betalningsbevis**.
5. Betalningsleverantören meddelar servern via signerad webhook. Servern
   verifierar råbody/signatur/tidsgräns/referenser, avstämmer aktuell
   auktoritativ betalnings-/abonnemangsstatus (inte enbart händelsetyp,
   success URL, kundens self-report eller eventets ordning), uppdaterar
   atomiskt receipt och entitlement med idempotens. Ingen browser-access
   till webhook- eller privilegierade tabeller.
6. Skyddad kund-API läser aktiv serververifierad grant per anrop; kräver
   även aktuell session, rätt ägare och dataset/publiceringspolicy för
   exakt purpose. UI visar serverstatus men är aldrig säkerhetsgrind.
   Vid utgång, uppsägning, misslyckad betalning, refund/chargeback, driftfel
   eller oklar/stale policy: fail closed enligt explicit beslutad period/
   grace-policy; bevara historik. Ingen automatisk grace-period i fixture.

Provideroberoende arkitektur. Som dokumentärt exempel, inte leverantörsval:
[Stripe checkout fulfillment](https://docs.stripe.com/checkout/fulfillment?ui=full-page)
och [webhooks](https://docs.stripe.com/webhooks) kontrollerade 2026-12-20:
webhooks behövs även om kunden återvänder; leverans kan dubbleras eller
komma i fel ordning. [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security),
[sessions](https://supabase.com/docs/guides/auth/sessions) och
[changelog](https://supabase.com/changelog.md) kontrollerade: identitet,
aktuell session, grants och RLS är separata skikt. Ingen verklig
provider-API, SDK, signaturmodell, checkout eller konto anslutet.

## 3. Syntetisk verifierbar grund

- [Server-fixture](../skogskoll/tests/fixtures/customer-membership-payment-fixture.mjs):
  injicerad betrodd verifierad/aktiv principal (emailVerified, sessionId),
  in-memory kundregister, exakt en syntetisk checkout per medlem, .invalid
  URL (aldrig öppnad), egen status/return, HMAC-SHA256 rawbody + timestamp
  med enbart syntetisk testnyckel, avstämning via injicerad aktuell
  provider-snapshot och exakt checkout/customer/subscription/plan-bindning.
  Reader-policy och owner-gate separata. Receipt/duplicate digest och
  monotont avstämningsrevision; motsägelse, stale, saknad eller felaktig
  evidens ger deny/unavailable, inga nya data exponeras. Syntetisk
  femminuters färskhetsgräns och periodgräns, ingen verklig SLA eller
  cache/reconciliation-strategi. Signaturformatet är inte en faktisk
  leverantörs eller nätverksprotokolls implementation.
- Första enbart syntetiska skyddade funktionen
  `feature.forest.personal_feed` följer produktåtkomstmodellens ID.
  API-design använder även namnet feature.forest.feed; slutlig katalog/
  alias ska avstämmas före produktionsintegration. Inget pris eller beslut
  om gratis/premium-paket. Betalning beviljar inte andra funktioner.
- [Medlemsstatus-projektion](../skogskoll/tests/fixtures/customer-membership-view-fixture.mjs)
  och [test-only medlemsvy](../skogskoll/tests/browser/customer-journey/membership.html).
  Lokala testscenarier, "simulera öppning", återkomst väntande och
  badge endast från koherent syntetiskt serversvar. Fristående förhandsvisning,
  inte ansluten till server-fixturen i webbläsaren; scenariovalet har
  ingen säkerhetsauktoritet. Ingen verklig betalningsredirect/login.
- [13 Node-metoder](../skogskoll/tests/customer-membership-payment.test.mjs)
  PASS lokalt Node 24.24.0, UI syntax OK. Kombinerad kundrese-/medlemsregression: 27/27 Node + 2/2 Python boundary PASS (29/29). Ordinarie UI CI inkluderar via
  glob. Två syntetiska identiteter, misslyckad betalning/refund/dispute/
  uppsägning/expiry, return-manipulation, obehörigt främmande scope,
  signaturfel, dubblett, felordning, stale/konflikt/outage, session/logout,
  datarättighet, UI-status och statisk lokal routegräns. Ingen browser
  exekverad. Ingen faktisk registrering, RLS, webhook eller betalning.

## 4. Säkerhets- och livscykelgrindar före faktisk integration

Ny server-side kund-API/RLS/grants design behöver verifierad auth.users-
relation och sessionbarriär, least privilege-serverroller, kundstatus endast
för egen användare, ingen client-write till subscription/entitlement/
receipt. Webhook endpoint separat från kund-JWT, med exakt officiell
provider-signatur, secret rotation, body limits, idempotency, verklig
transaktion/replay, periodisk reconciliation av missade events och
serialiserad current-state kontroll med leverantörsspecifik semantik.
Fixture-revision är inte verifierad provider-version; ingen ordning utifrån
event timestamps. En synkron in-memory Map är inte beständig deduplicering,
ingen verklig concurrency-/rollback-/revocation response-barriär.
Samma receipt får inte skriva över historik; konflikter kräver reconciliation/
review. Inget produktionsklarhetsbevis.

Nästa: koppla ihop den separata kundklientens medlemsvy med en test-only
serverrespons för account/check-out/status och den redan signerade
versionsbundna feed-fixturen, direkt API-test med två namespace/sessioner
och separat rättighetsgrind. Därefter designgranska minimal test-only
DB-tabell-/RLS-kandidat och först sedan separat val av betalningsleverantör,
provkonto, avtal och kostnad samt testmiljö/engångskörning. Ingen debit,
registrering av leverantör, betal-/molnresurs, installation, verklig SMTP,
kunddata eller lansering utan beslut.

## Ägarbeslut 2026-12-20 – produktprioritering

Betalande kund/medlemskap och extern checkout bevaras som framtida
produktförutsättning; den beskrivna implementeringssekvensen ovan är
parkerad tills alla avsedda v1-kärnfunktioner finns på plats. Ingen
aktiv betalningsgrind i v1-kärnflödet, inget val av betalleverantör,
pris, plan, webhook, migration eller providerkonto nu. Den separata
syntetiska medlemsfixturen behålls för framtida arbete, utan att
kopplas till feed-adaptern. Identitet, ägarskap, session och
datapubliceringsrättighetsgrind behövs för v1 oberoende av betalning.
Fortsätt med [kundklientens kärnflöde](SKOGSSIKT_V1_SYNTHETIC_CUSTOMER_CLIENT_2026-12-20.md).
