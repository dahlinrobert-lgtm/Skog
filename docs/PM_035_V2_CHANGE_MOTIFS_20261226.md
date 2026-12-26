# PM-035-V2-CHANGE-MOTIFS-016 – separat pixelstudie för skogliga förändringar

2026-12-26. #2424 verifierad merged. Bas `a659a761f8cff1d4c21fcc3a335f18f3d1e48519`. Tre egna grafiska kandidater för fortsatt granskning, inte utökad V1-funktionalitet.

## Motiv och grafiskt uttryck

| Kandidat | Illustrativ idé | Avgränsning |
|---|---|---|
| Kalavverkning | Låg silhuett, öppet mellan stubbar | Ingen information om omfattning, föryngring, tidpunkt eller verkligt markslag |
| Gallring | Tre ungefär jämnhöga kvarstående barrträdsformer, mellanrum och stubbar | Ingen observerad intensitet, metod eller kvarvarande volym |
| Plockhuggning | Asymmetriskt grupperade olika höga trädsilhuetter, lokal lucka och stubbe | Inte ett kännetecken som bevisar plockhuggning eller kontinuitetsskogsbruk |

Formen är en medveten förenkling, inte en definition av åtgärden eller en fjärranalysmodell. V2-motiv är separata från V1:s registrerade/utförda avverkning och från status/klassificeringsbevis. En förändringsobservation utan verifierad metod får inte automatiskt tilldelas dessa motiv. Okänt eller ofullständigt underlag innebär ingen vald V2-typ, inte noll förändringar. Ingen satellit-/laserklassificering, kundvisningsrättighet eller ny dataåtkomst kvalificerad.

### Grafiska val

Originaldesign på transparent 36×24 rutnät; varje pixel är kvadratisk med heltalsprojektion 1×, 2×, 3×. Dämpade gröna och jordnära kulörer, ingen röd/grön statuskodning, inga isometriska kuber, spelmekanik eller 3D-block. En ljus gräsnyans är ny i kandidatpaletten. Uttrycket är en flat naturillustration i vår grafiska riktning, inte en konkurrentgranskning eller ett påstående om juridisk ensamrätt. V1:s befintliga utförd-avverkning visas exakt som separat jämförelse (2×). Fem ärvda referensfiler pinade, ingen originalgrafik eller logo ändrad. Vid 1× måste textetikett finnas; gallring/plockhuggning är närliggande motiv och deras igenkänning måste prövas med människor.

## Reproducerbar verifiering

42 befintliga lokala inputblobbar matchar main. Nya 10 Node-tester + tidigare 107 = 117/117 PASS: pinavvisning, exakta V1-bytes, 36×24 rutnät, palett, olika monokroma masker (inte mänsklig igenkänning), projektion i 1×/2×/3×, gränser och icke-överlapp, tydliga villkor, determinism och exakt 390-preview. 320/390 XML-parsade och rasterrenderade visuellt inspekterade med lokal DejaVu Sans som fallback (Source Sans 3 fortfarande ägarvald). Inga faktiska browser/AT/PD05–07/BV01–08, klass-/fältvalidering, användartester eller PM025 rights/evidence pass. Inga nya workflows, externa resurser, kostnad, privat repo eller hosting. 
```sh
node --test skogskoll/tests/fixtures/pm035*.test.cjs
node skogskoll/tests/fixtures/pm035-v2-change-motifs.cjs 390 > /tmp/pm035-v2.svg
```

HOLD från flyttad main hanterad före branch: `f696ed3877c806e6f58f6a9df1e34101b605541b` → `a659a761f8cff1d4c21fcc3a335f18f3d1e48519`; endast oberoende leveransdokumentation ändrad, 42 inputblobbar matchar och de tre huvudstatusfilerna samt grafisk riktning byteidentiska.

## Nästa efter granskad merge

Separat V2-igenkänningsprov: jämför gallring/plockhuggning blint i normal kartstorlek, etiketter på/av, monokrom och kartkontrast; inkludera okänd förändringsmetod utan påhittad V2-typ. Offline först; ingen slutlig designacceptans eller produktintegration innan faktisk användar-/browseracceptans och evidence/rights. V1 och B:s Start-riktning oförändrade. Därefter samlad brand-/kartkandidat mot framtida privat beta, utan att förväxla repo- eller designriktning med driftmandat.


**Publiceringsavstämning:** ursprunglig kandidat `a3b3cfd0e2ff581f656b37c13152270a23d66611` bevaras efter HOLD för #2426. #2426 verifierad merged, ny bas `807cc58e8c0eb93dd2165031772f5e072dd6d61a`. Diff från `a659a761f8cff1d4c21fcc3a335f18f3d1e48519` endast dokumentförändringar, 42 tidigare lokala inputblobbar matchar ny main; tre nya fixture/preview-blobbar exakt oförändrade, 117/117 Node omkörda PASS. Append bevarar privat beta-repots nya settings review och bootstrap HOLD, inga nya resurs-/driftåtgärder. Källstatus/dataöversikt byteidentiska. Komplett preflight 2026-12-26T17:39:39Z: 23 open, nio äldre handover-only REVIEW, inga aktiva HOLD; unik append, ägargranskning och ingen auto-merge.
