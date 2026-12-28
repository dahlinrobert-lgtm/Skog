# GD9.6e5c — control plan for an existing isolated test scope

2026-12-28 · INFRA-ONEDRIVE-ACCESS-001 · **HOLD, plan only; no provider access authorized.**

## Owner evidence and scope

[Skog #2567](https://github.com/dahlinrobert-lgtm/Skog/pull/2567) verified merged at `8d86acdf0eb22f2f40aa1574021a54ea77c6d7ea`. [Owner acceptance receipt](https://github.com/dahlinrobert-lgtm/Skog/pull/2567#issuecomment-8153754809): Robert reports 6/6 offline visual checks PASS (banner, simulated login, overview/both lists, 21 aliases/96 unresolved, narrow/wide, logout). Owner-reported only; device/browser and tested file digest not separately supplied; no production authentication or release acceptance. Owner also reports not knowing whether a separate suitable existing test container exists, and authorizes preparing this control plan only. No live inspection, new resource, role or policy change, real data access, or conditional-write attempt.

## C1 — owner-side nomination (proposed read-only manual review, not performed)

Use an already permitted private Azure Portal session on an authorized device; no workplace-policy bypass or new sign-in requested by this document. Do not use any work/employer subscription. Begin with the existing known project account in the private subscription; do not enumerate unrelated subscriptions or accounts. No automatic discovery, downloading, listing blob payloads, copying keys or secrets, or opening production data.

1. Confirm this is the intended private project subscription and known existing storage account. If unknown/unavailable, stop.
2. Inspect the existing container-name overview only, and the documentation of the intended purpose. Nominate at most one already dedicated synthetic-only, mutable nonproduction container. No production/source/archive container or prefix in a production container qualifies. No need to list blob contents. Unknown purpose or isolation => HOLD; do not assume an unfamiliar name means test-only.
3. For that container, inspect existing access scope/roles and identity, account/container data protection, WORM/legal hold/immutability constraints, versioning/retention and billing implications. Use only normal read-only metadata screens and privately held current grant evidence. Check that the designated dedicated identity lacks effective broader production grants, inherited broad grants or unintended credential fallback. Unknown effective permission, mutable policy, retained-version costs or scope => HOLD. A role name alone is not sufficient. No role activation, assignments, role edits, policy changes, create/delete/overwrite or permission probes. Any programmatic or wider provider census requires a distinct scoped plan and consent.
4. Report only owner-side classification, not account/subscription/tenant/principal IDs, endpoint, container name, keys, SAS, token, screenshots, real object names or contents. Alias such as TEST-A is optional; use the following sanitized return.

| Field | Allowed values |
|---|---|
| candidate | existing_dedicated / none / unknown |
| owner_private_scope | confirmed / unknown |
| purpose_isolation | confirmed / unknown |
| designated_identity_scope | documented_narrow / broader_or_unknown |
| mutable_policy | compatible / incompatible_or_unknown |
| object_version_retention_cost | accepted_for_review / unknown |
| private_binding_available | yes / no |
| changed_anything | no (otherwise STOP and reconcile) |

All confirmed values are documentary owner evidence only, not a fully authenticated provider attestation or capability proof. If the owner does not have a permitted private session, defer this review. A candidate with any unknown remains HOLD; none => defer the existing-resource path. Separate approval would be required even to propose provisioning with cost/resource/identity implications.

## C2 — privately freeze and review (not performed)

A candidate, if found, must be pinned in a private owner-controlled preflight: exact tenant/subscription/account/container/endpoint and dedicated principal, existing grant and effective scope evidence, one unique synthetic object path, API/client revision, execution environment and time window, applicable policy/config, retention/normal operation cost and sanitized approval receipt. No IDs or credentials in GitHub or this chat. No account-wide identity reuse. Do not infer the role from earlier AZ-04 or WORM evidence, or target project-manager/latest.json. If an automated metadata-only review becomes necessary, design endpoint/method/request/content/time caps and auth/management budget separately before asking for explicit consent. No generic Azure CLI discovery or fallback.

## C3 — review runner and eventual conditional proof

After exact scope review, freeze the inert runner against [GD9.6e5 plan](SKOGSSIKT_GD9_6E5_ISOLATED_AZURE_CONDITIONAL_PROOF_20261228.md): 5 data-plane requests planned (6 ceiling, runner denies sixth), 120s proposed, 1 KiB request body each, 8 KiB summed response body; conditional create, exact GET, If-Match A, stale B expected 412, final GET A. No automatic retries, redirects, discovery, cleanup or fallback; authentication/management budget separate. No live dispatch until bounds and isolation are reviewed and owner expressly approves one exact attempt. Ready for review is not execution approval. No production release, current storage availability or restore conclusion.

## Next order

GD9.6e5b owner PASS; GD9.6e5c control plan only, actual candidate unknown. GD9.6e5d real proof HOLD; production publisher/collector provenance and conditional publication review GD9.6f, GD9.7 actual recovery, and 032 Boden (0/20) separate. No source status/data overview change, no migration, no new paid resource. Initial staging held publication while #2568 and then #2569 overlapped the central handover. Both are now verified merged; refreshed main `3eacda4e3732294c0ca36e622587f74b492aa339` preserves the complete current handover. Fresh preflight: 23 observed open PR file sets, nine older central-only REVIEW, no active target overlap observed, census not authoritative. No automatic merge.
