# PM-036 – autentiserad inlämningskanal: isolerad evidensbindning

Work-ID `PM-036-PCP-DIRECT-RETURN-021` · 2026-12-25 · **HOLD för verklig PCP/submit/drift**. Underlag: [readiness #011](PCP_SUBMIT_ROUTE_READINESS_20261224.md), [disposition §14 (#020)](PCP_SUBMIT_REVIEW_DISPOSITION_20261224.md), [submit-only-kontraktet och rehearsal #007–010](DIRECT_SUBMISSION.md). #2279 verifierat merged `532e935ee9f4adb1f0dbff5a64c89537d0997f7e`, PR UI 51808167738 och main UI 51809818216 success. 19/23 dokumentära scope-fält från historisk replay kvar; inga nya owner-scope- eller providerobservationer. De fyra okända fälten (Default Workspace-mode, modellval, alternativa routes, event/deploymentkopplingar) kvarstår. Ingen slutsats om aktuell Mistral-session eller effektiv denial.

## 1. Minimal avgränsning

Väg A (ägarmedierad manuell retur) förblir tillgänglig. Väg B (separat submit-only transport/policy-broker) kvalificeras stegvis, inte aktiverad. Väg C (generell native GitHub-skrivbehörighet hos Mistral) föreslås inte. Den nya rena modulen `scripts/project_manager_ai_message_submit_auth_boundary.py` är en **inert, sluten offline-evidensjoin** ovanför befintlig mock-grant och exakt mock-payload, inte tokenvalidator, ny authserver, provideradapter, production API, distribuerad journal eller ingress/egress-spärr. Inga verkliga credentials, signeringsnycklar, nätverksanrop, dispatchers, filer eller externa resurser i modulen. Befintliga fixtures och deras schema lämnas oförändrade. Inget output används som exekveringsgrind för annan kod.

## 2. Föreslagen gräns mellan aktörer

| Informationskälla | Verkligt framtida krav (ej påvisat) | Offline nu |
| --- | --- | --- |
| Klientsession | Serverbetrodd validering av issuer/audience/subject/session, roll, kontinuitet, expiry/revocation | Separat pinnat mock actor-receipt |
| Ägarapproval | Oberoende verifierad ägarprincipal + explicit acceptans av exakt immutable grant/payload och klientsession | Separat mock owner-receipt, annan issuer och subject, exakt actor-receipt-hash |
| Modell-/workspaceattest | Betrodd provider/session-bindning, inte ett självrapporterat modellnamn eller användarlogin | Separat mock model-receipt, annan issuer, exact workspace, actor-receipt-hash |
| Grant/request | Kortlivat, serverhärlett, unikt ID; binder revisioner, scope, path/ref, payload/blob/size, reads/writes och kostnad | Återanvänder exakta `GRANT`, `GRANT_HASH`, request schema och `RAW` från #008 |
| Externt witness/stop | Separat trust, durable unique reservation och intent/attempt före varje outbound dispatch; oberoende stop/revoke, clock och verifierad readback | Injected pins/epoch/virtual clock/stop; ingen durable konsumtion eller signerare här |

Granskning av ett autentiserat klientkonto bevisar inte modellens upphov. Ett deklarerat modellnamn väljer aldrig policy, issuer, route eller scope. Modellattest saknas: output model_evidence unknown och HOLD. Motsägande deklaration: conflict och HOLD. Fullständiga mock-kvitton: synthetic_binding_match=true och fortfarande HOLD. Detta fält får aldrig användas som actual authentication, provenance eller execution authority. Separat owner-mediated väg är inte samma sak som direkt verifierad model-submit.

## 3. Exakt offline-kontrakt och avvisning

Request får endast innehålla grant_id, request_id och exakt draft. Receipt-formatet är kanonisk strikt JSON, max 4096 bytes per kvitto; separat caller-supplied SHA-256-pin jämförs före schema/semantik, dublettnycklar, nonfinite constants, felaktig kodning, schemaavvikelse och fel scope avvisas. Tre mock-receipts för samma grant-hash, actor/session, request och payload SHA-256 samt rätt skilda issuer/subject och gemensam audience. Owner/model-receipts är dessutom exakt bundna till actor-receiptens SHA-256. Varje kvitto har samma injected epoch, issued/expires inom det befintliga mock-grantets tidsram och max 60 virtuella sekunder (förslag för fixture, inte live-TTL). Heltal strikt, bool ej heltal. Stop/revoke eller fel/tidsgräns ger HOLD; återställning eller återuppspelning skapar ingen authority. Grantets exakta bytes härrör från den tidigare closed fixture; detta är en **fast syntetisk tuple**, inte en generell requestserver eller schema för användardata.

Inputpins är **inte autentiserade**; caller som kontrollerar alla underlag kan tillverka dem. SHA-256 är bindning, inte bevis på signerare eller oberoende trust. Varken verklig klocka, signerad attest, identitetskälla, sessionreplay, distribuerad konsistens, oberoende revocation, provider-/app-routeseparation, rättigheter, servergräns, hard cap eller no-merge-policy verifieras av denna funktion. Upprepade identiska anrop kan ge samma syntetiska binding match; ingen unik konsumtion, ingen retry-grant. `status=HOLD`, alla authorityflaggor false och actual_github_calls=0 oavsett resultat. Verklig modellversion och workspace ej bevisade.

## 4. Test och verifiering

18 riktade AB01–AB18 unittest-metoder (inkl. no-socket/subprocess positiva fallet, saknad/partiell modellattest, deklarationskonflikt, pin/issuer/audience/kind/role/subject/grant/session/payload, receipt join, workspace, expiry/future/epoch/stop/revoke, schema/bytes/dubbletter, cross-channel, replay). Flera subfall med **omräknad hypotetisk pin** verifierar att semantik och kanalbindning inte bara är hashmatch. Den positiva matchen är alltid inert. Ny testfil `tests/test_project_manager_ai_message_submit_auth_boundary.py`.

Verifiering mot main `532e935ee9f4adb1f0dbff5a64c89537d0997f7e`: 37/37 befintliga lokala kod-/test-/fixture-/preflightblobbar exakt matchade. 18/18 riktade nya testmetoder PASS; `PYTHONPATH=scripts:tests python -m unittest discover -s tests -p 'test_project_manager_ai_message*.py' -q`: 332/332 PASS (11.844 s; 314 tidigare + 18 nya), `python -m compileall -q scripts tests`: PASS. Ingen författar-självattest av verklig säkerhet. Inkorg: avgränsad titelsökning gav inga öppna [AI-REVIEW]-issues, incoming på Skog-main samma README och tidigare rapport; ingen ny rapport behandlad.

## 5. Fortsatt ordning och oöppnade grindar

1. Nästa offlinekontrakt: återanvänd #014:s durable six-read cap-princip och #009/#010:s separata intent/attempt/witness för en **pre-dispatch** gräns. Föreslå fast ordinal per tillåtet read/write-step och exakt receipt-binding till grant/epoch; konsumera före utgående försök, aldrig refund (inkl parserfel, timeout, lost-response), ingen retry. Påvisa att auth-boundary-output inte ensamt kan dispatcha. Befintligt max 4 mutating G1–G4 och 10 reads är fixture-tak, inte beviljad live-budget; det tidigare sexläsningsprovet är ett annat scope. Ingen livekörning.
2. Separat oberoende granskning av faktisk auth- och witnessdesign, rollback/revoke/race/egress, kontraktets negative cases och minsta permissions. Välj host, issuer, signerare, retention, fysisk trustdomän och budget först genom ägarbeslut; ingen credentialanskaffning här. Modellattest kan förbli unknown, då HOLD för direkt modell-submit.
3. Separat beslut om legal/privacy/rights, faktisk settingskontroll, Mistral scope, GitHub app/installation/rulesets och oberoende provider-observation. Samtliga RG01–12 HOLD. Manuell inlämning kvar.
4. Endast efter verifierade operativa grindar och uttryckligt nytt pilotmandat: avgränsad engångspilot utan generell native GitHub-skrivåtkomst, automatic retry/cleanup/merge eller acceptans.

Publiceringspreflight 2026-12-25T15:53:42Z: oförändrad main; 24 observerade öppna PR, direkt state/head/updated_at/fillista, nio äldre handover-only overlap; ny #2280 överlappar AI_HANDOVER.md. HOLD exit 3, separat kandidatgren, ny preflight efter #2280 terminal; inga konkurrerande PR eller auto-merge.
