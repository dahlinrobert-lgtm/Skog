# PM-036-MANUAL-LOCAL-001 — owner-local preparation and manual consultation (2027-01-01)

Owner reports access to the private home PC and selects option C (local preparation plus a manual consultation pilot). Base `3242e37b28ac20a44a69f16991e0c7bfe3a0e8d3`. This is a staged runbook, not qualification or activation of the API route. The home PC is not accessible to the assistant's execution sandbox, and no local observations have yet been returned. The existing [route readiness](PM036_MISTRAL_API_ROUTE_READINESS.md) remains authoritative: C2d/RG01–12 HOLD, C3/C4 NOT_RUN. The specialist follow-up has been sent; no later technical response was found in the scoped mailbox check. No mailbox contents or private identifiers are included.

## A — owner-local preparation (read-only, no provider contact)

The owner may open a normal non-elevated Windows PowerShell session with no profile, then run only the following diagnostic. It uses PowerShell built-ins and reports command discovery, not binary paths or execution. A Windows Store alias may appear present; presence is not runtime verification. Do not execute discovered tools, install packages, enumerate personal files, inspect credentials/environment, change policy, create keys, enroll identities, connect to GitHub/Mistral, or alter network settings. If any unexpected error or sign-in prompt appears, stop; no retry or fallback.

```powershell
$PSVersionTable.PSVersion.ToString()
[pscustomobject]@{
  OS64Bit = [Environment]::Is64BitOperatingSystem
  PythonCommand = [bool](Get-Command python.exe -CommandType Application -ErrorAction SilentlyContinue)
  PyLauncher = [bool](Get-Command py.exe -CommandType Application -ErrorAction SilentlyContinue)
  GitCommand = [bool](Get-Command git.exe -CommandType Application -ErrorAction SilentlyContinue)
} | ConvertTo-Json -Compress
```

Return only the PowerShell version and four booleans in private chat. No account name, device ID, path, token, screenshot or log. This is a capability inventory, not evidence for protected execution, WIF entitlement, egress, revocation, independent witness, cost enforcement or custody. No runtime test has been done on the Windows host. Do not publish owner output to GitHub without separate assessment/approval. No installation, local file write, provider/account interaction or additional cost authorised in A.

Decision: use findings to assess feasibility of the owner-local alternative only. If commands are missing, retain unknown/not ready; no automatic installation or route switch. Identity-only GitHub candidate remains preferred for assessment, not provisioned. Neither route is chosen/approved for live operations.

## B — manually relayed, non-operational pilot

Follow [consultant policy](PROJECT_MANAGER_AI_CONSULTANT.md) and [task allocation](PROJECT_MANAGER_AI_TASK_ALLOCATION.md). Nominate a small synthetic product-quality task: distinguish current, unchanged, delayed and incomplete observations in a hypothetical customer feed without implying deletions or certainty. No repo input, real source data, customers, keys, private files or links. Use a single standalone prompt, delivered manually by the owner only after an exact separate scope decision.

Before sending: confirm provider/actual displayed model or explicitly reported version/unknown, allowed exact prompt and input hash, owner-reviewed terms/data scope, reviewer (ChatGPT), one answer only, 10-minute proposed window, 0 SEK proposed additional spend, max 250 words output (not a hard token cap). No API, tools, web, connectors, attachments, onward transfer, retry or publication. If the selected UI/model would entail new spend or cannot respect the scope, do not send. Exact challenge and assessment key are not published in the public repo. Unknown model/usage remains unknown and prevents formal resource settlement/certification; this is a manual pilot only.

Return the original UTKAST in private chat with actually displayed model label, elapsed time, cost/usage if known, and any scope deviation. ChatGPT checks independently against the synthetic inputs and assesses whether suggestions are actionable without redoing the whole task. Rubric: accuracy (0–2), distinction between observation and certainty (0–2), false-deletion avoidance (0–2), concise usable wording (0–2), scope compliance (0–2); critical misrepresentation/scope violation stops acceptance regardless of score. Note reviewer time, rework and any missing evidence; do not infer savings from one unpaired trial. A later matched solo/joint trial requires the existing PM-037 controls, separate private novel challenges and independent blind reviewer. No pilot result is authority, qualification or publication clearance.

## Continued decision order

| Step | State | Next |
|---|---|---|
| A local discovery | STAGED / NOT_RUN | Owner returns minimal categorical output; assess without granting local runner trust. |
| B manual pilot | STAGED / awaiting exact scope | Owner confirms displayed model, permission to transfer exact synthetic challenge, version/cost/terms; then one manual return and independent review. |
| C2d vendor-supported route | HOLD | Await specialist response and assess existing vs separate empty workspace; read-only provider observation needs separate authorization. |
| C3 metadata | NOT_RUN | Exact host/identity/entitlement, independent witness/custody, egress, region/terms/cost and separate one-shot owner decision. |
| C4 synthetic inference | NOT_RUN | Separate exact prompt/model/operation approval after C3. |
| C5+ | PLANNED | Matched resource comparison and separately qualified ChatGPT-facing broker, then possible reserve role. |

No new provider request, credential, workspace, workflow, permission, API use, cost, data transfer or result has occurred. No expansion of offline synthetic API tests merely to increase count. Only the documentation and handover are proposed; no central status/index mutation. Main and 26 observed open PRs checked with direct state/head/timestamp and paginated filenames; no overlap found, authoritative completeness unverified (offline preflight REVIEW exit 2, no HOLD). AI-review issue title query zero, five separate review repo PRs visible; incoming directory enumeration unavailable, partial inbox. No auto-merge.


## 2027-01-01 — PM-036-MANUAL-LOCAL-002: owner discovery and first manual return

#2820 verified merged at `272259cb15d0c3f35d1f730aab3ecd00e3ab43af` (current base `272259cb15d0c3f35d1f730aab3ecd00e3ab43af`). Owner explicitly approves the exact manual prompt, no incremental spend subject to accepted service terms, local version-only check, and sanitized control-status documentation. No raw owner diagnostic, private path, challenge text/hash, assessment key or original model response is published here. The owner returns the manual draft directly to ChatGPT, not through an API/broker.

**A1 owner-reported discovery:** all four requested capability checks positive (64-bit OS and three command discoveries). PowerShell version omitted. This is owner-reported categorical evidence; no assistant execution on Windows, no binary/runtime verification, protected-host qualification or security assurance. A2 version-only scope approved, NOT_RUN: normal non-elevated PowerShell, one attempt each at `$PSVersionTable.PSVersion.ToString()`, `python --version`, `git --version`; if an alias opens a store/sign-in, unexpected prompt/error appears or a command is absent, stop that command; no retry/fallback, install or network. Return versions only, no paths/logs. Do not run any project code, pip, package manager or network/credential commands. No host/identity route selection from these checks.

**B first manual consultation (FEED-UX-001):** owner reports UI selection Mistral Flash 5 High; returned text reports Mistral 5 Flash. The specific backend/version, transport, tool/connector inactivity, elapsed time, token usage and actual incremental cost are not independently verified (unknown). Approved additional cost ceiling 0 SEK is not a measured cost. Exactly one returned draft was examined; no further model request authorized. The expected output is a small synthetic customer-feed wording exercise; no raw output or challenge is included. ChatGPT checks the returned text against the predeclared rubric independently of the reported author (but authored the prompt and is not a blind reviewer): five categories, respectively 2/2 accuracy, observation-vs-certainty, false-deletion avoidance, concise usable wording, visible scope compliance; 10/10 content-only. Text distinguishes complete/no-change from delayed/incomplete controls, preserves prior baseline and does not infer a deletion, and notes lack of real evidence. No critical textual deviation; the answer meets the requested length/format. Actual off-screen compliance, backend, source custody, timing and total resource use cannot be inferred. No code change, provider/API qualification, product release, formal settlement, savings claim or promotion credit; unknown usage remains unknown. No public release of original external report or intake issue is authorized by this summary.

Next: owner executes A2 version-only diagnostics and returns version strings plus optional elapsed time and displayed usage/cost of the completed manual pilot if already known (no provider query/retry). Assess actual local feasibility; not WIF or protected execution evidence. Further manual task requires new exact scope, and matched resource study remains separate PM-037 work. C2d/RG01–12 HOLD; C3/C4 NOT_RUN unchanged. No provider/credential/role/workflow/permissions change, additional API call, new test execution on Windows, or production activity in this documentation step. No additional cost incurred by ChatGPT for Mistral API activity; actual manual cost unknown.

Publication preflight: current main confirmed; 26 observed open PRs with direct state/head/time and paginated file lists, no observed overlap, authoritative inventory completeness unverified (offline REVIEW exit 2, no HOLD). AI-review title query zero, five separate review-repo PRs visible, incoming not enumerated; partial inbox. Append-only; no auto-merge.


## 2027-01-01 — PM-036-MANUAL-LOCAL-003: version observation and next bounded local/technical practice

#2821 verified merged at `c3aff77814d581dd94563fcce6031a151a2fa378`. Owner returns all three approved version-only commands with version strings (Windows PowerShell 5.1, Python 3.12 and Git for Windows); only broad sanitized status recorded, not patch-level fingerprint, paths, or raw output. All three are positive owner-reported command execution evidence, not independent host attestation, project-code compatibility, secure runner selection, current revocation/egress or credential custody. No runtime error reported. A1/A2 complete for the narrow owner observation. No newer technical vendor response found in the scoped follow-up search; C2d/RG01–12 HOLD, C3/C4 NOT_RUN.

### A3 — propose one local in-memory compatibility smoke (NOT_RUN on owner PC)

Purpose: verify Python isolated invocation and deterministic synthetic request digest/readback in the actual proposed Windows host, not add another API simulation suite. Separate explicit owner approval before local execution. One invocation from ordinary non-elevated PowerShell; ASCII-only fixed stdin snippet, stdlib only, no explicit file writes, package installs, external connections, process launches by script, project checkout, credentials, actual provider request or other inputs. No retry/fallback. Stop on any unexpected prompt/error; return only three booleans or sanitized failure. This does not demonstrate authenticated identity, persistent/witness custody, tamper-proof storage, network denial, protected execution or host qualification. The expected digest is public fixture metadata, not a secret or signature.

```powershell
@'
import hashlib, json, sys
raw = b'{"work_id":"LOCAL-FIXTURE-001","payload":"synthetic-only"}'
expected = "fdacaf9c874e78e0e2af107b44a84804cfac2912e0d380649561247cc3686090"
def verify(data):
    return hashlib.sha256(data).hexdigest() == expected and json.loads(data) == {"work_id":"LOCAL-FIXTURE-001","payload":"synthetic-only"}
flags = bool(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode)
positive = verify(raw)
negative = not verify(raw.replace(b"only", b"else"))
print(json.dumps({"isolated_flags":flags,"positive":positive,"changed_rejected":negative}, separators=(",",":")))
sys.exit(0 if flags and positive and negative else 1)
'@ | python -I -S -B -
```

Exact Python snippet run once in the assistant's separate Python 3.12.16 environment with the same Python flags and stdin via shell heredoc: exit 0, three expected true values. No Windows PowerShell or private PC execution claimed. This checks only fixture behavior and interpreter flags; no external enforcement of networking or filesystem. If Windows differs, HOLD the owner-local candidate and assess without automatic fixes. If succeeds, basic local Python feasibility increases, but WIF/host/independent custody remain HOLD; no automatic route choice or new broker deployment.

### B4 — proposed second manual, technical test-design task (NOT_RUN)

One fresh standalone synthetic ordered-history test-design exercise, no real repo/context, no exact challenge/answer key or hash published. Goal: assess whether one manually returned test proposal is technically useful and estimate review overhead, not repeat public offline suites merely to increase count. Reuse earlier manual route and owner-selected UI model as candidate only. Separate exact owner approval, accepted terms, one answer, max 250 words, max 10 min, 0 SEK incremental ceiling; no API/tools/web/connectors, links, files, retry or publication of report. Owner manually measures elapsed time and reports available usage/cost/model label (or unknown); ChatGPT records review and rework effort and independently assesses expected event/baseline behavior. No baseline-matched blind study or actual savings claim, no invented conversion between products, unknowns propagate. No scope approval for this new prompt from prior pilot. PM-037 remains authority for actual resource comparison; matched private challenge and authenticated blind reviewer still needed. If further manual work is not useful or scope/budget cannot be followed, defer rather than create more pilots.

Next: owner reviews this staged procedure, explicitly authorizes A3 and exact B4 scope before execution; report only minimal local categorical result and privately returned UTKAST/known measurements. Then assess whether to continue local preparation or pause pending specialist response. No new provider request, identity/workspace/role/credential, workflow, API, production, or cost change in this checkpoint. The separate GitHub-hosted and owner-local candidates remain unqualified. Existing C2d/RG01–12 HOLD, C3/C4 NOT_RUN unchanged.

Publication preflight: current main confirmed; 26 observed open PRs with direct state/head/time and paginated file lists, no observed overlap, authoritative inventory completeness unverified (offline REVIEW exit 2, no HOLD). AI-review title query zero, five separate review-repo PRs visible, incoming not enumerated; partial inbox. Append-only; no auto-merge.


## 2027-01-01 — PM-036-MANUAL-LOCAL-004: owner-local smoke and second consultation disposition

#2822 verified merged at `f75545e6a4cfc65a2e20e548e75c7b4728aa9302`. Owner approves A3 and B4 preparation, executes the fixed A3 snippet and manually relays one B4 answer after receiving the exact bounded text. A3: owner-reported three positive categorical results, matching the prior assistant Linux fixture run; code transcript is consistent with the staged snippet. Actual Windows process exit code not separately reported. This is a successful narrow compatibility observation, not independent machine attestation, authenticated message custody, filesystem/network enforcement, trusted host or runtime route qualification. No raw owner diagnostic, private path or exact device version published.

B4 SNAPSHOT-TEST-002: owner-relayed final UTKAST reviewed against the five specified ordered synthetic cases; 5/5 case dispositions correct (first baseline quiet, incomplete does not replace or create events, complete comparison uses last complete baseline, identical replay adds no events, conflicting ID rejects without mutation). Useful test design includes baseline and event-log comparison plus event-count checks. Final draft is concise and identifies that actual execution/storage/delivery/concurrency were not tested. No actual project test, implementation, independent blind review or publication approval follows. ChatGPT authored prompt and reviewed the visible final draft independently of the reported author; no execution or use of accompanying model deliberation as evidence. Original answer, prompt, hash, and any accompanying model deliberation remain outside the repo. No intake issue or report publication. Reported model label in answer Mistral 5 Flash, exact backend/version unknown. One displayed thinking-time indicator of 7 seconds reported (duplicated display text not summed); this is not total response/wall time, review effort, authenticated usage, confirmed budget compliance or evidence of savings. Cost, tokens/credits, off-screen tool activity and end-to-end wall/effort measurements remain unknown. No formal PM-037 settlement, matched arm, promotion, or actual resource saving claimed. No further model invocation authorized.

**Disposition / next:** A1–A3 complete as owner-reported basic Windows feasibility; B first product wording exercise and second technical draft content reviewed positively. Recommend pause A4 persistent broker/host implementation and further synthetic-only practice until supported route/identity/entitlement clarification or a separate owner-selected operationally useful manual advisory task. Do not expand tests merely to increase count. Keep the existing manual one-shot route available with exact separate terms/scope/budget/owner decision; no automated dispatch. If vendor answers, classify questions against C2d, compare supported host/workspace route and separately gate read-only feasibility, then C3 metadata and C4 inference each separately approved. No new API, credentials, permissions, workflow, provider or code changes in this checkpoint; C2d/RG01–12 remain HOLD, C3/C4 NOT_RUN. PM-037 remains authority for actual matched resource comparison.

Publication preflight: current main confirmed; 26 observed open PRs with direct state/head/time and paginated file lists, no observed overlap, authoritative inventory completeness unverified (offline REVIEW exit 2, no HOLD). AI-review title query zero, five separate review-repo PRs visible, incoming not enumerated; partial inbox. Append-only; no auto-merge.
