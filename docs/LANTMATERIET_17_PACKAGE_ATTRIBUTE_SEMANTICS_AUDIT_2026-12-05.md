# Lantmäteriet 2026.12 – attributsemantisk jämförelse av 17 kommunpaket

**Kontrolldatum:** 2026-12-05  
**Urval:** 0114, 0187, 0461, 0480, 0488, 0584, 0586, 1284, 1421, 1472, 1473, 1480, 2029, 2080, 2082, 2326, 2380.  
**Metod:** read-only, endast attribut; ingen geometri lästes.

## 1. Källintegritet

Samtliga 17 ZIP-paket verifierades mot `download_manifest.csv`:
- 17/17 status `downloaded`.
- 17/17 faktisk storlek matchar manifestet.
- 17/17 SHA-256 matchar manifestet.
- Varje ZIP innehöll exakt ett GeoPackage.

Körningen använde Python 3.13.5 och standardbiblioteket. SQLite-anslutningarna öppnades read-only. Inga källfiler ändrades.

## 2. Omfattning

| Lager | Features | Unika objektidentiteter | Registerreferenser (summa per paket) | Referensgrupper med flera features (summa per paket) | Grupper med flera objekttyper inom lagret |
|---|---:|---:|---:|---:|---:|
| `registerenhetsomradesyta` | 304 095 | 304 095 | 245 039 | 21 152 | 230 |
| `registerenhetsomradespunkt` | 1 704 | 1 704 | 1 413 | 164 | 2 |
| `registerenhetsomradeslinje` | 3 239 | 3 239 | 1 176 | 567 | 0 |
| **Totalt** | **309 038** | **309 038** | – | – | – |

Referenssummorna i tabellen summerar paketvisa unika värden och är därför inte nationella unika tal.

## 3. Registerreferenser och identiteter mellan paket

Sammanräknat över de 17 paketen:
- **246 344** unika `registerenhetsreferens`.
- **110 referenser** förekommer i mer än ett kommunpaket.
- **498 referenser** har mer än en objekttyp när de tre lagren räknas tillsammans.
- **0 `objektidentitet`** återkommer i samma lager mellan två av de 17 paketen.
- **0 referenser** hade flera kombinationer av basfälten `kommunkod/trakt/block/enhet`, även när samma referens följdes mellan flera paket.

De 110 referenser som förekommer i flera paket ska behålla samtliga paket-/featureprovenienser. Förekomsten är inte en instruktion att deduplicera källfeatures.

## 4. Kandidatnyckel och etikett

### 4.1 Basfält

I urvalet fanns:
- 246 344 distinkta kombinationer av `kommunkod + trakt + block + enhet`.
- **0 kombinationer** som pekade på mer än en `registerenhetsreferens`.
- **0 referenser** med flera basfältssignaturer.

Detta upprepar KN2580-resultatet i ett bredare, stratifierat urval och stärker basfältens värde som kandidat-/sökfält. Det är fortfarande inte en officiell nationell unikhetsgaranti eller en rättsligt fastställd parserregel.

### 4.2 Exakta etiketter

- 303 637 distinkta kombinationer av `kommunkod + trakt + etikett` förekom för referenser med värde.
- **0 exakta etikettkombinationer** pekade på mer än en registerreferens i urvalet.

En referens kan däremot ha många olika etiketter eftersom den kan ha flera områdesrepresentationer. Etiketten ska därför bevaras exakt och visas med kommun/trakt, objekttyp och representationskontext.

### 4.3 Diagnostiska mönster och undantag

I ytskiktets icke-tomma etiketter:
- `fastighetsområde`: 285 045 etiketter matchade ett diagnostiskt mönster med valfritt numeriskt block, enhet, sämjelittera och suffix.
- `samfällighetsområde`: 12 191 etiketter matchade `s:enhet` med valfritt suffix.
- `fiskesamfällighet`: 1 000 etiketter matchade `fs:enhet` med suffix.

Fyra etiketter hade suffix som inte motsvarade `omradesnummer`:
- KN0187/FID 22000536: `3:25>33`, `omradesnummer=3`.
- KN0187/FID 22005366: `3:123>12`, `omradesnummer=1`.
- KN2082/FID 232000479: `s:1>33`, `omradesnummer=3`.
- KN2082/FID 232008591: `6>22`, `omradesnummer=2`.

Mönstren är diagnostiska observationer, inte en implementerad parser. Suffixet får inte generellt tolkas som `omradesnummer`.

### 4.4 Sämjelittera

I de 17 ytskikten förekom `samjelittera`:
- A: 23
- B: 13
- C: 4
- S: 1
- K: 1

Fältet ska bevaras separat. Det är inte tillräckligt att enbart lagra en normaliserad `etikett`.

## 5. Outrett-områden

- 5 266 polygoner saknade `registerenhetsreferens`; samtliga var `outrett fastighetsområde` eller `outrett samfällighetsområde`.
- `outrettomradesinformation` hade 5 266 rader.
- 0 null eller dubblerade `omradesreferens`.
- 0 orphan-referenser mot `registerenhetsomradesyta.objektidentitet`.
- 0 orphan i `registerenhetsomradesytaid`-kopplingen.
- 0 outrett-polygoner utan informationsrad.

Detta verifierar relationstäckning i just de 17 paketen, inte nationell fullständighet.

## 6. Slutsatser

1. `registerenhetsreferens` fungerar i urvalet som registerenhetsrelation, men en referens kan ha många features, lager och objekttyper.
2. `kommunkod/trakt/block/enhet` är en stark kandidatkombination för att hitta registerenhetskandidater. Inga kollisioner hittades i 17 paket.
3. `omradesnummer` och `samjelittera` ska hållas som separata attribut.
4. `etikett` är en visnings-/sökledtråd, inte ensam långsiktig identitet. Exakta källvärden ska bevaras.
5. `objektidentitet` är feature-/leveransproveniens; den får inte ersätta registerenhetsreferensen.
6. Outrett hanteras via den särskilda lokala relationen och ska inte tilldelas påhittad registerreferens.

## 7. Begränsningar och nästa steg

- Urvalet omfattar 17 av 290 kommunpaket och ersätter inte nationell verifiering.
- Fullständig officiell beteckningsgrammatik för 2026.12 är ännu inte verifierad i dokumentationen.
- Ingen geometri, topologi, grannrelation eller juridisk gränsriktighet har analyserats.
- Ingen reparation, union, förenkling, deduplicering, import, Azure-write, gallring eller kundpublicering har skett.

**Nästa steg:** bygg en liten read-only resolverpilot för en fastighet i ett paket. Den ska använda basfälten för kandidatgenerering, returnera alla kandidater och representationer, bevara etikett och objekttyp, och kräva explicit val vid tvetydighet. Piloten ska testas mot dessa 17 paket innan grannrelationslogik påbörjas.
