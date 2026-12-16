# Privat fastighetssökning – verifierad normal läs-/skrivresurslivscykel (200k)

**Datum:** 2026-12-16. **Status:** verifierat syntetiskt, avgränsat diagnostiskt prov. Ingen produktionsarkitektur beslutad.

## Källor och verifieringsgrind

- [PR #1555](https://github.com/dahlinrobert-lgtm/Skog/pull/1555) mergad, exakt main merge-SHA `9a684b6da1c1b9e01bb4a8054f65353a5d3d0ff0`.
- [Manuell GitHub Actions-körning #49851355526](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49851355526), jobb `153611207991`, 2026-12-16, `workflow_dispatch` på **exakt samma main-SHA**, `completed/success` försök 1. Granskad rå jobblogg, inte endast grönt workflow.
- Frysta beroenden: `cryptography==51.0.1`, `cffi==2.1.1`, `pycparser==3.12`; kontroll och offlineinstallation genomförda. 3/3 nya resurstester godkända.
- Samma genererade datakälla på 200 000 rader och befintligt signerat administrativt rotationskontrakt. Åtta avslutade försök: 1/2/4/8 läsare, två upprepningar, separat färsk servingprocess per försök.

## Faktiskt uppmätta utfall

Sammanfattning från `SHARED_WRITER_RESOURCE_COMPLETE`: `trials=8`, `completed_rotations=8`, `scheduled=240`, `matched=30`, `denied=30`, `unattempted=180`, `pre_wave_matched=120`, `post_commit_old_denied=30`, `next_generation_matched=32`, `cleanup_verified=true`, `verdict=finite_diagnostic_only`.

Nekande är förväntat fail-closed efter rotation; de 180 ej utförda försöken får **inte** presenteras som träffar, normala no-match-resultat eller mätt throughput. Samtliga referenssvar före och efter godkänd generation matchade och de signerade rotationerna fullföljdes.

| Oberoende läsare | Skrivartid ms, rep 1 / 2 | Process VmHWM MiB, rep 1 / 2 | Privata kopior efter antagning, logiska MiB | Max observerat totalt workspace, inkl. index, MiB |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 631.582 / 631.274 | 42.30 / 42.70 | 166.195 | 428.806 |
| 2 | 631.414 / 631.132 | 43.06 / 42.71 | 332.391 | 595.001 |
| 4 | 932.848 / 932.467 | 43.48 / 43.85 | 664.781 | 927.392 |
| 8 | 2139.664 / 2138.646 | 45.64 / 45.66 | 1329.562 | 1592.173 |

Separat byggprocess: VmHWM **984.60 MiB** (1 032 425 472 bytes), inte den vanliga serverprocessens minne. Samma färdiga källindex **275 338 134 logiska bytes**, privat SQLite-projektion **174 268 416 bytes** per läsare. Råloggens observationspunkter visar exakt N privata kopior efter initial admission, 0 efter rotationsvågen och efter gamla läsarnas nekande, 0 före ersättningsgenerationens antagning, 1 efter antagningen och 0 efter städning. Ursprungsindexets observerade filstorlek ändras inte.

## Begränsningar och arkitekturbedömning

Fyra oberoende `SharedLedgerReader` förblir **villkorad syntetisk utvärderingskandidat** på grundval av tidigare jämförande genomströmningsförsök och detta normala signerade skrivförlopp. Detta är inte ett produktionsbeslut eller en kapacitets-, kund-, SLA- eller kostnadsgaranti. `VmHWM` mäter processens kumulativa högvattenmärke, inte total container-/host-RAM, page cache eller extern lagring. Workspace storlekar och block är observerade kontrollpunkter, inte kontinuerligt uppmätt peak; cgroup-minnesvärdena delas med runner och kan inte hänföras till provet. Den nya generationen återanvände **samma genererade källprojektion**; två *olika* samtidiga indexgenerationers lagringsöverlapptest saknas. Testet mäter inte uthållig samtidighet, writer starvation, abrupt administrativt avbrott medan en läsning faktiskt pågår, autentiserade kunder eller nationell data.

**Nästa konkreta arbetssteg:** planera och implementera en separat, test-only **två-distinkta-syntetiska-snapshots**-livscykel med verifierad original-/manifestproveniens, invariant att ofullständig publicering inte tar bort giltig äldre generation, explicita tillståndspunkter före/under/efter atomisk växling, gamla privata kopior tills läsare avslutas och säker cleanup. Mät verifierat maximalt observerat logiskt/allokerat lagringsutrymme per fas samt processminne; skilj observerade kontrollpunkter från okänd mellanliggande peak. Börja med 200 syntetiska rader i CI, lägg endast efter verifiering till manuellt bekräftad 200k-profil från main. Gör ingen produktions- eller Azure-konfigurationsändring och ändra inga befintliga kryptografiska, CAS-, hash-, versions- eller timeoutgrindar. Därefter kan förslag på resursmarginaler utvärderas separat med fortsatt normal ändlig last. Ingen kundpublicering eller riktig fastighetsdata.
