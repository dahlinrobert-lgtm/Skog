# Skogssikt – omvärldsbevakning: Skogsradar

Datum: 2026-12-26 (Europe/Stockholm). Arbetsrubrik PM-025 / PM-038 – konkurrensunderlag. Status: dokumentär bedömning, kandidat för ägargranskning. Inte ändrad produktomfattning, rättighetsprövning eller releasebeslut.

## 1. Avgränsning och evidens

Utgångspunkt är den publika sidan [Upptäck](https://skogsradar.se/upptack) och tillhörande publika produkt-, pris-, käll- och villkorssidor granskade 2026-12-26. Ingen inloggning, aktivt fastighetsuppslag, datainsamling ur tjänsten, konto, köp eller teknisk probing. Egen funktionalitet bakom inloggning, faktiskt driftutfall, täckning och kvalitet har inte testats. "Inte identifierat" innebär inte att funktionen saknas. Inga skärmbilder, texter, kod, foton eller sammanställningar återpubliceras.

Redan etablerad positionering från 2026-11-02: [Produktinspiration och roadmap](product-inspiration-and-roadmap.md) behandlar Skogsradar som marknadsreferens och skiljer bevakningsflödet från skogsbruksplanering. Denna uppföljning stärker riktningen; den ersätter inte befintlig [V1-specifikation](SKOGSSIKT_V1_SPECIFICATION.md), [produktbehörighet](SKOGSSIKT_PRODUCT_ACCESS_MODEL.md), [rättighetsmatris](rights-and-restrictions-matrix.md) eller [backlogg](PROJECT_BACKLOG.md).

Repo-underlag läst från main före kandidat: 73220bceca32328074208f61cbd8f72bc52bda02 (main observerad efter hämtning; centrala dokumentblobs AI_HANDOVER 604ee6f614ae2e0f295f0e51df23c01567e73506, SOURCE_STATUS fca9f46e868d9192bc550968f4004d1bb4744229, DATA_OVERVIEW 21c26f07a834bf0d3f6d680ea7f53d882e015e73). Efter #2363 merge kontrollerades main bd2637a2e015ed6165375b5bda0b8ed432d2a2b5; backlogg, källstatus, dataöversikt, befintlig produktinspiration och rättighetsmatris hade samma blobbar som föregående granskning. Aktuell drift eller fullständiga kundrättigheter är inte bevisade genom dokumentläsningen.

## 2. Observerade överlapp

Skogsradar beskriver en plattform för skogsägare och aktörer i skogskedjan; fastighetsuppslag utan konto, planering, skogliga skattningar, historiska flygbilder, fält- och entreprenörsfunktioner, aviseringar samt AI. [Om](https://www.skogsradar.se/om), [produkt](https://skogsradar.se/), [Upptäck](https://skogsradar.se/upptack).

| Område | Offentlig konkurrentuppgift | Konsekvens för Skogssikt |
|---|---|---|
| Fastighetssökning/gränser | Publikt uppslag, Lantmäteriet | Hög överlappning; behåll som navigations- och bevakningsfunktion, inte ensam differentiering. |
| Planerad/utförd avverkning | Registerlager, larm, historik | Hög; prioritera spårbar förändrings- och statushistorik. |
| Satellit/laser | Sentinel-2-bekräftelse och trädhöjd | Hög; eget arbete med gallring, plockhuggning/kalavverkning kräver validering och rättighetsgrind före kundvisning. Ingen unikhets- eller precisionsgaranti. |
| Naturvärden, skydd, vägnät | Kartlager och skogliga beslutsunderlag | Gemensamma myndighetskällor kan ge kontext; licens per produkt. |
| Skogsbruksplan, värdeskattning, fältpass, traktdirektiv, virkesinköp | Ingår i offentligt produktutbud | Inte prioriterad V1-funktion hos Skogssikt; ingen duplicering av konkurrentens arbetsflöde. |
| Kronologiskt myndighetsövergripande förändringsflöde | Motsvarande samlad funktion inte identifierad i granskade publika sidor | Möjlig differentiering, verifieras mot kundbehov. |
| Länsstyrelsediarier, samråd, naturvårdsåtgärder, jakt-/viltrelaterade och trafikrelaterade händelser | Motsvarande samlat bevakningsflöde inte identifierat | Möjliga tillägg, endast efter källspecifik avgränsning, täckning, dataskydd och kundrättighet. Inte krav för V1. |

[Priser](https://skogsradar.se/priser) vid granskningen: gratis en fastighet upp till 300 ha produktiv skogsmark, utökad prenumeration från 690 kr/år exkl. moms, företagsmoduler på offert. Betalprodukten anges säljas till näringsidkare. Publika villkor och pris är daterad marknadsobservation, inte Skogssikts prisbeslut. Äldre indexerade sidor kan ge andra siffror; använd aktuell originalprissida vid nästa jämförelse.

## 3. Rättigheter och självständig utveckling

- Hämta data från originalleverantörerna, inte ur konkurrentens tjänst; [villkoren](https://www.skogsradar.se/villkor) (versionsdatum 2026-11-19 enligt sidan) begränsar bland annat systematisk skörd och kringgående av tekniska begränsningar. Ingen automatiserad konkurrentinsamling eller autentiserad användning ingår.
- Generella produktidéer och gemensamma myndighetskällor ska hållas isär från skyddade uttryck, programkod, design, fotografier, kännetecken, databassammanställningar och eventuella patent. Se [PRV upphovsrätt](https://www.prv.se/sv/upphovsratt/om-upphovsratt/) och [PRV immateriella rättigheter](https://www.prv.se/sv/kurser/vanliga-ord-och-begrepp/immateriella-rattigheter/). Inget juridiskt klareringsutlåtande.
- Konkurrentens [datakällor](https://skogsradar.se/datakallor) är en referens för formatet på en egen källredovisning, inte ett licensbevis för vår behandling. Skogsradar uppger 37 källor. Använd egen produktnamngivning, källregister, metadata och granskade licenser.
- [Skogsstyrelsens geodatavillkor](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/villkor/) anger CC0 där inget annat anges. Vår granskade exakta avverkningsprodukt har separat CC0-bedömning, inte automatisk kundbehörighet.
- Lantmäteriets fastighetsindelning Nedladdning, vektor: hänvisa till befintligt bifall för exakt ändamål och miljö, CC BY 4.0-attribution och kvarvarande dataskyddsgrindar. Direkt/OAPIF fortsatt separat. Inga nya rättigheter här. [Geotorget](https://geotorget.lantmateriet.se/geodataprodukter/fastighetsindelning-nedladdning-vektor).
- Sentinel: [Copernicus Sentinel-licens](https://ewds.climate.copernicus.eu/licences/ec-sentinel) och källangivelse vid distribution. Satmosaik 2.0: befintligt dokumenterat CC0-besked, separat pixel-/teknisk grind. Diarier och Life2Taiga: respektive befintlig granskning; ej generell återpubliceringsrätt.
- Integritet: fastighetsbeteckningar, geometri och ärendemetadata kan vara indirekt identifierande beroende på sammanhang; [IMY](https://www.imy.se/privatperson/dataskydd/introduktion-till-gdpr/vad-ar-personuppgifter/). Bevara ändamålsbegränsning och kundens privata bevakningsuppgifter; ingen ägarregisterexpansion i denna kandidat.
- Varumärke: [befintlig kontroll 2026-12-22](SKOGSSIKT_BRAND_AND_AZURE_2026-12-22.md) är preliminär. Förnya med Skogsradar och fonetiskt/visuellt närliggande kännetecken i relevanta tjänsteklasser före ansökan/bred lansering, enligt [PRV:s databasguide](https://www.prv.se/sv/varumarke/forbered-dig-infor-varumarkesansokan/databaser). Ingen registrering eller ansökan i detta steg. Behåll egen pixelträdsprofil och originaltypografi; slogan kvar som förslag.

## 4. Rekommenderad produktprioritering (ingen ändring av fastställd ordning)

Kärnan i Skogssikt är händelser snarare än en fullständig planeringsplattform: vad förändrades, var, när, vilken källa och varför berör det bevakningsområdet? Spårbar historik ska skilja registrerat ärende, egen observation, modellindikation och myndighetsbekräftelse, samt källdatum, observationstid och publiceringstid. Ofullständig körning får aldrig orsaka falsk borttagning och första baslinjen får inte generera historiska larm.

| Befintlig arbetsdel | Rekommenderat underlag | Acceptance / gräns |
|---|---|---|
| PM-025-A/B/D, PM-033 | Dag-för-dag-flöde, komplett jämförbar snapshotkedja, källstatus, geografisk bevakning | Befintliga end-to-end-/fullständighets-/rättighetsgrindar oförändrade. Ingen historisk larmgenerering. |
| PM-035 | Befintliga Start, Flöde, Min bevakning, Sök/Utforska; samma händelse i karta och flöde, käll- och tidsinformation | Återanvänd egen grafisk kandidat; inget nytt designspår eller browser-/releasegodkännande. |
| PM-034 | Portabilitet för egna observationer, manifest, historik och licensmetadata | Endast befintligt portabilitetsspår, ingen migration eller ny lagring. |
| PM-038-C/D/E | Konkurrensobservation som daterat evidensunderlag till kundnytta och veckoprioritering | Inga nya poäng utan mätbasis, ändrad grundprioritet, lås eller automatik. Obligatoriska säkerhetsgrindar får inte skjutas upp. |
| PM-025-D och rättighetsregister | Publik käll-/licens-/aktualitetssida som framtida produktunderlag | Per exakt produkt/lager, produktnamn, licenslänk/källangivelse, bearbetning, källår, observationsdatum, täckning, senaste lyckade hämtning/fördröjning/okänt; publicera endast tillåtna uppgifter. |
| PM-025 och releaseplan | Första webbkunden före separat mobilapp; bredare målgrupper och betalpaket undersöks efter kärnacceptans | Privat skogsägare förblir beslutad V1-målgrupp. Ingen prissättning, betalaktivering, kundpublicering eller ny modul beslutad. |

Kundhypotes för framtida utvärdering: områdesbevakning kan vara användbar även för personer utan egen fastighet. Pröva intresse och begriplighet i befintlig beta-/kundreseprocess, utan att automatiskt bredda V1-scope. Bevara historik och egen arkitektur; konkurrensargument är inte bevisad efterfrågan.

## 5. Förslag till fortsatt omvärldsbevakning

Använd befintlig PM-025/PM-038-process, ingen parallell backlogg eller ny schemalagd körning. Vid ordinarie planeringsöversyn: dokumentera observationsdatum, exakt publik URL, förändring från föregående granskning, belägg, begränsning/okänt, överlapp eller kundhypotes, föreslagen PM-koppling och ägarens disposition. Förändring av pris, källlicens, målgrupp eller central funktion är en ny observation, inte automatiskt uppgift eller ändrad prioritet. Ingen systematisk skörd, planerad bot, inloggning, provköp eller kostnad. Interna strategiska bedömningar som inte bör vara offentliga hålls utanför det publika repot.

## 6. Nästa konkreta arbetssteg

Efter samordnad dokumentationsmerge: ta fram en kundnära källredovisningskandidat utifrån befintliga källregister, rättighetsmatris och produktåtkomstmodell; börja offline med ett litet syntetiskt urval och tydlig skillnad mellan källans datum, senaste kompletta observation och kundvisningsstatus. Separat beslut före integration eller kundpublicering. Parallellt fortsätter befintliga blockerande V1-test- och driftgrindar. Ingen ändring av källstatus, kod, data, workflow, provider, faktisk kostnad eller produktionsmiljö i denna dokumentationskandidat.
