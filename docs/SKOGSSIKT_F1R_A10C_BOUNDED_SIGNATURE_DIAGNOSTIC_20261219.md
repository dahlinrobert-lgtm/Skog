# F1R-A10c-A — fixed-scope signature diagnostic proposal (2026-12-19)

## Owner decision and limits

Owner chose A: prepare limited diagnostic using existing private Windows installation as conditional trust basis. Explicitly no real execution, download or installation approved. No independent OS provenance established, no permission to alter trust, network configuration or cost. This is a proposal and mock report rehearsal, not a runnable launcher or an execution grant. No command to run now.

## Proposed exact diagnostic, not yet authorized

| Field | Proposed limit |
| --- | --- |
| Host | Same private AMD64 Windows PowerShell 5.1.26100.10248, exact nine previously observed file pins unchanged (A10b1/b2), no elevation or employer network |
| Sample | Only `[Environment]::SystemDirectory\mssip32.dll` (non-secret, existing, already observed) |
| Sample identity | 32768 bytes, SHA-256 `8c71160a0039e55aedf566465882076060d74989ba8b67a9b808ef0f2ac574cd` |
| Call | One invocation of module-qualified Microsoft.PowerShell.Security Get-AuthenticodeSignature, literal single path, no wildcard, no content execution, no retry |
| Scope | Diagnostic status and reported selected signature type (catalog/embedded/none); no independent expected signer or anchor pin established. Microsoft Windows publisher is a hypothesis only; no candidate acceptance even if Valid |
| Process | Proposed one exact pre-pinned 64-bit PowerShell worker, noninteractive, no profiles, explicit sanitized environment, absolute path, no child tools, no dynamic module path; whole-process containment and exit confirmation required before use |
| Bounds | Proposed maximum 60 s wall clock incl pre/post checks; 4096-byte sanitized output; no retries; entire process/scope exit confirmed before restoration |
| Network | No outbound access intended; independently checked external isolation for host and relevant services required, not just command flags. No new firewall rules, adapters disabled or disconnection in this PR |
| Store | Existing OS signature provider may consult local stores/catalogs/cache internally. No direct store enumeration/export/import, cache clear, root update, or trust-setting change requested; no claim that the provider never touches stores or caches |
| Data | No paths beyond fixed sample label, certificate subjects/serials/raw certificates, usernames, environment, tokens, network logs or raw exception text in returned report |
| Result | Always HOLD; diagnostic only, never installation/SDK/Google/browser authority |

Why this sample: already pinned in A10b1 and rechecked in A10b2, so no additional inventory or acquisition needed to *select* it. It is itself part of the verifier family; this intentionally tests only the behavior of the existing OS signature API, not integrity of that verifier or independent Microsoft provenance. Authenticity/expected signer and anchor identities remain separate blocking requirements for any installer verification. Do not equate reported status or strong-name token with trust.

## Required execution design review (before any permission request)

1. Preserve exact existing nine pins; recheck all before and after the proposed call. Retain the exact sample through a read-only, deny-write/delete handle, use existing reviewed final-path/identity checks, compare pre/post file identity, size and digest; if the API can only take a path, bind the path to retained identity and reject uncertainty. Do not weaken existing reparse/hardlink/SDK gates. No unreviewed P/Invoke; if this binding cannot be implemented without the unavailable SDK, HOLD and select separately reviewed independent route or safe alternative.
2. Select external no-egress enforcement and independently observable isolation/restoration. Proposed owner-local disconnected run may be considered only after a separately reviewed method to cover all network paths including other interfaces, VPN/tethering/virtual adapters, relevant services, and reconnection behavior; no claim that local flags, process-only filtering or an owner checkbox are proof. No remote session relied on. Do not change network settings now. If no suitable practical boundary is available, HOLD and revisit independent baseline. Ensure worker/service side effects can be bounded; do not kill shared system services or assume process exit ends service work.
3. Review process containment, hard deadline, output cap and cleanup; terminate only owned scope, never shared OS processes. If termination/cleanup or restoration is uncertain, report HOLD and do not reconnect/continue without explicit safe recovery review. No unreviewed worker or actual script in this PR.
4. Approval must name exact reviewed runner/source SHA, sample pin, host/scope, maximum one call, time/output limits, isolation method, local trust-provider implications and restoration method. Owner's present decision is preparation only. A later exact consent is consumed once; no auto-retry, fallback to network, store change, alternate sample or privileges. Nothing in mock output can count as consent.
5. Result review limited to status enum and reported signature type, signer and timestamp presence booleans, pin/identity and containment/cleanup outcomes. Unknown or invalid result HOLD; even reported Valid with Authenticode type remains HOLD. No actual chain freshness, signer identity, root/anchor, independent timestamp proof or embedded-only guarantee. Any future report format must be reviewed separately (mock fields cannot be relabeled as real evidence).

Microsoft [Windows PowerShell 5.1 cmdlet reference](https://learn.microsoft.com/en-gb/powershell/module/Microsoft.PowerShell.Security/get-authenticodesignature?view=powershell-5.1) documents catalog priority. [SignatureStatus](https://learn.microsoft.com/en-us/dotnet/api/system.management.automation.signaturestatus) and [SignatureType](https://learn.microsoft.com/en-us/dotnet/api/system.management.automation.signaturetype) inform the finite mock enums, not trust decisions. Cache-only API flags from A10c review are not exposed as such by this cmdlet and are not an egress boundary.

## Offline implementation

`os_signature_diagnostic_policy.py` / `test_os_signature_diagnostic_policy.py`: injected bounded mock report only (4096 bytes, exact single sample pin, scope, status/type, presence flags, positive mock gate requirements, one call, 60s bound, stopped states, strict JSON and no raw certs). All authority flags false; no host checks, API calls, actual process/time/egress enforcement, cryptography, approval ledger or executable launch. 18 new tests, 219/219 combined local synthetic regression; hosted CI pending. No new source or rights, F2 Google 0/3 GET and actual browser 0/8 HOLD; no Azure/F03/customer data or production change.

Next: merge reviewed PR and verify CI, choose and review a practicable isolation/containment approach before implementing the pinned live runner and submitting separate exact execution approval. No owner action or change now other than PR review.

## A10d isolation and containment review (2026-12-19)

[#1809](https://github.com/dahlinrobert-lgtm/Skog/pull/1809) merged `34906f1c2be65f11dae64e2de3635b893c27f10f`; updated PR UI/source 50479717999/50479717976 and main UI/source 50480205559/50480205642 success at run level. [A10d isolation/containment review](SKOGSSIKT_F1R_A10D_ISOLATION_CONTAINMENT_REVIEW_20261219.md) separates externally verified all-path network boundary and shared service/quiescence/recovery from owned Windows Job Object process scope (sealed, suspended assignment before resume, active-process-zero and pipe EOF evidence); no native runner or network changes. Owner feasibility question only, no disconnection. New injected ordered lifecycle rehearsal binds same boundary, report bytes/SHA, exact one mock call, 60s bound, nine pins/retained identity, service/recovery review, always HOLD/no restore permission. 16 new tests, 235 combined local regression pass; hosted CI pending. No real isolation, service, process, signature call or trust claim. Next owner feasible external isolation/restore review, then if viable pinned worker/identity integration and separate exact one-shot activation approval; otherwise revisit independent environment. No source/rights/customer/production/Azure/F03 changes. F2 Google 0/3 GET and actual browser 0/8 HOLD.
