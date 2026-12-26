# PM-035 – separat privat GitHub-repo för betakvalificering

Arbets-ID: PM-035-V1-VISUAL-PROTOTYPE. 2026-12-26. **Ägarval av väg, inte beslut om att skapa resurs, ändra behörigheter, konsumera kvot, ladda upp/hämta bytes, starta jobb eller publicera beta.** #2420 verifierat mergad på `a8a98ab0e5601fcb4551bcb52a13be02223c3501`; #2421 verifierat mergad; aktuell main `e672f92e9b04d924e5ff469c2a7056d75e60bb2c`.

## 1. Vald arkitektur

Robert väljer separat privat GitHub-repo för betatestning och kvalificering. Föreslaget exakt namn `dahlinrobert-lgtm/skogssikt-beta-qualification`. Direkt repo-metadata GET gav 404 med befintlig integration; det bevisar ej global frånvaro eller tillgång. Ingen ny resurs skapad. Befintliga privata repor återanvänds inte utan separat beslut. Huvudrepot `dahlinrobert-lgtm/Skog` förblir publikt, auktoritativt för kod, dokumentation och tidigare beslut. Ingen fork, spegling, full checkout, kunddata, credentials, råmetadata eller fullständig huvudrepo-export till det nya repot. Den privata kvalificeringsytan är inte betawebbhosting i sig; privat användaråtkomst efter verklig browseracceptans kräver separat beslut.

## 2. Ägaren skapar en tom, privat yta

När ägaren separat väljer att skapa resursen: [GitHub new repository](https://github.com/new). Owner: `dahlinrobert-lgtm`; Repository name: `skogssikt-beta-qualification`; Description: `Isolated private qualification workspace for Skogssikt beta`; visibility **Private**; Add README: On (neutral text only); no template/import/fork; no collaborators, actions workflow, secrets, environments, deployment, Pages, GitHub App access expansion or paid add-on as part of this step. No license is chosen for the private bootstrap. Owner reports repository URL/Private UI badge. Existing repo name/404 is not a reservation. GitHub integration currently exposes no create-repository capability; owner UI is the straightforward route.

## 3. Read-only kontroll och separata beslut före test

- Bind exact repository owner/full name/id, visibility private, default branch, GitHub App access limited to required repo and intended operator permission. If connector says 404 or incomplete rights, HOLD; owner reviews precise access, no broad grant. Owner verifies collaborators/teams/apps and Actions policy in settings; intended readers only. No secret values, account records, access tokens or account billing screenshots with sensitive details in public Skog.
- Billing: private GitHub-hosted standard runner usage and storage draw from account allowance; independently review remaining compute/storage allowance and an explicit Actions stop-spending/budget policy (no extra paid resource without owner decision). Unknown or unavailable -> HOLD. No actual budget setting applied here. Proposed ceilings per future metadata job: one standard runner job, max 300 s, 120 s parent/provider deadline, max 5 reviewed metadata GETs/2 MiB each, 0 package/layer/binary GETs and 0 browser starts. Existing tests only; version 1.66.0 is a candidate, no support/origin authority.
- Set and verify short artifact retention appropriate to private readback (proposed 3 days for ephemeral transfer, pending owner review; not a substitute for durable approved custody). Restrict uploaded files to exact expected names, size envelope and manifest of SHA-256 + original bytes; raw metadata stays private. No unauthorized delete or lifecycle change; preserve verified original evidence separately before any expiration. Connector advertises private artifact download capability, but actual new repo permission, retrieval, raw-byte custody and artifact path remain unverified. Separate authorization for one synthetic upload/download readback pilot if necessary; no new run or raw transfer by this document. Do not copy raw metadata to public log, artifact, issue, PR or repo.
- First transfer only separately reviewed exact source allowlist (table below), no app assets needed for metadata phase. Establish actual repo ID and reviewed commit, independently read back bytes/size/hash, exact inactive workflow projection in separate candidate PR. Existing four files are owner-local transport/gate and test sources, not a GitHub operational wrapper. A new private wrapper needs exact pinned identity, fixed-ref review, run/census confirmation, one copied scope+SHA field and separate owner-approved bounded provider action. Previous retired workflows remain disabled/do not reuse.
- Continue A metadata with same-job host check, B provenance/complete runtime byte lock/acquisition separately approved, C isolation rehearsal, D first seven portal cases separately approved and same-job rechecks, E human visual acceptance and private hosting/access/cost/rights review. All eight real gates MISSING and 0/45 actual browser cases; no provider call, install/container/browser, publishing or production change here.

## 4. Prospective minimal source allowlist (not copied)

| Main path under `skogskoll/tests/fixtures/` | Bytes | SHA-256 |
| --- | ---: | --- |
| `pm035-playwright-metadata-preflight.py` | 7540 | `fc59cf11a8b851f1a39973250ddfa316eb3e9c8e861c61c49cebe35d635ceb5d` |
| `pm035-playwright-metadata-preflight.test.py` | 5542 | `56057420e7f611dc73e6af8256dc497561ab61c5bf997a0565d90712b0d57a66` |
| `pm035-playwright-metadata-transport.py` | 11622 | `33856a270a5efc2d54997049d340b94d4f47ee10181a6e4b749ea92f2e66c3d2` |
| `pm035-playwright-metadata-transport.test.py` | 9995 | `82a93cf05b3d0d7587e925435de5f0cef23dbf3cc953bd3d2daa44ed38c26dd3` |

No authorization to transfer these or additional material until the private target exists, owner verifies access and approves exact scope. No file transfer performed. Local four metadata blobs and two consolidated qualification blobs match current main. Regression: 21 Node methods plus 15 offline validator and 19 transport fixture methods = 55/55 PASS. No live provider/host browser verification.

## 5. References and limits

Official GitHub documentation: [create repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository), [artifact read access](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts), [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions), [budgets and alerts](https://docs.github.com/en/billing/concepts/budgets-and-alerts), [Actions settings/retention](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository). Documentation review does not certify actual account or repository controls.

Preflight 2026-12-26T17:10:33Z: 24 observed open PR, complete census, nine older handover-only REVIEW, no active HOLD; #2421's independent Start/season work preserved. Owner review/merge, no auto-merge.

**Next concrete step:** owner creates the empty private repo or explicitly asks us to create it with a supported route, supplies URL. Verify read-only identity/access, then separate decision on exact bootstrap/custody and account cost before any workflow activation/dispatch. No resource created or operational authority from this document.
