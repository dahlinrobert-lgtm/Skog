# PM-035-V2-RECOGNITION-017 – kartkontrast och förberett igenkänningsprov

2026-12-26. #2429 verifierad merged. Bas `a1defbf9cb98cddecfe68df84541631b3c6f057d`. Fristående offline designprov; tre befintliga V2-motiv är exakt återanvända, inga ändringar i V1/V2-original, logotyp, app, klassificering eller verklig kartdata.

## Grafisk studie

Två påhittade kartytor (ljus/mörk, fyra färgprover vardera) med väg-/vattendrag-liknande linjer utan geografi. Varje originalmotiv i 36×24 px/1× i tre presentationer: oförändrad färg direkt på karta, exakt samma färg på neutral ljus platta 44×32 px med tunn kant, och härledd monokrom mask på samma platta. Monokrom ersätter endast fill, inte geometrin. Plattan är ett designförslag, inte faktisk touch-yta. Motivet på platta är en rekommenderad kandidat för fortsatt prov; monokrom är kontrastalternativ, inte ett slutligt val.

### Syntetiska mätningar

Beräknad sRGB relativ luminans och kontrastkvot (Lmax+0,05)/(Lmin+0,05), direkt motiv mäts konservativt mot minsta kvot bland de fyra kartfärgproverna per upptagen pixel, platta mot jämn bakgrund. Räknar antal upptagna pixlar med kvot under 3:1, inte faktisk pixelposition, perceptuell läsbarhet/AT, WCAG-pass eller klassificeringsprecision. Gräns 3:1 är ett diagnostiskt screeningvärde.

| Motiv | Upptagna pixlar | Direkt ljus under 3 | Direkt mörk under 3 | Färgplatta under 3 | Monokromplatta under 3 |
|---|---:|---:|---:|---:|---:|
| Kalavverkning | 90 | 86 | 90 | 59 | 0 |
| Gallring | 263 | 147 | 263 | 54 | 0 |
| Plockhuggning | 245 | 144 | 245 | 55 | 0 |

Monokrom mot platta: 11,37:1 för alla upptagna pixlar. Originalets ljusare pixlar kan fortfarande ha låg kontrast på plattan; den monokroma masken förlorar intern färginformation. Direkt färg på mörk karta rekommenderas inte som enda cue. Det går inte att påstå att gallring/plockhuggning känns igen utan verkligt användarprov. Etiketter och källstatus separata.

### Okänd metod

Neutral ring med frågetecken och text ”Metod okänd” när syntetisk komplett läsning bara har möjlig förändringsobservation utan kvalificerad metod. Ingen V2-typ tilldelas; ingen okänd trädarts-/metodslutsats. Ofullständig/otillgänglig läsning: ingen aktuell markör; inte bevis på noll förändringar; ingen mutation av lagrade objekt. Komplett utan kvalificerat underlag: ingen ny slutsats. Modellens 36 fiktiva kombinationer inkluderar kvalificerad metod, endast observation, saknat bevis. Fiktiv kontroll, ingen produktimplementation eller kundvisningsrättighet.

## Förberett manuellt igenkänningsprov

Två fasta formulär A/B (omvänd ordningsföljd, inte randomiserad population) med vardera tolv fall: 3 motiv × 2 kartteman × 2 presentationer (färgplatta/monokrom). Ingen facitkod, motiv-ID eller statustyp i deltagar-SVG, separata facit via key. Samma pixelmotiv återkommer, kan ge inlärningseffekt; resultaten får inte användas som klassificeringsvalidering. Föreslagen handläggning: efter separat godkännande, ge varje frivillig endast A eller B först vid normal zoom utan förhandsvisning, låt välja K/G/P/O (osäker), notera aggregerat antal svar per avsett motiv, tema och presentation samt förväxlingar och osäkerhet. Därefter visa etiketter och neutral/otillgänglig scen för förståelsegranskning. Förhandsbestäm urval och bedömningskriterier innan prov; inget godkännande baserat på ett fåtal svar. Ingen automatisk registrering eller nätverksåtkomst; samla inte identifierande uppgifter i publikt repo. 0 verkliga deltagare; 0 faktisk browser/AT.

## Verifiering

45 ärvda lokala inputblobbar matchade main. 126/126 Node PASS (9 nya +117 tidigare); 36 dispositioner, 12 fall per formulär, originalbytes/pins, monokrommask, kontrastberäkning, deterministiska preview-SVG, spärr mot facitannotering och externa resurser. Sex XML-parsade statiska rastervyer 320/390 (board, A/B) visuellt inspekterade. DejaVu Sans som lokal fallback; Source Sans 3 fortfarande ägarvald. Ej verklig DOM, touch, browser, AT, mänsklig acceptans, PM025 evidence/rights eller data/hosting.

```sh
node --test skogskoll/tests/fixtures/pm035*.test.cjs
node skogskoll/tests/fixtures/pm035-v2-recognition.cjs board 390 > /tmp/contrast.svg
node skogskoll/tests/fixtures/pm035-v2-recognition.cjs blind 390 B > /tmp/blind-B.svg
node skogskoll/tests/fixtures/pm035-v2-recognition.cjs key 390 B > /tmp/facit-B.json
```

## Nästa efter granskad merge

Separat mockad kartkandidat med 1× märken, textetikett, neutral metod och mono-komparator, utan produktion eller verklig klassificering. Därefter samlat mänskligt igenkänningsprov och verklig browser-/AT-kvalificering enligt separat beta-/rättighetsgrind. Ingen ny workflow, privat repo-överföring, kostnad eller driftaktivering.


**Publiceringsavstämning:** ursprunglig kandidat `81a82800e9587047fc3777dd55109c8989fae248` bevaras efter HOLD candidate_base_not_current. Ny bas `0707419afe0c22a0cc02a8ed5ba6b2480da253f5` från `a1defbf9cb98cddecfe68df84541631b3c6f057d`; endast oberoende leveransdokumentation ändrad, tre statusfiler och grafisk riktning byteidentiska, 45 tidigare inputblobbar matchar. Fyra nya fixture/preview-blobbar exakt oförändrade, 126/126 Node omkörda PASS. Ny fullständig preflight före publicering; ingen auto-merge eller driftaktivering.
