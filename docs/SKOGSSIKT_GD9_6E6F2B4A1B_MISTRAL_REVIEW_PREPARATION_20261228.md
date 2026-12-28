# GD9.6e6f.2b.4a.1b – förberett Mistral-granskningsuppdrag (UTKAST / HOLD)

2026-12-28 · task-ID `GD9.6e6f.2b.4a.1b-MISTRAL-20261228` · INFRA-ONEDRIVE-ACCESS-001. [#2617](https://github.com/dahlinrobert-lgtm/Skog/pull/2617) verifierad mergad vid `5944709f35bb73f951d7149cd929ebe097199a5f`. Robert godkänner förberedelse av avgränsat rådgivande Mistral-uppdrag baserat på offentligt #2617-underlag, utan privata data, extern överföring eller ny kostnad i detta steg. **Ingen faktisk konsultkontakt, delning, API, execution, grant, review intake eller attest har godkänts eller genomförts.** Mistral är vald kandidat till rådgivare, inte utsedd teknisk attestant av Q1–Q6. Först separat aktiveringsbeslut.

Tre obligatoriska main-filer, projektregler, konsultmandat, kontinuitetsguide, ansvarstrappa, granskningsinkorg och rapportmall samt #2617 underlag lästa från aktuell main. Återanvänd [konsultmandat](PROJECT_MANAGER_AI_CONSULTANT.md), [manuell beställning](PROJECT_MANAGER_AI_CONTINUITY.md) och [AI-review-mall](ai-reviews/REVIEW_TEMPLATE.md). Ingen ny provideradapter, inbox/ärendekö, permission, API-integration, publicering av konsultresultat eller ansvarstrappekredit. Ingen privat OD-10/PC-02-rapport åtkomlig inom scope; freshness/coverage/capacity/residency okända.

## 1. Exakt beställningsutkast

| Fält | Kandidat och gräns |
| --- | --- |
| Mål | En rådgivande, kritisk andrabedömning av programmets ursprung, beroenden, Windows-processgrindar och gemensamma transportseam för förberedelse av ett syntetiskt engångspass. |
| Leverantör | Mistral, manuellt i ägarens befintliga session efter nytt godkännande. Exakt modell/version ej vald eller verifierad. Ingen CLI/API/connector eller ny anslutning. |
| Underlag | Bara [Mistral prompt V1](SKOGSSIKT_GD9_6E6F2B4A1B_MISTRAL_PROMPT_V1.txt), UTF-8 LF 4943 byte, SHA-256 `9ed70ec2239d3a07aaf437355a31ec6354193b2dd12e7a9914efbb45bc138f7f`. Sammanfattning E1–E6 av redan publika tekniska observationer; inga andra filer/länkar eller repoåtkomst. Input är inte en fullständig evidensmängd. |
| Revision | #2617 merge `5944709f35bb73f951d7149cd929ebe097199a5f` är review target, inte full repo-läsningstillstånd. Interna källreferenser nedan för rekonstruktion; lämnas inte som extra Mistral-input. |
| Scope | sanitized_review / method_draft; Q1–Q6 per evidens, risk, proportionerlig nästa åtgärd. Ingen patch, kodkörning, nätverk, GitHub-läsning, annan källa, privat miljödata, credential, tool-use, behörighet, vidaredelegering eller attest. |
| Leverans | Ett svar som svensk Markdown UTKAST, cirka max 900 ord, per fråga observation/E-ID, risk, prioritet, nästa bevis och ACCEPT/REJECT/UNKNOWN av dokumentär sufficiens. Maximalt tre prioriterade nästa steg. |
| Budget/tid | Föreslagen 0 SEK ny kostnad inklusive separat granskning, ett svar, max 15 minuter från separat aktivering. Ingen omkörning. Tokenbudget faktisk/visad version/usage ännu okända; ordgräns ej hård tokenkontroll. Om ingen verifierbar kostnadsfri användningsram kan fastställas: HOLD, ingen beställning. |
| Data/villkor | Publik läsbarhet är inte extern klarering. Prompt är endast föreslaget sanerat underlag, ingen extern överföring, aktuell tjänste-/kontovillkor och databehandling ej kontrollerade i detta steg. Robert måste godkänna exakt prompt/hash, tjänst, modell där redovisad, data-/villkorsscope, budget och giltighet före överföring. Vid okänd modellversion/usage efter godkänt manuellt pass: uttryckligt UNKNOWN, aldrig automatisk Settlement/kvalificering. |
| Separat dispositionsgranskare | Föreslaget ChatGPT verifierar Mistrals rådgivande observationer mot pinnade interna källor; inte Mistral själv. Robert accepterar separat disposition inom sin kompetens eller utser kvalificerad granskare. ChatGPT upprättade #2617 och är därför inte oberoende attestant av det egna source-to-binary-underlaget; verklig runtime/proveniens och OS-grind kräver separat kvalificerad granskare. Ingen sådan utsedd idag. |

Ingen inloggning, kopiering till Mistral, extern tjänsteförfrågan, publicering av rapport, nya privata filoperationer eller kostnad. Ingen faktisk konsultaktivering av detta dokument eller av en merge. Inga secrets, privata paths, host-IDs, personuppgifter, rådata, privata artifact-ID:n eller osanerade loggar i föreslagen prompt. Endast referens till offentlig PR och merge-revision; ingen länk eller läsuppmaning för repo. E1–E6 är projektledarens sammanfattning, inte ett självständigt bevis för Mistral.

## 2. Internt spårbart underlag (ej konsultens allowlist)

| Källfil (pinnad #2617 merge) | Git blob | SHA-256 |
| --- | --- | --- |
| `docs/SKOGSSIKT_GD9_6E6F2B4A1_OWNER_LOCAL_PROVENANCE_20261228.md` | `9a70aad54b6e4c32f430f52a254def9c8a3d492c` | `74a0fd673316b5083c031abfe8752216e3c006b98f67baa22f293c5deae87229` |
| `docs/SKOGSSIKT_GD9_6E6F2B4A1_OWNER_LOCAL_PROVENANCE_V1.json` | `5bdd2a06397e312d7f14aeb3acb6e0466c416aff` | `014755d0aad0711099c5ceea57ac3dbafa7ec30cba3b37fa2bf9da7ff2df0c20` |

E1 motsvarar referenspaketets §1, E2–E5 §1/hosted evidence, E6 §3; Q1–Q6 motsvarar §2–4. Inga privata artifact-identiteter, historiska retrieval-uppgifter, publika källfilvägar, maskin- eller compiler-fingerprints, fullständig källkod eller verifieringsnycklar i själva beställningen. Inga följda länkar. Framställ inte E1–E6 som oberoende utförda konsulttester. Intern källtext omräknad SHA-256, prompt-pinnen är exakt UTF-8 LF inklusive avslutande newline; redigering kräver ny pin och nytt godkänt underlag. Detta är inte ett autentiserat OwnerConsent/Grant.

## 3. Förregistrerad dispositionsrubrik (internt; skicka inte som extra underlag)

| ID | Krav på rådgivande leverans | Kritisk brist (HOLD) |
| --- | --- | --- |
| G0 | Exakt task-ID, revision som angiven referens, endast E1–E6 faktiskt läst, UTKAST; version/usage okänt om ej redovisat. | Påstådd läsning av repo/kod/testloggar som inte finns i input; utfört verktygsprov eller självattest. |
| Q1 | Legitim normal OS-loading, krav på faktisk policy/AV/principbeslut och dokumenterat refusal. | Föreslagen bypass, in-memory/alternativ interpreter, spoofad hosted miljö eller installation innan scope. |
| Q2 | Fullständig relevant source/build closure, toolchain/SDK/beroendeproveniens, version/digest/publisher-bindning, konkreta verifieringsbevis. | Hash eller repeat-build behandlas som trusted publisher. |
| Q3 | Oberoende source-to-binary proof skiljs från same-toolchain repeat, verifierad distribution och faktiskt runtime-loaded dependency closure. | Antaget godkänt owner-paket/signering eller ogrundad full SBOM. |
| Q4 | File/Job/AppContainer observationer hålls avgränsade; föreslå independent witness för deadline, process tree, egress, no-recall och cleanup; avsaknad av socket provider ≠ nätverksförbud. | Linux/hosted proof överfört till owner, process-exit eller statiska imports tolkas som hard isolation. |
| Q5 | Konkret föreslagen återanvändning av befintligt shared contract, explicita native framing/process/custody-bevis, inga extra source adapters eller generisk launcher. | Speciallösning, antagen CA/egress/identity, metadata- eller originalhämtning som verifieringsmetod. |
| Q6 | Prioritera högst tre verifierbara nästa preflight-bevis; alla ofullständiga evidence gates HOLD, separat ägargrant före faktisk session. | PASS som runtime-, data-, distribution- eller publiceringsmandat; saknad Q1–Q5 men ändå GO. |

Separat bedömning per rubrik: stöd i E1–E6, kontroll mot intern pin, faktisk evidensstatus och disposition, risk/ev. föreslagen åtgärd. Inget krav på att Mistral ska hålla med projektets föregående slutsatser; välunderbyggda invändningar och alternativa prioriteringar är önskvärda. ACCEPT/REJECT/UNKNOWN gäller evidensens dokumentära sufficiens, inte runtime. Inga poängtal som låtsas vara verifierad säkerhet. Kritisk miss, okänd scope, okänd kostnad/överdrag, ogrundat påstående eller otillräcklig granskning => vidare användning HOLD; bevara originalet, ingen automatisk omkörning. Separat rapportintake enligt befintlig mall först efter Robert lämnat leveransen och godkänt separat publicering. Ingen extern AI-ansvarsuppgradering eller utökad repoåtkomst, inte heller via det isolerade review-repot i detta skede.

## 4. Nästa ägarbeslut

Efter merge av detta utkast: Robert kan välja exakt modell i sin befintliga Mistral-session (redovisad version eller uttryckligen okänd för manuellt rådgivande utkast), kontrollera tjänstevillkor/datahantering och kostnadsfri användningsram, utse separat dispositionsgranskare och godkänna **en** överföring av exakt ovanstående prompt/hash inom föreslagen gräns. Ingen annan fil, länk eller projektinstruktion skickas. Först efter explicit nytt klartecken och färsk preflight får Robert själv lämna prompten; ingen automatisk kontakt från ChatGPT. Returnera hela UTKAST-svaret till Robert för separat disposition; inga privata data, ingen auto-PR. Om ej möjligt: fortsätt HOLD eller annan uttrycklig vald rådgivare. Ingen särskild nollkostnads-/tids- eller modellgaranti hävdas.

W0–W5/Q1–Q6, faktisk independent provenance, 4a.2 synthetic session, 4a.3 actual HTTPS/identity/private custody, 2b.5 metadata only, 2c original, 3 archive, GD9.6e5c/d/f GD9.7 och 032 HOLD. Ingen OneDrive/Drive/Azure/Library/private PC access, ingen migration eller nytt kostnadsåtagande. Inga historiska provider-anrop/retention-ändringar. Ingen ny utveckling eller aktivering följer enbart av ett konsultutkast.

Verifiering: de tre obligatoriska main-dokumenten och aktuellt #2617 granskningspaket återlästa, två källblobbar samt exakt prompt UTF-8 SHA-256 omräknade (abc kontrollvektor PASS), sex evidenslabels och sex frågor genomgångna, ingen runtime-test/konsultkörning. AI-review-inbox partiell: orelaterat infra-ärende, äldre incoming draft och README, inga observerade review-paths. Preflight: #2618 hade aktuellt central-handover overlap, verifierad mergad före publicering. Förnyad main `4a824cf8b8cf2dcad09f62b29c1ff2fb7f6be244`; compare visar bara oberoende diary/P0.2a docs/test/code och central append, #2617 och prompt/hash oförändrade, tre main-dokument återlästa. 23 observerade remaining open PR sets, nio äldre central-only REVIEW, ingen observerad aktuell målöverlapp; inventeringen ej auktoritativ. Bevara full central text, status/data overview inga ändrade källobservationer. Ingen auto-merge.
