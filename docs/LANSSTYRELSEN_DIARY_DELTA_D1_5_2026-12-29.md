# D1.5 – samlad utvärdering av diariedeltalagring och produktionsgrind (2026-12-29)

**Syntetisk utvärdering dokumentärt avslutad för denna omfattning; skarp lagringsmodell och drift HOLD.** [#2658](https://github.com/dahlinrobert-lgtm/Skog/pull/2658) verifierad mergad vid `566b78419b680a13fc777b2329a6a39be6c7de25`; tre centrala main-dokument lästa vid samma SHA. Ägarbeslut B: offline, ingen ny myndighetskontakt. Ingen ny benchmark, verklig rådata, flytt, radering, provideråtkomst, arbetsflödesändring eller release. Tidigare testresultat återanvänds, inte summerade som oberoende tester.

## 1. Vad har faktiskt förbättrats?

| Etapp | Exakt syntetisk omfattning | Resultat / avgränsning |
| --- | --- | --- |
| [D1.1](LANSSTYRELSEN_DIARY_DELTA_D1_1_2026-12-27.md) | 20 försök, 18 admitted/2 karantän, 24 013 logiska rader, 1 014 versioner, 1 001 aktuella ärenden | Kanonisk full-per-run 9 872 447 → 2 646 479 byte (73,19%); jämförbar hel-gzip 1 399 191 → 1 034 963 (26,03%). Båda exakta; inte verklig råtransport, Git-pack eller ackumulerad state/events. |
| [D1.2](LANSSTYRELSEN_DIARY_DELTA_D1_2_2026-12-27.md) | 68 försök, 64/4, 25 slutärenden, 27 transitions | SQLite + befintlig B3/B4 receipt/admission, 7/30 **admitted** mellan checkpoints. Slutfil 315 392 B båda, införda BLOB-byte 164 174/161 790 (inte fysiska skrivningar). Full B3 audit 42,963/47,322 ms; efter audit hel projektion 10,412/10,530 ms, checkpoint+tail 0,218/0,682 ms (median 5). 6 faktiska processavbrott; historiken kvar. |
| [D1.3](LANSSTYRELSEN_DIARY_DELTA_D1_3_2026-12-27.md) | Två separata 1 600-case/45-försökskohorter, 93 714 rader vardera, 5/40 promille planerad churn, 42/3, slut 1 602 ärenden; observerade ändringar 346/2 754 | Filarkiv 7/30 **attempts**, jämförelse nedan; exakt kanonisk run parity, oberoende syntetisk projektion-fold och förpinnad historik, full och delta7 oförändrade. Inte B3/B4-råevidens eller faktisk portalpopulation. |
| [D1.4](LANSSTYRELSEN_DIARY_DELTA_D1_4_2026-12-27.md) | 32 initialfall/32 försök, 30/2, 34 slutärenden | Lokal fsync + SQLite catalog CAS, 5 faktiska processavbrott, gammalt eller nytt verifierat head. En 81 709 B delta7-generation → 32 530 B delta30 (60,19% mindre), men totalt kvarvarande 320 623 → 353 153 B (+10,15%). |
| [D1.4b](LANSSTYRELSEN_DIARY_DELTA_D1_4B_2026-12-29.md)–[D1.4c](LANSSTYRELSEN_DIARY_DELTA_D1_4C_2026-12-29.md) | Samma disposable lagringsfamilj, kooperativa lås och delad privacy-modell | En konkurrerande vinnare, gammal catalog pin/stale ticket nekas; aktuell privacy-vänteperiod/restriktion/upstream måste fortfarande tillåta exakt lane. Inte distribuerad atomäritet eller faktisk payload. |
| [D1.4d](LANSSTYRELSEN_DIARY_DELTA_D1_4D_2026-12-29.md)–[D1.4e.1](LANSSTYRELSEN_DIARY_DELTA_D1_4E1_2026-12-29.md) | Fysisk roster, in-memory respektive lokal beständig kontrollpunkt; en syntetisk medlem × två representationer × sex lanes per head =12, 24 totalt | Verifierade lokal omstart, lost reply, pending/old/third/foreign HOLD och exakt vald medlemskapspinne. Återställs även vittne och gammal förväntning kan gammal metadata godtas. Inget skyddat oberoende externt head eller komplett verklig medlems-/kopiekarta. Observation och mapping inte atomära genom vittnets commit. |

D1.1 14/14, D1.2 95/95, D1.3 151/151, D1.4 215/215, D1.4b 45/45, D1.4c 77/77, D1.4d 39/39, D1.4e.1 44/44 är tidigare rapporterade **överlappande** lokala suites, inte en total, värdplattformens CI eller D1.5-testrun. D1.4e är en dokumentär ruta.

## 2. Jämförbara uppmätta filarkiv, D1.3

Källa: [exakt benchmark receipt](LANSSTYRELSEN_DIARY_DELTA_D1_3_BENCHMARK_2026-12-27.json). Låg/hög churn är två konstruerade kohorter, inte intervall för faktisk källa. Filbytes inkluderar index och checkpoints, **exkluderar** separat 3 648 B anchor. Ingen fysisk diskallokering, Git-pack, faktureringsstorlek eller besparing i befintlig drift.

| Modell | Låg / hög, byte | Minskning vs full, låg / hög | Full history audit s | Projektion checkpoint+tail s | Sista försök s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full per attempt | 16 778 486 / 16 961 164 | 0 / 0% | 2,120 / 1,807 | 2,197 / 1,936 (utan checkpoint) | 0,042 / 0,047 |
| Delta7 + 6 checkpoints | 8 158 826 / 9 291 222 | 51,37 / 45,22% | 2,008 / 2,356 | 0,185 / 0,239 | 0,135 / 0,146 |
| Kompakterad delta30 + 1 checkpoint | 4 564 791 / 5 225 719 | 72,79 / 69,19% | 1,714 / 1,708 | 0,613 / 0,707 | 0,504 / 0,565 |
| Hel45 utan checkpoint | 3 840 637 / 4 376 156 | 77,11 / 74,20% | 1,605 / 1,819 | 1,533 / 1,708 (utan checkpoint) | 1,381 / 1,407 |

Byggtid full 2,433/2,270 s (generator exkl.), delta7 4,226/4,089, delta30 3,989/4,146, hel45 3,559/4,085; olika arbete ingår, inte jämförbar end-to-end ingestion SLA. Varma enstaka lokala tider, inga kalla/hostade/externa prov. Matchade full/delta payload-grupper om 30 (exkl index/checkpoint/anchor) 75,01/72,18% mindre: versiondeduplicering, inte bara gzip-gruppering. Checkpoint+tail kan lyckas trots skadat tidigare segment; endast full historikaudit mot självständigt bevarad pin kan kontrollera prefixet. D1.2:s projektionstid efter B3-audit och D1.3:s projektionstid jämförs inte direkt.

**Rekommenderad designkandidat, inte aktivering:** ett ordnat append-only observations-/receiptarkiv med exakt version + medlemskap och separata checkpoint-projektioner. Använd delta7 som arbets-/korttidskandidat (kortare tail) och skapa delta30 som ny verifierad arkivgeneration, inte som överskrivning. Delta30 ger 43,76–44,05% lägre generationsstorlek än delta7 i D1.3 och är 18,86–19,41% större än hel45, men snabbare checkpoint-/sista-försöksläsning här. Full per-attempt är stark comparator och originalen bevaras; hel45 är utrymmesjämförelse, ej förstahandsval. 7/30 är pilotparametrar baserade på **attempts** i D1.3, inte kalenderdagar, verklig insamlingsfrekvens, garanterad latens eller vald produktionspolicy. D1.2 intervall räknar admitted; ingen sammanblandning. Misslyckade/försenade observationer bevarar receipts/karantän när kvalificerat, får aldrig skapa falska borttagningar eller initiala historiska larm.

## 3. Kapacitetsräkneexempel (inte prognos)

Formel: N × (uppmätt 45-försöksarkiv + en 3 648 B anchor per oberoende, identiskt dimensionerad syntetisk kohort). Retained är full + delta7 + delta30 + **en** anchor per kohort. Nedan decimal MB (1 MB = 1 000 000 byte), avrundat till två decimaler. Åtta block =360 attempts, 40 block =1 800 attempts; ungefär ett/fem år *endast om* exakt ett försök per dag utan variation, inte observerad takt. Separata upprepade testblock nollställer kohortens historia, ingen kontinuerlig växande historik, absolut ingen nationell prognos. En verklig växande checkpoint/eventlogg, skilda scopes, rollbacks, karantän, katalog, vittne, reservkopior och tomma/svaga körningar förändrar totalen. D1.3 mätte inte dessa upprepningar.

| Hypotetiskt alternativ | 1 block låg/hög MB | 8 block låg/hög MB | 40 block låg/hög MB |
| --- | ---: | ---: | ---: |
| Full + anchor | 16,78 / 16,96 | 134,26 / 135,72 | 671,29 / 678,59 |
| Delta7 + anchor, endast denna generation | 8,16 / 9,29 | 65,30 / 74,36 | 326,50 / 371,79 |
| Delta30 + anchor, endast denna generation | 4,57 / 5,23 | 36,55 / 41,83 | 182,74 / 209,17 |
| Hel45 + anchor, endast denna generation | 3,84 / 4,38 | 30,75 / 35,04 | 153,77 / 175,19 |
| Full + delta7 + delta30 + anchor, alla kvar | 29,51 / 31,48 | 236,05 / 251,85 | 1 180,23 / 1 259,27 |

De tre delta-only-raderna är **jämförelser**, inte tillstånd att ta bort original. Samtliga tre representationer kvar ger i detta räkneexempel +75,82/+85,57% mot full+anchor. D1.4 mätte en verklig *syntetisk* ökning +10,15% vid tillägg av kompakterad generation (annan liten testkohort, inklusive katalog), inte minskning av totalen. Räkna inte generationens 69–73% som faktisk total besparing. Ingen kostnad i kronor kan härledas; faktiskt val av tjänst, nät/operationer/egress, fysisk kapacitet, datatillväxt, retention, redundans och återställningskostnad okända. PM027 cost unknown avslutat oförändrat.

### Verklig historisk metadata, separat jämförelsegrund

[C1a.3](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C1A3_2026-12-27.md) / [manifest](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C1A3_MANIFEST_2026-12-27.json): 20 historiska lyckade output commits 7–27 dec UTC, 60 unika Git blob-ID:n, 702 678 205 annonserade byte. Eventloggar 537 987 628 (76,56%), state 164 582 850, sammanfattningar 107 727; state + events 99,98%. Detta identifierar den största **logiska** volymen att senare undersöka (cumulativ events/state), inte verifierad fysisk pack-/faktureringsstorlek eller faktisk append-only byteprefix. Inga rådata hämtades, ingen färsk retention/readback eller källa antagen komplett. D1.1/D1.3 modellerar kanoniska observationsrader och inte befintlig state/events; inga procentsatser får appliceras på 702 MB, inga löften om 50/70% disk- eller kostnadsvinst. Vid separat godkänd verklig pilot: mät exakta originalbytes och oberoende prefix/transition parity före/efter, rå vs komprimerad vs fysisk/billed bytes, all retained overhead och faktisk återställning.

## 4. Kvarstående grindar – återanvänd befintliga, ingen ny parallell policy

| Krav | Syntetiskt belägg / faktiskt återstående |
| --- | --- |
| Datainhämtning och coverage | D2.2b i separat fixture visar cursor-missar (registration 4/7, modified 5/7, full reconcile 7/7); ingen verifierad modifieringsfeed, ordning, tidszon, belastnings-/transportgräns eller nationell täckning. Storage delta är inte source delta. Ägarens B kvar: D2.2e.5d HOLD. |
| Original/custody | Exakt kanonisk parity lokal; verklig C1c.2 separat rights/method/privacy/identity/transport/grant, ingen råbytesåtkomst i denna PR. Bevara befintlig historik; ingen cleanup eller omskrivning. |
| Oberoende och atomäritet | D1.4e sex rutter HOLD, GD9.5c 96 krav (90 unknown + 6 not granted), ingen kvalificerad rutt. D1.4e.1 gemensam OS/admin/restore domän, publik fixture-nyckel, check/commit-race; oberoende betrodd monotont head, färskhet/nyckelrotation och säkert handoff kvar. |
| Retention/dataskydd och kund | Gemensam P0.1–P0.6, exakt ändamål/roller/coverage/full UseKey + Target + lane/payload/decision, full verklig kopieroster, aktuell graph-restriktion/review/expiry, separat säker release. P0.6A är vald avverkningspilot, ej diariegodkännande. Bevarande av original i test är inte juridisk retention-grant. |
| Resurser/återställning | D1.4 lokala per-worker hårda AS 512 MiB/CPU 8 s/fil 32 MiB, förälder 15 s join; prov med lägre CPU/wall/file limits. Ingen uppmätt peak RSS i de jämförbara D1.1–D1.4 receipts, AS är inte RSS; ingen hård totaldiskkvot, cold/remote RPO/RTO, Windows/power-loss eller process-tree SLA. D1.2 sampled journalbytes är diskbytes. Före verkligt prov: hela läs-/skriv-/disk/RSS/tidsbudget och faktisk oberoende restore/rollback på exakt godkänd rutt, separat kostnadstak/godkännande. |
| Produktionsdrift | Ingen produktionsschema-/cadence-/retention-/providerselektion. Ingen automatisk aktivering, migration, deletion, retry/fallback eller check-then-publish. Separat owner disposition efter bevis. Kundpublicering separat GD9/P0.5/P0.6/G3/G4. |

**D1-serien avslutas som evidens för den syntetiska arbetsmodellen**, inte som realdata-PASS. Mer syntetisk deltalagring har låg marginalnytta utan faktisk representativt kvalificerad data och oberoende custody. Återöppna bara vid konkret nytt krav eller nytt verifierat underlag, inte fler godtyckliga D1-PR:er.

## 5. Uppdaterad utvecklingsordning

1. D1.5: denna sammanställning, owner review. Ingen ytterligare syntetisk lagringsloop planeras.
2. D2.5b2: prioriterad nästa *kvalitetsgrind* när fullständig oberoende kvalificerad bedömning och explicit gold freeze finns. [D2.5b1g](LANSSTYRELSEN_DIARY_TAXONOMY_D2_5B1G_ADVISORY_INTAKE_2026-12-29.md) tredje AI-svar REJECT/HOLD, 0 accepterade; behåll tidigare underlag rådgivande. Ingen självetikettering, auto-retry, ny AI-överföring eller scoring. Ägaren kan senare välja en separat kvalificerad granskare eller pausa; inte ny förfrågan nu.
3. D2.2f.8b: faktisk isolerad browseracceptans bara på kvalificerad befintlig delad runtime när sådan finns; ingen ny installation/download eller osäker sandbox. D2.2f.9 och G3/G4 kart-/platskvalitet därefter separat. AIV-route/rights/private custody och Life2Taiga HOLD/paus.
4. Verklig historisk diarielagring: endast exakt C1c.2-pilot efter GD9/P0.6 och source-specific rights/custody/ägardisposition; faktisk självständig witness + komplett mapping, mät realdata utan att ändra original. D2.2e.5d ny insamling förblir owner B HOLD. Ingen tvungen ny myndighetskontakt.
5. Under väntan: om ingen av dessa grindar är uppfylld, prioritera ett oberoende redan godkänt Skogssikt beta-arbetsområde istället för duplicerade syntetiska diarietester. P0.6A 0/20 privata avverkningsposter, jobbdator-HOLD, inte ersättningsroute för diarium. Ingen omprioritering av övriga projektbeslut i denna PR.

## 6. Verifiering & dokumentära pins

10/10 ad hoc dokument-/räknekontroller PASS: fixture-dimensioner; filsumma segment/checkpoint/index; checkpoint/tail; D1.3 avrundade procentsatser; D1.1 procent; D1.4 före/efter; historisk manifest-cardinality/unika blob-ID:n; historisk längdsumma per filtyp; scenariomultiplikation och retained summa; kvarstående authority HOLD. Historiska receipts lästa på pinnad main, inga nya rådata eller provider-anrop. Ingen runtimekod eller testsvit ändrad/körd; source status/data overview oförändrade (inget verkligt käll-/dataläge ändrat). Publikationsbranch readback/mergeability kontrolleras separat. 18 repo-dokument/pins nedan, inte operativ attest eller nya behörigheter.

| Main-dokument | Git blob |
| --- | --- |
| [LANSSTYRELSEN_DIARY_DELTA_D1_4E1_2026-12-29.md](LANSSTYRELSEN_DIARY_DELTA_D1_4E1_2026-12-29.md) | `d2d7028b92c05a7ae7291fd4f050a1784b74d6db` |
| [LANSSTYRELSEN_DIARY_DELTA_D1_4E_2026-12-29.md](LANSSTYRELSEN_DIARY_DELTA_D1_4E_2026-12-29.md) | `2f1ac46181f9e4bc6774f85665a63aa6d36aeed2` |
| [LANSSTYRELSEN_DIARY_DELTA_D1_4D_2026-12-29.md](LANSSTYRELSEN_DIARY_DELTA_D1_4D_2026-12-29.md) | `5a6bc364ef3d31474dd780afc7ba16589e1f514c` |
| [LANSSTYRELSEN_DIARY_DELTA_D1_4C_2026-12-29.md](LANSSTYRELSEN_DIARY_DELTA_D1_4C_2026-12-29.md) | `88e198ace77085a4ef96315f389bd42e15b88c48` |
| [LANSSTYRELSEN_DIARY_DELTA_D1_4B_2026-12-29.md](LANSSTYRELSEN_DIARY_DELTA_D1_4B_2026-12-29.md) | `17ddd44661c2da1c12fcff9a28e68ce0d37586a9` |
| [LANSSTYRELSEN_DIARY_DELTA_D1_4_2026-12-27.md](LANSSTYRELSEN_DIARY_DELTA_D1_4_2026-12-27.md) | `1acb7d7e7967d5d356beb9ca81a1493a4bb76551` |
| [LANSSTYRELSEN_DIARY_DELTA_D1_3_2026-12-27.md](LANSSTYRELSEN_DIARY_DELTA_D1_3_2026-12-27.md) | `f982e87816fad00e5489f35e8dde23f273ada7ec` |
| [LANSSTYRELSEN_DIARY_DELTA_D1_2_2026-12-27.md](LANSSTYRELSEN_DIARY_DELTA_D1_2_2026-12-27.md) | `56f2102f00d474e71cf0cae3db9a73e5e7563c5b` |
| [LANSSTYRELSEN_DIARY_DELTA_D1_1_2026-12-27.md](LANSSTYRELSEN_DIARY_DELTA_D1_1_2026-12-27.md) | `d49c5934f89ed57c23bf47d0c8841c76d9501a6b` |
| [LANSSTYRELSEN_DIARY_DELTA_D1_3_BENCHMARK_2026-12-27.json](LANSSTYRELSEN_DIARY_DELTA_D1_3_BENCHMARK_2026-12-27.json) | `4d4d66b3239ae1412302979758436975221b5641` |
| [LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C1A3_2026-12-27.md](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C1A3_2026-12-27.md) | `86a8fdfaf1620f9be37ac069b8ca4aaac213dd60` |
| [LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C1A3_MANIFEST_2026-12-27.json](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C1A3_MANIFEST_2026-12-27.json) | `0cb7cd7e3fa1eac046c429ebdcdb5dd2825fd144` |
| [SKOGSSIKT_GD9_5C_RECOVERY_GATE_REVIEW_20261227.md](SKOGSSIKT_GD9_5C_RECOVERY_GATE_REVIEW_20261227.md) | `684b151d6b413f78297334a91469d7e062f68069` |
| [LANSSTYRELSEN_DIARY_DELTA_D1_4E_CONTRACT_V1.json](LANSSTYRELSEN_DIARY_DELTA_D1_4E_CONTRACT_V1.json) | `3d10ce54fe345be19ea29a724b4eeeeb1a495bc7` |
| [LANSSTYRELSEN_DIARY_FIRST_PROBE_DECISION_D2_2E5C_2026-12-28.md](LANSSTYRELSEN_DIARY_FIRST_PROBE_DECISION_D2_2E5C_2026-12-28.md) | `46702808a5c06091644cee05c12a0d7b586cc5f2` |
| [LANSSTYRELSEN_DIARY_INCREMENTAL_D2_2B_2026-12-27.md](LANSSTYRELSEN_DIARY_INCREMENTAL_D2_2B_2026-12-27.md) | `64e7f4fcb3feb09904b0da36c49fe893a0559ad8` |
| [SKOGSSIKT_SHARED_FIELD_PRIVACY_P06A_HARVEST_OWNER_PREFLIGHT_20261229.md](SKOGSSIKT_SHARED_FIELD_PRIVACY_P06A_HARVEST_OWNER_PREFLIGHT_20261229.md) | `911fcd584bc2df014c9953c2d41b809a9aa8cae1` |
| [LANSSTYRELSEN_DIARY_TAXONOMY_D2_5B1G_ADVISORY_INTAKE_2026-12-29.md](LANSSTYRELSEN_DIARY_TAXONOMY_D2_5B1G_ADVISORY_INTAKE_2026-12-29.md) | `3f0d691bee4c8b34bbb90c9b1f9dd19385a067b7` |
