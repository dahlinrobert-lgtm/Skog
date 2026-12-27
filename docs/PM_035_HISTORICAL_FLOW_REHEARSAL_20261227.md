# PM-035 – 032C-förberedelse från jobbdator: historiska rader

Ägaren rapporterade #2487 merged och att han sitter vid jobbdatorn. Verifierat #2487 merged 46b471d97db2ed8115d3dba8eafd0e4bd15293ae; #2483 main Snapshot [52020868453](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52020868453) nu success, UI 52020868516 success; #2487 main UI 52021808276 success; aktuell bas b332a7ad5beb89481f889604ce1d5cee073ef3eb UI 52108607377 success. Ingen ny Snapshot-körning observerad på de två doc-only merge-commitsen.

## Separat syntetisk presentationsmodell

`skogskoll/tests/fixtures/pm035-historical-flow-rehearsal.cjs` och dess test är ett isolerat presentationskontrakt utan I/O, inte en importadapter för originalfil eller faktiskt kvitto. En enda fast fiktiv historisk baslinje med 20 fiktiva ordningsnummer i Boden, explicit fiktiv källa/observationsdatum, anmälningsdatum/areal/utförande okända. Inga kartmarkörer eller länkar, inga larm, inga borttagningar, okänd täckning. Inget räknas som aktuellt eller som utförd avverkning. Kommun/kategori tränas enbart med Boden, Luleå, alla och fyra kategorier; detta ersätter inte fulla SCB-registret i 030. Fel/partial/HOLD, främmande data och oväntade attribut avvisas, senast kompletta fiktiva modell bevaras, separat senaste försök. Återspelning idempotent. Verklig projektionsstatus local_review_only och verklig snapshot-ID avvisas avsiktligt. Ingen autentisering av verkligt kvitto, inga bestående lagrings-/utgivningsfunktioner, ingen koppling till 030 HTML ännu.

Node 24.24.0: 63/63 lokala riktade testmetoder PASS (8 nya +55 tidigare), exakt 29/29 tidigare source/test/registerblobbar mot basen. Ingen faktisk browser, CI för den nya kandidaten, Windows, provider, OneDrive, Azure, privat repo eller rättighets-/kundgranskning. 0/20 verkliga poster. Ingen ändring av privat förhandsvisning 030, SOURCE_STATUS/DATA_OVERVIEW, workflow eller produktionskod.

## Nästa faktiska steg (HOLD tills privat dator)

Följ PM_035_LOCAL_HARVEST_OWNER_PREFLIGHT_20261226.md. När ägaren är vid sin privata Windowsdator, bekräfta att den exakta ZIP redan finns lokalt utan opening/hydration/hämtning, prep av pinnad kod/Python3.12 och RAM/disk/offline. Ny färsk kontroll och separat owner-go för exakt 1/10 min/max20 Boden innan körkommando; inga nya råbytesåtkomster från denna chatt. Vid lyckat prov separat granskning av fält, länkning, faktisk review-output och eventuell privat visning; ingen rättighets- eller transferauktorisation från denna fixture. Inga nya mellanliggande syntetiska datasteg krävs före det lokala provet. Ägargranskning och ny preflight, ingen auto-merge.

24 observerade öppna PR med fillistor (inklusive disjunkt #2491), nio äldre handover-only REVIEW, inga nya aktiva målfilsöverlapp; observation inte oberoende komplett.
