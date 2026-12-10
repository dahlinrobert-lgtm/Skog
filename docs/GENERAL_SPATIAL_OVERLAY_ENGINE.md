# Generell geometrisk överlagring mellan geolager

**Status:** produkt- och teknisk design för nästa utvecklingssteg. Detta dokument beskriver önskad funktion och acceptanskriterier; det innebär inte att en generell motor eller nationell klassificering redan är implementerad.

## 1. Syfte och grundprincip

Skogskoll ska kunna jämföra två valfria, kompatibla geolager och redovisa deras geometriska relationer. Ett konkret exempel är Lantmäteriets aktuella fastighetslager (geolager 1) mot Skogsstyrelsens lager för utförda avverkningar (geolager 2).

Utgångspunkten för fastighetslagret är det senast tillgängliga live-datasetet från Lantmäteriet. Skogskoll ska inte försöka återskapa äldre fastighetsindelningar eller följa fastigheters historiska utveckling. Källans aktuella identiteter, attribut och geometrier används för den aktuella matchningen.

En geometrisk relation är inte ett juridiskt ägandebesked och en källindikering för utförd avverkning är inte i sig fältverifiering.

## 2. Överlapp och arealredovisning

För polygon–polygon beräknas faktisk skärningsgeometri i ett verifierat lämpligt projicerat CRS, i svensk nationell analys normalt EPSG:3006 när källornas CRS och transformation är verifierade.

För varje källobjekt i geolager 2 ska resultatet kunna redovisa:
- varje matchande feature/referens i geolager 1;
- skärningsarea i m² och/eller hektar;
- andel av geolager 2-objektets area;
- andel av geolager 1-featurets area;
- eventuell aggregering per unik fastighetsreferens, utan att tappa featureproveniens;
- relationstyp, kvalitetsstatus, källa, lager, källversion/hämtningstid och metodversion.

Andelar ska beräknas mot respektive objekts egen area. De ska inte normaliseras till 100 procent. Om källgeometrier överlappar varandra kan summerade arealer/andelar överstiga objektets area/100 procent; detta ska redovisas, inte döljas. Flera features som tillhör samma referens får inte orsaka dubbelräkning i en aggregerad areal. Källfeatures och deras identiteter bevaras separat.

En presentationsgräns får inte radera råa positiva träffar eller ändra analysresultatet.

## 3. Generell modell för två geolager

Matchningsmotorn ska vara lagerneutral. Varje körning får:
- geolager 1 och dess käll-/lageridentitet;
- geolager 2 och dess käll-/lageridentitet;
- deklarerade CRS och geometri-/objektsemantik;
- valda relationer och analysparametrar;
- körnings-ID, källversioner och metodversion.

Motorn ska använda spatial indexering för att hitta kandidater och därefter beräkna exakta relationer. Polygon–polygon är första prioritet. Punkt-, linje- och närhetsrelationer ska ha separata semantiska regler och får inte blandas ihop med positiv polygonöverlappning.

## 4. Resultatklasser och komplicerade geometrier

Minst följande utfall ska skiljas åt:

- **matchad:** relation har beräknats och uppfyller vald relationstyp;
- **ingen överlappning:** giltiga och kompletta geometrier har analyserats utan relevant relation;
- **komplicerad geometri:** geometrin eller beräkningen hindrar ett tillförlitligt resultat;
- **ofullständigt underlag:** källuttag, CRS eller körning är ofullständig/okänd och frånvaro kan därför inte fastställas;
- **ej stödd relation/typ:** objektets geometri eller relationstyp stöds ännu inte av motorn.

Komplicerade geometrier ska få en orsakskod, exempelvis ogiltig geometri, tom geometri, okänt/olämpligt CRS, geometri som inte stöds, topologiskt beräkningsfel, koordinat-/numeriskt problem eller resurs-/tidsgräns. Exakta koder fastställs i implementationen utifrån faktiska fel och testfall; de ska inte hittas på enbart utifrån visuell komplexitet.

En nationell problemkatalog kan byggas från verifierade körresultat och aggregeras per källa, lager, region och geometri-typ. En yta får inte förhandsklassas som problematisk enbart för att den har många hörn, hål eller multipart-geometri; klassningen ska grundas på dokumenterade kvalitetsregler eller faktiskt reproducerat problem.

## 5. Förbehandling och reparation

Första versionen ska vara read-only och fail-closed:
- originalgeometrier ändras aldrig;
- ingen tyst reparation, förenkling, union eller deduplicering av källfeatures;
- misslyckad geometri lämnas som komplicerad/ofullständigt analyserad, inte som ingen överlappning.

Senare kan kontrollerade härledda arbetsgeometrier prövas för specifika felklasser. Då krävs separat, explicit metod, tolerans, proveniens, jämförelse mot originalet och acceptanskriterier för areal- och gränsavvikelse. Originalet bevaras alltid och reparation får aldrig automatiskt ersätta källgeometrin.

## 6. Användarupplevelse

Vid sökning ska användaren få:
- beräknade överlapp, arealer och andelar när de är tillförlitliga;
- samtliga relevanta relationer utan automatisk juridisk vinnare;
- tydlig information om ingen överlappning när analysen är komplett;
- ett begripligt meddelande när en geometri är komplicerad eller inte kan beräknas;
- tydlig varning när underlaget är ofullständigt.

Exempel på meddelande: ”Den här ytan innehåller en geometri som vi för närvarande inte kan matcha tillförlitligt. Ytan är därför klassad som komplicerad geometri.” Användaren ska inte få intrycket att ytan saknar relationer när beräkningen misslyckats.

## 7. Nationell kvalitet och mätetal

Efter att motorn verifierats på ett avgränsat urval kan den köras bredare. Rapportering ska minst omfatta:
- antal inlästa, giltiga, tomma och ogiltiga objekt;
- antal matchade, utan överlapp, komplicerade, ej stödda och ofullständiga objekt;
- antal relationer och fördelning per relationstyp;
- överlappsarea och andelsfördelning;
- problemorsak per källa/lager, region och geometri-typ;
- CRS-, proveniens- och källtäckning;
- körstatus och om hela källomfånget faktiskt analyserats.

Nationella sammanställningar får inte dölja regionala luckor. Partiella eller misslyckade körningar får aldrig skapa falska frånvarobesked eller borttagningar.

## 8. Utvecklingsordning

1. Behåll nuvarande Luleå/Boden-pilot som referens och bygg ett generellt lager-till-lager-kontrakt runt den verifierade polygon–polygon-funktionen.
2. Lägg till tydliga resultat- och felklasser för komplicerad geometri respektive ofullständigt underlag.
3. Lägg till testfall för areal/andel, flera features per referens, överlappande källpolygoner, slivers, gränstouch, ogiltig geometri och CRS-fel.
4. Kör read-only på Luleå/Boden och jämför mot nuvarande resultat; bevara alla råa träffar och källfeatures.
5. Utvärdera punkt/linje och fler geolager separat.
6. Först efter verifierad kvalitet: planera nationell körning och eventuell kontrollerad hantering av specifika problemklasser.

## 9. Befintligt läge och avgränsningar

Den befintliga `scripts/match_forest_events_to_cadastral_areas.py` är en read-only polygon–polygon-matchare för skogshändelser mot konventionella fastighetsområdespolygoner. Den använder EPSG:3006 för analys, bevarar källfeatures och proveniens, och utför inte reparation/förenkling/deduplicering av källgeometri. Den är inte ännu en generell tvålagermotor. Den nuvarande pilotens resultat är inte bevis för nationell täckning eller för stöd till punkt-/linjeobjekt.

Gällande regler om semantiska fastighetsundantag, rättigheter, källproveniens och partiella körningar fortsätter att gälla. Detta dokument ersätter inte dessa regler.


## 10. Read-only parity pilot (PR #1228)

A separate comparison harness is proposed in `scripts/spatial_overlay_parity_pilot.py`. It runs the legacy cadastral matcher and the generic polygon overlay on the same fixed event baseline and freshly validated municipal packages. The report compares pair identities and intersection areas while separately accounting for semantic exclusions and the legacy 0.01 m² threshold. It emits aggregate-only output and does not change the existing matcher, source archives, Azure storage or customer data. Synthetic tests run in PR CI; live comparison is a separate manually confirmed workflow. No live comparison result is verified until its aggregate report has been reviewed.