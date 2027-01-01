# PM-035 – Mistral före B16: avgränsade konsultgranskningar

Status: PROPOSED / NOT_RUN / actual-host och release HOLD. Bas `53a157c6d1a26790d34b8c7b0a53085bc042fb5c`. [#2836](https://github.com/dahlinrobert-lgtm/Skog/pull/2836) verifierad mergad, customer UI tests och source probe success, fyra ändrade blobbar matchar PR-head på main. Ägaren efterfrågar när och hur Mistral ska nyttjas före B16. Ingen ändring av befintlig metod, symboler, tillstånd eller releasegrind.

## 1. Två granskningspunkter

| Punkt | När | Nytta |
|---|---|---|
| B15c.3a-M / PM035-METHOD-REVIEW-003 | Nu, parallellt med host-frågan, före ägarbeslut om B15c.3b | Adversarial metodgranskning av pilot, ordning, ledtrådar, felklassning och trösklar. Ingen upprepning av de två bildgranskningarna. |
| B15c.4-M / PM035-CONTEXT-REVIEW-004 | Efter B15c.2:s faktiska verifierade rendering och före B15d | Visuell andra åsikt om faktisk mobil/desktop-presentation, kategori/status, hand/yxa och liten storlek; använd endast exakta separat klarerade syntetiska utsnitt från kvalificerad miljö. |

### 003 – föreslaget exakt manualmandat (väntar på godkännande)

Mistral Flash 5 High, om exakt vald modell visas/tillgänglig; avvikelse eller okänd modell innan körning => fråga ägaren. Roll: tillfällig metodgranskare. Ett svar märkt UTKAST, högst 450 ord, 10 minuter från submission och 0 SEK tillkommande kostnad inklusive eventuell ytterligare granskning; ingen retry eller förlängning. Manuell enstaka textchatt genom ägaren, ingen API-aktivering, inget repo-/verktygs-/webbmandat och ingen annan AI-delegering. Tokenåtgång och backendversion kan vara okända i manualspåret; rapportera som okänd, ingen kvalificeringskredit. Villkor/data- och kostnadsklarering samt ägarens uttryckliga godkännande före överföring; stoppa om budgeten inte kan upprätthållas.

Exakt enda föreslagen indata utöver den avgränsade beställningstexten: [B15c.3a avsnitt 1–3, rader 5–29](https://github.com/dahlinrobert-lgtm/Skog/blob/53a157c6d1a26790d34b8c7b0a53085bc042fb5c/docs/PM035_B15C3_SYMBOL_RECOGNITION_20270101.md#L5-L29); UTF-8 excerpt, LF och avslutande LF, SHA-256 `50f813398320d6db2094657842de3f35d0fb7e80c151472500b69af654cd5cf3`. Ägaren kopierar endast utdragets text, inga länkar att följa, inga andra filer, inga bilder, inga verkliga studiedata eller personuppgifter. GitHub-publicering är inte automatiskt godkännande av extern behandling. Exakt prompt visas separat för ägarbeslut; ingen privat prompt eller svar publiceras.

Bedömningsområden: (1) balans/ordning och repetition; (2) ledande frågor och kategorikodning; (3) konsekvenser av föreslagna 13/16, 6/8 och kritisk-feltolkning/osäkerhet-grindar, inklusive litet urval; (4) saknade fall, särskilt hand/yxa, beslut/samråd och faktiska gränser; (5) avbrott, bias, dataminimering. Högst fem prioriterade observationer med konkret test- eller metodändring, positivt fungerande delmoment och ej verifierade punkter. Inga påståenden om att någon grafik har granskats eller att verkliga prov körts.

### 004 – nominering, inte färdigbeställt

Förutsätter B15c.2 actual-host och verifierade mobil/desktop-renderingar för exakt symbolrevision. Föreslå två nya syntetiska PNG-bilder (mobil + desktop, inklusive flöde, karta och legend; om det inte går att visa läsbart, revidera scope före ägarbeslut). Ingen geografisk verklighet, känslig information eller verkliga deltagare. Hashpinna exakt rendering, kontrollera lokalt visuellt, spara privat enligt befintlig process. Nytt mandat för exakt modell, bilder, mål, villkor, tid och budget först därefter; 0 kr och ett svar max 450 ord/10 minuter endast föreslagna gränser. Mistral bedömer visuella problem, inte browser- eller assistiv teknik-verifiering, juridik eller release. Ingen ny ikonproduktion. Om faktisk rendering inte är kvalificerad, 004 HOLD.

## 2. Oberoende disposition och betagrind

Ägaren returnerar Mistrals originalutkast privat. ChatGPT bedömer separat mot pinnad metod eller renderingsunderlag, markerar varje påstående verifierat/rapporterat/ej verifierat och varje förslag accepterat/avslaget/utanför scope/öppet. Ägaren beslutar vilka ändringar som ska genomföras. Endast separat godkänd sanerad status i GitHub; tidigare intake [#2825](https://github.com/dahlinrobert-lgtm/Skog/issues/2825) ändras inte. Ingen automatisk publicering, ny issue, integration, permissions, API, credential, kostnad eller promotion. PM-036 C2d/RG01–12 HOLD, C3/C4 NOT_RUN kvar; manuell konsultation ersätter inte kvalificering.

Ordning: 003 metodgranskning och disposition -> ägarbeslut om B15c.3b metod/samtycke -> kvalificera B15c.2 och verifiera faktisk rendering (kan förberedas parallellt) -> faktisk användarstudie enligt separat godkänt protokoll och separat tillgänglighet/font/rättighetsbedömning -> 004 om nytt renderingsunderlag finns -> B15d samlat ägarbeslut -> B16 endast separat godkänd betaintegrering. 004 kan förberedas parallellt med studien efter B15c.2. Ingen konsultbedömning kan ersätta de oberoende empiriska grindarna. Om konsultation uteblir, markera NOT_RUN och låt ägaren uttryckligen bedöma disposition, aldrig behandla som godkänd. Ingen ändring av actual-host HOLD eller tidigare releasebeslut.
