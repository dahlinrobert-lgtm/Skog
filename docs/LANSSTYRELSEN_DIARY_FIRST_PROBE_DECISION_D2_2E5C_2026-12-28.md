# D2.2e.5c – beslutspaket för första avgränsade diarimetodprovet

2026-12-28, Europe/Stockholm. **Beslutsunderlag klart; ny kontakt, verkligt prov, behandling och release HOLD.** [#2618](https://github.com/dahlinrobert-lgtm/Skog/pull/2618) och [#2619](https://github.com/dahlinrobert-lgtm/Skog/pull/2619) verifierade mergade. [Maskinläsbart beslutspaket](LANSSTYRELSEN_DIARY_FIRST_PROBE_DECISION_D2_2E5C_V1.json) binder tolv exakta repo-blobbar vid main `4a824cf8b8cf2dcad09f62b29c1ff2fb7f6be244`, inte en runtime-policy, autentiserad grant eller behandlingsevidens. Återanvänd [P0.2a kvalitativ modell](SKOGSSIKT_SHARED_FIELD_PRIVACY_P02A_20261228.md), [P0.1 gemensam inspektor](SKOGSSIKT_SHARED_FIELD_PRIVACY_P01_20261228.md) och [D2.2e.5b](LANSSTYRELSEN_DIARY_PHRASE_MONTH_METHOD_D2_2E5B_2026-12-28.md). P0.2b journal och P0.3 livscykel ligger i gemensam lane; här bryts de öppna frågorna ned för just valt metodprov, ingen ny konkurrerande integritetsmodell. Ingen ny juridisk bedömning, källa, myndighetskontakt, faktisk dataläsning, privat miljö/lagring, radering, workflow-ändring eller kostnad.

## 1. Kvalitativ bedömning och separat operativ grind

Ägarens princip i P0.2a: oklarheter bedöms kvalitativt; verifierade tillämpliga bindande villkor respekteras. HOLD betyder att ny verkställighet ännu inte är klarerad inom exakt scope, inte att lagen förbjuder användningen. Status avser avgränsad dimension, inte en sammanvägd legal riskpoäng.

| Dimension | Dokumentärt läge | Konsekvens och nästa verifiering |
|---|---|---|
| Principiell webbmetod | CONDITIONAL_SUPPORT | [#2609](LANSSTYRELSEN_DIARY_METHOD_CLARIFICATION_2026-12-28.md) positivt vägledande med undantag; inte generell licens eller bindande beslut om vår behandling. |
| Exakt metod/frekvens | INSUFFICIENT_EVIDENCE | Precisera ordinarie publika form, en manuell session, konkret månad och belastning. Ingen verifierad aktuell API/export/change feed; inget nytt API-önskemål. |
| Nödvändighet och personuppgiftsrisk | QUALITATIVE_REVIEW | Separera teknisk metoddiagnostik från fält-/coveragekvalitet och senare kundprodukt; indirekta identifierare, fria rubriker, små grupper, samkörning och ofrånkomlig HTML-mottagning. Låg detaljnivå minskar inte nödvändigtvis identifierbarhet till noll. |
| Rättslig grund och produkt-/fältvillkor | INSUFFICIENT_EVIDENCE | Befintlig principiell/kommersiell återbruksinformation är inte vald grund för denna behandling. P0.2b dokumenterar avvägning, alternativ och tillämplighet; ingen ny rättslig slutsats här och ingen default intresseavvägning. |
| Säkerhet/retention | INSUFFICIENT_EVIDENCE | Befintlig browser-CLI saknar hård interception och råminimering; ännu inte verifierad fysisk gräns eller mottagning/correction/restore-kontroll. P0.3 samordnas; ingen vald beständig tid. |
| Kvalitet/färskhet | INSUFFICIENT_EVIDENCE | Kalendermånadens exakta filtersemantik, stabil paginering/terminal och oberoende medlemskapsbevis okända. Syntetisk PASS är inte mätning av faktisk källa. |
| Mottagare/kund | QUALITATIVE_REVIEW för möjlig senare minimerad yta; ingen kundbehandling ingår | Kundnytta av naturvårdskategori och plats kan vara verklig, men separat derivat, geokodningskvalitet, kombinationsrisk, rättigheter och releasebeslut krävs. |

Inget verifierat generellt förbud mot webbavläsning påstås. Bilder/handlingar/vapen/logotyp, råa identifierare, detaljer, länkar och fri text som standard kundfält utesluts från denna kandidat enligt tidigare avgränsning; detta är en designbegränsning, inte ett nytt påstående om varje enskilt fälts rättsläge. Källa `lansstyrelsen.public_diary` kvar development/planned 1.5 optional, conditional/amber; inte ändrad roadmap, SLA eller rättighetsstatus.

## 2. Konkret föreslaget första scope – fortfarande inte godkänt

| Parameter | Kandidat |
|---|---|
| Produkt/metod | Ordinarie publika webbdiariets befintliga län + fras + kalender-månad-form, efter kvalificering |
| Län / fras | Länsstyrelsen i Norrbottens län / naturvårdsbränning |
| Exakt nominellt intervall | 2026-12-01 till 2026-12-31, efter månadsskifte tidigast 2027-01-01. Datums inklusivitet/registrering/ändring/tidszon ännu okända; korrigera scope separat före grant om semantik inte stämmer. Ingen verklig kördag reserverad. |
| Körform | En manuellt initierad engångssession; ingen schemaläggning eller utvidgning |
| Belastningsram | 1 session globalt, högst 12 HTTP-försök över alla origins, 1 MiB båda riktningars wire totalt och separat 1 MiB avkodat svar, 120 s total väggtid, inga automatiska retries/redirects/detaljer/bilagor |
| Stoppa | Före överskridande/okänd egress eller timing, 403/429/5xx, skyddssignal, oväntad origin/redirect/postback, saknad terminal/instabilitet, otillåten payload eller minimeringsfel. Ingen ny körning/ökad budget vid HOLD. |
| Miljö/receipt custody | Ej vald. Ägarens jobbdatorstatus är inte säkerhetsbevis. Shared native/HTTPS/P0 arbete återanvänds där kvalificerat, stateful browser route behöver egen adapter till gemensam supervisor; ingen drift eller ny resurs nu. |
| Senare frekvens | Separat diskussionsalternativ: högst en sådan avgränsad session per vecka med ny scopeprövning vid månadsskifte, aldrig förstaprovet |

December föreslås för en avslutad månad nära aktuell tid; ett framtida datum är inte en instruktion att automatiskt köra. Tidigare 12/48 000 byte var bara fixture. Ovanstående 12/1 MiB/120 s är oförändrade **konservativa omätta diskussionsgränser**, inte myndighetens tillåtna frekvens eller faktisk fysisk cap. En verklig browser kan behöva mer; då ska inget prov utföras under otillräcklig cap. DNS/TLS/OS/resursgräns och all bakgrundsaktivitet kvalificeras separat, inte undantag från belastningsredovisning.

### Välj minsta nödvändiga provnivå

| Alternativ, separat behandling | Nytta | Föreslagen dataminimering och begränsning |
|---|---|---|
| M – metoddiagnostik först (föredragen vid senare verkligt prov) | Kontrollera stöd för avgränsad form, faktisk HTTP/byte/tid, stoppsignal och scope. | Inget kundflöde, ingen titelklassificering, ingen radidentitetslagring eller observation admission. Endast minimerat internt tekniskt aggregatkvitto om behandling/åtkomst och dess livslängd godkänns. Oundviklig rå HTML-mottagning kan fortfarande innehålla personuppgifter; måste prövas före anrop. Ingen claim om komplett observation om identitets-/täckningsbevis saknas. |
| C – täckningsprov (senare separat grant) | Verifiera förväntat/returnerat, dubblett/konflikt, terminal och faktiskt scope. | Kräver uttryckligt nödvändighetsbeslut för transient läsning av scoped case-ID inom isolerad lane; ingen permanent rå identitet som standard, ingen rå titel/party/contact/logg. Exakt B3/B4 receipt och oberoende verifierbart källbevis; inget nationellt antagande eller ändringscursor. |
| U – ingen verklig källa nu | Fullt offline framdrift av host, kvalitetsgrind, P0.2b/P0.3 och kvalificering. | Ingen ny rå mottagning eller kundprojektion; kan inte besvara verklig portaltrafik eller kvalitet. |

M är inte en väg runt personuppgiftsbedömningen. Om metoden ofrånkomligen levererar större HTML eller saknar tillräcklig minimering och säker mottagning, är även M HOLD. Att inte spara raw är inte samma sak som att inte behandla raw. C kräver senare egen bedömning, inte ett automatiskt andra steg. Ingen P1c-historisk dataläsning, kundgeokodning eller produktionsdata. G3/G4 kräver egna verkliga referenser och granskad action-vs-reference geografi.

## 3. P0.1 krav till konkret beslut – elva fortfarande obesvarade

Exakt samma krav-ID:n som `scripts/shared_field_privacy_rehearsal.py` REQUIREMENTS. Detta är scope-specifika uppgifter till P0.2b/P0.3, inte en ny inspector, fältpolicy eller godkänd behandlingsjournal. P0.1:s 51 fasta fältförekomster ändras inte. M använder främst avgränsad kontext (scope, tids-/täckningsdiagnostik) och eventuellt transportmetadata; C kan behöva separat scoped identity. För faktisk fältoperation ska P0.2b bindas till exakt source/product/version/view/path/purpose/operation/recipient, inget wildcard eller policyarv mellan operationer/mottagare. Oundviklig HTML före fältnormalisering saknar verifierad minimiprojektion; inte en ny P0-fältväg tillåten genom att kalla den teknisk.

| Gemensamt krav-ID | Öppet konkret underlag |
|---|---|
| controller_and_role | Namnge ansvarig och behörig reviewer/operator, mottagare/biträden om tillämpligt; roller inte antagna. |
| purpose_and_necessity | M vs C vs U: varför mindre ingripande alternativ inte täcker behovet; skilj trafikdiagnostik, coverage, senare kund. |
| identifiability_and_join_risk | Möjlig raw HTML, indirekta ID, fria rubriker, känsliga/sällsynta platser och små aggregate; ingen kombination med andra källor. Motivera risknivå och återstående osäkerhet, inte en automatisk anonymitetsgräns. |
| source_rights_and_method | Avgränsad metodfråga, aktuell tillämpning av källvillkor, exakt form/scope, separat source- och release-dimension. |
| lawful_basis_or_documented_non_personal_scope | Bedöm faktisk mottagning och derivat per operation; ingen vald grund eller bevisad anonymitet. |
| article_9_10_screen | Screening av risk kring möjliga rubriker/fält, ingen antagen förekomst eller frånvaro; ingen detail/bilaga. |
| retention_and_review_date | P0.3 verklig minimering, separat motiverad receipt-tid/review och rättelse/backup/restore; ingen data flyttas/raderas. |
| access_security_and_recipients | Behörig isolerad miljö, faktisk egress/lease/stop/readback, minimerad diagnos och receipt-åtkomst; ingen rå Git/Actions/artifact/cache eller AI-inbox. |
| transparency_and_rights_workflow | Dokumentera ansvar och hantering av registrerades rättigheter där tillämpligt, inklusive rättelse av härledningar. |
| impact_assessment_screen | Dokumenterad bedömning av behov av konsekvensbedömning och lämplig granskare, ingen slutsats i detta paket. |
| independent_approval_and_revision | Oberoende teknisk och behandlingsgranskning, exakt nytt scopegrant, färsk preflight och separat trigger-/pausebeslut. |

P0.3 föreslagen M-disposition: endast minimerad intern aggregatdiagnostik om godkänd, inte beständig rå HTML/rubrik/ID, privata sökresultat, sessionscookiedump, hela felmeddelanden eller bilder/skärmdumpar; inga råloggar/exports/cache/backup eller Git-artefakter. Verifiera kontroll före anrop och byte-/requestgräns, cleanup/correction/restore i isolerat prov. Bevis att ett system rensar sin avsedda cache är inte bevis att andra kopior saknas. Ingen retentionstid vald för något faktiskt kvitto eller derivat; även små aggregat prövas. Källfrånvaro eller ofullständig observation är inte en rättelse/gallringsbegäran, inga historiska larm från första baseline.

## 4. Utkast till en enda avgränsad metodfråga – **INTE SKICKAD**

Förslaget använder befintlig mejltråd, inte ny API-/exportfråga. Inga privata namn, adresser, meddelande-ID eller citat från originalmejl i repo. Skicka endast efter uttryckligt nytt ägarbeslut för denna text/omfattning. Länsstyrelsen ombeds förtydliga metod/belastning, inte bedöma vår rättsliga grund eller ge generell licens. Utkastet är medvetet kort.

> Tack för ert tidigare klargörande om webbdiariet och automatiserad webbavläsning. Vi vill avgränsa ett första tekniskt metodprov till Norrbottens län, en sökfras (naturvårdsbränning) och en avslutad kalendermånad i ordinarie publika sökform. Förslaget är en enda manuellt initierad session, högst 12 HTTP-anrop inklusive sidbyten/resurser, högst 1 MiB totalt räknad trafik i båda riktningar, separat högst 1 MiB avkodat svar och längst två minuter, inga automatiska omförsök, omdirigeringar eller öppning av ärendedetaljer/bilagor. Vi avbryter vid spärr, fel eller gräns. Först måste vi ha bedömt vår egen behandling av uppgifter och kunna verifiera begränsningarna.
>
> Bedömer ni att denna avgränsade metod ligger inom ert tidigare besked, eller rekommenderar ni annan lägre belastning/metod? Om ett sådant prov senare skulle vara välfungerande, vad bedömer ni om högst en motsvarande avgränsad session per vecka? Vi undrar även om datumfiltret avser registrering eller uppdatering, om datumgränserna är inkluderande och om resultatets sidindelning kan förändras under samma sökning.
>
> Vi planerar ingen obevakad drift eller kundpublicering utifrån detta prov.

Detta är diskussionsram, inte löfte om faktisk möjlig browsercap; om myndigheten föreslår lägre eller andra villkor, bedöm och dokumentera dem innan någon körning. Vid uteblivet svar: INSUFFICIENT_EVIDENCE för osäker fråga, inte automatiskt förbjudet eller tillåtet; kvalificerad bedömning av befintligt stöd, undvik upprepade kontakter/fallback. Inget mejl skapat/skickat, ingen ny mailbox-read; tidigare sanerade repo-evidens räcker för detta utkast.

## 5. Beslutsordning och konkreta val för ägaren

- **A – godkänn endast en metodfråga:** exakt ovanstående innehåll i befintliga tråden, ingen datakörning eller drift. Rekommenderat eftersom exakt frekvens/filtersemantik fortfarande är väsentliga oklarheter. Separat avstämning före avsändning, ingen automatisk uppföljning. Ett svar dokumenteras i sanerad form och bedöms kvalitativt; inte i sig klartecken för faktiska personuppgifter.
- **B – avvakta kontakt:** fortsätt D2.2f.7 offline host/preview-plan samt P0.2b/P0.3 och gemensam teknisk kvalificering. Ingen realdata förrän separat evidens och beslut. Detta alternativ är inte ett avslag på framtida användning.
- **Varken A eller B är ännu valt i detta paket.** En senare uttrycklig grant för ett enda, exakt realt M-prov kräver att rättighets-/minimeringsbeslutet, godkänd faktisk miljö, korrekt verifierad hardcap/egress/lease/cancellation/receipt och owner read-only main/settings + derived route + färsk preflight/aktiveringsbeslut är klara. Gamla workflows förblir HOLD för förändring, ingen global paus styrkt. Ingen ändring av tidigare gate.
- **Nästa utvecklingsordning:** D2.2e.5c dokumentärt klart. P0.2b/P0.3 gemensam bedömningsjournal/livscykel, D2.2f.7 offline integrationsplan för verklig intern preview kan fortgå parallellt medan kontakt-/metodval väntar. D2.2e.5d betecknar separat eventuell källmetodrespons/reviderat scope och faktisk runtime-relevans (inte körning). P1c/D2.5b1, G3/G4, privat AIV/custody och Life2Taiga fortsatt oberoende. Inga nya syntetiska tester bör ersätta de öppna faktiska bevisen.

## Dokumentkontroll

14/14 dokumentära struktur-/paritetskontroller, 16/16 avsiktliga negativa mutationer avvisade (scope, månad, pin, kravlistan, falsk verifiering, cap, vald grund/retention, antagen auktoritet/ägargodkännande, raw reception review). Alla elva krav-ID:n exakt jämförda med befintlig P0.1 REQUIREMENTS, budget exakt D2.2e.5a, tolv evidensblobbar återlästa med identisk SHA och text på färsk main `5f4eca6f52d5e36297f9308dc1aba5a8d541b6c0` efter #2620 (oberoende Mistral/infrastrukturdokument och additiv handover). Tre centrala main-dokument återlästa. Inga nya runtime-testfall eller tidigare regressioner omkörda; detta är en engångsstrukturkontroll, inte en operationell policyvalidator eller faktisk myndighets-/rättighetsverifikation. Full tidigare central överlämning bevaras, source/data overview oförändrade.
