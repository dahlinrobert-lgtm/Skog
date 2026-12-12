# Experimentellt karantänkontrakt v1

Utgår från [census #3](NATIONAL_HARVEST_AZURE_PROJECTION_CENSUS_RUN3_CRS_PROVENANCE_20261213.md). Föreslagen härledd representation ska bindas till snapshot, export-SHA, transformationsversion och originalidentitet. Originalarkivet är auktoritativt. Karantän är aldrig borttagning eller larm.

Den nya rena Python-validatorn kontrollerar exakt disjunkt ID-partition, avvisar saknade/dubbla/främmande ID och okända felkoder, returnerar enbart aggregerade tal. Den tar redan normaliserade sträng-ID:n; normalisering, källhashbindning, geometrivalidering och faktisk härledd lagring ingår ännu inte. Ingen serving eller historisk CRS-approval. Syntetisk PR-CI tillagd; verifiering återstår.

Historisk requestrevision och 536 GeoJSON-batcher är tidigare belagda. Originalresponsers CRS är fortsatt ej verifierad. Nästa: verifiera CI, inventera historiska responsbevis och integrera partitionen med den frysta censusens faktiska ID-flöde i separat read-only proof. Förväntad fördelning 133809/133799/10 är inte ett nytt körresultat. Ingen Azure-skrivning, reparation eller produktionsändring. Gemensamma styrdokument samordnas senare.
