# Cadastre spatial review report – Luleå och Boden

**Status:** implementation merged in PR #1171 (merge commit `68d69c584a423ecd3ccfc48c7c739adde186e2c5`) and post-merge checks passed. Manual run #7 (2026-12-09, [run 48353697080](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48353697080)) failed before source processing because the CLI did not register `--review-report-output`; no report artifact was produced. A CLI fix and regression test are being prepared on branch `fix/cadastre-review-report-cli-argument-20261209`. User approval for public artifact upload with three-day retention remains in effect; rerun only after the fix is merged and CI passes.

## Syfte

Ta fram ett separat, read-only analysunderlag för händelser med status:
- `multiple_matches_review`
- `unmatched`
- `subthreshold_overlap_only` (redovisas separat som kontrollfall)

Rapporten ska förklara geometriska träffar utan att avgöra juridiskt vilken fastighet som avses.

## Innehåll

Varje inkluderad händelse får en run-scopad HMAC-pseudonym. Varje registerenhetsreferens får en separat run-scopad HMAC-pseudonym som kan följas mellan händelser i samma rapport. HMAC-nyckeln genereras slumpmässigt per körning och ingår inte i rapporten.

Rapporten innehåller:
- kommun, matchningsstatus och antal kandidater;
- pseudonymiserad kandidatnyckel;
- antal ursprungliga källpolygoner per kandidat;
- varje källpolygons skärningsarea, andel av händelsepolygonen och andel av källpolygonen;
- summerad skärningsarea per kandidat, uttryckligen märkt som icke-union;
- antal gränsberöringar, subtröskelträffar och exkluderade semantiska träffar.

Rapporten innehåller inte händelse-ID, `Beteckn`, registerenhetsreferenser, FID, asset-URL:er eller geometrier.

## Tolkning och begränsningar

- Pseudonymisering är inte anonymisering. Händelsemått kan fortfarande vara möjliga att korrelera med andra källor.
- GitHub-repot är publikt. Actions-artifact kan därför läsas av andra med åtkomst till repot.
- Artifact-uppladdning är avstängd som standard och kräver en separat `confirm_public_report_artifact=true` i workflow-dispatch.
- Artifact-retention är tre dagar.
- HMAC-nyckeln sparas inte; pseudonymer kan därför inte länkas mellan olika körningar.
- Summan av skärningsareor för flera källfeatures är inte en union och kan dubbelräkna överlapp.
- Areor för olika kandidater får inte summeras som unik täckt händelseyta.
- Analysgränsen 0,01 m² är en teknisk analysparameter, inte en officiell gränstolerans.
- Källgeometrier ändras inte. Ingen reparation, union, förenkling eller deduplicering utförs.
- Ingen automatisk juridisk fastighetsbestämning, beständig lagring eller kundpublicering sker.

## Körning

Workflow: [Cadastre spatial matching pilot – Luleå and Boden](../.github/workflows/cadastre-spatial-matching-pilot.yml).

Körningen kräver:
1. `confirm_spatial_match=true`
2. `confirm_download=true` (nya tillfälliga GET-anrop till Lantmäteriet)
3. `confirm_public_report_artifact=true` endast om rapporten får laddas upp som kortlivat artifact i det publika repot.

Om tredje bekräftelsen är false skapas rapportfilen endast temporärt på runnern och laddas inte upp.

## Acceptanskontroller

- Rapportens statusantal ska stämma med matchningsrapportens statusantal för de inkluderade kategorierna.
- Alla 772 flerkandidatfall och 7 omatchade fall från den låsta baslinjen ska återfinnas om underlaget är oförändrat; subtröskelfall redovisas separat.
- Inga råa event-ID, `Beteckn`, registerenhetsreferenser, FID, asset-URL:er eller geometrier får förekomma.
- Varje källfeature redovisas separat; inga areaunioner eller automatiska vinnarkandidater införs.
- Artifact ska endast laddas upp efter uttrycklig tredje bekräftelse och behållas i högst tre dagar.
