# SAT-FUSION-T2B.3 – kombinationstäckning och beroendestress (syntetiskt)

**2026-12-27.** [#2493](https://github.com/dahlinrobert-lgtm/Skog/pull/2493) verifierad mergad, bas `c571357635e52356b42353c74aee6da78505aa14`. Underordnad [T2B2](SENTINEL_FUSION_SOURCE_RECEIPTS_T2B2_2026-12-27.md), T2A/T1H och 16C. Ingen verklig coverage, data/rights/label/utvärderingsauktorisation.

## Kombinationsreducerare

Ny [syntetisk kombinations- och beroendereplay](../scripts/sentinel_fusion_combination_stress_synthetic.py) anropar exakt befintlig T2B2 source receipt bridge och dess T2B1 matrix, inga caller-supplied resultatrader. A=Sentinel-2, B=A+ortofoto, C=A+laser, D=A+ortofoto+laser. Satmosaik separat benchmark, ortofoto-reference separat diagnos; varken benchmark eller referens får fylla en saknad input. Samma 10 planerade slotar per model, per-slot status från faktiskt syntetiskt replay. Behåll ursprungliga källstatusar; kombinerad summary väljer första förekommande i prioritet invalid / unsupported / missing / unknown / candidate_overlap / qualified_metadata, plus not_selected för oifyllt urval. Ingen ifyllning eller tyst bortfall, samtliga nämnare reconcileras. Malformed receipts stoppar hela fixture, inte en rad som tyst räknas invalid.

Kvalificerat metadata betyder att alla **erforderliga hypotetiska** källor är kvalificerade, inte verklig modellberedskap. Separat dependency census (not_assessed / shared_fixture_group / unknown_mapping / no_known_shared_fixture_group) för kvalificerade kombinationer. Läs source-specific acquisition token (S2 före/efter, ortofoto contributors, laser scan/delivery) och explicit bounded typad alias→group mapping (namespace, ID, group, max 2048). Unknown/omappad key inte oberoende; duplikat/ej observerad aliasidentitet nekas. Direkt återanvänd key eller delad deklarerad group över distinkta slot/source/phase owners flaggas, även om samma ID saknar alias. Distinkta contributors inom samma observation räknas inte som oberoende observationer. Scope per modell omfattar enbart dess inputkällor över alla valda slotar, även unresolved receipts; Satmosaik benchmark separat. No-known-shared betyder endast att denna uppgivna fixture mapping saknar observerad collision, inte verklig eller statistisk oberoende; ingen transitive fysisk leakage-verifiering eller källauthenticitet.

Referensdiagnostik: jämför alla modellinputs och referenser (även unresolved), flagga input/reference och reference/reference alias/direct reuse; separat från A–D inputcoverage. Referensens intervalldisposition bibehålls, dependency-status kompletterar och kan vara shared/unknown även när intervallet är feasible. Ingen reference eligibility/label/stability promote. Samma grupp, olika tider inom en observation och uppgivna aliases är förenklade testförutsättningar, inte bevis om verkliga acquisitions. Saknade reference slots rapporteras. Samtliga actual-/evaluation-/customer-flags false, zero source calls. Ingen modellkörning.

## Stresstest och resultat

5 metadata-statusar (qualified, missing, unknown, candidate_overlap, unsupported) × fyra källor = 625 konstruerade statuskombinationer, en hypotetisk positiv slot varierar, matchad kontroll saknar receipts; 8 unfilled. 2500 modell-/positiva-slot dispositioner jämförda med separat explicit prioritetsoracle i test. Fullt syntetiskt resultat (sweep direkt observerad lokalt):

| Modell | Qualified | Candidate overlap | Unknown | Missing | Unsupported | Totalt |
|---|---:|---:|---:|---:|---:|---:|
| A | 125 | 125 | 125 | 125 | 125 | 625 |
| B | 25 | 75 | 125 | 175 | 225 | 625 |
| C | 25 | 75 | 125 | 175 | 225 | 625 |
| D | 5 | 35 | 95 | 185 | 305 | 625 |

D:s 5 kvalificerade kombinationer är exakt samtliga tre erforderliga inputstatusar kvalificerade oavsett Satmosaiks fem statusar. Ingen frekvens-/prestanda-/rättighetsinferens; jämnt konstruerad statusprodukt är inte verklig tillgänglighetsfördelning. Alla kvalificerade i sweep har okänd dependency mapping (ingen mapping levererad), inte giltig oberoende. Separata kontroller: full modeled fixture med kända icke-delade grupper; tvärkällans aliasdelning påverkar B/D men inte A/C; direkt återbruk över slots även utan alias; saknad mapping, reference/reference reuse, unresolved input mot reference alias, benchmark/ref ineffectual för input, kombinerad tidkonflikt/partial footprint, felaktig alias/receipt och ordningsinvarians.

Python 3.12.16: 12/12 nya [tester](../tests/test_sentinel_fusion_combination_stress_synthetic.py) inklusive 625-fallssweep, plus 51/51 tidigare riktade (13 T2B2 + 11 T2B1 + 6 scope + 12 ortho + 9 metadataanalys) = 63/63; compile PASS. Kör via `python3 -m unittest discover -s tests -p 'test_sentinel_fusion_combination_stress_synthetic.py' -v` (återanvänder T2B2:s testfixtures via discovery). Elva föregående kod/test Git blobs exakt verifierade lokalt mot main. Hosted CI ej verifierad, nya tester ej påstådda inkluderade i workflow, ingen workflowändring.

## Nästa T2C

T2B syntetiska matchningsförberedelser avslutas med denna mekanismreplay, inte faktisk geographical matching. Nästa: skapa konkret readiness-table utifrån redan dokumenterade tillåtna metadata-/frame-evidens, särskilt exakta kandidat-frame/mask/kontroller och CDSE S2 metadata som första A-källa. Ingen ny providerprobe eller privat data utan separat ägar-go för exakt scope, pins, read-budget, transport och rights. Ingen re-run av förbrukade ortofotokatalogmandat, ingen FTPS/raster eller nya syntetiska säkerhetskedjor enbart för fler tester. 5+5, 2022–2025, 60/360, 0/0 verkliga oberoende etiketter och F03/F04/native/lagrings-/rättighets-/kund-HOLD kvar. Central AI_HANDOVER oförändrad p.g.a. nio äldre överlapp; separat checkpoint enligt T2B2. SOURCE_STATUS/DATA_OVERVIEW oförändrade. Inga provideranrop, privata filer, data, installation, Azure, kostnader eller kundvisning.
