# Sentinel-2 + ortofoto + laser: teoretisk potential

**Datum:** 2026-12-26. **Arbets-ID:** SAT-FUSION-THEORY-001 (förslag inom befintligt satellit-/laserspår). **Status:** teoretisk förstudie, inte empiriskt resultat, ny pilotauktorisation, produktionsdesign eller beslutad V1-funktion. Bas: main `afee92c674df35861c7c52aa8885e8ed5c7398d6`.

Ägarens inriktning: utred först teoretisk potential att nyttja högupplösta flygbilder tillsammans med lägre upplöst Sentinel/Copernicus-data. Prioriterad frågeställning: gallring/plockhuggning kontra kalavverkning. Storm och andra förändringar är separata förväxlingsfall, inte nya produktklasser.

## 1. Tre skilda estimand

- Detektion: kan en giltig Sentinel-tidsserie visa en förändring trots att berörd yta är mindre än pixeln?
- Fraktionsskattning: hur stor andel av pixelns yta har ändrad krontäckning (inte automatiskt avverkad mark, stamantal, volym eller virkesuttag)?
- Lokalisering: var inom pixeln inträffade förändringen? En äldre högupplöst bild är ett rumsligt prior, inte en ny observation. En skarpare kartprodukt kan inte ensam bevisa en högre effektiv upplösning.

Prioritera detektion/fraktion och objektbaserad avgränsning före prediktion av högupplöst raster. Ingen påstådd ny minsta detekterbar areal.

## 2. Geometrisk potential (exakt idealiserad pixelarea)

| Nominell cell | Area m² | Celler per 10×10 m | Celler per ha (areaekvivalent) |
|---|---:|---:|---:|
| 20 m (native SWIR/red-edge m.fl.) | 400 | 0,25 | 25 |
| 10 m (native RGB/NIR B8) | 100 | 1 | 100 |
| 5 m (möjlig modellgrid, ej observerad) | 25 | 4 | 400 |
| 2,5 m (möjlig modellgrid, ej observerad) | 6,25 | 16 | 1600 |
| 0,4 m (ortofoto) | 0,16 | 625 | 62500 |
| 0,16 m (ortofoto) | 0,0256 | 3906,25 | 390625 |

Bråkdelar anger areaförhållande, inte antal helt inneslutna pixlar; förutsätter plan yta. Pixelspacing är inte optisk upplösning. 20 m-band omresamplade till 10 m blir inte 10 m oberoende mätningar. Optiskt punktutbredningssvar (PSF), georegistrering, topografi, skugga och spektral respons måste beaktas.

| Ändrad projicerad krontäckningsyta | Andel av 10 m pixel | Andel av 20 m pixel |
|---|---:|---:|
| 5 m² | 5 % | 1,25 % |
| 10 m² | 10 % | 2,5 % |
| 20 m² | 20 % | 5 % |
| 25 m² | 25 % | 6,25 % |
| 50 m² | 50 % | 12,5 % |

Värden är geometri under idealiserat fullständigt överlapp inom en pixel, inte detektionssannolikhet. En förändring på 20 m² som delas mellan fyra pixlar kan ge endast 5 m² per pixel. En kant som förskjuts en meter tvärs en ideal 10 m pixel kan ändra den geometriska blandningsandelen med 10 procentenheter, även utan verklig förändring. Därför är samregistrering central.

## 3. Fysikalisk tankeövning

För ett optiskt band, ideal linjär blandning av krona och öppning: r = f*r_krona + (1-f)*r_öppning + e. Om spektralsignaturer och ljusförhållanden förblir identiska mellan datum blir delta_r = delta_f*(r_krona-r_öppning) + delta_e. Exempel (helt påhittade dimensionslösa reflektanser, ej Sentinel-mätningar): r_krona=0,45, r_öppning=0,25, kontrast=0,20. Kronandelen minskar 0,80→0,60: r=0,41→0,37, differens -0,04. En ensam 5-procentenheters förändring ger -0,01 under samma antaganden. Om hypotetisk effektiv osäkerhet för differensen är 0,02 är signal/osäkerhet 2 respektive 0,5; detta är inte en beslutströskel eller empirisk sensormodell. Med flera oberoende jämförbara observationer kan slumpbrus minska, men systematisk bias, korrelation och säsongseffekter försvinner inte automatiskt.

Samma minskade krontäckning kan uppstå i många olika delpixlar eller via olika händelser. 16 okända 2,5 m delcellers fraktioner och ett förenklat pixelmedelvärde ger en underbestämd invers uppgift: många rumsliga lösningar passar exakt samma observation. Äldre ortofoto kan begränsa rimliga alternativ, men kan även införa falsk precision. Flera spektralband/tidpunkter och laser förbättrar eventuellt identifierbarheten; de utgör inte ett bevis för exakt lokalisering. Ingen vanlig RGB-ortobild kan direkt mäta Sentinel SWIR; bandharmonisering krävs och endmembers måste skattas med lämpliga data. NDVI är en icke-linjär kvot, inte en fraktion som kan fördelas linjärt på underpixlar.

## 4. Metoder och hypotetisk marginalnytta

| Modul | Metod | Syfte | Risk |
|---|---|---|---|
| A | Sentinel-2 native stöd, spektraldifferens och tidsserie | transparent jämförelsebaslinje | säsong/moln/snö, blandade pixlar |
| B | A + för-event ortofoto: krontäckning, luckor, bestånds- och vägmask, objektaggregat | stratifierad bakgrund, subpixelfraktion, rimligare gräns | inaktuella kronor, skuggor, spektralskillnader |
| C | A + för-event laser: höjd-/krontäckningsstruktur | skilja strukturellt olika skogsnivåer och stöd för tolkning | åldersskillnad, skanningsskillnad |
| D | A + B:s ortofotofeatures + C:s laserfeatures | testa komplementaritet | överanpassning, tidsläckage, geografisk bias |
| E (senare) | guided super-resolution / spatiotemporal fusion, ev. Sentinel-1 | modellgrid med osäkerhet; radar som separat marginaltest | hallucinerade/ärvda detaljer, speckle/fukt |

Objekt- och spektral blandningsanalys först. Jämför samma giltiga observationsfönster, data tillgängliga **före** prediktionscutoff och identiska grupper. Rapportera både gemensamt giltigt urval och total täckning/avståenden; inte enbart ett gynnsamt färdigbildsurval. Om en ny lasertidsserie finns kan oberoende mätning av vertikal förändring vara starkare, men det är ett separat experiment, inte för-event jämförelsens input. Gallring/plockhuggning kan vara svagt eller diffust fördelad och i vissa fall spektralt oskiljbar från exempelvis storm, skada eller fenologi; krontäckning är inte behandlingsklass.

## 5. Teoretisk framtida teststege (inte godkänd)

Fas T0 (denna förstudie): handräknade exempel, litteratur och metodavgränsning. Ingen modellträning eller raster.
Fas T1 (föreslås som nästa steg): syntetiskt offlineexperiment där en känd fin krontäckningskarta degraderas med explicita pixelstöd/PSF; variera 0/5/10/20/40 procentenheters bortfall, klustrat kontra diffust, slumpfrö, kontrast, osäkerhet, georegistrering, moln/nodata och gammal referens. Inkludera två olika sanna detaljscenarier med samma grova signal, oförändrad skog, falsk kantförskjutning och en blindad syntetisk testmängd. Mät upptäckt av förändring, fraktionsfel, felaktig delpixellokalisering, falsklarm och abstention; simuleringens antaganden är inte verklig sensorprestanda.
Fas T2: metadata-/rättighetsinventering av exakta ortofotoprodukter, förvärvsdatum (inte publicering), upplösning, CRS, mosaikbidrag, historisk täckning och laseromdrev, med separat scopebeslut före extern anrop/åtkomst.
Fas T3: först efter separata godkännanden för raster, lagring, oberoende referens och kostnad: lokalt metodprov A–D. Den befintliga Luleå/Boden-referensfeasibilityns max 5 möjliga positiva + 5 möjliga kontroller är oförändrad, inte ett prestandaurval. Ingen expansion eller faktisk nominering.
Fas T4: eventuell framtida oberoende utvärdering enligt befintligt SAT-LASER-16C-protokoll; grupper disjunkta mellan utveckling/kalibrering/holdout. Före-event foto/laser som input får inte också räknas som oberoende facit; separat senare foto/fältdata med blind granskning och dokumenterat datumintervall. Utförd-avverkning och anmälan är kandidatram, inte facit. Mät klassvis recall/precision, falsklarm per yta, fraktions-MAE, kalibrering/osäkerhet, areal- och gränsfel, storleksstrata, tid till signal och ej bedömbart, med gruppbaserad osäkerhet. Ingen numerisk acceptansgräns eller nationell extrapolering beslutas.

## 6. Källor och evidensgränser

- [ESA Sentinel-2 User Handbook](https://sentinels.copernicus.eu/documents/247904/685211/Sentinel-2_User_Handbook), s. 52: native 10/20/60 m-band.
- [Lantmäteriet Ortofoto Nedladdning produktdokumentation](https://geotorget.lantmateriet.se/dokument/projects/ortofoto-nedladdning/released/2025.02/): 0,4/0,16 m, bildförsörjningsintervall varierar geografiskt. [Geotorget](https://geotorget.lantmateriet.se/geodataprodukter?category=nedladdning) anger avgiftsfri nedladdningsprodukt med juridisk prövning; separat från avgiftsbelagd Årsvisa Visning. Ingen verifierad Skogssikt-behörighet eller rätt för analys/träning/härledda resultat/kundvisning antas.
- [Modeling Forest Canopy Cover: A Synergistic Use of Sentinel-2, Aerial Photogrammetry Data, and Machine Learning (2022)](https://doi.org/10.3390/rs14061453): metodexempel som kombinerar Sentinel med UAV-ortofoto/ytmodell för krontäckningsskattning, inte bevis för svensk gallringsdetektion eller äkta superupplösning.
- [Small Area Canopy Cover Change Estimation Using Sentinel 2 Data (2025)](https://doi.org/10.1155/ijfr/6891829): stöd för starka krontäckningsförändringar vid 20 m; begränsningar vid små diffusa förändringar. Inga prestandatal överförs.
- [ESA Sen2Like ATBD](https://sentinels.copernicus.eu/documents/247904/685211/S2-PDGS-MPC-S2L-ATBD-V2.0.pdf), §8: exempel på datafusion för Landsat/Sentinel, inte validering av Sentinel/ortofoto.
- Befintliga styrande repo-dokument: [metodinventering](SENTINEL_IMAGE_METHOD_INVENTORY_2026-12-07.md), [oberoende referensdesign](SENTINEL_INDEPENDENT_REFERENCE_DESIGN_2026-12-09.md), [valideringsprotokoll](SENTINEL_LASER_VALIDATION_ACCEPTANCE_PROTOCOL_2026-12-24.md).

## 7. Överlämning

Inga nya faktiska källobservationer, pixels, behörigheter, träningsdata, produktionsresultat eller ändringar av källstatus. Ingen datahämtning, installation, modellträning, Azure-write, kundpublicering eller ny schemalagd körning. Därför inga ändringar i source status/data overview. Central AI_HANDOVER uppdateras efter samordning i separat steg om planeringscheckpoint ska registreras; äldre öppna PR:er överlappar den. Denna fristående förstudie ändrar inte befintliga arbetsgrindar. Nästa konkreta förslag: T1, avgränsat syntetiskt offlineprov, utan verkliga raster eller externa provideranrop. Empirisk potential förblir okänd.
