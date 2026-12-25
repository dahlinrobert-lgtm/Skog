# PM-036 – Mistral API-route och förmedlare: C0
2026-12-26 (Europe/Stockholm). Status: dokumenterad designkandidat, HOLD för livekontakt.

## 1. Bas och observerat stöd
Main `ad2cddec6b194cc081dba1e3b2e1f092f4e55b8e`, #2354 verifierat merged. [Manuellt prov 002](PM036_MISTRAL_MANUAL_PILOT_002.md) gav 12/12 rådgivande kriterier efter explicit JSON-extraktion; fulltext HOLD, ingen API- eller kostnadsattest. [Delegeringsplan](PM036_MISTRAL_DELEGATION_PLAN.md) §9 och [readiness](../.github/ci/pm036-mistral-oidc/READINESS_20261225.md) är styrande; RG01–12 kvar HOLD.

Publika officiella dokument lästa via webbsökning, inte autentiserad Mistral-kontakt. Ingen Mistral-inferens, modellcensus eller ny credential har körts.

| Observerad dokumentation | Konsekvens |
| --- | --- |
| [Native chat completions](https://docs.mistral.ai/inference/conversations/chat-completion), [API-schema](https://docs.mistral.ai/api/endpoint/chat) | POST https://api.mistral.ai/v1/chat/completions. Välj native schema; OpenAI-kompatibel alternativ route i preview väljs inte. |
| [Modell-listning](https://docs.mistral.ai/fr/api/endpoint/models) | GET https://api.mistral.ai/v1/models med autentisering; kan styrka vilka modell-ID:n som är synliga för den faktiska principalen. Bevisar inte inferensrätt, exakt backend, pris eller villkor. |
| [Release 17 december](https://docs.mistral.ai/resources/release-notes/2026-12-17-mistral-5-nano-and-flash-public-preview), [modellkatalog](https://docs.mistral.ai/models) | Två dokumenterade public-preview-kandidater, se nedan. Ingen koppling från UI-etikett till exakt runtime-ID antas. |
| [Reasoning](https://docs.mistral.ai/inference/conversations/reasoning) | Reasoning kan ge separata svarschunks och extra tokens. Inget automatiskt höjt reasoning-läge eller sparade tankespår; förregistrera exakt stöd, cap och rubric. |
| [Pristabell](https://docs.mistral.ai/inference/pricing?currency=usd) | Publicerade standardpriser i USD; cache/region/plan kan ändra pris. Faktisk kontospecifik ram, valuta, villkor, skatter, reviewer och hosting ej styrkta. |
| [Service accounts](https://docs.mistral.ai/admin/identity-access/service-accounts), [WIF](https://docs.mistral.ai/admin/identity-access/workload-identity) | Workspaceprincipal, issuerregistrering, engångsaudience och signerad proof vid enrollment; separat runtime-audience api-gateway dokumenterad för Kubernetes. Inte bevis på att GitHub-hosted klient eller generisk bearer-route accepteras. |
| [API keys](https://docs.mistral.ai/admin/identity-access/api-keys), [Admin API](https://docs.mistral.ai/admin/admin-api) | Nyckelalternativ dokumenterat; inte godkänt som fallback. Admin API Enterprise-only, ej grund för vanlig inferens eller kostnadsstyrning. |
| [OpenAI custom MCP server](https://developers.openai.com/api/docs/guides/custom-mcp-server), [anslutningsprov](https://developers.openai.com/plugins/deploy/connect-chatgpt) | Möjlig ChatGPT-facing plugin via HTTPS eller stödd säker tunnel, kontopolicy gäller. Inget bevis på detta kontos stöd eller installation. |

Aktuell ChatGPT-session: GitHub-integration fungerar. Ingen exponerad Mistral-inferensfunktion identifierad; begränsad katalogssökning efter Mistral AI fann ingen relevant direktplugin (inte en komplett kataloginventering). Mistrals GitHub connector är motsatt riktning, inte en ChatGPT→Mistral route. Ingen ny plugin, tunnel, service eller broker har skapats.

## 2. Föreslagen modellpolicy (inte godkänd)
| Uppgift | Kandidat-ID enligt release, ej runtimeverifierat | Offentligt standardpris USD / 1M input respektive output |
| --- | --- | --- |
| Avgränsad syntetisk andra bedömning, kod-/testgranskning | Mistral 5 Flash: mistral-5-0-flash (även alias mistral-5-flash) | 0.21 / 0.60 |
| Senare enkel klassning, extraktion eller formatkontroll | Mistral 5 Nano: mistral-5-0-nano (även alias mistral-5-nano) | 0.105 / 0.30 |

Versionerade beteckningar är kandidater, inte bevis på oföränderlig backend. Flash först för separat kvalificering, Nano senare endast med separat rubric och beslut. UI-namnet Mistral 5 Flash High Preview kan inte likställas med dessa ID:n. Ingen automatisk fallback, aliasväxling, modelljämförelse eller routing till tredjepartsmodeller. Båda i public preview, ändringar kräver omprövning. Dokumenterat pris är inte faktisk kostnad eller hård budget: tidigare ägarrapporterad pay-as-you-go av och 1 EUR/mån får inte behandlas som verifierad spärr. Ingen ny kostnad godkänd här.

## 3. Två separata gränser
Målflöde: Robert → ChatGPT (planera, välja låg risk) → avgränsad broker → Mistral API (rådgivande utkast) → broker (sanerat receipt) → ChatGPT (oberoende bedömning, eget arbete, tydlig attribution) → Robert (beslut). Ingen operativ authority hos modellen. Om broker är HOLD/otillgänglig fortsätter ChatGPT oberoende; ingen tyst ersättning/retry.

| Route | Ställning |
| --- | --- |
| Befintlig manuell ägarrelä | Verifierad innehållspilot; fallback med separat ägarbeslut, inte API eller automatisering. |
| Isolerat identity-only GitHub-repo + pinnad skyddad runner/workflow | Tidigare föredragen kandidat för separat WIF/enrollment- och provider-facing engångskvalificering. Repo, visibility, immutable owner/repo/ref/workflow/event/subject, host/egress, providerstöd, confidential proof handoff och budget saknar verifierad/ägarbeslutad konfiguration. Ej skapad. Inte i sig ett ChatGPT-verktyg eller in-turn parallellitet. |
| Ägarstyrd separat lokal runner | Alternativ om skyddad host, credential custody, egress, revocation och kostnadsram kan kvalificeras. Ingen åtkomst till privat dator förutsätts; ej valt eller godkänt. |
| Autentiserad separat MCP-broker | Föreslagen långsiktig ChatGPT-facing söm; endast efter konto-/policy-/hostingbeslut, strikt schema, auth och tool selection-test. Kan hålla avgränsad arbetsstatus och kvitto, inte auktoritativ parallell ledger; faktisk samtidighet, tillgänglighet inom samma tur och kostnad ännu ej verifierade. |

Håll provider-facing host separerad från ChatGPT-facing auth. Ingen credential i prompt, UI, repo, logg, artifact eller svar. Ingen befintlig Skog-subjectändring, Azure-identitetsändring, review-repo Actions, organisationsvid trust eller nya connector-scopes. WIF är föredraget för framtida maskinidentitet om exakt binder och confidential enrollment kan verifieras; credential kan återkallas enligt provider men faktisk revocation/timing okänd. Ingen API-key fallback utan separat nytt beslut. Fast HTTPS origin/path, TLS-verifiering, ingen omdirigering, inga dynamiska URL:er, inga verktyg/connectorer; kvalificera region/egress/villkor före kontakt. ChatGPT ensam AI med Google Drive/OneDrive-roll; Mistral workspace övriga 15 connectors blocked, GitHub tre read-only tools enligt ägarbekräftad #2335/#2336. Ingen ändring av någon behörighet.

## 4. Nästa tekniska etapp C1 – offline provider-facing adapter
Implementera utan nätverksberoende en injicerad mocktransport (ingen default eller verklig HTTP-klient, inget credentialfält) som endast förbereder och granskar en strikt tillåten request/response-envelope. Separat metadata-GET-requestform och en hypotetisk native completion med pinnat syntetiskt innehåll, exakt modell-ID, n=1, non-stream, max tokens, tids-/bytesgräns, verktyg av, inga redirects/retries. Exakt JSON/Payload-hash och bind till befintligt work/order/attempt/witness; okända ID:n, dubbla nycklar, wrong origin/path/model/status, verktygsanrop, extra data, timeout, okänd/överskriden usage, omatchad receipt eller budget ger HOLD. Separera application JSON-rubric från provider-envelope; ignorera/lagra aldrig reasoning traces. Inga modellinstruktioner exekveras. Använd befintliga PCP/konsult/receipt-kontrakt; ingen konkurrerande authority/ledger. Testa simulerade positiva och negativa svar; alla faktiska provider/authority/dispatch flags false. Verifiera model-ID som uppgiven providerdata, inte oberoende backendattest.

Budgetdesign: pinnad aktuell priskälla, exakt valuta och separat input-/output-/review-/hostgräns, konservativ kostnadsberäkning inklusive overhead/region och okänd förbrukning ger HOLD. Estimat är inte verklig hård spärr. Durable pre-dispatch intent/attempt och separat witness, revocation, timeout och globalt engångsmandat krävs före livekontakt. Rapportera faktisk modell/ID, latency, usage/kostnad med källa, rubric och bidrag eller unknown.

## 5. Först därefter: två åtskilda ägargrindar
A. Eventuell metadata-only census: en GET /v1/models, endast efter separat owner-approved exakt host/principal/credential/region/egress/terms/budget och kvalificerad durable attempt/witness, max ett anrop, föreslagna 30 s, 256 KiB svar, inga redirects, ingen retry. Ingen prompt, inga completions eller model tools, inget rått katalog-/credentialmaterial i GitHub; endast matchning på två kandidater och relevanta sanerade capabilities. Okänt pris eller scope => HOLD. Ingen auktorisation ges här; om WIF ej kvalificerad, stoppa.
B. Efter granskad metadata: separat förregistrerad pilot med en native completion, nytt work-ID och separat exakt syntetisk prompt/fixture, modell/version och reasoning/usage/actual-cost villkor, tids-/budgetgräns inklusive reviewer, inga verktyg eller retry. Ingen automatisk upptrappning eller verklig data. Mottagen avvikelse eller uteblivet svar är terminal HOLD. ChatGPT granskar oberoende och anger om Mistral faktiskt användes; endast en separat senare ägargrind får medge integration.

## 6. Verifiering
Dokumentationsetapp; ingen ny kod, workflow, runtime, API-kallelse, credentials, dataöverföring, kostnad eller ändrade permissions. Publika källor observerade, kontospecifik tillgänglighet och faktisk transport ej verifierade. Aktuell main/status/rules/PCP/plan granskade; 23 observerade öppna PR med direkt metadata/fillistor, nio äldre handover-only overlap, inga observerade aktuella överlapp, completeness unknown: REVIEW exit 2. AI-REVIEW öppna intake-issues sökning noll, sex synliga review-repo PR; incoming ej enumererat, partiell inkorg. Append-only, ingen auto-merge. RG01–12 HOLD.


## 7. Etapp C1 – inert native envelope-rehearsal (2026-12-26)

#2355 verifierat merged f099ecde2f9f83c4419b6be1af7bcd65566bdfcc; #2356 mergades till a446972bf12567671882c227ee65fd001bfd23eb (två disjunkta regional-metadata/workflow paths). 41/41 hämtade dokument-/kod-/test-/fixtureblobbar oförändrade mot ny main.

Ny `api_route_rehearsal.py` och `test_api_route_rehearsal.py` under `.github/ci/pm036-mistral-oidc/` (utanför workflows). Ingen nätverksklient eller callable transport; en explicit fryst MockExchange tillförs som **data**, aldrig en funktion att anropa. Positivt resultat är ett utkast/no authority.

| Gräns | Testkontrakt |
| --- | --- |
| Metadata | GET exakt origin/path, tom body och separat pinnad syntetisk census-scope. 30 s/256 KiB. Sluten reducerad katalog med Flash/Nano ID och chat capability; okänd/duplicerad/alias-ID eller saknad Flash HOLD. Ingen verklig inferens eller entitlement. En faktisk full providerkatalog behöver separat kvalificerad parser/projektion. |
| Completion | POST exakt native origin/path, oföränderlig liten syntetisk prompt, pinnad mock order med mock-mistral-general → dokumenterat Flash-ID som planeringskandidat (ingen runtimeattest), n=1, non-stream, max_tokens=24, tool_choice=none. Ingen dynamisk URL, credential eller connector. 30 s/8 KiB. Inga omdirigeringar/omförsök. |
| Korrelationsgrind | Räkna om befintlig selector/order och work/message/attempt ordinal=1; bind kanonisk request/payload-hash och separat förväntad fixture witness (mock_spent, exakt attempt/request/message, samma fixturesekund) med separat caller-pin. Matcha transportens echo, status, tid, route och lokal history. Ingen verklig reservation eller faktisk tids-/TLS-attest. |
| JSON | Strict UTF-8 bytes, duplicate keys, nonfinite/floats, depth >16, fel schema/typ, uppgiven model/id/created, val/finish och verktyg/structured reasoning-chunks stoppas; svarsinnehåll returneras inte, endast hash, application-rubric separat. Inga instruktioner körs. |
| Resurs | Syntetisk input 48, output 24, 72 totalt; fast fiktiv EUR-tariff pin 1/2 mikrouniter per token, 4 för host. Rundning uppåt integer per del, max 96 modellmikrouniter; review- och hostcap måste också rymmas i befintlig totalcap. Inte offentlig prislista, verklig tokenizer/usage/FX/budgetspärr eller förbrukningsbevis. Faktisk pris-/region-/terms-pin krävs senare. Okänd usage HOLD; korrelerad känd syntetisk usage bevaras vid budget/choice/content-HOLD; felbindad eller försenad transport attribueras inte. Metadata saknar inferensusage (unknown, inte 0). |
| Receipt | Översätt endast verifierad fixture-envelope till befintlig receipt.observe med mock-modell, work/message/input/revision/attempt och output-hash; AWAIT_REVIEW, aldrig review/promotion. Metadata FIXTURE_CENSUS_DRAFT eller HOLD. Samtliga actual provider/model/usage/cost/authority/dispatch/retry/integration-flaggor false. |

Request anger native form utifrån C0, inte ett verifierat komplett API-schema eller bevis på att provider accepterar parametrarna. Ingen faktisk HTTP, token, bodyförsändelse, autentisering, hård timeout/egress, tokenizer, separat persistent witness, verklig reviewer eller kostnad. Injected pins och klocka är inte autentiserade; identisk omspelning kan ge samma draft, inget globalt konsumtionsskydd. Ingen konkurrerande ledger. Rå innehålls-/reasoningbytes sparas inte i resultat eller logg; felaktiga content chunks avvisas helt. Dokumentationsgrind RG01–12 HOLD.

24 nya + 150 befintliga = 174/174 lokala unittest-metoder PASS (Python 3.12.16; 2.632 s); separat delegation-regression 82/82 PASS och riktad py_compile PASS. Inledande djup-JSON-test avvek; explicit nesting cap 16 infördes, samtliga därefter PASS. Ingen hosted CI-verifiering påstås.

Nästa C2: kvalificera separat **pre-dispatch custody och trust/host** genom befintliga PCP/konsult/authority-kontrakt (inte enrollment-witness återanvänd som verkligt inference-mandat). Exakt operation/census vs completion, request digest, ordinal/intent, oberoende witness före transport, rollback/race/stop/revoke/unknown outcome, fail-closed no retry; undersök isolerat identity-only repo/ägarlokal host och confidential WIF proof handoff utan att ändra huvudrepo/issuer/credential. Separat ägarbeslut för host/region/principal/budget/villkor först efter kvalificering; C3 metadata-GET och C4 completion är fortfarande HOLD. Inga nya connector/storage permissions, ingen datadelning eller kostnad.

Preflight REVIEW exit 2: 23 observerade öppna PR med direkt state/head/updated_at/fillistor, nio äldre handover-only overlap, inga observerade aktuella överlapp; auktoritativ census okänd. AI-REVIEW öppna intake-issues noll, sex synliga review-repo PR, incoming ej enumererat, partiell inkorg. Append-only, ingen auto-merge.
