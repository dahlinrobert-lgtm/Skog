# Kvalitetsregler för nationell fastighetsbaserad geometristjänst

**Status:** föreslagna produkt- och datakvalitetsregler från Luleå/Boden-piloten. De befintliga matchningsreglerna i `CADASTRE_SPECIAL_CASE_HANDLING.md` gäller fortsatt. Detta dokument beskriver hur de ska användas i en bredare söktjänst. Reglerna är inte i sig ett beslut om juridisk fastighetsbestämning, källrättigheter eller produktionssättning.

## 1. Produktens sökmodell

Fastigheten är användarens sökingång. Tjänsten ska kunna hitta och visa relevanta geometrier från flera oberoende källor som berör fastigheten, till exempel:

- planerade avverkningsanmälningar;
- utförda avverkningar och satellitbaserade förändringsindikationer;
- samrådsobjekt (punkt, linje och yta);
- andra relevanta geodataobjekt med egen källidentitet och geometri.

En sökning på en fastighet ska inte innebära att källobjektet tilldelas fastigheten som juridisk ägare. Resultatet är en dokumenterad geografisk relation mellan två källobjekt: fastighetsgeometrin och källgeometrin.

## 2. Skilj identitet, geometri och händelse

Håll följande begrepp åtskilda i datamodell och API:

1. **Fastighetsidentitet:** auktoritativ registerenhetsreferens och de källfält som behövs för att slå upp/visa beteckningen.
2. **Fastighetsgeometri:** en eller flera källfeatures som representerar fastighetsområden eller andra fastighetsrelaterade objekt.
3. **Källobjekt:** ursprunglig feature från en extern källa, med stabilt käll-ID, lager, version/snapshot och attribut.
4. **Händelse eller observation:** den tolkade företeelsen, exempelvis en planerad anmälan eller en utförd avverkningsindikation.
5. **Spatial relation:** beräknat samband mellan fastighetsgeometri och källgeometri.

En händelse får ha flera observationer och källfeatures över tid. Samma källfeature får inte bli flera händelser enbart för att den förekommer i flera snapshots. Samtidigt får historiska versioner inte skrivas över eller tappas bort.

## 3. Spatiala sökregler

- Primär relation för att säga att ett objekt **berör** en fastighet är faktisk geometrisk skärning (`intersects`) med positiv skärningsarea för polygon–polygon.
- Punkt- och linjeobjekt måste hanteras med egna relationstyper. En punkt på gränsen, en linje som korsar fastigheten och en polygon med positiv area är inte samma sak.
- Närhetsresultat får visas som en separat kategori med avstånd och använd parameter. Närhet får aldrig presenteras som skärning.
- Beräkna skärningsarea i verifierat lämpligt projicerat CRS (för nationell svensk arealberäkning används EPSG:3006 där källornas CRS och transformation är verifierade).
- Kontrollera CRS, geometri-typ, tomma geometrier och giltighet före analys. Osäker CRS eller ogiltig geometri ska ge explicit kvalitetsstatus och fail-closed för den berörda beräkningen. Ingen tyst reparation, förenkling eller deduplicering av källgeometri.
- Små positiva skärningar ska bevaras i rå analys. En eventuell presentationsgräns får endast påverka visuell framhävning och får inte radera relationen eller ändra dess råa status.
- Redovisa skärningsarea, andel av fastighetsgeometrin och andel av källgeometrin separat. Normalisera inte andelar till 100 procent. Överlapp mellan olika fastighetsreferenser eller källfeatures ska redovisas, inte döljas.
- Om en fastighet består av flera källfeatures ska varje feature och dess proveniens bevaras. Gruppering till en fastighetsidentitet får ske för sökresultat och arealredovisning, men källfeatures får inte slås ihop eller ersättas.
- Om ett källobjekt skär flera olika kvalificerade fastighetsreferenser ska alla relationer behållas. Ingen fastighet väljs automatiskt som vinnare.

## 4. Datum och händelsesemantik är källspecifika

Datumfält får inte ges en generell betydelse bara för att de är datum.

Exempel från Skogsstyrelsens källor:

| Källtyp | Fält | Betydelse i tjänsten |
|---|---|---|
| Planerad avverkningsanmälan | `Inkomdatum` | När anmälan kom in till källan |
| Utförd avverkning | `Avvdatum` | Källans rapporterade avverkningsdatum |
| Utförd avverkning | `KallaDatum` | Proveniens för hur avverkningsdatumet tagits fram |
| Samråd | `Inkomdatum` | Registrerings-/inkomstdatum enligt samrådskällan |
| Alla källor | hämtningstid/snapshot-tid | När Skogskoll observerade källversionen; inte händelsedatum |

Behåll alltid råvärde och källfältets namn. Normaliserade UTC- och lokala datum får lagras separat tillsammans med omvandlingsregel. Saknat datum ska förbli saknat; använd inte ärendeår, snapshotdatum eller ett annat källfälts datum som tyst ersättning. Visa datumets roll i gränssnittet (exempelvis ”anmälan inkom”, ”rapporterat avverkningsdatum” eller ”senast observerad”).

## 5. Proveniens och uppdateringar

Varje visat objekt och varje spatial relation ska kunna spåras till:

- källa, produkt och lager;
- stabilt käll-ID och eventuell källidentitet;
- källans CRS och geometri;
- snapshot-/versions-ID, hämtningstid och innehållshash;
- transformations- och analysversion;
- använd spatial relation och beräkningsparametrar;
- datakvalitetsstatus och eventuella varningar.

Nya snapshots skapar nya observationer/versioner enligt källans identitetsmodell. Försvunna objekt får inte automatiskt tolkas som borttagna, avbokade eller genomförda. Frånvaro får bara bedömas när en körning är komplett för samma dokumenterade geografiska och tematiska scope. Partiella eller misslyckade körningar får inte ge falska borttagningar.

## 6. Resultatstatusar och kundpresentation

Håll statusar separata i minst tre dimensioner:

- **Käll-/insamling:** complete, partial, failed, stale eller motsvarande.
- **Geometri-/relationskvalitet:** valid, invalid, unknown CRS, intersects, boundary touch, proximity only, no relation inom komplett scope.
- **Händelse-/tolkningsstatus:** planned notification, registered consultation, completed-harvest source indication, manually reviewed eller unknown.

En tom sökträfflista får bara beskrivas som ”inga träffar i det kompletta underlaget för angivet scope och datum”. Om en källa inte kunde läsas eller scope inte täcktes ska UI visa att resultatet är ofullständigt, inte att objekt saknas.

Visa källans egen klassificering och osäkerhet. En planerad anmälan är inte bevis på genomförd avverkning. En satellitbaserad utförd-avverkning-indikation är inte automatiskt markverifierad. En geometrisk fastighetsrelation är inte ett juridiskt ägandebesked.

## 7. Rättigheter och kundvisning

Teknisk åtkomst, lagring, intern analys, härledda data, kundvisning och vidareleverans ska bedömas separat per produkt/lager. En fastighetssökning får inte göra ett källobjekt kundvisningsbart bara för att det går att hämta eller geometriskt koppla det. Följ källregistret och blockera endast den berörda användningen när en konkret rättighets- eller avtalsbegränsning finns.

## 8. Nationell kvalitetskontroll före uppskalning

Varje ny källa/lager ska testas i ett representativt urval med:

- olika geometri- och objekttyper;
- fastigheter med en respektive flera källfeatures;
- objekt som ligger helt inom, delvis inom, korsar gräns eller endast tangerar fastighet;
- små sliver-överlapp och överlapp mellan flera fastighetsreferenser;
- saknade/ogiltiga geometrier, okänd CRS och semantiska undantag;
- saknade, motstridiga och källspecifika datum;
- duplicerade och förändrade källversioner;
- fullständiga, partiella och misslyckade källuttag;
- test av att en fastighetssökning hittar samma källobjekt som en omvänd sökning på objektets geometri.

Kvalitetsmått ska minst omfatta täckning i körningen, andel objekt med giltig geometri/CRS, antal relationer per fastighet, andel gräns-/subtröskel-/närhetsfall, dubbletter, saknade attribut, datumtäckning och provenienskompletthet. Resultat ska redovisas per källa, lager, kommun/region och geometri-typ. Ett nationellt genomsnitt får inte dölja lokala luckor.

## 9. Acceptanskriterier för en första nationell fastighetssökning

- Fastighetens identitet kan slås upp utan att en fri textbeteckning behandlas som unik nyckel.
- Alla källobjekt med verifierad positiv geometrisk skärning hittas inom ett komplett källscope.
- Punkt-, linje-, polygon- och närhetsrelationer presenteras med olika semantik.
- Flera fastighetsreferenser och flera källfeatures bevaras; ingen automatisk juridisk vinnare utses.
- Datumfält och deras betydelse är källspecifika och spårbara.
- Partiella källkörningar ger synlig ofullständighet och aldrig falsk frånvaro.
- Varje resultat har proveniens, kvalitetsstatus och rättighets-/visningsstatus.
- Historik och originaldata bevaras; härledda geometrier och relationer kan återskapas från dokumenterade källversioner och analysversioner.

## 10. Vad piloten ännu inte bevisar

Luleå/Boden-piloten verifierar en avgränsad polygon–polygon-matchning mot två kommunala Lantmäteriet-paket. Den bevisar inte nationell täckning, fullständig fastighetsidentitetssökning, punkt-/linjesökning, alla specialobjekt, alla källors datumsemantik, kundrättigheter eller prestanda vid nationell skala. Dessa måste valideras separat innan nationell lansering.
