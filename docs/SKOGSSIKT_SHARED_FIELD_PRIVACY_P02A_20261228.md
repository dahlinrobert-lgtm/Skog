# Skogssikt P0.2a – kvalitativ, användningsspecifik rättighets- och integritetsbedömning (2026-12-28)

**Ägarens förtydligande:** bedömningar är inte alltid binära; där rättsläge, villkor eller integritetsrisk behöver tolkas krävs kvalitativ bedömning. Tydliga tillämpliga och bindande licensvillkor och rättsliga krav ska följas. P0.1 [#2616](https://github.com/dahlinrobert-lgtm/Skog/pull/2616) verifierad mergad vid `79e17342a32211742bc7a611d88429dec7f9201a`. Detta dokument är en granskningsmodell, inte ett juridiskt utlåtande, ny grant, ändrad produktionspolicy eller ny behandlingsgrund.

## 1. Två skilda dimensioner, ingen konkurrerande policy

Återanvänd [rättighetsmatrisen](rights-and-restrictions-matrix.md), särskilt §0 (okänt är varken förbud eller tillstånd; bedöm tillämpliga normer, licens/avtal och den faktiska användningen), [P0](SKOGSSIKT_SHARED_FIELD_PRIVACY_P0_20261228.md) och [P0.1](SKOGSSIKT_SHARED_FIELD_PRIVACY_P01_20261228.md). Samma exakta källa, produkt/version, vy, fältsökväg, ändamål, operation och mottagare/yta; om flera fält eller produkter används, bedöm den exakta kombinationen också. P0.1 verifierar syntetisk metadatakonsistens, inte juridik. Ett tekniskt HOLD betyder ingen ny verkställighet inom den grindens scope, inte att lagen förbjuder användningen. Befintliga godkännanden för andra separerbara behandlingar ändras inte.

| Dokumentär bedömningsstatus (föreslagna koder, ej runtime) | Innebörd | Nästa disposition |
|---|---|---|
| CLEAR_SUPPORT | Tillräckligt dokumenterat stöd för den avgränsade frågan | Kontrollera övriga dimensioner; inte automatisk drift |
| CONDITIONAL_SUPPORT | Stöd med identifierade tillämpliga villkor | Verifiera uppfyllelse; öppna villkor kvarstår synligt |
| QUALITATIVE_REVIEW | Belagda fakta men en relevant tolknings-/avvägningsfråga återstår | Dokumenterad bedömning av alternativ, risk och proportionalitet; lämplig sakkunnig vid behov |
| INSUFFICIENT_EVIDENCE | Avgörande fakta eller underlag saknas, föråldrat eller motstridigt | Specificera luckan, inhämta underlag lagligt och avgränsat; inte tolka tystnad som förbud eller tillstånd |
| CLEAR_RESTRICTION | Verifierad tillämplig bindande regel utesluter den exakta användningen | Ingen sådan användning; undersök en separat tillåten design eller kvalificerat nytt rättsligt underlag |

Status anges **per dimension**: åtkomst/metod, licens/avtal, tillämplig rätt och eventuell personuppgiftsgrund, säkerhet/retention, kvalitet/färskhet och mottagare. Flera status kan samexistera i samma scenario; sammanväg inte till ett medelvärde eller en sannolikhet för laglighet. En klar restriktion väger inte mindre för att nyttan är hög. En icke-bindande rekommendation är relevant evidens, inte automatiskt en bindande rättsregel. Dokumentera vid tvist exakt tillämpning, scope och stöd; eskalera till sakkunnig i stället för att kringgå ett villkor. Vid ändring av fakta, produkt, ändamål, mottagare, metod eller villkor: ompröva berörd bedömning; inte automatiskt alla övriga källor.

Operativ gate för varje **ny** verklig behandling är separat: HOLD tills ansvarig har verifierat rättighetsunderlag, nödvändiga tekniska grindar, verklig säkerhet, behörig beslutsordning och exakt avgränsning. Inget positivt bedömningsutfall i denna modell kan självt ge grant. Inga befintliga auktoritetsflaggor ändras. Projektpreferenser (t.ex. att undvika rå rubrik som standard) dokumenteras separat från faktiskt bindande förbud.

## 2. Kvalitativ bedömningsjournal (föreslagen, ej behandlingsregister ännu)

| Del | Vad reviewer ska dokumentera |
|---|---|
| Identitet och scope | Exakt P0-nyckel; separat samkörningsnyckel; produkt-/policyversion, datakategorier, berörda människor, mottagare och behandlingskedjan inklusive ofrånkomlig rå mottagning |
| Nytta och nödvändighet | Konkret legitimt ändamål, varför varje fält/operation behövs, alternativ utan behandling eller med mindre detaljer, tidsgräns, aggregering, härledning eller lokalt avgränsad åtkomst; jämför faktisk behovstäckning |
| Rättighets- och rättsligt stöd | Exakt käll-/licens-/avtals-/regelreferens, datum, version och omfattning, vad som är bindande respektive vägledning, fakta/antaganden, motargument och öppna frågor; tillämplighet av GDPR och rättslig grund om så krävs |
| Integritetsrisk | Direkt/indirekt identifiering, fri text, plats, sällsynta händelser, länkar, kombinationer, berördas rimliga förväntningar, omfattning och varaktighet, konsekvenser för registrerade innan/efter skydd; gradering låg/måttlig/hög/okänd på motiverat underlag, ingen matematisk legal tröskel |
| Skydd och restfrågor | Minimering före persistens, åtkomst/roll, pseudonymisering (inte anonymitetsintyg), logg/export/backup, transparens, rättelse/gallring och om lämpligt behov av konsekvensbedömning; kvarstående risk, osäkerhet och vilka bevis som saknas |
| Beslut och revision | Status per dimension, tydligt skäl, alternativ som valts eller förkastats, villkor och verifieringsbehov, ansvarig reviewer/behörig beslutsfattare (ej antagna), eventuell oenighet/sakkunnig granskning, version och nästa översyn/ändringstrigger; operativ gate separat |

Om personuppgifter behandlas ska den tillämpliga rättsliga grunden bedömas; intresseavvägning är **ett alternativ att utreda**, aldrig ett default. Om det alternativet är relevant ska berättigat intresse, nödvändighet och de registrerades intressen/fri- och rättigheter prövas separat och i sitt sammanhang. Bedöm om andra villkor, särskilda kategorier, lagöverträdelser eller krav på konsekvensbedömning aktualiseras; ingen sådan bedömning är här slutförd. Källa: [GDPR, särskilt artiklar 5, 6, 9–10, 25, 32, 35](https://eur-lex.europa.eu/legal-content/SV/TXT/?uri=CELEX%3A32016R0679) och [IMY om intresseavvägning](https://www.imy.se/verksamhet/dataskydd/det-har-galler-enligt-gdpr/rattslig-grund/intresseavvagning/) kontrollerade som generell vägledning 2026-12-28. Ingen faktisk grund eller retentionstid utsedd, inga nya leverantörskontakter.

## 3. Tillämpning på projektets redan dokumenterade evidens (ingen ny källverifikation)

| Avgränsad fråga | Dokumentär status i just den dimensionen | Nästa kvalitativa arbete och gräns |
|---|---|---|
| Diarium: återkommande avläsning av publikt sökgränssnitt | CONDITIONAL_SUPPORT på principnivå; exakt driftmetod INSUFFICIENT_EVIDENCE | [#2609](LANSSTYRELSEN_DIARY_METHOD_CLARIFICATION_2026-12-28.md) ger positivt villkorat metodunderlag, inte exakt frekvens eller generell drift-/personuppgiftsrätt. [D2.2e.5a](LANSSTYRELSEN_DIARY_FIELD_METHOD_D2_2E5A_2026-12-28.md) avgränsar föreslagen metod; HOLD för ny körning. |
| Diarium: internt diarienummer för matchning, inte kundvisning | QUALITATIVE_REVIEW; laglig grund och faktisk retention INSUFFICIENT_EVIDENCE | Behov av att följa ett ärende över tid ställs mot kopplingsbarhet, alternativa mindre identifierande nycklar, korrigering, avgränsad tillgång, retention och oavsiktlig rå mottagning. Ännu ingen positiv slutsats. |
| Diarium: härledd naturåtgärdskategori + län/kommun utan rå ID/rubrik för kund | QUALITATIVE_REVIEW; faktisk identifierbarhet och rättighetsunderlag INSUFFICIENT_EVIDENCE | Jämför nyttan med högre upplösning, risken i sällsynta händelser och kombinationer, status/färskhet och korrekt geografi. Ingen anonymitetsgaranti eller kundrelease; pröva minimerad yta separat. |
| Avverkningsanmälningar: exakt CC0-produkt, licensdimension för tidigare beskriven privat analys | CLEAR_SUPPORT enligt befintlig daterad licensbedömning i rättighetsmatrisen | Ingen ny källa eller godkänd användning; geometri + ärendebeteckning/kundkombination bedöms separat, befintligt avgränsat beslut bevaras. |
| Fastighetsindelning Nedladdning vektor: LM2026/171968, exakt godkänt ändamål | CONDITIONAL_SUPPORT enligt tidigare dokumenterat bifall och licens; villkorsuppfyllelse per faktisk användning | Respektera ändamål, nödvändighet, attribution, lagrings-/spridningsvillkor; ingen behörighetsöverföring till Direkt/OAPIF. |
| Samma fastighetsprodukt: fristående rådataerbjudande inom nuvarande beslut | CLEAR_RESTRICTION för den aktuella beslutade omfattningen | Den godkända ansökan utesluter denna spridningsmodell enligt rättighetsmatrisen. Ingen sådan exponering under befintligt beslut; en annan modell kräver egen rättighetsprövning. |
| Fastighetsindelning Direkt/OAPIF | INSUFFICIENT_EVIDENCE för separat produktbehörighet | Ingen nedärvd rätt från Nedladdning; rättsläget utreds separat och befintligt HOLD kvar. |

Ovan är dokumentär status på delvillkor – inte ny kontroll av faktiska källdata, fullständig bedömning av 51 P1b-förekomster eller juridiskt utlåtande för någondera produkten.

## 4. Nästa utvecklingsordning

- **P0.2a:** denna kvalitativa modell och beslutade ägarprincip. Ingen ändring av P0:s 51 fält/klasser eller P0.1:s konservativa syntetiska testutfall.
- **P0.2b:** isolerad syntetisk bedömningsjournal/validering för exakta P0-nycklar och separat kombination, med fall: bindande restriktion trots hög nytta; okänd är inte förbud; positiv licens men oklar integritetsgrund; villkor ej uppfyllt; motstridigt/utgånget stöd; berättigat ändamål men mindre ingripande alternativ; separerbar godkänd behandling; förändrat ändamål; alla verkliga grants false. Inspektorn kontrollerar form och spårbarhet, aldrig maskinell juridisk slutsats. Samordna D2.2e.5b:s exakta metod och fältkandidater; när #2618 är terminal samordnas den föreslagna D2.2e.5c-beslutspunkten med P0.2b/P0.3. Den öppna PR:n är inte bevis för mergad implementation.
- **P0.3–P0.6:** oförändrad ordning: retention/rättelse, kombinationsrisk, minimerad kundprojektion och separat verklig pilot efter grindar. D2.2e.5 aktivering och realdata, D2.5b1/P1c/G3/G4, privat AIV/custody, Life2Taiga och kundrelease oförändrat HOLD/paus. Ingen falsk borttagning från ofullständig observation eller baslinjeavisering. Inga nya källanrop, mejl, originaldata, workflow, lagring, kod eller runtimebehörigheter.

## Publiceringspreflight

#2617 mergad vid `5944709f35bb73f951d7149cd929ebe097199a5f`, endast additiv central överlämning och två oberoende infrastrukturdokument. Tre centrala main-dokument återlästa, source/data overview oförändrade. #2618 (D2.2e.5b) observerad öppen med central AI_HANDOVER-överlapp; P0.2a publiceras som fristående dokument, ingen central ändring förrän #2618 terminal och färsk preflight. Den redan mergade rättighetsmatrisen och P0/P0.1 lämnas oförändrade. Nästa centrala hänvisning och samordnad status i P0.2b efter ny preflight. 23 tidigare observerade PR:er kvar för separat granskning, ny #2618 kontrollerad avseende målfilvägar, äldre PR:er orörda; census inte global reservation. Inga nya runtime-tester behövs för denna dokumentändring; P0.1:s tidigare tester ej omkörda. Ingen auto-merge.
