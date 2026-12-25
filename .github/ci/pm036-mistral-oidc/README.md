# PM-036-MISTRAL-OIDC-001 — inert registration rehearsal (HOLD)

2026-12-25. Base main fac005c33017b8cd4f0a3acf378c21d4b48e3864 (#2290).
Separate from [PCP direct return](../../../docs/ai-reviews/PCP_SUBMIT_AUTH_BOUNDARY_20261225.md):
this route would authenticate a GitHub workload to Mistral, not Mistral to
GitHub, not an attested model, not an authorized reviewer or submit broker.
All PCP RG01–12 remain HOLD; manual return remains available.

## Owner-observed state

Owner screenshots show a registered GitHub Actions issuer with
https://token.actions.githubusercontent.com, separate Skogssikt AI workspace,
existing skogssikt-ai-bridge service account, Member role, no workload
credentials or active API keys in the service-account view, and GitHub Actions
selected in Add credential. Owner paused before Create registration.
This is documentary UI evidence, not independent Mistral API/configuration
readback, and the actual JWKS, effective scope, budget and registration status
are not independently attested. Earlier owner reports Pay-as-you-go off,
1 EUR/month API budget and 7-day API-key rule; no evidence here of a federated
credential's expiry or effective workspace-wide cost cap.
No screenshot, account/workspace identifier, proof token or real nonce retained.

## Candidate and explicit constraints

- registration-candidate.yml is outside .github/workflows and additionally
  has a permanently false job condition, empty permissions, no checkout,
  actions, secrets, token endpoint or provider client. Even its sole shell
  step fails closed if invoked separately. No runnable live adapter.
- claim_rehearsal.py compares a closed, fictional record to a single
  fixed expected tuple. It consumes no JWT, does not verify a signature,
  has no actual clock, does not parse provider responses and cannot dispatch.
  Immutable-looking subject, owner/repo ID, environment, workflow/ref/revision,
  actor, event and attempt are hypothetical distinct metadata checks.
  A match always returns HOLD; repeated matches do not establish replay
  prevention or a global one-shot cap.
- test_candidate.py is explicit local-only, not a new CI route. Existing
  repository workflows, checks, rules, app installations, secrets, settings,
  and review-repo (Actions disabled per earlier owner evidence) remain unchanged.
  No new package, dependency, checkout or runtime acquisition here.

## Documentary design gates — no activation

Mistral's [federation guide](https://docs.mistral.ai/admin/identity-access/workload-identity)
documents a one-time registration audience and signed proof, deriving the
bound subject from that proof; runtime audience api-gateway is distinct.
The examples target Kubernetes workers, not proof of GitHub-hosted direct
model-API compatibility. GitHub [OIDC reference](https://docs.github.com/en/actions/reference/security/oidc)
describes branch/environment subjects and optional customized claims.
The default branch/environment subject alone does not bind an individual
workflow or dispatch event. An env subject also replaces branch in the
default subject. Local comparison of workflow_ref/event_name cannot enforce
Mistral's trust after enrollment. Therefore do not register a broad main or
environment subject now. Verify actual GitHub subject template and Mistral's
server-side matching; assess an exact workflow-bound immutable subject and
protected execution context, or a separately approved isolated repo design.
Do not globally change subject customization in Skog (may break existing
Azure OIDC integrations). Do not enable Actions in the review repo.

Before any actual registration:
1. Owner inventory of issuer JWKS, workspace Connectors and Limits (API scope,
   1 EUR/month applies to workspace/account consumption; verify provider
   enforcement and plan availability), service-account effective role and
   shared resources. Keep Member; no role escalation, no API key.
2. Select exact repo/ref/workflow/subject/runner boundaries and evaluate
   GitHub protection, workflow-change controls, fork/PR/alternate mint path,
   actual immutable ID subject and provider denial of alternative identities.
   No wildcard trust, no production or external AI data.
3. Separately design and review a confidential proof handoff into the owner's
   Mistral UI. A bearer token must never pass through chat, Actions logs,
   output summaries, repository files, artifacts, public URLs or shared clipboard
   services. No insecure workaround if a direct private handoff is unavailable.
   No request to create a registration until this mechanism and exact
   approved scope, TTL, revocation and no-extra-cost budget are established.
4. Only after explicit separate owner approval: one bounded registration
   proof path, no model request, no retries, no secret fallback, exact owner
   disposition and attempt custody. A run_attempt claim alone is not a
   durable one-shot cap. Stop on failure, uncertainty or stale base.
5. Verify the resulting exact credential subject/expiry and revocation
   behavior separately (revocation need not cancel already authenticated
   sessions). A separate bounded auth-only observation may be needed before
   any separately approved synthetic model call. No automatic progression.

Reference [service accounts](https://docs.mistral.ai/admin/identity-access/service-accounts)
and [limits](https://docs.mistral.ai/admin/billing-usage/limits). Member can
access shared workspace resources; no role-based inference of zero access.
No autonomous Mistral execution, GitHub writes, model provenance or grant.

## Verification and publication

Executed locally with existing Python 3.12.16 and PyYAML 6.0.3:
PYTHONDONTWRITEBYTECODE=1 python .github/ci/pm036-mistral-oidc/test_candidate.py -v
11/11 PASS (fixed YAML schema, path, fail-closed bash, mock identity/context
mismatches, missing and additional fields, time/type, event, stop, repeat).
No hosted execution or signature/actual policy/identity verification.
Mandatory three main docs, AGENTS, applicable project rules, roadmap,
backlog, decisions, inbox and direct-return/auth-boundary docs retrieved.
Inbox title search returned no open intake issue; incoming directory listing
unavailable with connector (partial), five visible review-repo PR unchanged
in observed list; no intake disposition or mutation.

Preflight 2026-12-25 17:09 UTC: 24 observed open PRs with direct state/head,
updated time and changed file lists, inventory completeness unverified,
main unchanged; nine older handover-only overlap and #2291 active overlap
on docs/AI_HANDOVER.md. Existing preflight returns HOLD.
Candidate branch only; no PR, no central handover edit until #2291 terminal
and fresh main/census plus re-test. Next append unique work-ID summary in
AI_HANDOVER and publish separately for owner review after reconciliation.
No Mistral calls, registration, token mint, new API keys or cost authorization.

Reconciliation after #2291 terminal/merged: new base e4437434acb7a7d4b9044fba99608b5282ad43ae; compare only independent PM035 code/tests/docs and central handover. Previous candidate 7d4a67be86b3c188309fdba47e55ed1f984ea486 preserved; 11/11 offline tests rerun. 23 observed open PRs; nine older handover-only overlap, no current observed overlap, no missing known file list, census not independently complete. REVIEW; unique handover append only, no automatic merge. New review before publication/merge.
