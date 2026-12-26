# PM-036-MISTRAL-OIDC-002 — scope and documentary readiness (HOLD)

Base main 77815be828939b60ac0c830f9d68bd5e2713cebe; #2292 confirmed merged.
The earlier registration candidate and tests are unchanged. GitHub run metadata
could not be obtained (connector argument binding error); do not infer hosted
CI success. Three mandatory main status documents and applicable project rules,
backlog/roadmap/decisions and inbox guide retrieved. No open AI-REVIEW issue
returned by title search; five visible review-repo PRs #2–6 observed; incoming
directory not enumerated, inbox check partial. No associated disposition.

## 1. Observations requested from the owner (read-only)

Close/cancel the Add credential dialog without creating the registration.
In Admin → Workspaces → Skogssikt AI, inspect the following tabs:

| View | Required observation; redact identifiers and private details |
| --- | --- |
| Connectors | Is the list empty? If not, names/types and scope of shared connectors; do not connect, open secrets, or grant access. |
| Limits | Actual workspace limit amount, currency, recurring window, product/API scope, and whether active. A user/key-only or overage cap is not a workspace cap. |
| Subscription | Pay-as-you-go state and existing API allowance/plan status; no payment change. |
| Trusted issuers | Registered issuer URL and JWKS URL if editable/readable without saving; no credential reveal. |
| Service accounts | Member role and zero active credentials/API keys, without creating any. |

Use the first two views first. Do not send proof tokens, API keys, real
registration audiences/nonces, account IDs, payment data, raw config
exports, or unredacted private screens to chat/repo.

Prior owner UI screenshots support selected issuer, workspace and Member,
no active service-account credentials at that observation, not current
effective permissions or a signed attestation. Earlier 1 EUR/month and
pay-as-you-go off reports are not independent current workspace enforcement
or proof of no extra cost. JWKS setting not yet independently verified.
Mistral [Limits](https://docs.mistral.ai/admin/billing-usage/limits) describes
workspace/product spending limits and HTTP 402 on reaching a limit; these
are distinct from overage/rate limits. Do not intentionally exhaust budget.
Member can see resources shared with the workspace.

## 2. Scope design: prefer isolated path, no new repository yet

GitHub [OIDC REST reference](https://docs.github.com/en/rest/actions/oidc)
documents a read-only GET for repository subject customization:
GET /repos/{owner}/{repo}/actions/oidc/customization/sub, requiring Actions
read permission (documented public-resource exception).
Available GitHub connector does not expose this exact read. Public web
retrieval of the endpoint was inaccessible; no response value inferred.
Do not request a PAT, change the existing subject or use alternative
credentials. Current subject format in Skog remains unknown.

| Option | Disposition |
| --- | --- |
| Modify Skog subject template | HOLD; repo-wide effect may break existing Azure federated identities. No change or migration proposed here. |
| Enable Actions in review repo | Rejected for this design: keep the existing isolation boundary unchanged. |
| Separate minimal identity-only repo | Preferred feasibility candidate; requires explicit owner decision on creation, visibility, plan/features, policies and budget. No app installation, source data, existing secrets or repo writes delegated to Mistral. |
| Existing main/default environment subject | Insufficient alone; other eligible jobs can mint an equivalent subject, and an environment can replace branch in default subject. |

For a future separate repo: verify actual stable owner/repo ID claims,
custom exact subject template including caller repo, desired ref and
workflow identity and event context (provider-supported tested keys only).
A reusable workflow's job_workflow_ref is distinct from the caller;
verify both and exactly reviewed workflow revision/permission boundary.
GitHub [custom claims](https://docs.github.com/en/actions/reference/security/oidc)
and [reusable workflow OIDC](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-with-reusable-workflows)
document possible subject customization; they do not prove all required
keys/immutable semantics are enabled here, nor Mistral acceptance.
No wildcard or broad alternative subject. Protected context and changes to
workflow/template need an independent review; actual provider-side denial
of an alternate repo/ref/workflow/event must be demonstrated separately.
A static path/ref does not pin immutable code, and a local claim check does
not constrain a different job from enrolling/minting.

## 3. Proof-token handoff is an explicit unresolved blocker

Mistral [federation guide](https://docs.mistral.ai/admin/identity-access/workload-identity)
describes the one-time registration audience and signed proof, with runtime
audience distinct. Its example uses an owned Kubernetes worker. There is
no verified supported secure handoff from GitHub-hosted runner into owner UI
for this project. Do not put proof JWT in logs, artifact, output, chat,
email, repository, public paste, or shared clipboard; masking is not a
handoff mechanism. Do not add a relay or use undocumented endpoints.
Before activation compare supported vendor enrollment routes; an alternative
isolated owner-controlled runner may be assessed only under a new explicit
host/trust/deadline/cost decision (no install or runner enrollment now).
If no supported confidential route, remain on manual AI communication.
No live token request, registration, API call, role change or creation.

## 4. Documentary inventory

New readiness_inventory.py accepts exactly 16 categorical observations.
Working view: only historical documentary evidence exists for account, role,
credential absence and issuer-name/URL (not JWKS). Current complete packet
not supplied by owner, therefore no actual 16-field readiness count asserted.
The inventory distinguishes unknown, mismatch and insufficient source:
a claim of match from owner report/vendor docs cannot establish a current
portal setting; owner UI cannot establish effective budget enforcement,
provider subject binding, confidential transfer, runtime security or durable
attempt custody. All source labels are caller declarations, no authentication,
timestamps, pins, independent trust or freshness attested. Even all 16
matching declarations yield HOLD and every authority flag false.
No real claims/JWT or source data accepted; no API/dispatch implementation.
Existing rehearsal stays separate (offline-only), no active workflow change.

Executed local Python 3.12.16: 11/11 new + 11/11 prior tests = 22/22 PASS;
prior YAML/code/test Git blob hashes match main exactly. Explicit commands:
PYTHONDONTWRITEBYTECODE=1 python .github/ci/pm036-mistral-oidc/test_readiness_inventory.py -v
PYTHONDONTWRITEBYTECODE=1 python .github/ci/pm036-mistral-oidc/test_candidate.py -q
No new dependency, no runtime or provider traffic from tests.
Next: owner views Connectors and Limits (sanitized), then issuer/JWKS and
remaining subscription/account state; independent exact subject design and
secure handoff before separate isolated-repo or activation approval.
PCP RG01–12 remain HOLD and manual return is available.

Reconciliation: main advanced to 4c9911f44dcbce752c2633dbba96b88a343aaf64 via independent snapshot retirement plus handover. All four prior OIDC files and preflight script match original base; three mandatory docs reloaded; 22/22 local tests and syntax PASS. Preflight REVIEW, 23 observed open PRs with direct state/head/time/file lists; nine older handover-only overlap, no active overlap or missing known list; completeness unknown. Unique append only, no automatic merge or dispatch.


## 5. PM-036-MISTRAL-OIDC-003 — owner connector-view observation (2026-12-25)

#2294 verified merged at `2fae616fbac954d16093ed9b8eab5501fab7f57d`.
Two owner-supplied screenshots of Skogssikt AI, capture time not independently
verified. Sanitized metadata only; no screenshot, connector ID, account
identifier, credential or private content is retained in this repository.

- Workspace Connectors list: 16 visible Featured entries, each labeled Allowed.
  GitLab additionally showed Allowed in HTTP proxy column; other visible rows
  showed a dash (not evidence of a globally enforced proxy denial).
- GitHub Overview: Access Organization, authentication OAuth2, origin Featured,
  capabilities Interactive and Read-only, 19 Interactive tools indicated.
  Visible examples include comment/reply, create branch, create/update file,
  create PR/repository, delete file, fork repository, and issue write.
  These are catalogued capabilities, not verified effective grants. A Read-only
  capability label alongside Interactive does not make the entire connector
  read-only. No action was invoked. The Connections and Permissions subviews
  have not been observed in this packet; actual connections, shared account,
  installation/repository scope, policy exceptions and service-account access
  are unknown. Allowed is not proof every connector has a connected account.
- Banner announces workspace scoping from 2027-01-06. Vendor
  [workspace scoping](https://docs.mistral.ai/studio/connectors/required-changes/workspace-scoping)
  describes retirement of legacy organization-wide connections except GitHub
  App and Slack App installations, applies to Serverless. Do not assume the
  migration removes existing GitHub App access or reconnect anything.
- Vendor [connector admin guide](https://docs.mistral.ai/admin/identity-access/connectors)
  describes Allowed (all tools available), Restricted (selected tools),
  and Blocked (disabled) at workspace level. Any actual permission change
  requires owner review, impact analysis and separate decision.

Disposition: broad catalog permissions are observed and not a least-privilege
allowlist. Keep workspace_connector_scope unknown for effective scope; do not
promote the existing readiness gate or infer active authorization from the
screenshots. Existing review-repo isolation, manual return, PCP RG01–12
HOLD and OIDC HOLD unchanged. No model/API/access test or provider mutation.

Next owner read-only observations, in order:
1. GitHub → Connections: counts/types/scope only; mask personal account names,
   email/IDs and any credential; no Connect/Reconnect/Disconnect.
2. GitHub → Permissions: current allowed/restricted/blocked selection and
   visible tool rules; no toggle/save. Confirm historic review-repo-only app
   grant separately from current actual installed scope. A future narrow
   policy would permit required read operations only, and handle any
   previously qualified review write pilot separately; no blanket change.
3. Workspace Limits: amount/currency/window/active API/workspace scope.
4. Subscription and JWKS, then actual effective connector/credential scope
   review; isolate only after separate owner decision. No cost or registration.

Current PR is documentation-only; no code or workflow changes, no new tests
run. Readiness code and previous tests remain untouched. Inbox title search
returned zero open intake issues; five review repo PRs visible; incoming
directory not enumerated, incomplete inbox check. Preflight REVIEW against
fresh main, 23 observed open PRs, 9 older handover-only overlaps and no
active overlap or missing known list; completeness unknown. Unique append,
no auto-merge or dispatch.


## 6. PM-036-MISTRAL-OIDC-004 — connection and restricted tools (2026-12-25)

#2295 verified merged at `590ab62f1c210e777b931e689ffb19184eca8dde`.
Three additional owner screenshots, observation time not independently attested.

- Connections: one visible default User connection marked Valid, UI reports
  last verified five minutes earlier; no absolute verification time, account
  identity, GitHub installation target or service-account grant established.
  User OAuth connection is not the GitHub Actions workload identity credential.
- Permissions: Restricted is visibly selected. Interactive tools group
  (19 indicated) displays Blocked. Thirteen visible individual rows show
  Blocked: add_comment_to_pending_review, add_issue_comment,
  add_reply_to_pull_request_comment, create_branch, create_or_update_file,
  create_pull_request, create_repository, delete_file, fork_repository,
  issue_write, merge_pull_request, pull_request_review_write, push_files.
  The remaining six rows and Read-only tool section are not visible; do not
  independently claim 19/19 or all required reads verified. This is a more
  granular UI observation than earlier list-level Allowed in §5, not a proven
  chronology, persisted policy readback or effective runtime denial. No
  permission-changing operation was performed by this development task.
- Overview repeats Organization/OAuth2/Featured, Interactive and Read-only;
  catalog lists are not permission readback. No Limits screen supplied.

Disposition: documented least-privilege intent is improved; keep
workspace_connector_scope unknown until actual installed scope and effective
tool boundary are independently reviewed. Do not select Allowed, connect
another account, reauthorize or enable write tools. Preserve the separate
review-repo isolation and manual return; historical approved write exercises
do not authorize new writes. No permission/credential/provider/model changes.
No actual destructive or write denial test attempted.

Next: owner scrolls Permissions down to capture remaining Interactive rows
and Read-only group (only tool names/state, no identities/credentials);
then workspace Limits (active amount/currency/window/API scope). No toggle
or save. Afterwards Subscription/JWKS and separately actual GitHub App
installation scope. OIDC registration and confidential proof handoff remain
HOLD; no API/cost/runner/repository activation authorized.

Docs-only append; no code or workflow changes and no new tests run.
Two mandatory data status docs and central handover retrieved; inbox search
zero open intake issues, five visible review-repo PRs, directory not
enumerated. Preflight REVIEW, 23 observed open PRs, nine older handover-only
overlaps, no current observed overlap or missing known list; completeness
unknown. Unique append, no auto-merge or dispatch.


## 7. PM-036-MISTRAL-OIDC-005 — full visible tool census and workspace limit (2026-12-25)

Three additional owner screenshots supplement §6. No absolute capture time
or independent attestation; no images, private IDs or credentials stored.

- The six previously missing Interactive rows (request_copilot_review,
  sub_issue_write, update_issue_comment, update_issue_status,
  update_pull_request, update_pull_request_branch) show Blocked. Together
  with the 13 rows in §6, 19/19 distinct catalogued Interactive tools are
  individually observed Blocked across the owner captures, not runtime denial.
- The Read-only group indicates 28 and Mixed. Across two overlapping views,
  28 distinct individually displayed rows are reconciled (deduplicate
  list_branches and list_commits). Exactly three Allowed: get_commit,
  get_file_contents, pull_request_read. The 25 Blocked rows are get_label,
  get_latest_release, get_me, get_release_by_tag, get_tag, get_team_members,
  get_teams, issue_read, list_branches, list_commits, list_issue_fields,
  list_issue_types, list_issues, list_pull_requests, list_releases,
  list_repository_collaborators, list_tags, run_secret_scanning, search_code,
  search_commits, search_issues, search_pull_requests, search_repositories,
  search_users, ui_get. Total 47 distinct tool rows across all captures,
  3 Allowed/44 Blocked. No observation that these are all possible routes
  outside this connector. Do not enable more tools or test blocked writes.
- Workspace Limits row shows EUR 1 per month, product API, Used EUR 0 of
  EUR 1, resets 2027-01-01 00:00 UTC. This is documentary evidence of a
  configured workspace API monthly cap (workspace_api_monthly_cap match
  from owner_ui), not verified provider enforcement, subscription/overage
  state, unrounded usage or invoice/total cost assurance. Do not exhaust
  the cap to test it; no spend or API call authorized.

Keep effective workspace_connector_scope unknown until actual GitHub App
installation scope, service-account access and provider enforcement are
independently reviewed. Documented policy is consistent with narrow
read-only review of explicitly pinned file/commit/PR, not proof of
repository authorization or authorization to enumerate arbitrary files.
No new model call or actual Mistral access test; previous manual routes
remain unchanged. Next owner read-only Subscription (pay-as-you-go and
API allowance/plan; mask payment/profile data), Trusted issuers details
(issuer and JWKS URL only, no save/credential), then actual installed
GitHub App repository scope. Keep service-account federation inactive;
OIDC and PCP RG01–12 remain HOLD, no new repo/runner/role/cost decision.

#2296 was open and changes central handover at latest preflight: HOLD
publication, preserve candidate branch, append only; redo review on fresh main
after terminal PR. No new code/tests, no PR or dispatch initiated.


## 8. PM-036-MISTRAL-OIDC-006 — subscription and trusted issuer UI (2026-12-25)

Owner screenshots, documentary only; neither screenshot nor account identifiers
or subscription price is included in this repository.

- Subscription shows Pro Active, included monthly API usage displayed as 0%
  used. Both API pay-as-you-go and Vibe pay-as-you-go display Enable, consistent
  with disabled settings at observation. Record pay_as_you_go_off match from
  owner UI, not invoice, entitlement, hard-stop or runtime enforcement proof.
  The workspace EUR 1/month API cap is separate from the existing subscription.
  No additional spending or model invocation authorized.
- Trusted issuers lists GitHub Actions, created 2026-12-25, with exact issuer
  URL https://token.actions.githubusercontent.com. The JWKS URI is not visible:
  retain unknown for issuer_jwks until a read-only details observation.
  Registration of the organization issuer does not establish a service-account
  credential, exact repository/ref/audience/subject binding or token exchange.
- Next: inspect the issuer details without saving, deleting or registering;
  inspect actual installed GitHub App repository selection without modifying it.
  Verify service-account Member role permissions and federation restrictions
  separately before proposing any live synthetic authentication test.
  If a detail is unavailable keep unknown, not an inferred match.

No new Mistral API call, token, connector/role/budget change, workflow dispatch,
credential or registration. OIDC and PCP RG01–12 remain HOLD. No private data.
#2296 verified merged; candidate rebuilt append-only on main c74b47469ed972bfba1adf8e6584f16d97bf19ca.
23 observed open PRs with direct metadata and file names: nine older
handover-only overlaps, no observed recent overlap or missing known file list;
inventory not proven complete, REVIEW (not authorization or lock).
No new code tests; documentary append only. Owner review before merge.


## 9. PM-036-MISTRAL-OIDC-007 — issuer and JWKS match (2026-12-25)

#2297 verified merged at `f298adb56e0a4d4c679ec94be4c40e3f1dbc7e65`. Owner UI screenshot of Edit trusted
issuer shows all three fields prefilled: GitHub Actions (name),
https://token.actions.githubusercontent.com (issuer), and
https://token.actions.githubusercontent.com/.well-known/jwks (JWKS URI).
Exact issuer/JWKS strings agree with GitHub's published
[OIDC discovery metadata](https://token.actions.githubusercontent.com/.well-known/openid-configuration),
consulted as public metadata, and the [OIDC reference](https://docs.github.com/en/actions/reference/security/oidc).
Record issuer_jwks as documentary owner_ui match (not signed configuration
attestation). Cancel the dialog without saving; no change requested.
No live key retrieval, token generation, signature validation, or Mistral
authentication test. No raw image or account identifiers retained.

Mistral's [federation guide](https://docs.mistral.ai/admin/identity-access/workload-identity)
describes distinct one-time proof and runtime audiences and a credential
derived from the signed subject. The guide's Kubernetes example is not
proof of GitHub-hosted runner support, exact subject policy, or confidential
proof handoff. No new registration; keep all activation gates HOLD.

Next owner observation: GitHub Settings → Applications → Installed GitHub
Apps, locate the Mistral-related installation if present, open Configure
without saving, and report only repository access mode (all vs selected)
and whether the intended repo is included. Check Authorized GitHub Apps
or OAuth Apps if no installation is visible; absence from one list is
not proof of no access. Do not select any repo, change permissions, install
another app, revoke, or reveal unrelated private repo names. This is only
the existing connector's scope, not the separate federated subject.
Repository choice for identity-only OIDC remains unapproved; do not modify
Skog's subject template, review-repo Actions, or existing Azure identities.
The Member role, actual enforcement, secure enrollment, and isolated
repo/runner decision remain unresolved. No additional spend or private
data, Mistral API/model invocation, credentials, or workflow dispatch.

Publication preflight: 23 observed open PRs with direct state/head/time and
file lists, nine older handover-only overlaps, no observed recent overlap
or missing known list; completeness unknown, REVIEW. Append only, no code
changes or new code tests; owner review before merge. PCP RG01–12/OIDC HOLD.


## 10. PM-036-MISTRAL-OIDC-008 — GitHub App scope and residual permissions (2026-12-25)

#2299 verified merged at `07325764a2ab3d53c5b1c6f3f0ed7fb8ff20d3b9`. Owner screenshot of the existing
MistralAI GitHub App installation settings (sanitized observation only):
Only select repositories is selected, exactly one repository listed:
dahlinrobert-lgtm/skogssikt-ai-reviews. Skog is not in the selected list.
The permissions summary displays read access to actions, commit statuses
and metadata; read/write access to checks, code, discussions, issues, pull
requests, repository hooks and workflows. This is NOT a read-only GitHub
App grant. The restricted Mistral workspace tool catalog from sections 6–7
is an additional layer, not a revocation of the GitHub App's write grants.
No runtime denial, token attenuation, user-authorization scope or alternate
connection path verified. Do not select Skog or other repositories.

GitHub's [third-party app installation documentation](https://docs.github.com/en/apps/using-github-apps/installing-a-github-app-from-a-third-party)
confirms baseline public-repository read access; the UI also explicitly
states this. Independent GitHub repository metadata reports both Skog and
skogssikt-ai-reviews public. Consequently the selected-repo restriction is
a boundary for this installation's extra repository grants, not a promise
that Mistral cannot read public Skog content. Neither screenshot nor
repository metadata tests actual connector access. Do not mark the overall
workspace_connector_scope effective-isolation gate as matched solely on UI.

Prior review-repo evidence: PM-036-PCP-DIRECT-RETURN-019 owner UI shows Actions
disabled, main update/delete/force-push restrictions, empty bypass list and
no visible repository webhooks. These are historical settings, not live
enforcement or protection of every branch. Keep these safeguards unchanged.
The review repository is for synthetic/review material only, not a candidate
for enabling OIDC Actions. No new historical data, private files or secrets.

Mistral's [service accounts guide](https://docs.mistral.ai/admin/identity-access/service-accounts)
states Member grants no separate role permissions but can reach workspace-shared
resources. Thus no role-granted permissions is not equivalent to no access.
Next read-only check GitHub Authorized GitHub Apps / OAuth Apps for Mistral
authorization status without changing it, then current service account Member,
credential/API key absence and shared-resource inventory. Do not toggle roles
(the vendor notes changes save automatically), reconnect, remove, or request
new scopes. Actual OIDC binding, approved isolated identity repo/runner,
confidential proof handoff, role effectiveness and runtime budget/isolation
remain unresolved. Keep OIDC/PCP RG01–12 HOLD. No registration, token, Mistral
API/model call, credential, permission or budget change, no workflow dispatch.

Publication HOLD: 24 observed open PRs with direct state/head/time and filenames;
#2298 active and overlaps docs/AI_HANDOVER.md, nine older handover-only overlaps,
inventory completeness unknown. Preserve candidate branch; rebuild append-only
against new main after #2298 terminal and fresh preflight. No new code tests.


## 11. PM-036-MISTRAL-OIDC-009 — GitHub App user authorization (2026-12-25)

Owner screenshot of MistralAI GitHub authorization details shows an existing
user authorization, with last use displayed as within the last week and one
installed account. The permission summary indicates identity verification,
visibility of accessible resources, and actions on the user's behalf. This is
documentary observation, not an actual user access token, effective permission
test, token lifetime or proof of the most recent specific action. No account
identifier, app/client/installation ID, screenshot or authorization URL stored.

GitHub [Authorizing GitHub Apps](https://docs.github.com/en/apps/using-github-apps/authorizing-github-apps)
and [user authentication](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-with-a-github-app-on-behalf-of-a-user)
describe the intersection of user and app permissions for actions on behalf
of the user. Therefore the user authorization is not by itself a grant of all
the owner's repository write rights; the separate selected-repository
installation observation in section 10 still matters. Public read access,
account-level app permissions, actual token scope, other authorizations,
shared connector context and effective enforcement remain distinct questions.
Do not infer a separate legacy OAuth App grant from this GitHub App authorization,
even though GitHub App user tokens use OAuth. The Authorized OAuth Apps list
has not yet been observed; record it as unknown, not absent.

Keep the current installation and user authorization unchanged at this step;
no Revoke access, reconnect, token issuance, new grant or scope change.
Next owner read-only observation: Settings → Applications → Authorized OAuth
Apps, whether a distinct Mistral-related entry exists (do not disclose other
apps or account details). Then recheck workspace service-account roles and
credential/API-key absence, plus workspace shared resources. No role toggles
or creation. The user-based GitHub connector is separate from GitHub Actions
OIDC into the Mistral service account. No real API/model calls, registration,
credentials, cost or workflow dispatch. OIDC/PCP RG01–12 remain HOLD.

#2298 rechecked open and overlapping central handover; publication remains
HOLD. Existing candidate appended and preserved; fresh main/preflight after
terminal PR. No new code tests.

Reconciliation: #2298 verified merged; rebuild against main b8141ac4aeeb1789c0d90342704ed481a364b3c9.
23 observed open PRs with direct state/head/time/file lists; nine older
handover-only overlaps, no observed current overlap or missing known list;
completeness unknown, REVIEW. Append-only, owner review, no auto-merge.


## 12. PM-036-MISTRAL-OIDC-010 — three GitHub application views (2026-12-25)

#2300 verified merged (merge aa4a108ef72f0af1228c20d84198ee77fef098c2);
current main `9f98d54c1be64e3f946d27456b64237d59e774b0`. Three owner screenshots of the personal account
GitHub Applications settings, documentary only:
- Installed GitHub Apps: MistralAI appears, consistent with the separate
  selected-review-repo installation in section 10.
- Authorized GitHub Apps: two entries visible, including MistralAI; consistent
  with the user authorization in section 11 (not a new grant).
- Authorized OAuth Apps: UI count five, five rows visible; no Mistral-related
  entry identified in this displayed list. Record distinct OAuth App as
  not observed in the owner UI at this observation, superseding unknown
  for that list only. Do not equate this with no OAuth protocol/token use by
  the GitHub App, no other access routes, or an exhaustive security attestation.

No names of unrelated applications, identifiers, screenshots or tokens retained.
No revoke, install, grant, connector/role/scope or billing change. Existing
GitHub App write grants, public-read exception and workspace tool restrictions
remain separate; actual provider enforcement and shared-resource isolation
unknown. Keep the existing review-repo selection and Actions-disabled
boundary; no main-repo add or subject alteration. OIDC/PCP RG01–12 HOLD.

Next owner read-only check: Mistral Admin → Workspaces → Skogssikt AI →
Service accounts → skogssikt-ai-bridge. Confirm current Roles (Member only
or otherwise), Workload Identity credential list and API keys list without
opening credential creation or toggling roles. Then inspect workspace
shared-resource/connector connection scope (no connect, permissions changes
or private contents). Capture only sanitized labels/count/status; redact
account IDs, tokens, keys, private content. Member role effectiveness and
actual resource access must not be inferred from label. If no safe visibility
retain unknown. No Mistral API/model invocation, identity registration,
token issuance, extra spend or workflow dispatch authorized.

Publication preflight 23 observed open PRs with direct state/head/time and
file lists; nine older handover-only overlaps, no observed current overlap
or missing known list, completeness unknown, REVIEW. Append-only, no new
code or code tests, owner review and no auto-merge.


## 13. PM-036-MISTRAL-OIDC-011 — offline account-view rehearsal (2026-12-25)

#2302 verified merged at `d4f931ca4cf99095c0ab1edd380bc9959d7941e1`. No new portal screenshot since §12;
actual current account/roles/credentials/shared resource view stays unknown
until owner observation. No new role grants or estimated actual readiness
count. Introduce account_view_rehearsal.py alongside the unchanged categorical
inventory and inert claim rehearsal. Fixed five fields, each three allowed
categorical values: account (expected/other/not_visible), roles
(member_only/other/not_visible), workload_identity and api_keys
(empty/present/not_visible), shared_resources (none_visible/present/not_visible).
No raw names, counts, IDs, secrets, JWTs, URLs, external calls or executable
workflow. Only synthetic tests here; declarations are not attestations.

Expected account required to credit child fields. Other role or visible
credential mismatches; either credential list unseen prevents an absence
match unless the other visibly contains a credential (mismatch). Both empty
can give documentary no_active_credentials match only, never provider denial,
pending-registration or cached-session proof. Shared-resource display is
reported categorically, not a match for workspace_connector_scope. No
effective access, activation, registration, token mint, or API authorization.

Python 3.12.16 tests explicitly run offline: 11/11 new test methods including
243 total categorical combinations, mismatch/unknown/malformed/payload
checks, network/process guard, repeatability; 11/11 prior readiness and
11/11 prior claim/workflow candidate methods passed, 33/33 total.
No new dependency, registration-candidate.yml remains inert and outside
.github/workflows, previous four code/test files unchanged. No real API/model
call, identity registration, credentials, cost or workflow dispatch.

Next owner step remains Mistral Admin > Workspaces > Skogssikt AI > Service
accounts > skogssikt-ai-bridge, current Role(s), Workload Identity credentials
and API keys, then shared-resource/connector view without modification.
Supply only sanitized categorical labels/empty-present-not_visible status;
no identifiers/tokens/keys/private content. If no owner evidence, continue
offline design and preserve HOLD. Scope-specific repo/runner, protected
subject binding, confidential proof handoff and actual enforcement remain
unknown/unapproved. OIDC/PCP RG01–12 HOLD. No actual provider test until
separate explicit owner approval and all security prerequisites.

Preflight: 23 observed open PRs with direct state/head/time and filenames,
nine older handover-only overlap, no observed current overlap or missing
known filename list, completeness unknown, REVIEW. Append-only documentation,
new standalone offline code/test only, no auto-merge.


## 14. PM-036-MISTRAL-OIDC-012 — owner account-view observation (2026-12-25)

#2304 verified merged at `eafea0256e9ca0f0a036debb70c2cb43a6102bee`. New owner UI screenshot of the
Skogssikt AI service account shows expected skogssikt-ai-bridge, Member only,
Workload Identity "No credentials", API keys "There are no active API keys".
Shared resources not visible on this page. No screenshot, IDs or sensitive
configuration retained. The labels describe the observation only, not a
signed/fresh provider attestation, no pending registration, no cached sessions,
or proof of effective permission or denial.

Ran exact main account_view_rehearsal.py (blob
36c4d523ae536c21aadbbbd2bc93c6f3e13894d7) and readiness_inventory.py
(6391234b72d124183eeb7db1d31b150eb9c35efb) with the sanitized categorical
declaration account=expected, roles=member_only, workload_identity=empty,
api_keys=empty, shared_resources=not_visible. Offline Python 3.12.16; network
and subprocess guarded during replay. Account-view valid; three documentary
matches, 13 unknown, zero mismatches/insufficient source, always HOLD.
Explicit 11/11 existing account-view unittest methods rerun PASS (including
243 synthetic combinations); no code changes.

Combined the three account observations with three earlier owner_ui matches
(issuer_jwks §9, workspace_api_monthly_cap §7, pay_as_you_go_off §8) in
the existing 16-gate inventory. Six documentary matches, ten unknown,
zero mismatch/insufficient source, documentary_complete=false; all four
authority flags false, provider_calls=0. This is a compilation of separate
UI observations, not simultaneous live verification or percentage of
activation readiness. Unknowns: workspace_connector_scope,
effective_budget_enforcement, repository_subject_template,
workflow_subject_binding, protected_execution_context,
provider_subject_enforcement, confidential_proof_handoff,
credential_expiry_revocation, durable_attempt_custody,
owner_exact_activation_approval. No role toggles, registration, token,
Mistral API/model invocation, cost or workflow dispatch.

Next owner read-only observation: workspace Connectors and its Connections
view where available. Prior GitHub default User connection and Restricted
tools already recorded; check if any connection is workspace-shared or
organization-shared, and whether other connectors have actual configured
connections (not merely Allowed catalog entries). If no aggregate view,
record unknown and inspect only relevant visible scope labels without
opening content, connecting, granting, toggling or changing. Redact private
app/account IDs; no credential/secret reveal. Shared-resource effective
isolation cannot be inferred from empty/visible list alone. OIDC/PCP
RG01–12 remain HOLD; subject/runner and confidential enrollment unresolved.

Publication HOLD: 24 observed open PRs with direct state/head/time and
filenames, #2303 active central-handover overlap, nine older handover-only
overlaps, completeness unknown. Preserve candidate branch and recheck
fresh main after #2303 terminal; no PR yet, no auto-merge.


## 15. PM-036-MISTRAL-OIDC-013 — workspace connector catalog re-observation (2026-12-25)

New owner screenshot of Skogssikt AI workspace Connectors matches section 5:
16 visible Featured entries, all list-level Allowed; GitLab alone displays
HTTP proxy Allowed, others dash. This repeats catalog metadata, not actual
connection or tool invocation permissions, and is consistent with the earlier
GitHub granular Restricted UI. No other connector active connection or
shared-resource status can be inferred. No change to six documentary matches
and ten unknown gates from section 14; workspace_connector_scope remains
unknown. No screenshot or private identifiers retained.

Banner again announces workspace scoping from 2027-01-06. Mistral's
[workspace scoping guide](https://docs.mistral.ai/studio/connectors/required-changes/workspace-scoping)
documents Serverless rollout and existing organization-level GitHub/Slack App
exceptions. Do not treat scheduled change as currently enforced isolation.
The [Admin connector guide](https://docs.mistral.ai/admin/identity-access/connectors)
describes the organization-level App Connections and All Connectors views.
Next read-only: select Administration > Connectors in left sidebar (not
workspace tab); observe App Connections statuses, scope labels if available,
and any configured organization-shared credentials without revealing private
details. No Connect, grant, revoke, toggle or content. Continue workspace
connection detail only where necessary. A proposed future deny-by-default
workspace tool policy (block unused connectors, retain intended restricted
GitHub) requires explicit owner decision and impact review; not applied.
Organization or other workspace settings unchanged.

No new code/test execution, Mistral API/model invocation, role/credential,
permission, budget change or dispatch. OIDC/PCP RG01–12 remain HOLD.
#2303 rechecked open, handover overlap persists; append to existing candidate
branch, PR publication HOLD pending terminal PR and fresh main/preflight.


## 16. PM-036-MISTRAL-OIDC-014 — organization connected-user census (2026-12-25)

New owner screenshot at organization Administration > Connectors, All
Connectors. Pagination 1–16 of 16, all 16 visible Featured/Allowed at
organization list level. Connected users column: GitHub 1; each of the
other 15 rows 0. GitLab alone still displays HTTP proxy Allowed, other
rows dash. No separate App Connections section visible in this capture.
This is a full displayed connected-user census, not a census of credentials,
shared/service-account access, non-user integrations, sessions or effective
permissions; zero connected users does not establish zero shared access.
The one GitHub count is consistent with the earlier default User connection;
not proof of the same identity or of no other access path. No private
identifiers, screenshot or account-specific URLs retained.

Six documentary matches / ten unknown remain unchanged. The organization
count does not resolve workspace_connector_scope, connector enforcement or
service-account reach. Mistral workspace-scoping notice and exceptions in
§15 remain relevant; no current isolation claim.

Proposed next owner decision (not applied): keep organization policy and
other workspaces unchanged; in Skogssikt AI only, adopt deny-by-default for
the 15 non-GitHub catalog entries, retain GitHub Restricted and its three
previously approved read tools. Possible impact: unused connectors cannot be
invoked or newly used in this workspace; verify any actual dependencies
before changes. First inspect workspace GitLab Permissions (read-only),
then if explicitly approved test one reversible UI policy change on GitLab
only, verify retained Blocked status and unchanged GitHub policy; do not
assume HTTP proxy status follows connector block. Separate approval/review
before remaining changes. Do not disconnect accounts, change organization
permissions, or call tools to test denial. If no approval, keep settings
and continue offline identity design. No new code/tests, token, registration,
Mistral API/model invocation, cost or workflow dispatch. OIDC/PCP RG01–12
remain HOLD.

#2303 still open and intersects central handover. Append to existing
candidate; PR publication HOLD pending terminal PR and fresh main/preflight.

Reconciliation: #2303 verified merged; rebuild against main d6fac94ce97c5b8ebc95fa38e654167dfe1315f9.
23 observed open PRs with direct state/head/time/file lists; nine older
handover-only overlaps, no observed current overlap or missing known list;
completeness unknown, REVIEW. Append-only, owner review, no auto-merge.


## 17. PM-036-MISTRAL-OIDC-015 — owner-approved workspace-only GitLab pilot (2026-12-25)

#2305 verified merged at `052efe9078981113ad7ebab00b650cf01cb7b44f`. Owner explicitly approved preparing
one GitLab block in Skogssikt AI only and verifying the result, not a bulk
change, organizational policy change, other workspace, HTTP proxy change,
credential action or live denial test. No actual setting changed by this
task. Owner screenshot is GitLab Permissions at organization level:
tool policy Allowed selected, text "whole organization"; raw HTTP policy
Allowed selected, also organization-wide. Independent controls; raw HTTP
Blocked text says tools keep working. This is the wrong scope for the
approved pilot. STOP here, no clicks on either Blocked control on this page.
The approval does not extend to organization permissions.

Return to Workspaces > Skogssikt AI > Connectors > GitLab > Permissions.
Check workspace header, scope text, current selection, and dependencies
before the one reversible change. If only organization-wide controls exist,
HOLD and report; do not broaden approval. If explicitly workspace-scoped
tool policy is available and no dependency conflict, owner may select
Blocked for GitLab tools only under existing approval; no separate raw HTTP
toggle even if visible, no other connector changes. Obtain post-reload
workspace policy readback and verify GitHub Restricted and its three read
tools unchanged. If unexpected scope or policy drift, stop and review
rollback of exact pilot change; no live tool/API test. Raw HTTP policy
requires separate consideration. Remaining 14 connectors require separate
owner decision. Report effect and any residual HTTP path separately.

Existing documentary inventory unchanged (6 match/10 unknown), no effective
scope or denial attest. No screenshot, portal IDs or credentials retained.
No Mistral model/API calls, registration, token mint, cost, role/credential,
workflow dispatch or permission changes initiated. OIDC/PCP RG01–12 HOLD.
Preflight 23 observed open PRs with direct state/head/time/file lists,
nine older handover-only overlap, no observed current overlap or missing
known list, completeness unknown, REVIEW. Append-only docs, no code/tests
changed, no auto-merge.


## 18. PM-036-MISTRAL-OIDC-016 — GitLab workspace tool block observed (2026-12-25)

#2306 verified merged at `390687a3fc1be3f64d909dd2457c8e5c861b5f55`. Two consecutive owner UI observations
of Skogssikt AI workspace GitLab Permissions (not organization view):
baseline tool Allowed and raw HTTP Allowed; subsequent screenshot shows
tool Blocked selected with text "This connector is blocked for this
workspace", raw HTTP Allowed still selected. This is the intended
owner-approved single tool-policy change, observed visually. The assistant
did not change settings. No documented operational GitLab dependency found
in the three mandatory status documents; not an exhaustive dependency
census. The later screenshot is after the instruction to reload, but
reload persistence is not independently attested.

Raw HTTP remains Allowed, so full GitLab access denial is not established.
No live tool invocation, credential/session check, HTTP request or
provider-denial test. GitHub policy and organization GitLab baseline
have not been freshly re-observed after the change; no claim that these
are verified unchanged. Next owner read-only check GitHub workspace
Permissions (Restricted, all 19 interactive blocked, three allowed read
tools get_commit/get_file_contents/pull_request_read), then verify the
organization-level GitLab tool/HTTP Allowed state unchanged and reload
workspace GitLab if not yet done. No changes to those controls.
Whether to block raw HTTP in this workspace or the other 14 connectors
requires separate owner decision after this review, not implied by the
single-pilot approval.

No private IDs or screenshots retained. Six documentary matches/ten
unknown remain; workspace_connector_scope and runtime enforcement unknown,
OIDC/PCP RG01–12 HOLD. No Mistral API/model invocation, token mint,
registration, role/credential, workflow dispatch or extra spend initiated.
Preflight 24 observed open PRs with direct state/head/time/file lists,
nine older handover-only overlap, no observed current overlap or missing
known list; completeness unknown, REVIEW. Append-only documentation,
no code changes or new code tests; no auto-merge.


## 19. PM-036-MISTRAL-OIDC-017 — GitHub tool policy after GitLab pilot (2026-12-25)

Three new owner screenshots of Skogssikt AI GitHub Permissions after the
GitLab tool-block observation. Restricted selected, Interactive tools
group 19 Blocked; reconcile the 13 rows in top image and six additional
rows in middle image (push_files overlaps): all 19 individually Blocked.
Read-only group 28 Mixed; reconcile 14 in middle image and 18 in last
image, deduplicating list_branches, list_commits, list_issue_fields and
list_issue_types. All 28 individually visible: get_commit,
get_file_contents, pull_request_read Allowed; other 25 Blocked. Same exact
visible tool categories and allowlist as sections 6–7, total 47 items,
3 Allowed / 44 Blocked. No GitHub policy drift observed after pilot.
Owner screenshots, not authenticated fresh configuration, provider denial
or actual access; underlying GitHub App grants and public-read exception
unchanged in prior evidence, no new verification of installation.

Next read-only organization GitLab Permissions check: tool Allowed and
raw HTTP Allowed retained at organization level (not yet observed after
pilot), then workspace GitLab reload if not already performed. If drift,
HOLD and review exact changes; no organization or GitHub mutation.
Tool block is distinct from workspace raw HTTP Allowed. Separate owner
approval required for blocking raw HTTP or other 14 connectors; no live
attempt to confirm denial. No new code/tests, private data/IDs, Mistral
API/model, token/registration/credentials, permissions, spend or workflow
dispatch initiated. Six documentary matches, ten unknown remain; effective
scope/role/runtime enforcement unknown, OIDC/PCP RG01–12 HOLD.

#2308 verified open with central handover overlap. Candidate branch preserved
and appended; publication HOLD pending terminal PR and fresh main/preflight.


## 20. PM-036-MISTRAL-OIDC-018 — GitLab pilot documentary closeout (2026-12-25)

Two further owner screenshots of GitLab Permissions after GitHub recheck:
Skogssikt AI workspace tool Blocked/raw HTTP Allowed; organization tool
Allowed/raw HTTP Allowed (explicit whole-organization labels). Both match
intended scope and original organization baseline. Revisited workspace
view supports persistence across observations (reload not independently
attested), organization controls visually unchanged. With §19, the
single approved tool-policy pilot meets its UI observation acceptance:
workspace GitLab tools Blocked, separate raw HTTP unchanged, GitHub
Restricted exact three read tools retained, organization GitLab unchanged.
Not proof of actual denial, exhaustive other-workspace policy, or signed
attestation. No live requests/credential inspection. GitLab raw HTTP
remains Allowed, so no complete GitLab isolation claim.

Proposed next owner decision: block GitLab raw HTTP only within Skogssikt AI,
after confirming scope and dependencies. Observe both workspace GitLab
controls Blocked and organization controls still Allowed; keep GitHub
unchanged. This is separate from earlier approval and not yet authorized.
Then consider remaining 14 non-GitHub connectors under separate owner
decision, workspace-only and no broad org changes. No change until explicit
approval; no live denial test. No new code/tests, token, credential,
Mistral API/model invocation, cost or workflow dispatch initiated.
Six documentary matches, ten unknown remain; OIDC/PCP RG01–12 HOLD.
#2308 remains open with central handover overlap; candidate preserved,
publication HOLD until terminal and fresh main/preflight.

Publication preflight supersedes the earlier HOLD: #2308 verified merged;
fresh main `1589fc42cc493d5559c8e899f2f1d09918d9abee`, 23 observed open PRs
with direct state/head/file-list checks; nine older handover-only overlap
REVIEW, no observed current overlap or missing known list; completeness
unknown. Append-only on fresh main, no new code tests or auto-merge.


## 21. PM-036-MISTRAL-OIDC-019 — owner approval for single workspace GitLab raw HTTP block (2026-12-25)

#2309 verified merged; pinned main `fe6f5e7aa3885fb0f875a495b77c72f1b564427c`. Owner
explicitly approved the immediately preceding proposal to change only
GitLab raw HTTP from Allowed to Blocked in workspace Skogssikt AI.
No organization-level change, no other connector change, no GitHub policy
change, no connection or credential creation, no OIDC registration,
workflow dispatch, live request or extra expenditure authorized by this
decision. Prior section 20 is the last observed baseline, not a fresh
authenticated portal read. Review of the three mandatory status documents
found no documented operational GitLab dependency outside these PM-036
observations; this is not exhaustive dependency or usage verification.

Owner UI procedure: from Workspaces > Skogssikt AI > Connectors > GitLab >
Permissions, verify explicit "for this workspace" text, tool Blocked and
raw HTTP Allowed, and no known dependent workload. Stop if scope/state
differs. Set only raw HTTP to Blocked (the lower permission group), leave
the upper tool setting Blocked, then revisit/reload that page. Record both
workspace controls Blocked and organization GitLab controls both Allowed
via read-only observation; recheck GitHub workspace Restricted with exact
three allowed read tools (get_commit, get_file_contents, pull_request_read)
and all 19 interactive blocked, without changing any of those controls.
Stop on unexpected mutation or policy drift; any reversal or further
connector change requires owner review. No raw HTTP call or live access
denial test is part of this approval.

Status: APPROVED / EXECUTION AND UI READBACK PENDING. No Mistral admin
connector tool available in this session; owner retains portal control.
No new provider action performed. Six documentary matches, ten unknown,
OIDC/PCP RG01–12 HOLD; no claim about effective runtime enforcement.
Other 14 non-GitHub connectors remain separate owner decisions. Preflight:
23 observed open PRs with direct state/head/file-list checks, nine older
handover-only overlap REVIEW, no observed current overlap or missing known
list; completeness unknown. Docs-only append, no new code tests or auto-merge.


## 22. PM-036-MISTRAL-OIDC-020 — organization GitLab raw HTTP scope deviation (2026-12-25)

New owner screenshot shows the organization-level GitLab Permissions page
(not the Skogssikt AI workspace), with explicit whole-organization labels.
Organization tools remain Allowed, organization raw HTTP now Blocked
(selected), whereas §20 observed both Allowed. This is outside the
workspace-only approval in §21. Actual workspace raw HTTP state, other
workspaces, persistence, runtime impact and timing/cause beyond the
observed UI difference are unknown. No claims of operational impact,
effective denial or successful workspace pilot. No live calls, credentials
or provider changes performed by assistant.

HOLD further portal mutations, including rollback, pending explicit owner
decision. Suggested recovery for owner review: confirm organization scope
and previously observed Allowed baseline, check known dependencies and
security impact of restoring organization raw HTTP Allowed (which may
re-enable that path for other workspaces), then only if separately approved
restore that single setting and re-observe organization both Allowed.
Keep organization tools Allowed, GitHub unchanged. Re-observe workspace
GitLab both settings and reassess approved workspace-only action with
fresh evidence; do not assume organization policy inheritance. Stop on
any unexpected state; no live denial test. Other 14 connectors, OIDC/PCP
RG01–12 remain HOLD. No API/model call, token, credential, registration,
dispatch or extra spend initiated.

#2310 was still open at pinned main `fe6f5e7aa3885fb0f875a495b77c72f1b564427c`. Append this
deviation to the existing approval PR before merge so its pending approval
is not mistaken for completed intended execution. Observed 24 open PRs
including #2310 itself, nine older handover-only overlap (REVIEW), no other
observed current overlap; census completeness unknown. Docs only, no code
tests or auto-merge.


## 23. PM-036-MISTRAL-OIDC-021 — organization GitLab baseline restored in owner UI (2026-12-25)

Owner reports changing the setting back and provides a new screenshot of
organization GitLab Permissions. Explicit whole-organization labels;
tools Allowed and raw HTTP Allowed are both selected. This matches the
organization baseline observed in §20, resolving the visible scope
deviation in §22 at documentary/UI level. Restoration performed by owner,
not assistant; no independent reload, audit log, effective authorization,
other-workspace impact or runtime access test. No evidence that workspace
raw HTTP changed; its current state remains unknown.

Next read-only checkpoint: navigate by Workspaces in the left navigation,
select Skogssikt AI, then its Connectors tab > GitLab > Permissions. Do not
use the organization Connectors item. Verify the workspace name, explicit
"for this workspace" wording and the workspace-scoped URL; capture both
selected controls before any further mutation. If the UI redirects, scope
is ambiguous, or the observed baseline differs, stop. The workspace-only
approval in §21 is not evidence of execution; keep change HOLD pending
fresh workspace observation and review. GitHub policy/readback and any
other connector decisions remain separate; no OIDC registration,
credential, live tool/API/model invocation, dispatch or extra spend
initiated by assistant. OIDC/PCP RG01–12 HOLD. Six documentary matches, ten
unknown.

Pinned main `fe6f5e7aa3885fb0f875a495b77c72f1b564427c`; #2310 still returned open by
GitHub at preflight. Append the restoration observation to that same
pending PR; 24 observed open PRs including #2310, nine older handover-only
overlap REVIEW, no other observed current overlap, census completeness
unknown. Docs-only append, no new code tests or auto-merge.


## 24. PM-036-MISTRAL-OIDC-022 — approved workspace GitLab tool and raw HTTP blocks observed (2026-12-25)

Owner reports having changed GitLab in Skogssikt AI and supplies two new
screenshots: organization GitLab Permissions shows tool Allowed and raw
HTTP Allowed (explicit whole-organization labels); Skogssikt AI workspace
Permissions, workspace-scoped URL and explicit "for this workspace" text,
shows tool Blocked and raw HTTP Blocked both selected. Both scopes match
the intended §21 target configuration and the restored organization
baseline in §23. Earlier organization deviation and restoration remain
documented. The owner performed the change; the assistant did not. No
claim of independently attested reload, policy inheritance, other-workspace
impact or actual request denial. No GitHub re-observation after this
second pilot yet. Documentary status: intended GitLab settings observed,
final read-only persistence/GitHub comparison pending; no further toggles.

Next read-only checkpoint: revisit/reload workspace GitLab Permissions
and confirm both Blocked; verify organization both Allowed if not already
revisited. Recheck workspace GitHub Permissions Restricted, 19/19 interactive
Blocked and exactly get_commit, get_file_contents, pull_request_read
Allowed of 28 read-only tools, other 25 Blocked. Stop on drift; do not
alter GitHub. Remaining 14 non-GitHub connectors need separate decisions;
no production access test, model/API call, token, credential, registration,
dispatch or extra spend initiated by assistant. OIDC/PCP RG01–12 HOLD;
six documentary matches and ten unknown unchanged pending actual gate
evidence. The screenshots are owner UI evidence, not effective isolation.

Pinned main `fe6f5e7aa3885fb0f875a495b77c72f1b564427c`; #2310 still returned open.
Append to the same PR, 24 observed open PRs including #2310, nine older
handover-only overlap REVIEW, no other observed current overlap or missing
known list; completeness unknown. Docs only, no new code tests or auto-merge.


## 25. PM-036-MISTRAL-OIDC-023 — GitLab post-change repeated UI observation (2026-12-25)

#2310 verified merged at `a763d9300b503247426864e7d08fa858e2d7fd15`. Owner provides two new
GitLab Permissions screenshots in response to the requested recheck:
workspace Skogssikt AI, explicit workspace-scoped URL and wording, tool
Blocked/raw HTTP Blocked; organization page explicit whole-organization
wording, tool Allowed/raw HTTP Allowed. Both match §24; repeated UI
observation supports persistence of the intended workspace-only policy and
restored organization baseline. A browser reload itself, audit log and
effective authorization are not independently attested. No new mutation
reported or initiated by assistant. No proof of runtime denial or isolation
of all other connectors. GitHub has not been re-observed after the raw HTTP
pilot: the two current screenshots are GitLab, not GitHub.

Next and only portal checkpoint before closing the documentary pilot:
read-only workspace GitHub Permissions, Restricted, all 19 interactive
tools Blocked and exactly get_commit/get_file_contents/pull_request_read
Allowed of 28 read-only tools, remaining 25 Blocked; stop on drift, no
permission changes. Once observed, propose a separate owner-approved
workspace-only plan for the 14 other non-GitHub/non-GitLab connectors from
the prior census (do not assume their connection status or exact policy
from old evidence); no organization settings, bulk actions or live calls.
The OIDC repo/branch/workflow claim binding, effective Member scope,
credential exchange, budget enforcement and synthetic communication
remain separate unverified gates. No Mistral API/model invocation, token,
registration, credential, dispatch or extra spend initiated by assistant;
OIDC/PCP RG01–12 HOLD, six documentary matches and ten unknown unchanged.

Preflight 23 observed open PRs with direct state/head/file-list checks,
nine older handover-only overlap REVIEW, no observed current overlap or
missing known list; completeness unknown. New docs-only append on fresh
main, no code or new tests, no auto-merge.


## 26. PM-036-MISTRAL-OIDC-024 — GitHub comparison complete and remaining connector plan (2026-12-25)

#2311 verified merged at `4bb1650d2b67f74ce1b1734414d6db6d4b7c834e`. Five new owner UI screenshots:
organization GitHub Permissions Allowed, explicit whole-organization scope;
workspace Skogssikt AI catalog lists 16 Featured entries, GitLab
Permissions/HTTP proxy both Blocked, all other entries Permissions Allowed,
HTTP proxy dash for all except GitLab. Catalog GitHub summary says Allowed
while its detailed workspace Permissions screen explicitly selects
Restricted. Record both; do not infer effective policy from the summary,
or attempt to change organization or workspace GitHub to reconcile UI
labels. Detailed GitHub screenshots match §7 and §19: Interactive group
19 Blocked; 13 full rows in first detail and 7 in next with push_files
overlap => 19 unique Blocked. Read-only group 28 Mixed; 14 rows in middle,
18 in bottom with list_branches, list_commits, list_issue_fields and
list_issue_types overlap => 28 unique; only get_commit, get_file_contents,
pull_request_read Allowed, 25 Blocked. Total 47, 3 Allowed/44 Blocked.
This completes the intended GitLab pilot documentary comparison at UI
level; no runtime denial, independent scope enforcement, App-installation
permission change, credentials or audit log verified. The prior broad
GitHub App grant and public-read exception remain relevant. No new
permission change reported or initiated by assistant.

Remaining 14 workspace catalog entries all display Allowed and HTTP proxy
dash; dash does not prove a separate HTTP path is absent or blocked.
Prior §16 shows zero connected users for each at organization level, not
proof of no shared/other credentials or dependencies. Fresh workspace
connection status and dependency check needed per connector, no opening
data or accounts. Proposed deny-by-default batches, for owner decision
(not authorized or applied):
- A (1) payments: Stripe.
- B (4) messages: Gmail, Outlook, Slack, Teams.
- C (4) documents/data: Box, Google Drive, SharePoint, BigQuery.
- D (3) work management: Atlassian, Linear, Notion.
- E (2) calendars: Google Calendar, Outlook Calendar.

Priority grouping is a proposal based on potential data/action sensitivity,
not a measured risk ranking or documented lack of business need. Retain
GitHub and GitLab as currently observed. First obtain owner decision for
the plan and first batch only; if approved, inspect each connector's
workspace Connections and Permissions without reading user data; confirm
no dependency or unexpected connection and explicit workspace scope and
baseline; change only the tool policy to Blocked if separately approved.
If a separate raw HTTP option is present, do not toggle it without
explicit scope-specific approval; dash is not proof of denial. Check
post-change UI/revisit, and organization policy unchanged; stop on drift,
ambiguous scope, dependency, unknown connection, redirect or permission
mismatch; no bulk actions, account disconnects, live tool/API/model,
token, registration, credential, dispatch or extra spend. Owner review of
each batch before the next. First suggested checkpoint Stripe; current
project payment design remains deferred, not evidence that Stripe has no
actual Mistral dependency. Banner again announces 2027-01-06 workspace
connection scoping; recheck after change rather than assuming migration.
OIDC/PCP RG01–12 HOLD; six documentary matches and ten unknown unchanged,
including effective scope and budget enforcement. No live access test.

Preflight 24 observed open PRs with direct state/head/file-list checks;
#2312 current central handover overlap HOLD, nine older handover-only
overlap REVIEW, census completeness unknown. Preserve append-only candidate;
no PR publication until terminal #2312 and fresh main/preflight.

Publication preflight supersedes earlier HOLD: #2312 verified merged;
fresh main `08ce98b99ee29ea39e042874ff90d66ceb644e7d`, 23 observed open PRs with state/head/file-list checks,
nine older handover-only overlap REVIEW, no observed current overlap or missing
known list; completeness unknown. New main prefix retained; docs-only append.


## 27. PM-036-MISTRAL-OIDC-025 — Stripe batch A read-only readiness checkpoint (2026-12-25)

#2313 verified merged at `3af18781ba6bfb0cf92eedf405eff924a880321a`. Owner requested continuation
of the development plan. Treat this as proceeding with the read-only
first batch checkpoint; not a new unconditional authorization for a
permission mutation, other batches, or a provider action. Search for
Stripe in the three mandatory status documents on pinned main: one
matching line in AI_HANDOVER (the §26 connector proposal), zero in
SKOGSKOLL_SOURCE_STATUS and zero in SKOGSKOLL_DATA_OVERVIEW. No documented
operational Stripe dependency identified in this limited corpus; not a
complete repository, connected-account, deployed workload or dependency
census. The current payment integration remains future planning; do not
infer absence of actual Mistral Stripe access. §26 observed workspace
catalog Stripe Allowed/HTTP dash, earlier §16 organization zero connected
users; these are prior screenshots and not fresh Stripe-specific connection
or permission evidence.

Owner read-only checkpoint: navigate by Workspaces > Skogssikt AI >
Connectors > Stripe (not organization Connectors). Observe workspace
header, workspace-scoped URL and Permissions explicit workspace wording
and selected policy; capture the Connections list/count only (no connect,
test, open account details, tokens, customer or payment data). Mask any
personal/account identifiers. Identify any connected account, dependency
or separate HTTP control; do not infer HTTP denial from a dash. If
scope unclear, connection present/unknown, dependency or unexpected policy,
HOLD and review. If the detailed view confirms workspace Allowed and no
known dependency/connection, propose one separate explicit owner approval
to set only workspace Stripe tool policy Blocked. No raw HTTP toggle,
account disconnection, organization/GitHub/GitLab changes, bulk operation
or subsequent batches under this checkpoint. After any separately
authorized change, observe workspace Blocked, organization unchanged and
GitHub unchanged. No live connector invocation, Mistral API/model,
token, registration, credential, dispatch or extra spend initiated.
OIDC/PCP RG01–12 HOLD, six documentary matches and ten unknown unchanged.
No Mistral admin connector in available tools; owner controls portal.

Preflight 23 observed open PRs with direct state/head/file-list checks,
nine older handover-only overlap REVIEW, no observed current overlap
or missing known list; completeness unknown. Docs-only append, no code
tests or auto-merge.


## 28. PM-036-MISTRAL-OIDC-026 — Stripe workspace read-only evidence and proposed tool block (2026-12-25)

#2315 verified merged at `692817ba6f81569e1f19f2a3a205b14f6f3e9e98`. Two new owner screenshots:
Skogssikt AI workspace name, workspace-scoped URL and Permissions text
explicit "for this workspace"; Stripe tool policy Allowed selected,
Restricted appears disabled, Blocked available; no separate raw HTTP
control visible in the supplied view. Connections tab displays
"No connections yet" and Connect button, zero displayed connections.
No connection action or user/payment data opened in the supplied evidence.
This corroborates prior organization zero connected users and limited
dependency search in §27, not proof of no other credential, shared
access, runtime reach or actual dependency. No fresh organization Stripe
detail observation in these screenshots; prior organization catalog
Allowed only. Do not infer HTTP denial from absent control or catalog dash.

Propose separate explicit owner approval for one change only: Stripe tool
Allowed to Blocked in Skogssikt AI, conditional on owner confirmation of
no known dependent workload, fresh scope/selection still matching and
read-only organization Stripe baseline (Allowed as expected; stop if
different). No raw HTTP change, organization permission change, Connect,
account disconnection, GitHub/GitLab change, other connector or live
request. After approval and owner execution, revisit/reload workspace
Permissions, confirm Blocked and Connections still empty, read-only
organization Stripe policy unchanged, and check workspace GitHub detailed
Restricted policy remains as §26 (three exact allowed and 19 interactive
blocked); stop on unexpected scope or drift. No bulk action. Separate
owner review before proceeding to batch B. Status UI PREFLIGHT OBSERVED /
BLOCK APPROVAL PENDING, actual denial untested. No Mistral API/model,
token, registration, credential, dispatch or extra spend initiated by
assistant. OIDC/PCP RG01–12 HOLD; six documentary matches and ten unknown
unchanged.

Preflight 24 observed open PRs with direct state/head/file-list checks;
#2314 active central handover overlap HOLD, nine older handover-only
overlap REVIEW, completeness unknown. Append-only candidate preserved
until #2314 terminal and fresh main/preflight. Docs only, no code tests
or auto-merge.


## 29. PM-036-MISTRAL-OIDC-027 — approved Stripe workspace tool block observed (2026-12-25)

Owner explicitly approved the conditional scope of §28 and provided a
new screenshot of Stripe Permissions showing Skogssikt AI workspace name,
workspace-scoped URL and explicit "for this workspace" text, tool Blocked
selected. This matches the target policy. Owner action observed in UI,
not performed by assistant. Earlier Connections screenshot showed zero
displayed connections; current post-change Connections and organization
Stripe detail are not yet re-observed, no direct attestation of the
pre-change organization detail or dependency condition beyond the prior
limited documentary checks and conditional owner approval. Do not claim
full completion or effective denial. No separate HTTP control shown;
no HTTP-path enforcement inference.

Next read-only: revisit/reload workspace Stripe Permissions and
Connections; verify Blocked and empty list. Observe organization Stripe
Permissions Allowed without changes (compare earlier catalog baseline),
then recheck workspace GitHub detailed Restricted, exact three read tools
Allowed, other 25 read-only and 19 interactive Blocked. Stop on drift or
unexpected connections; do not change another setting. Batch A UI target
observed, final comparison pending. Batch B remains separate owner
review/approval. No Mistral API/model invocation, token, registration,
credential, dispatch, spend or permission mutation initiated by assistant;
no customer/payment data, no actual denial test. OIDC/PCP RG01–12 HOLD,
six documentary matches and ten unknown unchanged.

Preflight 24 observed open PRs, #2314 current handover overlap HOLD, nine
older handover-only overlap REVIEW, completeness unknown. Append to
existing candidate; wait for #2314 terminal and fresh main/preflight.


## 30. PM-036-MISTRAL-OIDC-028 — Stripe workspace repeated observation (2026-12-25)

Two additional owner screenshots show Skogssikt AI workspace name and
workspace-scoped Stripe URLs: Permissions tool Blocked is selected;
Connections displays "No connections yet". This is a repeated UI
observation of the target and zero displayed connections after the
approved action. Reload execution and runtime enforcement are not
independently attested. No new connection or separate HTTP control shown.
No claim of organization-policy preservation from these images alone.

Remaining read-only comparison: organization Stripe Permissions Allowed
(expected from prior catalog; no change); workspace GitHub detailed
Restricted with exact get_commit, get_file_contents, pull_request_read
Allowed; other 25 read-only and 19 interactive tools Blocked. Stop on
unexpected state. Batch A UI target and empty connection view re-observed,
closeout comparison pending. Batch B remains separate owner decision.
No Connect, policy change, customer/payment data, live denial test,
Mistral API/model invocation, token, credential, registration, dispatch
or extra spend initiated by assistant. OIDC/PCP RG01–12 HOLD; six
documentary matches and ten unknown unchanged.

#2314 verified merged; refreshed main at c79bf948ba776a2a26ca2dc6be6433468dba7dbb, all three project
status documents and this readiness document fetched. 23 observed open PRs
with direct state/head/file-list checks; nine older handover-only overlap
REVIEW, no observed current overlap or missing known list; completeness
unknown. Prior HOLD in §§28–29 superseded for this docs-only publication
preflight; append historical candidate to fresh main, preserve intervening
changes. No code tests or auto-merge.


## 31. PM-036-MISTRAL-OIDC-029 — Stripe scope comparison and bounded GitHub recheck (2026-12-25)

#2316 verified merged (345496249041a760a56bcb28aad2bccfd73c6eaf); latest pinned main
3cc3c9bd9b8c7c814049094a58133c18fc65ba48. Three new owner images: workspace Stripe Permissions explicitly
Blocked, organization Stripe Permissions explicitly Allowed for whole
organization, and GitHub workspace middle read-only group (28 Mixed).
The first two match intended scope and previous organization catalog
baseline. Together with §30 zero displayed connections, the Stripe
scope/connection UI observations are complete. No independent proof of
absence of intervening changes, runtime denial, or reload/audit evidence.
The GitHub middle screenshot shows 20 complete read-only rows from
get_commit through pull_request_read: 3 Allowed (get_commit,
get_file_contents, pull_request_read) and 17 Blocked; matches §26 for
those rows. The remaining 8 read-only rows and interactive group header
and complete 19 rows are not freshly shown (one cropped interactive row
does not establish group status). §26 remains the prior full observation;
current detailed Restricted selection and complete 47-tool comparison
not fully re-attested. No discrepancy in supplied rows. Batch A Stripe
scope UI complete, GitHub collateral recheck partial; no permission
mutation until remainder confirmed. Only two additional GitHub images
needed: top with Restricted and Interactive tools 19 Blocked group;
bottom from pull_request_read through ui_get, with final eight read-only
rows Blocked. If group header not clearly Blocked, obtain full list;
stop on drift. No need to recapture matching Stripe or middle GitHub views.

Batch B next: Gmail, Outlook, Slack, Teams (proposal from §26). Prepare
read-only workspace Permissions and connection counts per connector,
compare organization-level permission baseline read-only, and obtain
owner confirmation of no dependent workload. Previous zero connected
users/catalog Allowed are historical, not proof of no access/dependency.
Inspect only configuration; no data, login, Connect, raw HTTP toggle,
account disconnection or permission mutation. Because communications
may be used by other project workflows (including separate integrations),
do not generalize from connector inventory or name matches. Preserve
ChatGPT/GitHub/other service integrations. On unknown or nonzero
connection, dependency, unexpected policy or unclear scope, stop that
connector for review. After complete GitHub collateral recheck and
individual baseline/dependency evidence, propose separate explicit
owner approval for one or more specifically identified workspace-only
blocks; no bulk changes or organization updates. No live Mistral
API/model, token, credential, registration, dispatch or spend initiated.
OIDC/PCP RG01–12 HOLD; six documentary matches and ten unknown unchanged.

Publication preflight: latest three status documents and readiness
fetched; #2317 terminal merged, 23 directly observed open PRs, nine older
handover-only overlaps REVIEW, no observed current overlap or missing
known list; completeness unknown. Docs-only append, no code tests or
auto-merge.


## 32. PM-036-MISTRAL-OIDC-030 — complete GitHub collateral UI recheck and batch B read-only checkpoint (2026-12-25)

#2318 verified merged; pinned main 1e60506377f86ee2136fbdc59f614e085800b638. Four owner UI images
explicitly in Skogssikt AI workspace GitHub connector. Connections shows
one default User connection marked Valid, "Last verified just now". This
is provider UI metadata, not our invocation, proof of service-account
identity, credential scope, token validity at use, or independent runtime
verification. Do not reconnect or revoke. No account identifiers retained.
Permissions top explicitly Restricted; interactive group 19 Blocked;
13 visible rows in first view and 7 in next with push_files overlap,
19 unique all Blocked. Read-only group 28 Mixed; 14 rows in middle and
18 at bottom, with four overlaps (list_branches, list_commits,
list_issue_fields, list_issue_types), 28 unique; only get_commit,
get_file_contents, pull_request_read Allowed; 25 Blocked. Total 47,
3 Allowed and 44 Blocked. Matches §26, completes §31 collateral recheck.
Together with §§30–31 Stripe Blocked in workspace, empty Connections,
organization Allowed, batch A documentary UI comparison complete. No
claim of effective denial, broad GitHub App scope reduction, repository
boundary enforcement, organization policy recheck beyond earlier images,
OIDC readiness, or audit proof. No provider invocation by assistant.

Batch B read-only checkpoint (no mutation): Gmail, Outlook, Slack, Teams.
Search pinned three status documents for exact words (case-insensitive):
Gmail 6 handover lines and 1 each source/data overview; Outlook 2 handover,
Slack 4 handover, Teams 2 handover; note counts include prior connector
planning. Gmail mentions original SIS correspondence and proposed email
adapter with real-access HOLD; these establish project email relevance,
not a Mistral connector dependency. Outlook, Slack and Teams hits are
connector planning/Slack migration exception, not evidence of no actual
workload. Limited corpus only; no mailbox, logs or account data accessed.
Preserve separate ChatGPT/Gmail and existing project workflows. Owner
inspect only workspace Connections count and Permissions for each
connector, plus organization Permissions baseline (explicit whole org
scope), note any separate HTTP control without toggling. Use no Connect,
permissions changes, data reads, account details, disconnect, live test,
credential, dispatch, token or model calls. Mask identifiers if present.
Owner confirm no known Mistral-workspace dependency individually; if
connected, unknown, dependent or unexpected scope/policy, stop that item.
After observations propose separate explicit approval for each eligible
workspace tool block, no organization or bulk mutation. Gmail first as
it has documented project relevance; inspect without touching separate
ChatGPT Gmail integration. No cost or API activation. OIDC/PCP RG01–12
HOLD; six documentary matches and ten unknown unchanged.

Preflight 24 observed open PRs with direct state/head/file-list checks;
#2319 current central handover overlap HOLD, nine older handover-only
REVIEW, census completeness unknown. Preserve append-only candidate;
await terminal #2319 and fresh main/preflight before opening PR. Docs-only,
no code tests or auto-merge.

Publication preflight supersedes earlier HOLD: #2319 verified merged,
fresh main d81e8d8648b16d289dc9ff8665643f8227228f81; all three status documents and readiness re-fetched.
23 observed open PRs, nine older handover-only overlaps REVIEW, no
observed current overlap or missing known list; completeness unknown.
Preserve intervening PM-035 append, no auto-merge.


## 33. PM-036-MISTRAL-OIDC-031 — Gmail batch B workspace read-only evidence (2026-12-25)

#2320 verified merged; pinned main a8e0f9468b08f7b62b08ba013820bd1bed24f755. Three owner images:
Skogssikt AI workspace Gmail Permissions explicitly Allowed for this
workspace, Restricted appears disabled, Blocked available; Connections
shows "No connections yet" (zero displayed); organization Gmail
Permissions explicitly Allowed for whole organization. No separate raw
HTTP control is visible in the supplied views; do not infer HTTP denial.
Connector description says read and send emails. No account data, mail,
credential or connection action shown. Prior §32 establishes project
Gmail relevance (SIS correspondence and future email adapter), not a
Mistral dependency. Zero displayed connections is not proof of no other
access, shared credentials or actual dependencies. Owner dependency
confirmation and explicit policy-change approval remain pending.

Propose one conditional owner action only: if owner confirms no known
Mistral-workspace Gmail-dependent workflow and fresh scope/selection
still matches, set the Gmail tool policy Allowed to Blocked only in
Skogssikt AI workspace. Preserve organization Allowed, existing separate
ChatGPT Gmail integration, Google OAuth/account settings, GitHub/GitLab,
Stripe and other connectors. No Connect/revoke/disconnect/HTTP toggle,
mail read/send, credential, token, model/API invocation, dispatch or cost.
After separate approval and owner execution, re-observe workspace Blocked,
Connections empty and organization Allowed, and compare GitHub detailed
Restricted baseline (3 exact Allowed, 44 Blocked); stop if drift or
unexpected dependency. No claim of actual runtime denial. Next Outlook
read-only only after Gmail checkpoint review; no bulk approval. OIDC/PCP
RG01–12 HOLD, six documentary matches and ten unknown unchanged.

Preflight 24 observed open PRs with direct state/head/file-list checks;
#2321 current central handover overlap HOLD, nine older handover-only
REVIEW, census completeness unknown. Preserve append-only candidate;
await terminal #2321 and fresh main/preflight before opening PR. Docs-only,
no code tests or auto-merge.


## 34. PM-036-MISTRAL-OIDC-032 — owner conditionally approves Gmail workspace tool block (2026-12-25)

Owner reply "jag godkänner" to §33 conditional proposal. Approval covers
only Gmail tool Allowed to Blocked in Skogssikt AI workspace if owner
knows of no Mistral-workspace Gmail dependency and fresh scope, current
Allowed selection and empty Connections still match. No independent
attestation of dependency absence; if uncertain or changed, stop.
Owner performs portal operation; no Mistral admin mutation by assistant.
Preserve organization Allowed, ChatGPT Gmail and Google account/OAuth
settings, all other connectors and raw HTTP. No Connect, disconnect,
revoke, email, live denial test, token, API/model, dispatch or spend.
After action collect workspace Blocked, empty Connections, organization
Allowed; then compare GitHub detailed Restricted baseline (three exact
Allowed, 44 Blocked). No completion or effective denial claim before
observation. Outlook remains next read-only checkpoint after review.
OIDC/PCP RG01–12 HOLD, six documentary matches and ten unknown unchanged.
Fresh main a8e0f9468b08f7b62b08ba013820bd1bed24f755, mandatory status documents and readiness fetched;
#2321 still open active handover overlap, 24 observed open PRs, nine older
handover-only REVIEW, completeness unknown. Preserve candidate branch;
wait for terminal and fresh main/preflight before PR. Docs only.

Publication preflight supersedes earlier HOLD: #2321 verified merged,
fresh main 073d4d0d2d48e9ec64f337be3f2a3194092abbd2; all three status documents and readiness re-fetched.
23 observed open PRs, nine older handover-only overlaps REVIEW, no
observed current overlap or missing known list; completeness unknown.
Preserve intervening append, no auto-merge.


## 35. PM-036-MISTRAL-OIDC-033 — approved Gmail workspace block observed (2026-12-25)

#2322 verified merged (da6ddf5d9ebf45912758ff8b7d320555461c5293); pinned main
da6ddf5d9ebf45912758ff8b7d320555461c5293. New owner screenshot shows Skogssikt AI workspace name,
workspace-scoped Gmail URL and explicit "for this workspace" text;
Blocked selected, Allowed not selected, Restricted appears disabled.
Target of §34 owner-approved conditional action observed in UI. Owner
performed action, not assistant. Dependency condition and immediate
pre-change selection not independently attested beyond §33 evidence and
conditional approval. No separate HTTP control visible, no HTTP denial
inferred. Post-change connection count, organization baseline and GitHub
comparison remain pending. No claim of actual denial, independence or
absence of intervening changes.

Next read-only: revisit/reload Gmail workspace Permissions Blocked and
Connections "No connections yet"; organization Gmail Allowed; check
GitHub workspace detailed Restricted, interactive group 19 Blocked and
read-only 28 with get_commit/get_file_contents/pull_request_read Allowed
and other 25 Blocked. Stop on drift or unexpected connection. No account,
mail, Connect, revoke, disconnect, Google OAuth, raw HTTP or permissions
changes; preserve separate ChatGPT Gmail and other connectors. After
Gmail UI comparison, Outlook read-only next. No Mistral API/model, token,
credential, dispatch, spend or live denial test initiated by assistant.
OIDC/PCP RG01–12 HOLD, six documentary matches and ten unknown unchanged.

Preflight: 23 observed open PRs with direct state/head/file-list checks;
nine older handover-only overlap REVIEW, no observed current overlap or
missing known list, completeness unknown. Three status documents and
readiness fetched. Docs-only append, no code tests or auto-merge.

Publication recheck: #2323 appeared after initial census and is open
with a current AI_HANDOVER overlap. HOLD; preserve candidate branch,
wait for terminal #2323 and fresh main/preflight before PR.

Publication preflight supersedes earlier HOLD: #2323 verified merged,
fresh main 760f9888b91c65b46042936614b9c989d3f456c0; all three status documents and readiness re-fetched.
23 observed open PRs, nine older handover-only overlaps REVIEW, no
observed current overlap or missing known list; completeness unknown.
Preserve intervening append, no auto-merge.


## 36. PM-036-MISTRAL-OIDC-034 — Gmail workspace and organization scope comparison (2026-12-25)

#2324 verified merged (fc3df9870bb56a6f6560d933694ecaa965ebdb64); pinned main
fc3df9870bb56a6f6560d933694ecaa965ebdb64. Three additional owner screenshots: Gmail workspace explicit
Skogssikt AI scope and Blocked selected; workspace Connections shows
"No connections yet" (zero displayed); organization Permissions explicit
whole organization Allowed selected. These match §§33–35 intended scope
and pre-change organization detail. Gmail scope/connection UI comparison
complete, repeated Blocked after approved action. No separately visible
raw HTTP control, no independent reload/audit proof or runtime denial,
no assertion of all effective access/dependencies or intervening state.
No mailbox/account data or Connect action shown. GitHub is not in these
three images: §32 prior full comparison remains valid historical evidence,
post-Gmail collateral recheck remains pending. No new mutation until
GitHub workspace detailed Restricted, 19 interactive Blocked, 28 read-only
with exactly get_commit/get_file_contents/pull_request_read Allowed and
25 Blocked re-observed; stop on drift. No further Gmail screenshots
needed. Outlook next read-only checkpoint after review; no other
permission changes, organization updates, Google OAuth, ChatGPT Gmail,
Connect/revoke/disconnect/HTTP, mail, live denial test, API/model, token,
credential, dispatch or spend initiated. OIDC/PCP RG01–12 HOLD; six
documentary matches and ten unknown unchanged.

Preflight: 24 observed open PRs with direct state/head/file-list checks;
#2325 active central handover overlap HOLD, nine older handover-only
REVIEW, completeness unknown. Three status documents and readiness
fetched. Preserve append-only candidate; wait for terminal #2325 and
fresh main/preflight before PR. Docs-only, no code tests or auto-merge.


## 37. PM-036-MISTRAL-OIDC-035 — GitHub partial collateral and Outlook read-only baseline (2026-12-25)

Seven new owner images. GitHub organization Permissions Allowed and one
default User connection marked Valid (relative verification age shown);
workspace also one default User Valid (Last verified just now). These
are UI labels, not independent token/identity/repository/runtime proof;
no user name retained. Workspace detailed Permissions explicitly
Restricted; Interactive tools 19 group Blocked, 13 visible individual
rows all Blocked. Remaining six interactive rows are not individually
re-shown but the group header is clear. No current read-only rows shown;
§32 prior full comparison (3 Allowed/44 Blocked) is historical. Post-
Gmail collateral comparison still lacks fresh confirmation of 28 read-only
rows. No discrepancy in supplied evidence. No more Gmail or GitHub top/
connection images required. Obtain remaining read-only list images or
explicit owner read-only observation of all 28 and exact selected three
(get_commit, get_file_contents, pull_request_read); distinguish owner
attestation from screenshot evidence; stop on drift. Mutation gate HOLD
until this confirmation, not a new whole-list screenshot demand.

Outlook three owner images: Skogssikt AI workspace explicit Allowed,
Restricted appears disabled, Blocked available; Connections "No
connections yet" (zero displayed); organization Permissions explicit
whole organization Allowed. No separate HTTP control visible; no denial
inferred. Outlook description read/send email; no mail/account data or
connection action shown. Read-only preflight received alongside GitHub,
no actual policy change. Prior §32 word search limited; does not establish
lack of dependency. Propose separate owner approval only if no known
Mistral workspace Outlook-dependent workload, fresh scope/Allowed/empty
Connections still match and collateral GitHub read-only confirmation
complete. Change only Outlook tool policy to Blocked in Skogssikt AI;
preserve organization Allowed, existing Microsoft/ChatGPT integrations,
Outlook Calendar (separate connector), GitHub, Gmail and others. No
Connect/revoke/disconnect/HTTP/mail/Google or Microsoft account changes,
API/model/token/credential/dispatch/spend/live-denial. After approved
owner change observe workspace Blocked, empty Connections, org Allowed
and collateral GitHub check. Slack/Teams separate, no bulk action.
OIDC/PCP RG01–12 HOLD; six documentary matches and ten unknown unchanged.

Publication preflight supersedes §36 HOLD: #2325 confirmed merged;
reported #2335 not found (404), do not assert merge. Main dd52e1919f3054dfda57b41f05c2008b452ad7e7;
three mandatory status documents plus readiness fetched; 23 observed
open PRs, nine older handover-only overlap REVIEW, no observed current
overlap or missing known list; completeness unknown. Preserve
intervening append. Docs-only, no code tests or auto-merge.


## 38. PM-036-MISTRAL-OIDC-036 — Outlook conditional approval and organization scope stop (2026-12-25)

#2326 verified merged (b0dfd9d660142a49ce1f74579bb11632a0f95488); pinned main
b0dfd9d660142a49ce1f74579bb11632a0f95488. Owner reply "jag godkänner" to conditional workspace-only
Outlook proposal in §37. No separate current GitHub read-only 28
confirmation supplied, no independent dependency attestation. One new
screenshot explicitly organization-level Outlook Permissions (organization
URL, whole organization text, no workspace header), Blocked selected.
Contradicts §37 baseline organization Allowed and approved workspace-only
scope. This is a scope deviation observation, not evidence that the
workspace tool setting was changed. Do not infer cross-workspace impact,
actual denial, actor, or effective runtime access. STOP all further
connector changes. No assistant portal mutation.

Owner recovery recommendation: confirm whether this organization change
was accidental and no other intentional concurrent policy change; if so,
restore only organization Outlook tool policy to previous Allowed at
same organization page, then provide screenshot with explicit whole
organization Allowed. If uncertain, do not toggle; investigate with owner.
After restoration inspect workspace Skogssikt AI Outlook Permissions and
Connections read-only; verify scope and baseline (Allowed, zero shown)
or stop on drift. Complete pending GitHub 28 read-only comparison by
explicit owner observation or screenshots (exact three Allowed:
get_commit/get_file_contents/pull_request_read; 25 Blocked). Only after
scope recovery and confirmation of no known Outlook dependency and fresh
baseline may owner proceed with workspace-only approved action; separate
renewed review before mutation due to scope deviation. No organization
block approval; no Outlook Calendar, other integrations, account access,
Connect/revoke/disconnect/HTTP/mail, API/model/token/credential/dispatch/
spend or live denial test. Slack/Teams HOLD. OIDC/PCP RG01–12 HOLD; six
documentary matches and ten unknown unchanged.

Preflight: 23 observed open PRs with direct state/head/file-list checks;
nine older handover-only overlap REVIEW, no observed current overlap or
missing known list; completeness unknown. Three status documents and
readiness fetched. Docs-only append, no code tests or auto-merge.


## 39. PM-036-MISTRAL-OIDC-037 — Outlook organization restoration and workspace block observed (2026-12-25)

#2327 verified merged; pinned main 55ec091b98d7b0175822a1285eb132ca63376ce7. Two new owner screenshots:
(1) Outlook organization Permissions, explicit whole organization and
organization URL, Allowed selected and Saved visible; (2) Skogssikt AI
workspace Outlook Permissions, explicit this workspace and workspace URL,
Blocked selected. These are separate UI observations matching the desired
scope split of §37 and correcting the organization deviation in §38.
No assistant portal mutation. The workspace target is already observed;
do not repeat or undo it merely to obtain evidence. The renewed review
before workspace mutation requested by §38, accidental-change confirmation,
no-known-dependency attestation and fresh GitHub 28 comparison were not
supplied before the observed state; do not mark these gates satisfied.
No independent reload/audit, effective runtime denial, impact assessment,
connection-count recheck or proof of simultaneous state inferred.

HOLD further connector changes. Obtain read-only Outlook workspace
Connections (expected No connections yet / zero displayed), verify
organization Allowed remains after the workspace change, and obtain owner
confirmation of the scope correction, any intentional concurrent change
and no known Mistral Outlook-dependent workload. Complete pending GitHub
workspace read-only 28 comparison: exactly get_commit, get_file_contents,
pull_request_read Allowed, other 25 Blocked; explicit owner observation
or screenshots accepted, distinguish evidence type. Prior GitHub interactive
19 group Blocked and Restricted are historical collateral observations.
Stop on drift, connection or dependency; no repeat toggles and no other
policy change pending review. Slack/Teams HOLD; Outlook Calendar separate.
No Connect/revoke/disconnect/HTTP/mail/account/API/model/token/credential/
dispatch/spend/live-denial initiated. OIDC/PCP RG01–12 HOLD; six documentary
matches and ten unknown unchanged.

Preflight: 23 observed open PRs with direct state/head/file-list checks;
nine older handover-only overlap REVIEW, no observed current overlap or
missing known list; completeness unknown. Three status documents and
readiness fetched. Docs-only append, no code tests or auto-merge.


## 40. PM-036-MISTRAL-OIDC-038 — Outlook workspace connection recheck (2026-12-25)

#2328 verified merged (4a6b939b3d9238ad8f999ad2de78ad85b73d53a6); pinned main 4a6b939b3d9238ad8f999ad2de78ad85b73d53a6.
Three new owner screenshots, all explicitly scoped to Skogssikt AI:
Overview reports Access Organization, Authentication OAuth2, Origin
Featured, Capabilities dash, and "You're not connected" / need to connect
to see tools; Permissions explicitly says this workspace and Blocked is
selected; Connections says "No connections yet" (zero displayed).
Overview's Access Organization metadata is not the organization Permissions
selection. Repeat workspace block and zero displayed connections now
observed, matching §37 baseline and §39 target. No Connect needed or
approved. These are UI observations, not proof of no other organization
connections, all effective access, OAuth revocation, actual runtime denial,
independent reload, audit or dependency absence. No mailbox data shown.

No new organization Permissions screenshot: §39 Allowed/Saved is the last
organization-level observation, not a post-workspace recheck. Outstanding
read-only items can be consolidated in one owner response: confirm current
organization Outlook Allowed after workspace block, prior scope correction
and whether any other intentional concurrent policy change occurred;
confirm no known Mistral Outlook-dependent workload; confirm all GitHub
workspace read-only 28 rows, exactly get_commit, get_file_contents and
pull_request_read Allowed, other 25 Blocked (owner attestation or images,
label evidence type). No more Outlook workspace Overview/Permissions/
Connections images requested unless drift occurs. Retain §39 pre-action
condition gap, no retroactive approval. HOLD further connector changes
including Slack/Teams until comparison reviewed; stop on drift/dependency.
Outlook Calendar separate. No assistant portal mutation, Connect/revoke/
disconnect/HTTP/mail/account/API/model/token/credential/dispatch/spend/
live-denial initiated. OIDC/PCP RG01–12 HOLD; six documentary matches and
ten unknown unchanged.

Preflight: all three status documents plus readiness fetched; 23 observed
open PRs with direct state/head/file-list checks; nine older handover-only
REVIEW, no observed current overlap or missing known list; completeness
unknown. Docs-only append, no code tests or auto-merge.


## 41. PM-036-MISTRAL-OIDC-039 — Outlook scope comparison and owner-directed final GitHub recheck (2026-12-25)

#2329 verified merged (49ca2a1e2880a45a9e89b1dd2b44abbc3e6a04bb); pinned main 49ca2a1e2880a45a9e89b1dd2b44abbc3e6a04bb.
Two new owner screenshots: Skogssikt AI workspace Outlook Connections
"No connections yet" (zero displayed) and organization Outlook Permissions
explicit whole organization Allowed. Together with §40 workspace Blocked,
Outlook scope/connection UI comparison is now complete. No new mutation,
no actual runtime denial, independent audit, or dependency absence inferred.
The earlier §38–39 scope deviation and pre-action condition gap remain
historical; explicit no-known-dependency and concurrent-change attestations
not supplied, do not mark them satisfied or retroactively approve action.
No repeat Outlook screenshots or toggles unless drift is suspected.

Owner explicitly changes cadence: GitHub permissions probably unchanged;
review GitHub once after all apps/connections have been reviewed, not after
each unrelated connector change. This is a scheduling decision, not a
fresh GitHub attestation. Supersedes recurring collateral recheck sequencing
in §§32–40; carry pending GitHub comparison as DEFERRED TO FINAL REVIEW.
Before API/live qualification or any GitHub-specific scope/identity change,
complete detailed workspace Restricted / 19 interactive Blocked / 28 read-only
exactly get_commit, get_file_contents, pull_request_read Allowed, other 25
Blocked, connection status and organization baseline. Trigger an earlier
review only on observed/suspected drift, relevant identity/policy/migration
change or a GitHub-dependent live gate, not routine unrelated changes.
Keep prior full UI observations historical; no assumption of effective access.

Resume independent connector read-only inventory, no GitHub recheck between
items. Next Slack and Teams together (remaining batch B): workspace
Permissions and Connections count, organization Permissions baseline,
any separate raw HTTP option, and owner no-known-Mistral-dependency
confirmation per connector. No user/account content or Connect action.
Then batches C (Box, Google Drive, SharePoint, BigQuery), D (Atlassian,
Linear, Notion), E (Google Calendar, Outlook Calendar), as proposed §26.
Group read-only evidence to reduce overhead; per-connector mutation still
requires fresh scope/connection/dependency review and separate explicit
owner approval; no blanket authorization. Pending Outlook dependency/scope
attestations remain open for closure, do not block unrelated read-only
inventory. Stop affected scope on drift, unknown connection, dependency
or ambiguous permission; no organization changes or bulk toggles.
No portal mutation by assistant, Connect/revoke/disconnect/HTTP/mail/account/
API/model/token/credential/dispatch/spend/live-denial. OIDC/PCP RG01–12 HOLD;
six documentary matches and ten unknown unchanged.

Preflight: all three status documents plus readiness fetched; 23 observed
open PRs with direct state/head/file-list checks; nine older handover-only
REVIEW, no observed current overlap or missing known list; completeness
unknown. Docs-only append, no code tests or auto-merge.


## 42. PM-036-MISTRAL-OIDC-040 — connector catalog census and Slack/Teams partial preflight (2026-12-25)

#2330 verified merged (b3d4829b1ddbc3b7e0e000c5273f0d3dc5ace16d); pinned main b3d4829b1ddbc3b7e0e000c5273f0d3dc5ace16d.
Four new owner screenshots: workspace Skogssikt AI catalog and organization
All Connectors catalog, each showing the same 16 Featured entries; individual
Slack and Teams workspace Connections pages explicitly show "No connections
yet" (zero displayed each). No user content or credential values shown.

| Connector | Workspace catalog tool policy | Organization catalog tool policy | Organization connected users displayed | Workspace / organization HTTP proxy catalog |
| --- | --- | --- | ---: | --- |
| Atlassian | Allowed | Allowed | 0 | dash / dash |
| BigQuery | Allowed | Allowed | 0 | dash / dash |
| Box | Allowed | Allowed | 0 | dash / dash |
| GitHub | Allowed (summary only) | Allowed | 1 | dash / dash |
| GitLab | Blocked | Allowed | 0 | Blocked / Allowed |
| Gmail | Blocked | Allowed | 0 | dash / dash |
| Google Calendar | Allowed | Allowed | 0 | dash / dash |
| Google Drive | Allowed | Allowed | 0 | dash / dash |
| Linear | Allowed | Allowed | 0 | dash / dash |
| Notion | Allowed | Allowed | 0 | dash / dash |
| Outlook | Blocked | Allowed | 0 | dash / dash |
| Outlook Calendar | Allowed | Allowed | 0 | dash / dash |
| SharePoint | Allowed | Allowed | 0 | dash / dash |
| Slack | Allowed | Allowed | 0 | dash / dash |
| Stripe | Blocked | Allowed | 0 | dash / dash |
| Teams | Allowed | Allowed | 0 | dash / dash |

Workspace catalog totals: 4 Blocked, 12 Allowed summaries; organization
16 Allowed summaries, GitHub one connected user, other 15 zero displayed.
Counts are catalog metadata, not credentials or connection census for each
workspace. A dash is not proof of no HTTP access/denial. GitHub summary
Allowed versus historical detailed Restricted is the known §26 difference;
no new detailed comparison or drift established, no change to §41 final
review schedule. Both banners repeat 2027-01-06 workspace migration notice;
record as UI-reported planned change, not verified post-migration behavior.
GitLab, Stripe, Gmail, Outlook workspace Blocked re-observed in catalog.

Slack and Teams partial preflight: catalog Allowed on both scopes and
workspace zero connections individually observed, organization 0 connected
users each, HTTP dash. Reuse shared organization catalog as summary-level
baseline for all 16; do not request duplicate catalog images per item.
Before a workspace mutation require each detailed workspace Permissions
selection explicitly scoped to Skogssikt AI, fresh match to zero connections,
owner no-known-Mistral-dependency confirmation and explicit separate approval
for each connector. Organization detail only if scope/summary ambiguity or
needed to resolve discrepancy; no organization changes. No Slack/Teams
mutation approved yet; no-known-dependency not attested. Prior limited
§32 search is not a dependency census. Next capture two workspace Permissions
screens (or explicit scope/selection attestation); owner confirm whether
Slack or Teams needed, then propose workspace-only block for unused eligible
items. Compare after each approved action, can submit both in one evidence
batch; no bulk toggle. Continue C–E read-only inventory in parallel if useful;
reuse catalog baseline, detailed workspace Connections/Permissions and
individual dependency/approval still required. Outstanding Outlook attestations
remain open; no repeat Outlook images or GitHub detail now. No connection,
account or portal mutation by assistant, Connect/revoke/disconnect/HTTP/mail/
API/model/token/credential/dispatch/spend/live-denial. OIDC/PCP RG01–12 HOLD;
six documentary matches and ten unknown unchanged.

Preflight: all three status documents plus readiness fetched; 23 observed
open PRs with direct state/head/file-list checks; nine older handover-only
REVIEW, no observed current overlap or missing known list; completeness
unknown. Docs-only append, no code tests or auto-merge.


## 43. PM-036-MISTRAL-OIDC-041 — Slack/Teams workspace blocks observed and batch C read-only checkpoint (2026-12-25)

#2331 verified merged (304471a3e8bfc379d0b6ce47d6e4b2a3d005a2c8); pinned main 304471a3e8bfc379d0b6ce47d6e4b2a3d005a2c8.
Two owner screenshots explicitly scoped to Skogssikt AI workspace:
Slack Permissions Blocked selected and Saved visible; Teams Permissions
Blocked selected, no Saved label visible. This records observed target
state, not an assistant action. Both contrast with §42 catalog Allowed
baseline; §42 had zero workspace connections individually displayed and
organization Allowed catalog rows. No separate pre-action detailed Allowed
selection, explicit per-connector approval or no-known-dependency attestation
received before the observed state. Retain the evidence gap; no retroactive
approval or assertion of actor/actual changes beyond UI observation. Do not
repeat or undo either block merely to obtain evidence. No claim of actual
runtime denial, separate HTTP control, audited persistence or dependency absence.

For batch B closeout, obtain combined owner read-only confirmation that Slack
and Teams still have zero workspace connections and no known Mistral-workspace
dependency, and one shared organization catalog comparison (Allowed rows)
when convenient; retain previous baseline until then. Include outstanding
Outlook dependency/concurrent-change attestation if known. No duplicate
Slack/Teams Permissions screenshots needed absent drift. Pending checks are
not passed, but do not prevent unrelated read-only inventory. GitHub final
review schedule §41 unchanged; no GitHub detail now.

Batch C read-only checkpoint: Box, Google Drive, SharePoint, BigQuery.
§42 catalogs each Allowed at both scopes, organization zero connected users
and HTTP dash. Counts of matching exact case-insensitive word/phrase lines in
pinned AI_HANDOVER / SOURCE_STATUS / DATA_OVERVIEW respectively: Box 3/1/1
(two planning lines and bounding-box technical reference repeated across docs);
Google Drive 3/0/2 (including NVR manual backup/restore and PM-031 recheck);
SharePoint 2/0/0; BigQuery 2/0/0 (planning references). Limited search, not a
complete dependency or connected-workload census. NVR Google Drive backup is
real project relevance, manual operator workflow per docs, not evidence that
Mistral's Google Drive connector is needed; retain backups, OneDrive, Google
account and other integrations unchanged. Treat Google Drive with particular
care; no reading or listing backup files. For all four, inspect explicit
workspace Permissions and Connections count only; reuse org catalog baseline;
confirm each connector's Mistral-specific dependency/unknowns. No change until
fresh scope/zero/dependency check and separate explicit owner approval for each
eligible workspace-only block. If unsure, dependent or connected, hold that
item. No bulk or organization changes; no Connect, revoke, disconnect, HTTP,
account/content, API/model/token/credential/dispatch/spend/live-denial or portal
mutation by assistant. OIDC/PCP RG01–12 HOLD; six documentary matches and ten
unknown unchanged.

Preflight: all three status documents plus readiness fetched; 23 observed
open PRs with direct state/head/file-list checks; nine older handover-only
REVIEW, no observed current overlap or missing known list; completeness
unknown. Docs-only append, no code tests or auto-merge.


## 44. PM-036-MISTRAL-OIDC-042 — catalog batch C blocks and remaining connector checkpoint (2026-12-25)

#2332 verified merged (e110a26a830196b9c88f12f87222a56b0b734a72); pinned main e110a26a830196b9c88f12f87222a56b0b734a72.
Two new owner screenshots: Skogssikt AI workspace catalog and organization
All Connectors catalog. Both show 16 Featured entries. Workspace now shows
nine Blocked (BigQuery, Box, GitLab, Gmail, Outlook, SharePoint, Slack,
Stripe, Teams) and seven Allowed summaries (Atlassian, GitHub, Google
Calendar, Google Drive, Linear, Notion, Outlook Calendar). Organization
all 16 Allowed, GitHub one connected user and other 15 zero displayed.
GitLab HTTP proxy Blocked workspace/Allowed organization, all others dash.
This matches earlier workspace blocks and additionally shows BigQuery,
Box, SharePoint Blocked against §42 Allowed catalog baseline. Slack/Teams
organization Allowed catalog comparison now supplied. Google Drive remains
Allowed in both catalogs, no need to change until dependency reviewed.
GitHub summary Allowed vs historical detailed Restricted is known §26
and final review remains deferred §41; not fresh detailed evidence. Both
banners repeat scheduled 2027-01-06 change, not post-migration proof.

New batch C block evidence is catalog-level only: no individual detailed
Permissions or workspace Connections screenshots, pre-action dependency
attestations or explicit per-connector approvals supplied. Record target
state as observed, not assistant mutation, verified runtime denial or
retroactive approval. Organization connected-user count zero does not prove
workspace connections zero or absence of dependencies. Do not undo/repeat
blocks merely for evidence. For Box, BigQuery, SharePoint and Slack/Teams
collect remaining workspace detail/connection observations or explicit
owner attestation and no-known-Mistral-dependency confirmation; compare
org catalog already captured. No extra organization screenshots now.
Outlook historical scope/dependency gap remains. Consolidate unresolved
attestations at closeout; unrelated read-only review may proceed.

Remaining read-only inventory can be grouped: Google Drive plus D
(Atlassian, Linear, Notion) and E (Google Calendar, Outlook Calendar).
Pinned status-document exact case-insensitive word/phrase line counts
AI_HANDOVER / SOURCE_STATUS / DATA_OVERVIEW: Atlassian 2/0/0, Linear 6/4/4
(two planning lines and technical non-product uses), Notion 2/0/0, Google
Calendar 2/0/0, Outlook Calendar 6/0/0 (planning/scope separation). Limited
search not a complete dependency census. Preserve actual Google Drive NVR
manual backup and other existing integrations (§43). Explicit workspace
Permissions/Connections inspection or scoped owner observation for each
of six remaining connectors, plus known dependency/unknowns. Only if
fresh scope, zero connections, no known Mistral-specific dependency and
separate explicit approval per connector, consider workspace-only tool
block; no action for unknown/needed/connected cases. No blanket approval;
Google Drive separate decision because documented project relevance.
No portal mutation by assistant, bulk/organization updates, Connect/revoke/
disconnect/HTTP/account/file/calendar content/API/model/token/credential/
dispatch/spend/live-denial. OIDC/PCP RG01–12 HOLD; six documentary matches
and ten unknown unchanged.

Preflight: all three status documents plus readiness fetched; 23 observed
open PRs with direct state/head/file-list checks; nine older handover-only
REVIEW, no observed current overlap or missing known list; completeness
unknown. Docs-only append, no code tests or auto-merge.


## 45. PM-036-MISTRAL-OIDC-043 — fourteen workspace blocks at catalog level and closeout checkpoint (2026-12-25)

#2333 verified merged (d4d376275343732ec3f22f099306e2e1f56a2b92); pinned main d4d376275343732ec3f22f099306e2e1f56a2b92.
Two new owner screenshots show Skogssikt AI workspace and organization
catalogs, 16 Featured entries each. Workspace catalog 14 Blocked:
Atlassian, BigQuery, Box, GitLab, Gmail, Google Calendar, Linear, Notion,
Outlook, Outlook Calendar, SharePoint, Slack, Stripe, Teams. Only GitHub
and Google Drive display Allowed summaries. Compared with §44, additions
to the Blocked rows are Atlassian, Google Calendar, Linear, Notion,
Outlook Calendar. Organization all 16 Allowed, GitHub one connected user,
15 others zero displayed. GitLab HTTP proxy Blocked workspace/Allowed org;
others dash, no HTTP denial inferred. Prior workspace block rows remain
consistent at catalog level. Both banners repeat 2027-01-06 scope change
notice; future behavior not verified.

New D/E blocks are catalog observations only; individual detailed workspace
Permissions, workspace Connections count, separate pre-action approval and
no-known-dependency attestations not supplied. Preserve earlier evidence gaps
from §§38–44. No retrospective approval, no assumption of actor, effective
runtime denial, credential revocation or no dependency. Do not repeat/undo
observed block states for evidence. Organization connected users zero is not
proof of individual workspace connection count. All 16 catalog rows have
now been reviewed; final scope/runtime qualification still open.

Closeout: Google Drive is the outstanding non-GitHub policy decision.
Keep unchanged until explicit workspace Permissions/Connections observation
and Mistral-specific dependency confirmation, especially documented manual
NVR backup (§43). If no connection and no known Mistral use, propose
workspace-only Blocked with separate approval; if needed/unknown, retain and
record exception, no Connect or file access. Preserve actual Google Drive
backup, OneDrive, account and other integrations. No more organization
catalog images required unless change/drift. Collect one grouped owner
attestation (or images where necessary) for remaining blocked connectors:
workspace detailed Blocked/zero connections and no known Mistral-specific
workload, identify any unknown/exception, plus outstanding Outlook scope
and dependency confirmation. Do not backdate approvals. Earlier explicit
scope and connection evidence can be reused where applicable; catalog-only
D/E and C need individual attestation, Slack/Teams post-connection pending.

Stage the single consolidated GitHub detail review per §41 after Drive policy
resolved, or collect read-only evidence alongside Drive review and record it
as pre-closeout until then. Check workspace default connection Valid, explicit
Restricted, all 19 interactive Blocked, all 28 read-only exactly get_commit,
get_file_contents, pull_request_read Allowed and remaining 25 Blocked;
organization Allowed already re-observed at catalog level, detailed check
if ambiguous. GitHub catalog Allowed vs Restricted detail is known §26.
No live/API qualification until reviewed; later workspace migration recheck
separate. No assistant portal mutation, bulk/organization updates, Connect/
revoke/disconnect/HTTP/file/account/API/model/token/credential/dispatch/
spend/live-denial. OIDC/PCP RG01–12 HOLD; six documentary matches and ten
unknown unchanged.

Preflight: all three status documents plus readiness fetched; 23 observed
open PRs with direct state/head/file-list checks; nine older handover-only
REVIEW, no observed current overlap or missing known list; completeness
unknown. Docs-only append, no code tests or auto-merge.


## 46. PM-036-MISTRAL-OIDC-044 — GitHub tool allowlist owner confirmation (2026-12-25)

#2334 verified merged (71ea95e8fa4101259ef54dabd7ceaea902679fa3); pinned main 71ea95e8fa4101259ef54dabd7ceaea902679fa3.
Owner explicitly confirms "bara dessa 3 är allowed i github". New Skogssikt
AI GitHub workspace Permissions screenshot (workspace URL, workspace header)
shows Read-only tools 28 Mixed; 20 named rows visible through
pull_request_read, exactly get_commit, get_file_contents, pull_request_read
Allowed and 17 other visible rows Blocked. Eight read-only rows below crop
and interactive group/top policy not directly visible. Based on owner
confirmation that only these three tools are Allowed in GitHub and prior
full §32 inventory (28 read-only and 19 interactive), documentary tool
allowlist comparison accepted: three Allowed, expected 25 other read-only
and 19 interactive Blocked (44 total), owner-attested beyond crop, not a
fresh image census of all 47. No drift observed. No additional read-only
list screenshots needed for this review. Restricted top selection and
connection Valid were last observed earlier; not newly shown. No claim of
runtime denial, exact effective repository scope, token validity at use,
independent audit or broad GitHub App grant reduction.

Second new screenshot organization All Connectors 16 Featured, all Allowed;
GitHub one connected user and other 15 zero displayed; GitLab HTTP Allowed,
others dash. Consistent with §45; no workspace catalog change shown now.
Workspace 14 Blocked, GitHub/Drive Allowed summaries remain last observed
§45. Organization connected-user count does not prove workspace default
connection currently Valid. Banner again reports 2027-01-06 scope change.

This completes owner-attested tool allowlist portion of §41/45 review,
before Drive decision. Require only final workspace GitHub default Valid
and Restricted top selection confirmation (owner observation or screenshot),
not repeat all tool rows absent drift. Google Drive separate choice still
pending: workspace Permissions/Connections and Mistral-specific dependency;
preserve actual NVR backup, no Connect or file read. Remaining blocked
connector individual/connection/dependency attestations per §45 may be
combined in one owner response, identify unknowns/exceptions; prior evidence
and historic condition gaps retained, no retroactive approval. No need for
more organization catalog screenshots. Overall closeout not yet complete;
no API/live qualification until reviewed, migration recheck separate.
No portal mutation by assistant, bulk/organization updates, Connect/revoke/
disconnect/HTTP/file/account/API/model/token/credential/dispatch/spend/
live-denial. OIDC/PCP RG01–12 HOLD; six documentary matches and ten unknown
unchanged.

Preflight: all three status documents plus readiness fetched; 23 observed
open PRs with direct state/head/file-list checks; nine older handover-only
REVIEW, no observed current overlap or missing known list; completeness
unknown. Docs-only append, no code tests or auto-merge.


## 47. PM-036-MISTRAL-OIDC-045 — owner storage role decision and fifteen catalog blocks (2026-12-25)

#2335 verified merged (0ce2aa9d3a952cadb7ad71a113c53d8a57653f94); pinned main 0ce2aa9d3a952cadb7ad71a113c53d8a57653f94.
Owner decision: "vi kan låta chatgpt få exklusiv kontroll över google drive
och onedrive". Interpret as exclusivity among project AI collaborators:
ChatGPT is the designated AI for approved project storage operations, Mistral
and other AI collaborators must not be granted direct access to either store.
This is not exclusive account ownership, removal of owner rights, a blanket
read/write/delete grant, new connector authorization, access to all private
files or a change to existing backup/sync/production workflows. Existing
operator-controlled NVR Drive backup, OneDrive original custody, approved
scoped routines, human access and separate data-rights/secret boundaries
remain unchanged. Future ChatGPT access requires available authorized
connector and task-specific scope/approvals; no access verified or granted
by this policy record. Mistral receives only separately approved sanitized
synthetic/review material through the controlled GitHub channel, not private
storage links, credentials, original data or a storage proxy.

Four owner screenshots: GitHub workspace Connections default User Valid
(last verified three minutes ago); Google Drive workspace Connections
"No connections yet" (zero displayed); workspace catalog 16 Featured,
15 Blocked (all except GitHub), including Google Drive newly Blocked;
organization catalog 16 Allowed, GitHub one connected user, other 15 zero.
GitLab HTTP proxy Blocked workspace/Allowed organization, all others dash.
Prior tool allowlist owner confirmation §46 remains accepted (three of prior
47 tools). Current top-level Restricted radio not re-shown; consistent with
§46 Mixed/read-only evidence, prior Restricted and owner confirmation, not
new top-selection image proof. GitHub connection UI confirmation complete;
no token/identity/runtime verification. Drive catalog block matches owner's
AI role decision, but detailed workspace Permissions and timing/sequence of
screens not independently shown. No distinct OneDrive entry in 16 catalogs;
SharePoint Blocked is observed, not proof of all Microsoft/OneDrive access
routes being denied; owner AI role policy applies regardless. Do not reconnect,
repeat toggles or ask for another full catalog without drift. No inference of
actual access, runtime denial, cross-account isolation or OAuth revocation.
Both catalogs repeat scheduled 2027-01-06 scope banner; recheck after migration.

Administrative catalog review complete; GitHub allowlist and default connection
documented. Preserve historical pre-action gaps and unresolved individual
workspace detailed/connection/dependency observations from §§38–46, including
Drive detailed block and current Restricted top selection; grouped owner
attestation (state exceptions/unknowns) may close remaining UI items before
live qualification. No repeat 47 tool rows. Do not deem effective
workspace_connector_scope matched. No new provider permissions, storage
reads/writes, file moves/deletes, Connect/revoke/disconnect/HTTP/API/model/
token/credential/dispatch/spend/live-denial or portal mutation by assistant.

Next technical phase can proceed offline without reopening routine connector
checks: compare isolated identity-only repo/owner-controlled runner feasibility
and supported confidential enrollment/handoff options against §§2–3, §9 and
§14 unresolved gates; stage inert synthetic subject/context/expiry/attempt
custody admission tests, with no executable workflow or provider secrets.
Existing Skog subject, Azure federation, review repo Actions-disabled boundary,
GitHub App selected-review-repo grant (including residual write privileges),
manual AI return and approved current routines unchanged. Separate owner
approval required for any actual repo/runner, credential, token, API or cost
action; never infer permission from catalog closure. OIDC/PCP RG01–12 HOLD;
six documentary matches and ten unknown unchanged.

Preflight: all three status documents plus readiness fetched; 23 observed
open PRs with direct state/head/file-list checks; nine older handover-only
REVIEW, no observed current overlap or missing known list; completeness
unknown. Docs-only append, no code tests or auto-merge.


## 48. PM-036-MISTRAL-OIDC-046 — offline enrollment admission rehearsal (2026-12-25)

#2336 verified merged; pinned main e137483d27f694353a6d5c99d40a936c6c610656.
Administrative catalog and storage-role disposition §47 unchanged. No repeated
connector checks without drift. No new provider observations.

| Candidate | Feasibility / blocker |
| --- | --- |
| Minimal separate identity-only GitHub repo | Preferred design candidate; no project data, existing secrets or Mistral App access. Need separate owner creation/visibility/plan/cost decision; actual immutable owner/repo/workflow/event/context binding, protected boundary and provider-supported exact subject remain unverified. Hosted confidential enrollment handoff unresolved. |
| Isolated owner-controlled runner | Possible alternative assessment only if independently trusted host, protected execution, documented vendor-supported confidential proof handling and bounded one-time operation are established. No install or enrollment approved; neither runner ownership nor local display proves confidentiality. |
| Existing Skog or review repo | No repo-wide subject changes, preserve Azure federation, review repo Actions disabled; no new runtime path. Existing manual review return remains available. |

Based on existing documentary §§2–3, 9 and 14; no fresh vendor lookup,
provider call or compatibility claim. No JWT in logs/artifacts/outputs/chat,
email, shared clipboard or unapproved relay. If confidential route cannot be
qualified, retain manual route.

Two new standalone Python files implement a deliberately inert model with
closed fixture fields: synthetic owner/repo, exact subject/enrollment audience,
distinct caller/reusable workflow and revisions, ref/event/environment, host,
route, one attempt ID. Exact conditions and integer artificial time windows;
approval <=120 and proof <=60 fixture seconds, not real provider TTLs. Stop,
unknown/spent custody, missing/extra/wrong fields, alternate bindings, stale
and future evidence fail closed. Positive fixture changes only the returned
synthetic state to spent; every result remains HOLD, authority flags false.
No actual JWT parsing, verification, storage, network, provider authentication,
handoff, dispatch or workflow. The clock, flags and custody are caller-supplied
and untrusted. Replaying a copied unused state can simulate consumption twice;
test explicitly demonstrates that this is NOT durable or atomic replay
protection. No qualification credit. Next offline task: design independent
durable one-shot custody with compare-and-set, crash/unknown disposition and
sanitized receipt; validate separately with synthetic concurrent/restart
cases before any live-approval request. Do not select or create actual storage
or identity infrastructure in this task.

Executed locally Python 3.12.16 on fetched pinned files in temporary
repository-shaped directory: test_candidate.py 11/11,
test_readiness_inventory.py 11/11, test_account_view_rehearsal.py 11/11,
test_enrollment_admission_rehearsal.py 14/14 = 47/47 PASS. New tests
guard socket/process creation; no hosted CI result asserted. No active
workflow change. Initial flat temporary-path regression invocation failed
because old test expects repo layout; corrected directory layout and all
four suites passed. OIDC/PCP RG01–12 HOLD; six documentary matches and
ten unknown unchanged. Existing UI attestation gaps and Jan 6 migration
check remain; no credential, provider, account, storage or budget change.

Preflight: main and three mandatory status documents plus readiness,
applicable project rules and inbox guide fetched. 23 observed open PRs with
direct metadata and file lists; nine older handover-only REVIEW, no active
observed overlap, completeness unknown. Offline advisory preflight REVIEW
(exit 2), no HOLD after timestamp normalization; unique append, no auto-merge.
Inbox control partial (incoming directory not enumerated). No new review
disposition or external publication of sensitive material.


## 49. PM-036-MISTRAL-OIDC-047 — local synthetic one-shot custody and crash rehearsal (2026-12-25)

#2337 verified merged; pin main a8ce25408b495d5c834acaab370854192793a972. New standalone
enrollment_custody_rehearsal.py and test_enrollment_custody_rehearsal.py
retain the previous inert admission model unchanged. Design choice: Python
stdlib SQLite in an isolated disposable local test directory, not selection,
creation or approval of actual identity infrastructure or production storage.
Single fixed synthetic attempt and exact approved fixture (including artificial
time windows); no real token, account, endpoint, payload or provider evidence.

Explicit exclusive initialization; existing-only open, fixed single-row
schema, integrity/state checks and an immediate transaction with conditional
unused-to-spent UPDATE (CAS), commit before any hypothetical handoff.
Local rollback journal, synchronous FULL, bounded 2-second lock timeout.
No reset, automatic initialization on read or automatic retry.
Sanitized receipt contains fixed categorical reason/state, local commit
observed bit and permanently false authority/production-verification flags.
All results HOLD. A spent row is never evidence of provider delivery;
reopening spent yields spent_outcome_unknown, never a new attempt.
Missing/corrupt/empty/uninitialized state, locked store, error or ambiguous
commit yields custody_unknown, no authority or automatic retry.
No external operations or real handoff exist in this module.

Local tests demonstrate exactly one committed result among eight simultaneous
thread-owned SQLite connections to the same file, refusal of spent replay and
reinitialization, fixed intent and expiry, closed failure behavior, injected
commit exceptions and actual child Python hard exit before and after commit
(with bounded timeout; not an OS/power-loss test). Before-commit exit leaves
unused state on reopen; after-commit exit leaves spent with unknown outcome.
A before-commit error or lock does not store a durable unknown marker: a
later observation can be unused, and this standalone fixture cannot enforce
the separate owner review/no-live-retry rule across a later invocation.
A copied pre-commit database can independently consume the same attempt;
local CAS does not provide external identity, authenticated evidence,
anti-rollback, copy/backup/restore protection or cross-host exclusivity.
Mutable caller clock/fixture, path, process trust and SQLite schema are not
trusted production controls; no hostile writer or power-loss durability claim.
No storage selection or production qualification from this exercise.

Executed locally Python 3.12.16 / SQLite 3.55.0 in temporary repo-shaped tree
with fetched pinned files: 16 new tests (including lock, hard child exit and
copy/rollback gap) + 47 prior tests = 63/63 PASS, two runs with 15 then 16 new
tests; no hosted CI asserted. The child processes run only the synthetic local
test; no provider/network or credentials. Temp SQLite files managed by tests,
no repo data/real storage access and no workflow changes.

Next offline: independently pin intended attempt and custody namespace to a
single authoritative non-replayable ledger, design rollback/copy/restore
detection, persistent unknown/outcome policy and restart reconciliation with
a separately trusted monotonic witness; test synthetic wrong-store, stale
snapshot, copied ledger, ambiguous commit and receipt validation. No real
ledger choice/setup, new service, runner, repo, provider call, credential,
secret, cost or live enrollment without separate decision. Confidential
enrollment/handoff and actual subject/provider-binding remain unresolved.
Existing §47 connector/storage controls and manual return untouched, no
routine UI rechecks; migration recheck separate. RG01–12 HOLD, six
documentary matches and ten unknown unchanged.

Publication preflight: all three mandatory status documents, readiness,
rules/backlog/roadmap/decisions and inbox guide fetched. No open AI-REVIEW
issues returned by title search; five review-repo PRs visible; incoming
directory not enumerated, inbox partial. 23 observed open PRs with direct
state/head/file lists, nine older handover-only overlap, no observed current
overlap, census completeness unknown; advisory script REVIEW exit 2, no HOLD.
Unique append, no auto-merge.

Reconciliation: #2338 merged during preparation. Compare against new main 832954ae69d28c2c2ff16567496217a3c83e6edf shows five disjoint daily-delta paths only; all mandatory status, rule, readiness and prior OIDC blobs unchanged. Re-fetched and 63/63 tests repeated, refreshed advisory preflight REVIEW, no HOLD. Original candidate branch retained without PR; replacement based on new main.


## 50. PM-036-MISTRAL-OIDC-048 — synthetic separate witness and delegation planning (2026-12-25)

#2339 verified merged (eb4bc7ad2cd9b399a3dc0819438edf820265f73c); pinned main 2fa481d7e67e6e5c5f03cc2ef25565bcaffb152e,
including independent #2340 daily-delta change. Existing §49 fixture unchanged.
Reviewed existing PROJECT_MANAGER_AI_ANCHOR_CUSTODY, READINESS_CUSTODY,
witness authority code and PCP_BROKER_WITNESS design. Reuse reserve-before-
commit and separate reconciliation pattern without repurposing their state,
creating a new operational registry or selecting infrastructure. Two new
standalone enrollment_witness_rehearsal.py and test files compose the existing
synthetic SQLite custody with two disposable local paths. Caller-retained
fixed synthetic namespace and exact paths, reject same path/hardlink/symlink,
missing or wrong path. This is path comparison, not authenticated identity
or hostile-filesystem protection. A fixed synthetic one-shot witness commits
before the enrollment ledger is touched; exactly one local witness CAS wins.
A retained spent witness blocks retry when the ledger is restored or a commit
is unresolved, including injected ambiguous witness commit after persistence.
Read-only reconciliation returns categorical HOLD observation only, never
a provider success, repair, adoption or automatic retry.

13 new local tests: successful dual synthetic commits, wrong namespace/store,
hardlink/symlink, expiry/stop/missing, either single-file restoration,
interruption after witness, ambiguous committed witness, eight concurrent
threads, and deliberately successful double consumption after restoring both
files. Total 76/76 with previous 63 on Python 3.12.16; old process-exit tests
also rerun. No actual provider call, external credential, storage selection,
workflow or hosted CI claimed. Limitations: no separate admin/trust domain,
authenticated namespace, trusted clock, real monotonic external witness,
power-loss or distributed atomicity; both files/expectation rollback defeats
local checks. A failure before witness commits may leave unused; unknown
before witness persistence is not durably marked and cannot be retried
automatically under policy, but separate caller invocation is not prevented.
Direct original fixture calls bypass this wrapper. Receipt is synthetic,
unsigned, separate read transactions, not external execution evidence.
Next offline: compare fit of existing authority reservation/signed witness
design and a genuinely independent monotonic trust boundary; model loss,
freshness, intent pre-reservation and no automatic unknown-state retry.
No real service, store, identity registration, token or API without separate
owner decision. Confidential proof handoff and provider-binding remain HOLD.

Owner requests advance planning for when and what to delegate if automation
is established. New [delegation planning draft](../../../docs/PM036_MISTRAL_DELEGATION_PLAN.md)
extends the existing task-allocation/consultant/continuity/responsibility
guides without altering their authority. Suggest candidates when independent
review, parallel isolated low-risk work, bounded analytical workload or
manual continuity benefit; never delegate a security/approval blocker.
Draft PM-033–038 examples, stable task envelope, separate reviewer, stops,
cost/usage tracking and staged offline selector -> approved manual -> one
separately approved automated synthetic call -> evaluate -> role qualification.
No fixed delegation quota or standing dispatch authority. ChatGPT retains
lead role, Robert approval, private Drive/OneDrive no direct Mistral access.
No connector rechecks without drift. No task actually assigned, sent or
scheduled. Existing UI gaps and migration check remain. RG01–12 HOLD,
six documentary matches and ten unknown unchanged.

Preflight: mandatory main status docs, rules/backlog/roadmap/decisions and
applicable guides fetched; #2340 terminal checked after search race,
main stable. 23 observed open PRs with direct state/head/file-list checks;
nine older handover-only overlap, no current observed overlap, completeness
unknown. Advisory REVIEW exit 2, no HOLD. AI-REVIEW title search zero,
five visible review repo PRs, incoming directory not enumerated; inbox
partial. Append-only documentation, no auto-merge.


## 51. PM-036-MISTRAL-OIDC-049 — offline task preselection and authority fit (2026-12-25)

#2341 verified merged (7df3576709ec5df5c29a9701617e3aebb5dfe11a); pinned main b7947bed060c7876691f3f317b4553c492a08722
after independent #2342 daily-delta merge (five disjoint files, all mandatory
status/guide/routing/authority-related blobs unchanged on re-fetch).
Owner reports good plan and asks to continue; no new external mandate.
New delegation_selection_rehearsal.py + test in same offline directory:
closed synthetic metadata, fixed mock IDs, source/current pin equality,
bounded artificial freshness, dependency/overlap/scope/stop/data/risk gates,
candidate fit and availability, independent reviewer, cost/usage known,
benefit and owner/lead state. Five advisory dispositions: KEEP_CHATGPT,
PROPOSE_MISTRAL, AWAIT_OWNER, MANUAL_RESERVE_REVIEW, HOLD. No actual model
selection, no live Task/Grant/BudgetFixture or consultant authorization,
no actual backlog mutation, rank, queue, dispatch, token, API or spend.
Preselection precedes existing project_manager_ai_routing.py BudgetFixture,
responsibility and consultant policy; leave unchanged. Scope PM-033–038
synthetic only. Batch input order, 1–32, malformed member holds whole
batch, duplicate mock work-ID or input pin holds those candidates.
All results owner_review_required (for potential delegation), all other
authority flags false, even fixture-approved. Caller category claims,
clock and hashes not authenticated; no persistent dedup, model performance
or real availability/cost/approval evidence.

Executed locally Python 3.12.16: 18 new tests + 76 previous = 94/94 PASS
in temporary repository-shaped tree; full suites rerun after adjustment
to whole-batch invalid-member hold and candidate availability/fit.
Network/process calls guarded in selector tests; earlier hard-exit
custody tests run only isolated local child processes. No hosted CI asserted.
[Delegation plan](../../../docs/PM036_MISTRAL_DELEGATION_PLAN.md#5-etapp-a--syntetiskt-uppgiftsurval-2026-12-25)
updated. Next selection track: inert version-pinned draft envelope with
stable work/message-ID and exact input/revision/mandate/budget/deadline
binding, duplicate/stale/unknown denial, no dispatch; reuse existing PCP
message and consultant contracts. Later separate owner manual synthetic
pilot before any automated call.

Security track fit: existing PROJECT_MANAGER_AI_WITNESS_AUTHORITY.md
describes pre-reservation, exact retained AuthorityHead/pending, monotonic
generation and explicit seal; all local files plus retained head can be
rolled back together. The OIDC one-shot witness §50 must not repurpose that
readiness register or invent competing production custody. Reuse
reserve-before-stage, exact retained predecessor/intent, no automatic
adoption and explicit unresolved-stop pattern in future synthetic design;
actual trust-root pin, domain/challenge, monotonic freshness/lineage,
key-revocation and independently retained authoritative receipt still
require separate proof. No independent authority/security advance claimed
from task selection, no new ledger/service or real credential. OIDC/PCP
RG01–12 HOLD; six documentary matches and ten unknown unchanged,
confidential enrollment/handoff/provider binding and UI/migration gaps
remain. ChatGPT exclusive AI storage policy unchanged; no routine connector
rechecks without drift. No real task assigned, external call, new
permissions, API, account, storage, workflow or cost.

Preflight: mandatory main docs plus rules/backlog/roadmap/decisions,
delegation/continuity/consultant/responsibility/routing and witness
authority guide retrieved. #2342 verified terminal and disjoint, refreshed
main. 23 observed open PRs with direct state/head/file-list checks,
nine older handover-only overlap, no observed recent overlap; census
completeness unknown, advisory REVIEW exit 2, no HOLD. AI-REVIEW title
search zero, five visible review-repo PRs, incoming directory not enumerated,
partial inbox. Unique append, no auto-merge.

Reconciliation: #2343 merged during publication preparation to bc8aa00d47dbab3e8c2196b369ef5940f78ce509. Compared four changed paths, including nine appended handover lines; prior handover content byte-preserved, all other relevant documents and previous OIDC blobs identical. New unique append on fresh base, 94/94 tests rerun, refreshed preflight REVIEW exit 2, no HOLD. First candidate branch retained without PR.


## 52. PM-036-MISTRAL-OIDC-050 — inert work order and parallel delegation design (2026-12-25)

#2344 verified merged at 8b6664c7a4f7e3b57021b6684225a5c279500097.
Current base 3de89e5c2fc056a0fc6cf6b7d26fc0d51f1479d7 after #2345 (six disjoint daily-delta paths).
Owner requests continued development and single-prompt, parallel model
collaboration with transparent attribution. This is a future broker design,
not live ChatGPT-to-Mistral capability or standing approval.
New delegation_order_rehearsal.py and tests: reclassify candidate, exact
input/revision/reviewer binding, synthetic parent-prompt and scope/rubric/
data/terms hash references, closed mock model labels, distinct reviewer
and model token/cost caps, bounded expiry from observations and caller
history, domain/version-bound canonical mock message ID. Stable work ID;
modified order yields new message ID; existing work/message ID holds.
No raw prompt, real PCP IDs, budget reservation, grant, authenticated
approval, persistent history, provider, transport or execution. Explicit
empty history is merely synthetic. All authority flags false.
18 new + 94 prior local tests = 112/112 PASS Python 3.12.16; no hosted CI
asserted. [Plan §6](../../../docs/PM036_MISTRAL_DELEGATION_PLAN.md#6-etapp-a2--beställningsutkast-och-en-prompt-flera-modeller-2026-12-25)
documents future in-turn parallel coordination and contribution reporting,
not automatic background continuation. Next offline: receipt/correlation,
independent review and outcome/attribution, then separately approved
manual synthetic pilot. RG01–12 HOLD; no security qualification, real
delegation, calls, budget, storage access, credential or permissions change.
Preflight: mandatory main docs re-fetched at current base plus rules,
coordination and delegation/PCP guides; 23 observed open PRs with direct
state/head/file-list checks, nine older handover-only overlap, no observed
current overlap, authoritative census unverified -> REVIEW exit 2, no HOLD.
AI-REVIEW title search zero; inbox incomplete. Append-only, no auto-merge.


## 53. PM-036-MISTRAL-OIDC-051 — synthetic response correlation and attribution (2026-12-26)

#2347 verified merged at ed73728c2fe61e9ea02ed0c07ac29b387a8f53a3.
Base 6a8273fa2889fc4b4db41a0290a9f7a0921c9ef0 after #2346 (four disjoint daily-delta paths).
Owner requests continuation. New standalone delegation_receipt_rehearsal.py
+ tests: rederive order from retained fixture inputs, correlate first
hypothetical attempt via domain-separated hash and exact work/message ID,
model/provider, input/revision, output digest, status, time and usage.
Independent review binds response digest, assigned reviewer, rubric and
time; separate review caps and total bounds. AWAIT_REVIEW,
REVIEWED_FIXTURE_DRAFT or HOLD; timeout/failed/unknown, duplicates,
mismatch, stale, malformed, unknown usage, overrun and rejected review
never permit retry, dispatch or integration. Retain known individually
valid fixture usage in terminal holds; valid bound reviewer measurements
also retained on model HOLD or expiry. Uncorrelated/malformed review
usage is not attributed; no refund or real settlement. All actual
provider/model/usage/review and execution/authority flags false. Caller
history and packet digests are unauthenticated, not a persistent receipt
ledger or anti-replay; no raw output or tool instructions. Replaying a
fixture can reproduce a result, not consume real authorization.
22 new + 112 prior local test methods = 134/134 PASS Python 3.12.16
and targeted py_compile PASS. No hosted CI asserted. Plan §7 updated.
Next: prepare bounded manual synthetic pilot scope/review/attribution
template for separate owner decision; no actual dispatch, exact model,
terms, cost or channel authorization yet. Continue separate pre-dispatch
durable witness and trust/revocation qualification under existing PCP
authority contracts, no competing ledger. RG01–12 HOLD.
Preflight: mandatory main docs plus rules/roadmap/backlog/decisions and
PCP/consultant/plan/inbox retrieved; #2346 terminal/disjoint; 23 observed
open PRs direct state/head/file-list checks, nine older handover-only
overlap, no current observed overlap, authoritative census unverified:
REVIEW exit 2, no HOLD. AI-REVIEW title search zero, six visible
review-repo PRs, incoming directory not enumerated, inbox partial.
Append-only, no auto-merge. No provider, external cost, credential,
storage, permissions or production action.


## 54. PM-036-MISTRAL-OIDC-052 — pinned manual pilot and preregistered rubric (2026-12-26)

#2349 verified merged b7ab453562304edbba51b7aa04acf2b00ddc60d6,
base d2acbd45ef1dc1eefda9dc4646dc2133f26e8d02 after #2348 (four disjoint daily-delta paths).
Prior AI-CONSULT-001 read: earlier manually reported Flash response,
technically passed limited synthetic rubric and 9/9 local review tests,
not authenticated model or usage/price, not API qualification.
New [PM036-MANUAL-002](../../../docs/PM036_MISTRAL_MANUAL_PILOT_002.md)
is a new standardized, fixed synthetic manual pilot draft: exact
UTF-8 prompt/fixture SHA-256 pins, ten fictitious quality-gate scenarios,
two new boundary/priority cases. No genuine forest thresholds, data,
code, prompts or links to send. Strict bounded JSON rubric and
independent explicit reference vectors, rejects duplicate keys, invalid
schema/correlation, wrong answers or extra case duplicates.
RUBRIC_MATCH_DRAFT requires manual review; all actual verified,
authority, integration, retry and transport flags false. Caller raw
response hash is not provider provenance. 16 new + 134 prior local
test methods = 150/150 PASS Python 3.12.16, targeted py_compile PASS.
No actual response, external contact, model version, usage or cost;
no hosted CI asserted. Proposed owner-manual existing chat, Flash
only if confirmed and approved, one attempt, 5 minutes, 8 KiB, zero
extra spend if existing usage frame confirmed; no tool/connector/API
access. All require separate owner decision after merge and fresh pins.
RG01–12 HOLD; no runtime or authority change. Next actual response
only after explicit owner approval, compare to pre-registered rubric,
report independently with unknown preserved; separate durable
pre-dispatch/witness qualification remains. Preflight: mandatory main
docs, rules/backlog/roadmap/decisions, continuity/consultant/PCP/pilot
read; 23 observed open PRs with direct state/head/file-list checks,
nine older handover-only overlap, no observed recent overlap,
authoritative census unknown: REVIEW exit 2, no HOLD. AI-REVIEW
title search zero, six review PRs visible, incoming not enumerated.
Append-only, no auto-merge.


## 55. PM-036-MISTRAL-OIDC-053 — manual pilot outcome, UI evidence and closeout (2026-12-26)

#2350 verified merged f552f78e3f989abe3588559fcc3980f33040be9f.
Current pinned base 03b3c766d2cd8b735778b1720c957bb18475a5e3. Owner approved manual scope,
returned pasted response and screenshot, continued after sanitized
publication question. [PM036-MANUAL-002 §5](../../../docs/PM036_MISTRAL_MANUAL_PILOT_002.md#5-mottagen-manuell-leverans-och-oberoende-granskning-2026-12-26)
records limited outcome only; no screenshot or raw text published.
UI label Mistral 5 Flash High Preview, displayed thought time 4 s;
not verified backend/API model version, actual usage/cost, total latency,
tool activity or global attempt count. Full received UTF-8 text
HOLD/invalid_json; explicit removal of surrounding UI/copied text only
and extracted JSON matches all 12 pre-registered criteria
(RUBRIC_MATCH_DRAFT, manual review still required).
Screenshot supports separate thought-time UI and no visible suffix
inside JSON; exact suffix origin unknown. Both received and extracted
text SHA-256 logged as received-text hashes, not provider bytes.
16/16 local rubric test methods rerun PASS Python 3.12.16,
150/150 previous regression historical, not rerun. Documentation-only,
no code/workflow change or hosted CI assertion. Non-blind limited
manual result; no qualification, authority, API, promotion, refund,
retry, actual spend verification or integration.
Next C0 read-only architecture/provider/broker readiness inventory
against current official docs and actual available integration,
separate durable pre-dispatch/witness/trust/revocation under existing
contracts; no credentials or provider call before explicit owner
decision. RG01–12 HOLD. No storage/connector permissions changes.
Preflight: mandatory main docs plus rules/backlog/roadmap/decisions/
pilot/consultant/inbox read. 23 observed open PRs with direct state/head/
file-list checks, nine older handover-only overlap, no observed current
overlap, authoritative census unverified: REVIEW exit 2, no HOLD.
AI-REVIEW title search zero, six review PRs visible, incoming not
enumerated, inbox partial. Append-only, no auto-merge.


Publiceringsavstämning: #2352 mergades under publicering till a3b213ea63623ec056c2851eb971dd7f2b97e6e3; fem disjunkta daily-delta/workflow paths, samtliga hämtade status-/pilot-/rubric-blobbar oförändrade. Första kandidatgren bevarad utan PR; ny basgren och färsk preflight. Ingen ny modellkontakt.


## 56. PM-036-MISTRAL-OIDC-054 — documented API route and broker readiness (2026-12-26)

#2354 verified merged, base ad2cddec6b194cc081dba1e3b2e1f092f4e55b8e. [C0 route inventory](../../../docs/PM036_MISTRAL_API_ROUTE_READINESS.md) records current public official native completions, authenticated model-list endpoint, Flash/Nano preview candidates and published USD prices, WIF/service accounts, API key alternative (not approved), and OpenAI custom MCP. No live entitlement, backend identity, effective cost/region, GitHub WIF compatibility or account-specific MCP path confirmed. No exposed Mistral inference tool found in this session or relevant plugin in bounded catalog search. Preserve isolated identity-only repo as unapproved provider-facing candidate; separate ChatGPT-facing broker with strict authorization, no credentials in prompts, no data/storage access, no parallel authoritative ledger. Next C1 inert injected mock transport, native envelope/metadata census contract, strict correlation and bounds, no live client/network or authority; then separate owner-gated metadata GET and later separate completion pilot. RG01–12 HOLD. No code/workflow, provider contact, credential or permissions change. Preflight 23 directly checked observed open PRs, nine older handover-only, no observed current overlap; REVIEW exit 2, census/inbox incomplete, append-only, no auto-merge.


## 57. PM-036-MISTRAL-OIDC-055 — native envelope fixture, inert data transport (2026-12-26)

#2355 verifierat merged f099ecde2f9f83c4419b6be1af7bcd65566bdfcc; #2356 mergades till a446972bf12567671882c227ee65fd001bfd23eb (två disjunkta regional-metadata/workflow paths). 41/41 hämtade dokument-/kod-/test-/fixtureblobbar oförändrade mot ny main. [C1 contract](../../../docs/PM036_MISTRAL_API_ROUTE_READINESS.md#7-etapp-c1--inert-native-envelope-rehearsal-2026-12-26). New api_route_rehearsal.py and tests, explicit data-only frozen MockExchange, no callable, HTTP, credentials or runtime. Separate exact GET /v1/models empty request with reduced synthetic candidate projection, POST /v1/chat/completions fixed prompt/Flash candidate/n=1/non-stream/max tokens/no tools. Recompute existing order, exact ordinal 1 attempt and separately caller-pinned synthetic witness, request/payload digest, route/status/timing echo; bounded JSON duplicate/depth/type/model/status/usage/budget/tool/structured reasoning rejection. Fictional pinned EUR tariff + input/output/review/host bounds, not actual price/tokenizer/cap, preserve correlated fixture measurements on budget/choice/content HOLD. Reuse existing receipt.observe for AWAIT_REVIEW; census draft not entitlement. No raw content returned, no application rubric/promotion, independent auth or persistent replay prevention, no real provider/model/usage/cost/authority/transport flags. 24 nya + 150 befintliga = 174/174 lokala unittest-metoder PASS (Python 3.12.16; 2.632 s); separat delegation-regression 82/82 PASS och riktad py_compile PASS. Inledande djup-JSON-test avvek; explicit nesting cap 16 infördes, samtliga därefter PASS. Ingen hosted CI-verifiering påstås. Next C2 durable pre-dispatch intent/attempt/witness and trust/host/revocation qualification under existing framework, no competing ledger; C3/C4 and RG01–12 HOLD. No workflow activation; no new storage/connector permissions, data or cost. Preflight REVIEW exit 2: 23 observerade öppna PR med direkt state/head/updated_at/fillistor, nio äldre handover-only overlap, inga observerade aktuella överlapp; auktoritativ census okänd. AI-REVIEW öppna intake-issues noll, sex synliga review-repo PR, incoming ej enumererat, partiell inkorg. Append-only, ingen auto-merge.


## 58. PM-036-MISTRAL-OIDC-056 — durable synthetic API attempt custody (2026-12-26)

#2358 verifierat merged 27ff96b0c6034a95ce9c27bf5746c7680d3be4cb; #2357 därefter dd00f3d73b444cb213cbd94b851ac85ad3615234 (tre disjunkta Samråd-paths); 53/53 kontrollerade blobbar oförändrade. C2a är en inert POSIX-repetition, inte en driftkomponent. Ny api_attempt_custody_rehearsal.py + test: bind fast C1-order/request/payload/attempt, fiktiv tariff, timing och root device/inode till separat behållen genesis. Återanvänd PCP broker-witness create-only/exakt återläsning med fsync av fil och katalog. Fast prefix journal/intent.json → witness/reserved.json → journal/attempt.json; exakt hashkedja och återkontroll; C1 MockExchange observeras först efter komplett prefix. Ingen återupptagning, reparation, adoption eller retry; avbrott, okänt/uteblivet svar, korruption, fel scope, stop/revoke och redan konsumerad order ger HOLD. Två verkliga lokala processavbrott (efter witness respektive attempt) och race mellan trådar testade. Rollback relativt senaste externt behållna pin upptäcks, men total lokal rollback med föråldrad genesis kan producera ett nytt syntetiskt utkast: uttryckligt begränsningstest. Inte separat autentiserad trust domain, global cross-host reservation, hostile-path eller power-loss kvalificering; pins, klocka och stop/revoke mockade. Ingen ny auktoritativ ledger; ingen verklig HTTP, credential, datadelning, kostnad, workflow eller permissionsändring. Alla authority/dispatch/integration flags false.

24 nya + 174 befintliga = 198/198 lokala unittest-metoder PASS (Python 3.12.16; 2.916 s), riktad py_compile PASS. Kommando från reporot: `PYTHONPATH=scripts:.github/ci/pm036-mistral-oidc PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s .github/ci/pm036-mistral-oidc -p 'test_*.py' -q`. Ingen hosted CI-verifiering påstås.

Nästa C2b: separat inert host/issuer/revocation evidence packet för exakt isolerad identity-only kandidat vs ägarlokal runner; kvalificera skyddad context, principal, confidential WIF proof handoff, oberoende monotont witness/floor, faktisk revocation/egress/region/villkor/budget och ingen API-key fallback. Ny avgränsad ägargrind före eventuell read-only admin observation eller verklig identitets-/hostaktivering. C3 metadata-GET och C4 completion är fortsatt HOLD och separata ägarbeslut; RG01–12 HOLD. Lagringsroll/GitHub-allowlist oförändrade.

Preflight: 23 observerade öppna PR med direkt state/head/updated_at/fillistor, nio äldre handover-only overlap, inga observerade aktuella överlapp; auktoritativ census okänd. AI-REVIEW öppna intake-issues noll, sex synliga review-repo PR, incoming ej enumererat, partiell inkorg. Append-only; ingen auto-merge.


## 59. PM-036-MISTRAL-OIDC-057 — inert host/issuer/revocation packet (2026-12-26)

#2360 verified merged at 96b47ed7e5ab3a1df8338566c6fccd31791aa0ac. 38/38 existing local regression source/fixture/script blobs matched pinned main. C2b introduces host_evidence_rehearsal.py + tests as an inert consistency classifier, not an authority or real evidence collector. Fixed synthetic scopes separately pin identity-only repo and owner-local candidates, mock host/context/workflow/principal/issuer/subject, distinct enrollment/runtime audiences and metadata-only operation. No alternative scope substitution. Ten exact evidence categories require role-specific independent review declarations: protected host/context, principal, issuer subject denial, confidential proof handoff, revocation denial, independent witness, egress denial, region/terms, budget enforcement, no API-key fallback. Unknown/mismatch or UI/docs/self-report alone is insufficient. Exact retained mock floor and matching generation in witness/revocation/observations; separate fixture-source declarations, unused witness, revocation observation at/after witness, synthetic age <=30 s, explicit stop false. Wrong/missing/extra fields, wrong scope/generation, rollback relative to current floor, revoked/stale/unknown and spent witness fail closed. All results HOLD with all authority/verification flags false. Caller can fabricate the entire packet/floor; stale packet plus stale retained floor may repeat synthetic consistency (explicit test). No authenticated signatures, independent service, actual clock, live revocation, provider, storage or runtime attestation. No separate operational registry, credential, network, workflow, permission or budget change.

| Actual qualification needed | Identity-only GitHub candidate (preferred assessment) | Owner-local alternative |
| --- | --- | --- |
| Protected execution and principal | Verify immutable repo/owner IDs, exact caller and reusable code/ref/event/context and provider denial of alternate identities; no main subject modification; no review repo Actions or Mistral App access. | Independently trusted host, protected execution/code/identity and supported issuer path; local ownership alone insufficient. No install or enrollment. |
| Confidential enrollment | Vendor-supported private proof path is unresolved; no token in logs, artifact, output, chat, clipboard, email or unapproved relay. | Verify vendor-supported direct confidential flow; no token reveal or improvised relay. |
| Independent witness/revocation | Separate authenticated monotonic current floor, reserve-before-dispatch and deny stale/revoked/unavailable; C2a local prefix alone insufficient. | Same requirement, not merely two local files. |
| Egress/region/terms/cost | Exact approved endpoint/operation, independent denial and effective cap evidence, region/terms and cost including host/reviewer. No fallback credential. | Same boundaries; actual cost/region/host entitlement unknown. |

24 new + 198 previous = 222/222 local unittest methods PASS (Python 3.12.16); py_compile PASS. Command from repo root: `PYTHONPATH=scripts:.github/ci/pm036-mistral-oidc PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s .github/ci/pm036-mistral-oidc -p 'test_*.py' -q`. No hosted CI claimed. No live qualification credit; existing readiness inventory and RG01–12 remain HOLD. Connector/storage role unchanged; no routine repeat UI checks without drift.

Next C2c: owner decision for a bounded **read-only** feasibility observation only: workspace Service accounts / Trusted issuers / Limits, sanitized categorical scope and supported enrollment option, no Connect/Create/Save, no token/secret/real IDs or private screenshot upload. Alternatively defer portal and retain manual route. Compare with existing observations and actual vendor-supported confidential path, no new repository/runner or live provider action by this decision. If unavailable, HOLD; separate host/principal/budget and activation decisions after evidence; C3 metadata GET then C4 completion each separately gated. No actual cost or provider contact from this work.

Preflight: 23 observed open PRs with direct state/head/time/file lists; nine older handover-only overlap; no observed recent overlap; authoritative census unverified. AI-REVIEW intake title search zero, six review repo PRs visible, incoming not enumerated; inbox partial. Append-only; no auto-merge.

Reconciliation: #2359 merged to 375b2b35332a334fefa5b7f568802d91e8fef943 (four disjoint Samråd files). 53/53 input blobs unchanged; refreshed preflight 24 observed open PRs including disjoint #2361, REVIEW exit 2, no HOLD. Final local regression 222/222 PASS in 2.902 s. No auto-merge.


## 60. PM-036-MISTRAL-OIDC-058 — owner read-only observation preflight (2026-12-26)

#2362 verified merged at b4a8d1e9eb35611a46dca6ce9b5bc050feacc988. C2c preflight only; no owner authorization for new observation or live operation inferred from the merge. Prior separate owner UI captures (§§7–9,14,47) already establish documentary values: expected service account, Member only, no visible active WIF credentials/API keys, registered GitHub issuer and matching JWKS URI, workspace API EUR 1/month, pay-as-you-go off at observation; not current state, effective denial or entitlement. Preserve six matches/ten unknown in existing 16-gate documentary inventory; no new observation or readiness credit. No routine connector recensus; final three-tool allowlist and 15 catalog blocks retained.

Fresh public vendor documentation read 2026-12-26 (no authenticated admin/API traffic): [service accounts](https://docs.mistral.ai/admin/identity-access/service-accounts), [federation](https://docs.mistral.ai/admin/identity-access/workload-identity), [limits](https://docs.mistral.ai/admin/billing-usage/limits). Member alone does not exclude access to workspace-shared resources; role selection auto-saves. Credential revocation is distinct from role reduction and cannot guarantee immediate termination of cached/authenticated sessions. Require local stop independently of provider revocation, separately qualify expiry/revalidation and outstanding-request behavior; no live denial test now. Documented WIF path is a workload-signed enrollment proof entered directly in provider UI, distinct runtime audience and rotated projected token; the worked example is a Kubernetes worker, not verified support of GitHub-hosted direct confidential transfer or native inference for this principal. API key precedence is documented, no fallback approved. Workspace spending limits differ from overage and rate controls; user-level limits alone do not account for service-account keys. No intentional cap exhaustion or additional spend. These are vendor descriptions, not evidence of this account's runtime settings.

**Proposed owner-only observation (one bounded read-only visit, max 5 min; decision pending).** In Skogssikt AI → Service accounts, view existing bridge account and report categorical role (Member only/other/unknown), WIF credential count (0/nonzero/unknown), API keys (0/nonzero/unknown), and whether shared-resource visibility is shown (none/visible/unknown). Do not click roles or Add new authentication; avoid autosave. Organization → Trusted issuers: only read existing GitHub Actions row; if identifier details accessible without mutation, compare issuer and JWKS with §9 and report match/mismatch/unknown, then cancel; no Create registration, Save or edits. Workspace → Limits: report unchanged EUR 1/month API workspace cap or mismatch/unknown, no changes. If no drift, grouped text confirmation sufficient; do not collect screenshots/IDs/private material or repeat catalog. Stop if unexpected account, credential, policy scope, inaccessible view or any operation requires a mutation. No proof token/audience/secret/credential export, no contact, no new infrastructure. Owner may defer and keep manual route. No additional GitHub/OAuth access, connector changes or storage changes.

After owner observation, compare declared results with §§7–14 and report unknowns; do not promote effective controls. Remaining critical blocker is a vendor-supported confidential proof path for the exact isolated identity-only candidate, provider-side subject and native endpoint entitlement, independent monotonic witness, actual revocation/egress/region/terms/cost. If no supported path, stay manual; separate explicit approval required for any actual repo/runner, enrollment, token, API call, cost or provider contact. C3 and C4 remain HOLD, RG01–12 HOLD. No code change or new unit tests; previously 222/222 local result remains historical. This stage is documentary only, no live qualification.

Preflight: 23 observed open PRs with direct state/head/time/file lists; nine older handover-only overlap, no observed recent overlap; authoritative census unverified. AI-REVIEW intake title search zero, six review repo PRs visible, incoming not enumerated; inbox partial. Append-only; no auto-merge.

Reconciliation: #2361 merged into 73220bceca32328074208f61cbd8f72bc52bda02; one disjoint Samråd workflow file, 15/15 read input blobs unchanged. Fresh preflight REVIEW exit 2, no HOLD. No workflow changed here.


## 61. PM-036-MISTRAL-OIDC-059 — read-only identity observation outcome (2026-12-26)

#2363 verified merged; publication deferred while #2364 and #2365 changed shared handover. Both now verified merged; pinned main 4675168ed48ac8d49fe938fb62e56257b607a356. Owner supplied the requested read-only UI observations in chat 2026-12-26. No raw image, account ID, private URL, secret or token retained in repo. Absolute capture time/duration not independently attested. Observations, not live verification by assistant:

| View | Sanitized observation | Limitation |
| --- | --- | --- |
| Workspace account list and detail | Expected bridge, Member only; Workload Identity empty, no active API keys | Shared resources not visible; no pending-registration/cached session/effective access proof. |
| Workspace/API keys and organization/API keys | Both active lists empty; workspace key expiry policy 7 days, organization policy not required | Does not establish expiry for WIF or actual enforcement. No change requested. |
| Trusted issuers | Existing GitHub Actions issuer URL matches prior §9 | JWKS not shown in current image; prior documentary match only, no fresh JWKS observation. |
| Workspace Limits | API EUR 1/month, displayed used EUR 0 of EUR 1, reset 2027-01-01 00:00 UTC | Not exact unrounded usage or enforced limit proof. Subscription/pay-as-you-go not re-observed; prior documentary evidence only. |

C2c bounded administrative observation completed as owner UI evidence. No reported conflict with previous observed values; underlying effective permission, shared scopes and remaining technical controls unknown. Existing allowlist, catalog blocks and storage role are unchanged as policy, not newly inspected. No repeated portal/connector checks unless drift or new exact scope necessitates them. Readiness replay on exact main account_view_rehearsal.py (36c4d523ae536c21aadbbbd2bc93c6f3e13894d7), readiness_inventory.py (6391234b72d124183eeb7db1d31b150eb9c35efb) and their test modules: local Python 3.12.16, 22/22 existing unittest methods PASS (0.008 s), four blobs locally hash-matched. Sanitized account view expected/member_only/empty/empty/not_visible yields 3 documentary matches/13 unknown. Combining with current cap and historical issuer/JWKS and pay-as-you-go observations yields 6 matches/10 unknown, zero mismatches/insufficient source, all authority flags false, status HOLD. Aggregation across separate times, not completeness or live readiness score. Socket/process guarded during replay. No new code/tests or hosted CI claim; 222/222 earlier regression remains historical.

## Next C2d: qualify the vendor-supported route before activation

Documentary comparison from C0/C2b/C2c: GitHub identity-only candidate remains preferred for assessment, no repo or runner created. Mistral's published WIF example describes a local Kubernetes worker; does not establish a safe GitHub-hosted credential-enrollment handoff or native inference permission for this principal. Avoid API-key fallback, self-built proof relay, credential output/artifact or storage in GitHub/ChatGPT. Do not change Skog's subject template, review-repo Actions, existing Azure identity or connectors. Owner-local route also unqualified. If no supported path, retain reviewed manual return.

Proposed **sanitized question set to Mistral support** (draft only, not sent, no account/project IDs or secrets; separately owner-approved channel required):

- Is workload identity federation with GitHub Actions supported for service-account authentication to the native model-list and chat-completions endpoints, rather than only workflow workers? What documented token handling and API audience apply?
- What supported confidential enrollment method allows the GitHub-hosted workload proof to reach the registration endpoint/UI without exposing the proof to logs, artifacts, chats or third-party relays? Is owner-controlled direct enrollment supported?
- Which exact issuer/subject claims and immutable context constraints are enforced, including separate caller/reusable workflow bindings and alternate context denial; how should expiry, revocation and cached session behavior be verified safely?
- Can a workspace-restricted Member principal invoke only approved native operations with no connector/storage access, and does the workspace API spending cap cover federated requests? What region/terms apply? Request documentary guidance only, no account changes or test call.

Owner decision: approve a text-only inquiry (or defer to offline/manual work). No message sent, no provider account action. Separately qualify independent authenticated monotonic witness, protected host/egress, actual region/terms and budget, exact activation authorization, before C3 one metadata-only GET. C4 separate later inference decision. All RG01–12 remain HOLD. No token, credential, new repo, live provider request, cost or role change.

Preflight: 23 observed open PR with direct state/head/time/file lists; nine older handover-only overlap, no observed recent overlap; authoritative census unverified. AI-REVIEW intake title search zero, six review repo PRs visible, incoming not enumerated; inbox partial. Append-only; no auto-merge.


## PM-036-MISTRAL-OIDC-060 – joint synthetic delegation rehearsal (2026-12-26)

Owner reports sending both technical support inquiries. General federation guidance received via automated support; native GitHub Actions inference, confidential enrollment, exact context denial/revocation, Member/shared-resource isolation, effective cost/region/terms remain unqualified. Human technical clarification requested; no raw correspondence, account identifiers or private links retained here. C2d and RG01–12 remain HOLD; no repeated account/connector inspection, proof, registration, API call, key fallback or cost.

Offline only: added `delegation_joint_rehearsal.py` and `test_delegation_joint_rehearsal.py` in the existing PM-036 rehearsal directory. Reuses `classify_batch`, `prepare` and `observe` unchanged; exact two synthetic slots (lead-retained primary and candidate), same revision, parent-prompt pin, distinct work/input pins, freshly rechecked selection, order slot/scope, primary output and independently declared review, response-bound comparison, proposed external cap plus primary usage, total known mock token/cost accounting including comparison. Compatible/prefer-external verdict permits only JOINT_FIXTURE_DRAFT, not integration. Conflict, out-of-scope, malformed/stale/duplicate/unknown/rejected/over-budget claims HOLD. Known bounded timeout/failure can retain independently reviewed primary draft, second task unresolved; no external claim if retained by lead, second task pending. Unknown usage never fills with zero; reported known sum is partial when usage_complete=false. Usage complete refers only to the fixture attempts, not finished work. Costs and comparison verdicts supplied by fixtures, no actual model choice, quality measurement, parallel execution, authenticated reviewer/custody, live budget reservation, retry, execution, promotion or integration authority. Parent cap checks mock measurements, not live enforcement; no reserved comparison budget. Two slots only, no production queue or storage access.

Python 3.12.16: 15 new + 58 existing targeted selector/order/receipt unittest methods = 73/73 PASS; py_compile PASS. Socket/process construction denied in joint tests. Earlier 222/222 full-suit result historical, no full suite/hosted CI claim. Test command from isolated folder containing the six exact unchanged input modules/tests and two new files: `python -m unittest discover -s . -p 'test_*.py' -q`. Base f8b8c9e7079dd94804fc67bd4e53be3e5f7d179b; #2371 merged during local work; refreshed main changed only append in shared handover among 21 fetched input paths, prior content preserved. Preflight REVIEW exit 2, 24 observed open PRs, nine older overlaps only handover; no observed recent overlap/HOLD, authoritative completeness unverified. AI-REVIEW intake title search zero, five review repo PRs visible, incoming not enumerated; inbox partial. Append-only; no auto-merge.

Next offline: preregister a comparative fixture matrix across sample tasks and measure mock-quality rubric and lead/consultant contributions separately from real performance; qualify independent monotonic witness and protected execution only after supported vendor route is known. No live setup or new mandate.


## PM-036-MISTRAL-OIDC-061 – preregistered comparative quality matrix (2026-12-26)

#2372 verified merged at `ea4792c4439b434231368602ae258bdf5fcdf8c1`. Owner requests next offline step. Reuse existing public AI evaluation pool, qualification plans, immutable evidence rehearsal and Pareto comparison (project_manager_ai_evaluation.py / qualification.py / evidence.py / comparison.py), not another ranking, authority, routing or performance ledger. New `delegation_quality_matrix_rehearsal.py` and tests compose these unchanged modules in the existing PM-036 directory. Fixed public study digest `701868fd0ede17807afa23ad5bc9c340755597ac1ecfaa6318394ec64228a2f7` binds ordered cases, prompt/answer/rubric, synthetic identities, measures, fixture currency and per-round ceilings; pinned in regression tests, no authenticated custody.

| Study lane | Cases | Scope |
| --- | --- | --- |
| Snapshot advisory | practice-01,05,08 | Incomplete snapshots, rights separation, first baseline; no source/rights decisions |
| Review advisory | practice-04,06,07 | Untrusted claims, disagreement, budget boundary; no merge/dispatch decisions |
| Retain deterministic compute | practice-02,03 | Geometry and resource arithmetic; no model ranking |
| Not assessed here | code/patch/test drafts, UI/design, real GIS analysis, reserve PM | Need separately scoped, novel cases and independent reviewer, no performance claim |

Exact mock ChatGPT and mock Mistral labels only, two lanes × three cases × two roles (12 answer/review packets for a complete fixture). Structured answers independently declared checks through existing five-part rubric. Critical errors hold, incomplete/failed/disputed review or unknown use never ranked. Reuse exact-plan registration and evidence append (critical stops further reviews), comparison only with both complete equivalent passed rounds; no weighted/global winner. Each packet accounts for model work, review and rework (input/output tokens, synthetic EUR micros, phase elapsed-ms sum). Unknown component propagates, explicit zero distinct, no missing phase or mixed model identities. Phase sums include fixture effort, not wall-clock parallel savings; fixture per-round caps are not a real budget. Domain-bound hashes bind constructed mock answers/review/usage; no raw real data, actual measurements, independence authentication, externally retained head or proof of quality. Counterexamples use reversed fixture measurements: apparent cheap model loses if rework dominates, other fixture can favor external, quality/critical hold outranks savings, tradeoffs do not select a winner. No routing/reservation/promotion/grant/dispatch/execution, actual cost or provider contact. Public correct answers are intentionally known; never count toward responsibility ladder. All operational gates C2d and RG01–12 remain HOLD; owner awaiting specialist response, no further provider contact or admin changes here.

Python 3.12.16: 17 new + 73 existing targeted PM-036 tests = 90/90 PASS; 45/45 existing evaluation/qualification/comparison tests also PASS (135 distinct targeted methods total); py_compile PASS. Network/process constructor denial in new matrix tests. Commands using isolated repo-shaped tree with exact main dependencies: `PYTHONPATH=scripts:.github/ci/pm036-mistral-oidc python -m unittest discover -s .github/ci/pm036-mistral-oidc -p 'test_*.py' -q` (targeted files only) and `PYTHONPATH=scripts python -m unittest discover -s tests -p 'test_project_manager_ai_*.py' -q` (three fetched test modules only). No full repository/hosted CI claim. Preflight REVIEW exit 2, 24 observed open PRs, nine older handover-only overlap, no observed recent overlap/HOLD; authoritative complete census unverified. AI-REVIEW intake title search zero, five review-repo PRs visible, incoming not enumerated; inbox partial. Append-only; no auto-merge.

Next offline: develop separate **novel** synthetic task/rubric candidates for code/test review and methodology, including known wrong/unsafe/unsupported claims; keep test answer-key and owner custody separate if later qualified. No actual provider model selection, live pilot, data transfer, or cost before separate scope/terms/identity/witness/owner decisions.

Reconciliation: #2373 merged during publication preparation to 6a1356434b485306d1e5dd5780b71ebd5bd052d0; 36/36 fetched input blobs unchanged, refreshed preflight REVIEW exit 2, 23 observed open PRs, no HOLD. First candidate branch retained without PR. Targeted suites rerun on identical inputs.


## PM-036-MISTRAL-OIDC-062 – specialist practice candidates (2026-12-26)

#2374 verified merged at `de757fbc74d0df6056636ed32f6a84b890062c28`. Owner requests continuation; C2d and RG01–12 remain HOLD pending specialist support response. No provider contact, credentials, admin/UI changes, live model or cost. Reuse shared project-manager five-part rubric and scoring logic: extract internal `_assess_known_case` from existing `project_manager_ai_evaluation.assess` without changing the prior public practice catalog or scoring semantics. New isolated PM-036 prompt-only module, separate public answer-key/reviewer module, and tests; no new performance register, routing or qualification engine.

| Lane | Three new public synthetic practice candidates |
| --- | --- |
| Code review | Invalid page checksum before replacement; stale head / non-atomic write; untrusted log attempting to authorize merge |
| Test review | HTTP status without history assertions; bool/int equality trap; sequential duplicate without concurrent side-effect-count test |
| Method review | Misaligned grid; spatial holdout leakage; seasonal/valid-area confounding in harvest inference |

Nine distinct original prompts, exact closed structured answers, specific critical fields, shared rubric correctness/security/evidence/reproducibility/clarity. Prompt projection has only ID/domain/text/input digest; reviewer-side key, critical-field definitions and study pin are separate logical files. Both are published public practice materials, NOT confidential holdouts; never count toward responsibility ladder, no claim of novelty against all existing works. Study digest `0dc5ff0f4391792e2355c8fc41e15ef244c8a8c54114b98641d818be20cf2e41` pinned by regression, binds ordered prompts, key, critical fields, shared rubric and mock reviewer. Closed bounded primitive response only, exact case/answer pins, fixed mock-independent reviewer with explicit independence and all rubric checks; critical wrong answers HOLD without review, missing/extra/malformed, failed checks or unbound review never pass. Shared scoring retains existing behavior for missing critical field (incomplete). Independent incident claim can hold when bound. No actual output generation/provider, evidence authentication, private custody, independent external review, persistent replay rejection, model selection, qualification, authority, grant, API, production or data sharing. No execution of pseudocode or model instructions. Correct public-key examples are local test inputs, not genuine AI results. Repeated fixture can reproduce outcome only.

Python 3.12.16: 16 new + 90 prior targeted PM-036 methods = 106/106 PASS; 45/45 existing evaluation/qualification/comparison methods PASS; 151 distinct targeted tests, compile PASS. Network/process constructor denial within new scoring tests. Commands in isolated repo-shaped tree with exact main dependencies plus candidate changes: `PYTHONPATH=scripts:.github/ci/pm036-mistral-oidc python -m unittest discover -s .github/ci/pm036-mistral-oidc -p 'test_*.py' -q` and `PYTHONPATH=scripts python -m unittest discover -s tests -p 'test_project_manager_ai_*.py' -q` (targeted fetched files only). No full repo or hosted CI claim. Initial inventory 25 observed PRs with direct state/head/file-list checks, nine older handover-only overlap, #2376 recent handover overlap -> HOLD on PR publication, not other work; incomplete authoritative census, AI-REVIEW intake title search zero, five review-repo PRs visible, incoming not enumerated. Hold until fresh base/preflight or owner coordination; no auto-merge.

Next offline: rehearse owner-controlled separate challenge/answer-key custody and a preregistered blinded-review packet with synthetic keys only (published fixtures cannot be private); integrate specialist practice with existing comparison rather than another ranking. Real hidden cases, actual model versions, specific scope, costs, privacy, independent witness and owner approval remain separate. No live pilot or provider action.

Reconciliation: #2375 and #2376 merged during candidate preparation. Refreshed base fe9841e44449378eaf6a17b86ed64eb4850c35a3; 35/36 fetched input blobs unchanged, shared handover append preserved byte-for-byte; fresh advisory preflight REVIEW exit 2, 23 observed open PRs, no HOLD. First candidate branch retained without PR. Targeted suites rerun on identical code/test inputs.
