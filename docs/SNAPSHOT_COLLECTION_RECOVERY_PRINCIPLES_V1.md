# Gemensam insamlingsprincip – partitionerad, återupptagbar snapshot (V1, förslag)

2026-12-30. Ägarens förslag från Älgdata N3/N4a: bevara godkända delar,
reparera enskilda fel löpande, hämta inte om allt. Detta är en generell
arkitekturprincip för kvalificering av kommande snapshotinsamlingar, inte
automatisk ändring av befintlig drift, rättigheter, bevarande eller SLA.

## 1. Två skilda livscykler

**Insamling:** pending → captured → verified → staged; ett fel i en del
kan lämna retry_pending, review_required, interrupted eller expired.
En verifierad, bytebunden del är oföränderlig. Spara avgränsad fel-/råevidens
i godkänd privat custody under respektive källas retention och rättigheter.
Återuppta endast saknade/underkända delar; upprepa inte verifierade delar.

**Publicering:** partial → reconciled_complete → qualified → published.
En partiell körning kan ha många godkända delar utan att vara en komplett
snapshot. Senaste kompletta jämförbara baseline ska stå kvar, med separat
status/ålder för partiell nyare insamling. Inga falska borttagnings-/historiska
larm, inget missing-as-zero. En ny komplett första baseline är tyst.
Positiva partiella observationer får endast användas i särskilt godkänd
visning/analys där avgränsning, observationstid och ofullständighet framgår;
de får aldrig implicit ersätta helheten. Teknisk fullständighet är inte
kommersiell rätt, dataskyddsbedömning eller kundrelease.

## 2. Gemensam kärna och källspecifik adapter

Återanvänd PM-033:s befintliga [DurableStagingProvider](../scripts/completed_harvest_staging_provider.py)
(PR [#932](https://github.com/dahlinrobert-lgtm/Skog/pull/932)), inte en
parallell generell lagringstjänst:

| Befintlig modell | Generaliserad tillämpning |
| --- | --- |
| StagingIdentity | Källidentitet, logiskt collection/run-ID, plan-, inventerings-, schemafingerprint och partitionsversion; bind datumscope, jämförbarhet, rättighets-/transportbeslut och observationsfönster till planen. |
| BatchKey | Stabil partition/ordinal inom exakt logisk körning; separat attempt-ID och oföränderlig observationsevidens. |
| BatchReceipt | Exakt byteantal, SHA-256, medlemskaps-/ID-hash och antal, readback innan delstatus får bli verifierad. |
| Checkpoint CAS | Atomisk tillståndsövergång, exakt föregående digest, separat historiska receipts; aldrig check-then-overwrite. |
| Publisher | Exakt oberoende reconciliation och kontrollerad atomisk promotion av komplett generation; ingen partiell replacement. |

N4a:s lokala receipt-journal är ett bevis för återhämtningslogik, inte en
implementerad eller kvalificerad DurableStagingProvider. Val av lagring,
åtkomst, åtkomstkontroll, atomik, extern återläsning/host-loss och kostnad
bedöms separat. Det befintliga BatchReceipt kräver positivt feature_count;
en uttryckligen verifierad tom källpartition behöver separat tomhetsbevis
och källsemantik, inte en ändring som likställer tomt med tekniskt fel.

## 3. Regler för plan, fel och tid

1. Frys exakt förväntad partition-/medlemsroster från kvalificerad inventering
   (inte endast ett förväntat antal). Även en ofullständig inventering ska
   synas som HOLD; det är inte tillåtet att trimma listan tills körningen ser komplett ut.
2. Begär endast godkänt scope, med begränsad belastning per källa.
   Journalför insamlingsförsök före anrop och utfall med faktisk lokal
   mottagningstid, eventuell källtidsstämpel, originalreferens och hash.
3. Isolera tillfälliga fel; första passet fortsätter där det är säkert.
   Retry enbart relevanta delar med begränsning, paus/backoff och källspecifik
   felklassning. Permanent innehåll/scopefel granskas och repareras, helst
   offline från bevarat original; ingen automatisk omtolkning till lyckat.
   Globalt stopp gäller åtkomstnekande, rate limit, systemfel eller osäker
   custody/identitet; globalt stopp får inte kringgås genom restart.
4. Återstart måste bevisa samma körningsidentitet, readback av godkända delar,
   tidigare försök/budget, autentiserat tillstånd och exklusiv writer/CAS.
   Ingen tyst reset efter förlorad checkpoint. Ingen ny hämtning när
   verifierat original räcker till riktad ombearbetning.
5. Ingen snapshot får fyllas ut med observationer från annan tid, säsong,
   scope eller generation utan en uttryckligt vald versions-/tidspolicy.
   Sena observationer får vara separat daterad komplettering/revision,
   inte retroaktivt påstådd samma-dag-observation.
6. Full leverans kräver exakt medlemskap, inga oklassificerade luckor,
   inga dubbletter/konflikter, käll- och schema/paritetskontroller, original
   och receipts, samt atomisk publiceringspunkt. Historisk replay ska bevisa
   oförändrade original och endast jämförbara kompletta baselines.

## 4. Exempel på källanpassning (inte godkänd driftsändring)

| Källa | Kandidat för minsta självständigt verifierbara partition | Särskilt villkor |
| --- | --- | --- |
| Älgdata | ÄFO med råa ÄJO-rader | Exakt nationell roster, säsong, registrerad observationstid; N3 129/129 och 3 237/3 237. Regional referens separat. |
| Skogsstyrelsen | Självständig lager-/kommun-/ID-batch eller dokumenterad del-leverans | Prioritet vinterläge; exakta ObjectID och CRS/schema. Full ZIP måste hållas som ett original om delhämtning saknar provad semantik. |
| Länsstyrelsens diarier | Självständigt län/tidsfönster om metoden tillåter | Befintlig paus, dataskydd, rättigheter, giltigt scope och gallring orörda. |
| GBIF/Rovbase | Oberoende kvalificerad export-/sökenhet | En enda versionsbunden arkivfil är atomisk; fortsätt inte godtyckligt byteintervall utan verifierad range/ETag/version. |
| Sentinel/CDSE | Rutor/scener eller metadatafönster | Utebliven scen/skymd observation är inte negativ markförändring. Metadata-only-grind kvar. |
| NVR/NVDB/fastighetsdata | Självständig leverans, lager eller geografisk partition där leverantörens semantik medger | Rättigheter, bevarandepolicy, nyckel/versionsscope och komplett inventering måste kvalificeras före förändringsslutsats. |

Om en källa endast levereras som en atomisk fil, är *filen* partitionen.
Återuppta bearbetningen av oförändrade lokala bytes, inte hitta på en
oberoende källpartition. Alla källor behöver inte samma tidsfönster eller
retrybudget som Älgdata; 3/60s/90 min i N4a är syntetiska testgränser.

## 5. Utvecklingsordning

1. Älgdata som första vertikal: N4a.2 adapter, N4a.3 privat beständig
   checkpoint integration och recovery proof; N4b historisk replay. N5
   separat beslut om återkommande körning.
2. PM-033: mappa en provad källadapter till befintligt stagingprotokoll och
   gemensam status/receiptmodell; mät faktisk mängd återhämtade delar och
   undvikna anrop, godkänd ledtid, stale/partial, felklassning, resurskostnad.
3. Källvis kvalificering, inte masstillkoppling. Prioritera källor med
   stor partitionerbar volym och redan tillåten teknisk åtkomst.

Referenser: [Skog #932](https://github.com/dahlinrobert-lgtm/Skog/pull/932),
[alg-grasmyr #110](https://github.com/dahlinrobert-lgtm/alg-grasmyr/pull/110),
[#111](https://github.com/dahlinrobert-lgtm/alg-grasmyr/pull/111),
[#112](https://github.com/dahlinrobert-lgtm/alg-grasmyr/pull/112).
Detta gäller datainsamling, inte GD9:s separat avgränsade
paket-/index-/signaturmanifest och dess G0–G5 trust gates.
