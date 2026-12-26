# PM-025 – Versionsbunden källinformation (offlineprov)

Status: intern dokumentär testkandidat, inte en publiceringspolicy eller kundfunktion.

## Underlag

#2365 verifierad merged på `4675168ed48ac8d49fe938fb62e56257b607a356`; head UI/probe och merge-commitens probe, customer-ui-tests, build, report-build-status och deploy success. Tidigare [syntetiskt UI-prov](SKOGSSIKT_SOURCE_INFORMATION_REHEARSAL_2026-12-26.md) oförändrat.

Källregister `data-platform/config/sources.yml`, schema 2, 56 källor (4 provenance, 19 operations), Git-blob `0d9135d808f518a96d06c910eeae01b91a3beabb`, SHA-256 `f19f9195a1c177ed6ff16b9aa4fbf2ba543f0f96156d6bb86c1ef40072b6e891`. Identitet, inte autenticitet eller attesterad rättighet. Exakt registerbytes från #2365; oförändrad i senare main `bce8a33a38217e2eca3827cce36740b5ba702a33`. En ändrad byte kräver nytt granskat pinbeslut, inte automatisk uppdatering. Inga nya källanrop.

## Urval och betydelse

| Registerkälla | Dokumentärt resultat (inte licensbeslut) |
| --- | --- |
| skogsstyrelsen.harvest_notifications | Villkorad generell CC0, exakt lager återstår; ingen provenance, operations väntar produkt-/lagerkontroll. |
| skogsstyrelsen.volume.omdrev3 | Villkorad CC0, rekommenderad kredit, exakt produkt/asset kvar; operations saknas. |
| lansstyrelsen.actions_in_water | Gemensamt system; angiven källkredit krävs men API-specifik scope kvar; operations saknas. |
| naturvardsverket.protected_areas | Okänd exakt lagerlicens, preliminär provenance, ingen licens-URL registrerad, operations saknas. |
| lantmateriet.fastighetsindelning_nedladdning_vector | CC BY 4.0 inom särskilt godkänt ändamål med GDPR-villkor, ingen provenance, kundvisning conditional. |
| lantmateriet.fastighetsindelning_direkt | Separat produkt; villkor inväntas, ingen provenance; inte täckt av nedladdningsbeslutet. |

[Offlineprojektion](../data-platform/scripts/rehearse_pm025_source_registry.py) väljer endast dessa nycklar i fast ordning, avvisar annan byteidentitet, schema, dubbletter och felaktiga valda fält. Lokal CLI ger enbart provsammanfattning. Projektionen är intern; ingen produktionsimport eller ny workflow. Den bevarar registertext om licens/bedömning/kommersiellt bruk/kredit och skilda rättighetskontrolldatum; provenance om deklarerad producent/distributör/datasetbeskrivning/credit status, text, scope och reviewdatum. Licens- och attribution-URL registreras endast som närvaro, inte länk eller giltighetsbevis. Operations ger endast registerets kundvisningsstatus och verifieringsdatum. Frånvaro av provenance/operations är null, inte infererad från provider. Ingen rådata, endpoints, interna evidensreferenser eller beslutsexport. För aktuell produkt och användning är separat exakt rättighetsgranskning nödvändig; tidigare registerbedömningar kan avvika från senare dokument och projektionen löser inte det.

Varken registrerad datasetbeskrivning, operations.last_verified eller rights.evidence_checked_on är faktisk dataset-ID, källdatum eller komplett observationsdatum. Dessa samt senaste försök, processing, aktualitet och godkänd kundkredit är explicit null. Ingen rad kan ge kund-/publik metadataauktorisation eller snapshotbevis, även vid registrerad 'approved'. Inte en generell sanerare; ingen automatisk omklassificering till UI-fixtures eller bekräftelse av verklig attribution/URL. Det privata mappingtestet använder manipulerade strukturer för att testa spärrar; det är inte ett alternativt live-ingångskontrakt.

## Verifiering

Python 3.12.16 / PyYAML: befintlig registryvalidator PASS (56/4/19); CLI PASS (6 valda, 0 auktoriserade); 10/10 nya unittest-metoder PASS. Node 24.24.0: befintlig PM-025 source-information regression 19/19 PASS. Exakt ingångsblob verifierad. Inga nya hosted CI-jobb aktiverade; Pythonprovet körs lokalt, inte automatiskt genom befintliga UI-jobbet. Ingen produktionskod, data, workflows, register, licensstatus, kundbehörighet eller V1-prioritet ändras.

```sh
python data-platform/scripts/validate_source_registry.py
python data-platform/scripts/rehearse_pm025_source_registry.py
python -m unittest discover -s data-platform/tests -p test_pm025_source_registry_rehearsal.py -v
node --test skogskoll/tests/pm025-source-information.test.mjs
```

## Nästa steg

1. Separat offlineinventering av auktoritativa snapshot-/manifestkontrakt för ett prioriterat källscope (börja avverkningsanmälningar). Separat bevisbindning av källnyckel, scope, försök, senast komplett jämförbar observation och fullständighets-/täckningsbevis; partial/fail får inte skriva över complete. Inga historiska baslinjelarm eller falska borttagningar.
2. Efter verifiering av kedjan: explicit metadata-allowlist, behandling, källa/rättighetsreconciliation på produkt-/lagernivå och separat releasegrind.
3. Först därefter kundintegration och PM-035-layout/browseracceptans; egen presentation, ingen konkurrentkopiering. Publicering, export, avisering och ny dataåtkomst kräver respektive ordinarie grind.

Inga nya provider-/Azure-/Supabase-/Actions-dispatcher, installationer, kostnader eller produktionsändringar.
