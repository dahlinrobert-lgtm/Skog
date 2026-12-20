# PM-038 – Avgränsad prövning av uppskjutet restarbete (2026-12-20)

## Status och beslut

Skog [#2037](https://github.com/dahlinrobert-lgtm/Skog/pull/2037) verifierad mergad a7b69821ddeaa6eab0673f53804bcc99638a2455, [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50686170227) success. PM-037 verklig Azure-auktoritet fortsatt HOLD; rollantal okänt. Ordinarie PM inventory #131/#132 och publisher #121/#122 redan verifierade för samma vecka; autentiserad vy och verklig veckojämförelse kvar.

PM [#152](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/152) staged, head 6df2e3a86d9c1772d11e25a17f0773e650c1fc38: separat offline testkontrakt, ingen ny runtimeintegration. 75/25 är illustrativ uppskattad arbetsfördelning, inte färdigprocent, tröskel, kostnadsuppgift eller automatiskt beslut; null tillåts. Kärnleverans kan vara verifierad medan huvuduppgiften fortsatt öppen.

## Rehearsal

Exakt snapshot och exakt innehållsbedömning bindas till separata externt verifierade digestset; digest är inte autentisering och verklig verifierare saknas. Recompute current proposal; en nedåtgående review_only deferred_candidate per entydig huvuduppgift, uttömmande partition i core, mandatory, en öppen rest; verifierade core/mandatory med evidens; alla lokala beroenden lösta, inga strukturerade downstream-beroenden på rest eller huvuduppgiften. Sju explicita gate-clearances (security, rights, privacy, data_completeness, operations, documentation, release) krävs. En oberoende granskare måste dessutom materiellt verifiera att partition och beroendekarta är uttömmande, att rest verkligen är oberoende och att clearances stämmer. Ingen textanalys kan bevisa det.

Syntetisk positiv fixture, 75/25 och okänd split; negativa tester på okända/saknade grindar, ofullständig partition, fel fas, ej verifierade grindar, lokala/omvända beroenden, stale veckoövergång, partial inventory, revision, manipulation, okänt trustset och felaktig procent. 7 nya + 12 befintliga weekly/replay testmetoder = 19/19 lokalt Python 3.12.16; exakt readback tre PM-filer. Hosted CI pending. Output endast reviewable_deferral_only eller held; task_completion_inferred, priority_changed, deferral_authorized, release_authorized, execution_authorized alltid false. Befintlig proposal_catalog och replay_dispositions ändras inte och nedåtgående accept hålls fortsatt. Ingen verklig bedömning, ägarbeslut, resursvärde, backlogstatus, prioritet eller definition of done ändrad. En fast begränsning är en restpunkt per prövning; flera restpunkter/oklar beroendegraph kräver separat design.

## Nästa steg, ordinarie kadens

1. Ägare verifierar den befintliga autentiserade Project Manager-vyn: aktuell inventory, två kända förslag om snapshot är från veckan 14 december, resursactuals ej publicerade. Rapportera endast funktion/avvikelse, inga privata uppgifter; aktuell snapshot kan ha ändrats.
2. Efter 2026-12-21 kl 07:00 Stockholm (06:00 UTC), invänta ordinarie inventory/publisher, hämta och matcha run/artifact/head/metadata-digests, jämför exakt verifierade intilliggande veckosnapshots offline via befintlig compare_weeks; stale/unknown/partial ger ej downgrade/removal. Om bedömningar saknas skall inga gamla förslag automatiskt förnyas.
3. Separat auktoriserad ägardisposition, oberoende semantisk bedömning, custody/lås/återprioritering och historik innan faktisk säker deferral får accepteras. Inga nya kostnader, scheman, manuella dispatch, grants eller publicering. P0/P1-ordning, PM-037 sentinel och #148 held oförändrade.
