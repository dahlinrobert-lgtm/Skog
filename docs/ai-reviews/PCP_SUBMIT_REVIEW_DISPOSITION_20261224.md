# PM-036 – teknisk disposition efter rådgivande read-only-granskning

Arbets-ID `PM-036-PCP-DIRECT-RETURN-012` · 2026-12-24 · **HOLD för PCP, verklig skrivning och produktion**.

## Underlag och avgränsning

[Readiness #011](PCP_SUBMIT_ROUTE_READINESS_20261224.md) (#2237, verifierad mergad `45e89b00c21369e1dffa69bc21d2d11c4b86b165`) är fortsatt operativt kontrakt. Ägaren har återlämnat ett privat rådgivande UTKAST för review-work-ID `PM-036-PCP-READINESS-REVIEW-011`. Detta dokument är huvud-AI:s egna tekniska disposition, inte publicering av review-utkastet, en reviewer-attest eller ett live-mandat. Ägardisposition återstår.

- Reviewkällan är exakt `0ea36467bea45da347261c2c026f0150f9bbf54e`. Sex observerade filläsningsresultat ur den ägaröverlämnade evidensen kunde dekodas till UTF-8 bytes. För varje fil matchade både oberoende omräknad Git blob SHA och SHA-256 den sexfiliga manifesttabellen i #011 (6/6). Även direkta pins från GitHub påvisade exakt samma blobs och de matchar denna arbetsomgångs main `aa9499f3f0261ab6920500e0eab4725d99997d97`.
- Detta styrker läst innehåll och deklarerad scope på filnivå, inte en komplett signerad provider-call-trail, oberoende actor/provider/modellattest, effektiv workspace/credential-gräns eller mätt tids-/kostnadstak. Rapporterat modellval avviker från först föreslaget val och saknar separat attest. Ingen faktisk negativ permission-test eller oberoende testexekvering av reviewern har styrkts. Ingen rålogg eller extern rapporttext offentliggörs.
- Huvud-AI verifierade #008–010:s kod/testgränser separat på faktiska publicerade källor. Alla 33 tidigare kod/test/fixture/preflightblobbar matchar main; lokal offline regression `PYTHONPATH=scripts:tests python -m unittest discover -s tests -p 'test_project_manager_ai_message*.py' -q`: 277/277 PASS (14.171 s); `python -m compileall -q scripts tests`: PASS. Detta är huvud-AI:s test, inte reviewer-test, och inte live- eller produktionsbevis.

## Teknisk riskdisposition

Risknivåer avser tänkt operativ exponering, inte påstådd ny exploaterbar produktionsbugg i inert fixture. Samtliga följande gränser är styrkta eller uttryckligen avgränsade i koden.

| Risk | Oberoende kontroll av publicerad kod | Disposition |
|---|---|---|
| Kritisk: mandat/identitet | `submit_fixture.py`: `submit`, `_gate`, konstanta GRANT/RAW och Approval/Context; `submit_custody.py`: `run_once`, exakt fast plan. Värdelikhet och inputpin är inte betrodd utfärdare, actor, session, expiry/revoke-attest. | RG02–04, RG09 HOLD. Separat autentisering och serververifierat mandat. |
| Hög: dispatch- och crash-gräns | `submit_fixture.py`: retained reservation/attempt före syntetiska G-steg. `submit_custody.py`: `_write_record`, `run_once`, exklusiva lokala filer och prefixkontroll. Inga verkliga GitHub-dispatches/OS- eller provider-crashgarantier. | RG07–09 HOLD. Verklig pre-dispatch attest och bounded read-only recovery måste verifieras separat. |
| Kritisk: witness och rollback | `submit_fixture.py`: readback från retained fake objects; `submit_retained_witness.py`: modulnivå `_primary`/`_witness`, separat reader, `inspect`, `retain_once`, `reconcile` med caller-observerad quiescence. Detektion relativt kvarhållet externt anchor; same-trust directories/hashkedja kan inte ge autentiserad oberoende retention vid gemensam rollback inklusive anchor. RW17/RW18 använder faktiskt separata lokala spawn-processer, inte endast en process; det är ändå samma administrativa trust. | RG07 HOLD. Separat principal/förvaring/restore-gräns och autentiserad monoton attempt-evidens före varje verklig dispatch. |
| Kritisk: samtidighet/retry | In-memory `RLock`, exklusiv marker create, fasta pins och replay/HOLD är lokalt modellerade. Avvisad preflight före konsumtion är inte samma sak som förbrukad attempt; när attempt/receipt överlever får samma försök inte startas om. Lokala markers och `quiescent=True` är inte distribuerad fencing/CAS eller bevisad global quiescence. | RG07–09, RG11 HOLD. Ingen blind retry vid unknown. Först stopp, read-only reconciliation och uttryckligt nytt ägarbeslut; anta inte att GitHub erbjuder idempotens/CAS för hela operationen. |
| Kritisk: verklig transport och auktoritet | Resultatgränser håller faktiska GitHub-anrop 0, autoritets-/write-/merge-flaggor false; fixture är ingen autentiserad submit-only adapter. Faktiskt GitHub App-scope, bypass och Actions-/eventeffekter är ej testade. | RG03–06, RG08–12 HOLD. Separat fast route, faktisk minsta scope och effektiv no-merge/effects-grind. |
| Medel (operativ): lokalt filesystem | `submit_custody.py` / `submit_retained_witness.py`: lokala trusted roots, exact bytes, exklusiva writes, quiescence. Inte en garanti mot hostile path races/TOCTOU eller fientlig lagringsadministration. | Begränsning inom RG07, inte ny live-bugg. Välj och verifiera separat trust innan deployment. |

Ingen kodändring behövs i den avgränsade offline-repetitionen enbart på grund av dessa risker; de bekräftar att det som nu saknas är operativ evidens och arkitekturval. Fler gröna fixture-fall ensamma stänger inte en livegrind. 

## Readiness och arbetsordning

- RG01: rådgivande granskningsinput har mottagits och dess sex källfilers bytes är verifierade; denna kodbaserade riskdisposition förtydligar gränser. Kritiska operativa blockerare är öppna och ägarens disposition/qualifiering kvarstår. Ingen oberoende säkerhetscertifiering, RG01 operativt HOLD.
- RG02–RG12: samtliga operativt HOLD enligt #011. Ingen ny auth, host, anslutning, token, betalplan, permissions-uppgradering eller verklig skrivning.
- Nästa konkreta arbetssteg: separat ägarklarering av **read-only evidenscensus för RG02/RG04–06**. Bekräfta faktisk Skogssikt AI workspace/modell, reviewer-sessionens tids- och merkostnadsgräns och separat connector Permissions/Connections, faktiskt GitHub App repo-/permission-scope för `skogssikt-ai-reviews`, main-ruleset/branch-bypass och Actions/webhook/integration/eventkoppling. Endast sanerade statusfält/observerbara settings, inga tokens/råloggar, inga testanrop till blockerade mutationer, inga ändringar. Ägarbekräftelse är inte samma som teknisk attest. Saknad åtkomst eller evidens -> unknown. Effektiv denial kan inte härledas enbart från en skärmbild eller en verktygskatalog.
- Efter denna census och separat beslut om val av autentisering, verkligt witness-förvar, host, dataskydd/budget/rights: staged transportkvalificering utan GitHub skrivcredential. En faktisk syntetisk submit-only pilot kräver nytt uttryckligt ägarbeslut och samtliga readinessgrindar. Manuell retur och oförändrade andra workspaces gäller tills dess.

Inget underlag här licensierar återanvändning/publicering av privat review-text eller någon liveoperation. Teknisk dokumentations-PR i Skog, ingen ny PR i review-intake. Ägaren ska granska och merga; inget automatiskt mergebeslut.

Preflight REVIEW exit 2: 23 observerade öppna PR, samma nio äldre överlapp endast AI_HANDOVER.md (#1255/#1229/#1223/#1186/#1168/#1157/#1072/#839/#595); inga aktuella överlapp eller kända saknade fillistor, census inte auktoritativt komplett. Teknisk bedömning: endast unik dokumentappend på färsk main, hela tidigare historiken bevaras. Förnyad kontroll efter PR-publicering, ägargranskning och aktuella checks före merge.
