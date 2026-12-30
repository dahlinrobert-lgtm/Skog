# PM035 B2b.2b.5d — bounded GitHub-hosted runner documentary feasibility observation

Work-ID PM-035-V1-VISUAL-PROTOTYPE. 2026-12-30. Result ROUTE_A_DOCUMENTARY_HOLD / ACTUAL_NOT_RUN. [#2683](https://github.com/dahlinrobert-lgtm/Skog/pull/2683) verified merged. Predecessor [joint boundary review](PM_035_JOINT_BOUNDARY_REVIEW_B2B2B5C_20261229.md), Git blob `f80045eb76ea621a6cb87fc9cce5d59814398d73`, binds both inert contracts and requires independent E and complete W/E/S/A boundary. This is a documentary observation by main AI, not independent external attestation, a real host proof, a determination that a mechanism cannot ever exist, or permission to configure/test a host.

## Owner-approved scope and read ledger

Owner explicitly approved B2b.2b.5d after the exact six candidate URLs and the 15 minute / 0 SEK additional cost / no execution limits were presented. Allowlist recorded before first read at 2026-12-30T14:36:01.016Z. Retrieved two of six official documentation pages on 2026-12-30, approximately 14:36 UTC; the retrieval tool reports crawl today, no immutable publisher revision available. Source facts below are paraphrased, no original file or external code copied. Stop first unresolved material prerequisite per merged plan, no alternative sources/retries. No account/private repository observation in this step; current settings, remaining included compute/storage, spend and actual final billing unknown. Zero additional paid resources or Actions dispatch initiated; ordinary existing PR checks may run.

| ID | Exact approved URL | Observation |
| --- | --- | --- |
| A1 | [Hosted runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) | READ; 2026-12-30 14:36 UTC |
| A2 | [Hosted runner concepts](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners) | READ; 2026-12-30 14:36 UTC |
| A3 | [Workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) | NOT_READ_STOP |
| A4 | [Workflow artifacts](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflow-artifacts) | NOT_READ_STOP |
| A5 | [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) | NOT_READ_STOP |
| A6 | [Budgets and alerts](https://docs.github.com/en/billing/concepts/budgets-and-alerts) | NOT_READ_STOP |

No linked pages were followed; scope ended after A2. A3–A6 are listed only to preserve the approved exact scope, not as evidence. No inference of actual quota/policy from earlier owner observations.

## Source observations and immediate decision

- A1, **Standard GitHub-hosted runners for private repositories**: standard `ubuntu-24.04` is listed as a Linux x64 VM with 2 CPU, 8 GB RAM and 14 GB SSD. Private standard runner usage draws on included compute and can be billed thereafter. These are whole-VM platform specifications, not dedicated 256 MiB/0 swap/16 tasks/1 MiB workload enforcement nor a promise of free use.
- A1, **Administrative privileges**: Linux VM jobs can use sudo without a password. Job-level access therefore does not itself establish a separate E protected from W; an explicitly designed, reviewed privilege boundary is still required. A1 **IP addresses/Communication requirements**: published ranges include unrelated cloud workloads; essential runner/service communication and artifact/log transfer have separate connectivity needs. A blanket VM-wide provider-only network claim would conflict with essential service traffic. A dedicated W-only default-deny path with bounded separate E/A connectivity could be considered conceptually, but is not supplied/proven by those IP ranges or service requirements. Broad allowlisting is not a dedicated peer or L3 counter.
- A2, **Overview/Runner images**: jobs receive fresh VM instances on standard multi-core hosted runners; provided tooling is refreshed regularly, with runner-image information in job logs. This supports a candidate baseline and ephemeral job allocation, not host-specific independent control or attestation. A2, **Preinstalled software**: nested virtualization is explicitly experimental/unsupported rather than a guaranteed fallback. A2 **Cloud hosts**: eligible 2-core and 4-core Linux runners may be placed across cloud providers. No current image/cloud instance/privilege/cgroup evidence for this owner's private job was read.

**First unresolved material prerequisite: R01 independent external E.** The sources describe a platform-managed job boundary and job admin privilege, but do not document a dedicated independently bounded control plane, protected from W, implementing the exact membership/admission and provider/observer controls. R02 likewise not substantiated. A new job census would not establish E. A credible mechanism connecting those capabilities to every required gate is absent from the authorized observations. STOP after A2, do not read A3–A6 or start a host probe. This is insufficient evidence, not proof that a locally designed sandbox on this VM is inherently impossible. Do not equate root privilege, VM separation, service isolation, or an external GitHub job timeout with all required independent enforcement. A remains HOLD as the current acquisition route.

## Gate-by-gate documentary status

All actual statuses HOLD/NOT_RUN; PARTIAL below indicates relevant general documented capability only, not a gate pass. MISSING means no accepted evidence for the specific requirement in these observations, not that feature absence was proven. Later topics not read are explicitly unassessed.

| Gate | Documentary assessment | Actual evidence gap |
| --- | --- | --- |
| R01 | PARTIAL / blocker | Fresh hosted VM and admin access documented; independently protected bounded E, exact host/image/mechanism, reviewed permissions and fresh owner policy/quota missing. |
| R02 | MISSING | VM/job allocation does not establish a dedicated W including bootstrap and every descendant, effective ancestors, denied migration or independent admission/complete accounting. |
| R03 | PARTIAL | Whole VM RAM spec only; independent finite aggregate charged memory controller and overlimit outcome missing. |
| R04 | MISSING | No enforced zero-swap W or attributable ancestor/readback evidence. |
| R05 | MISSING | No independent 16-task aggregate limit including threads/descendants. |
| R06 | MISSING | No aggregate CPU/rate plus independent monotonic full-attempt deadline/cleanup proof. Workflow syntax A3 not read. |
| R07 | PARTIAL | Whole VM storage spec only; hard aggregate S quota incl metadata/inodes/temp/overlay/deleted-open and FD ledger missing. |
| R08 | PARTIAL | Service connectivity for logs/artifacts known; actual bounded E/A staging, complete output/receipt accounting and custody missing. A4 not read. |
| R09 | PARTIAL | Fresh VM allocation/lifecycle is general platform evidence; independently bounded kill/reap of all W without unrelated signals, no descendants/handles/escapes and cleanup missing. |
| N01 | PARTIAL / blocker | Runner and service networking requirement documented; broad public ranges unsuitable as narrow allowlist, no independent dedicated W-only route/all E paths default-deny and exact DNS/peer binding. Whole-VM provider-only assumption incompatible with normal service traffic. |
| N02 | MISSING | No independently pinned actual system trust provenance or exact host/chain/peer validation. |
| N03 | MISSING | No attributable dedicated bidirectional L3 counters, cap/latent/stop/cleanup proof, separate service-accounting bound or actual physical-wire limit. |

Counts: 6 PARTIAL (R01/R03/R07/R08/R09/N01), 6 MISSING (R02/R04/R05/R06/N02/N03), 12/12 actual HOLD, 0/12 actual qualified. No categorical impossibility claim for standard runner; no inferred permission or cost guarantee. Current private Actions policy and included-budget hard stop not reread; billing and artifact sections intentionally not reached.

## Recommended next decision — no new execution

1. Keep A standard-hosted runner available for already reviewed synthetic-only work and previous custody functions; no further actual acquisition/host tests under this proposal. Historical offline receipts unchanged and not reread.
2. Ask owner whether **B, an existing independently controlled Linux environment** with a credible distinct external E, dedicated W, hard quota and isolated measured route, is available. If yes, nominate exact existing host type/control scope, not its secrets, user identity or address; prepare documentary boundary comparison and new explicitly reviewed permission/cost plan. No new VM, self-hosted runner registration, cloud resource, container, kernel/privileged change or paid setup by implication.
3. If not, choose **C, owner local route**, as documentary design only if owner wishes (prior Windows/local context does not establish Linux support, current availability or equivalent controls). Or **D, design alternative** without weakening actual gates: offline review of acquisition architecture and potential staged verified original runtime material custody, with exact source/provenance/rights and separate grants; no substitution for B3/C or actual browser qualification. Continue disjoint existing portal design/synthetic work only if explicitly prioritized. No repeat of census to seek favorable result or assumption that Azure hosting support grants a Linux runner.

B2b.2 actual metadata, B2b.3 provenance, B3 archive/closure, C runtime isolation, D first seven actual browser cases, E hosting/human acceptance HOLD. 0/45 actual first seven NOT_RUN. All real host/mechanism/limit selections null. No actual provider requests, no private access, no private receipt reread, no install/download/runtime, no live trust/DNS/port/network tests, no workflow or settings change, no extra paid resource initiated.

## Verification and publication

Reviewed main `2a6c7cb7cbfbbd7acd5c4ea1f84561be82d71b5a`: mandatory three status files freshly read and 13/13 fetched public doc Git identities matched, 12/12 joint contract reference pins unchanged, 48/48 retained local public fixture Git blobs match. Earlier 36/36 pure model tests, 150/150 prior tests and original custody observations historical, not rerun or privately reread. Documentary review only. No new code or tests. Direct public doc observation within 2/6 reads, stopped at R01 after A2. Initial publication preflight 2026-12-30T14:37:00Z: 24 observed open PR sets, complete paginated direct file/state observations; nine older handover-only REVIEW and active recent central-handover overlap [#2685](https://github.com/dahlinrobert-lgtm/Skog/pull/2685) HOLD. Candidate locally retained; no PR publication or main write pending fresh main/overlap control. No auto-merge.

Documentary structure, exact approved URL ledger, gate roster/count, retained denial status and scope checks: 10/10 PASS.

Publication refresh after verified merge [#2685](https://github.com/dahlinrobert-lgtm/Skog/pull/2685): main `3f24bc788fbe98edec21a528a4416e96c8e31f67`, three mandatory status files reread, 13/13 public document Git identities verified, 12/12 joint pins and 48/48 retained fixture blobs unchanged. The retained original review SHA-256 `c1f876fca1b87c8f5625ffff735e0028ddc67f756f1680d82be8ffc1db2cad29` was rechecked before append. 10/10 documentary checks retained, not new runtime testing; two official page reads only, no reread/retry. Preflight 2026-12-30T14:42:57Z: 23 observed open PR sets, complete paginated direct file/state observations; nine older handover-only REVIEW, no active target overlap or HOLD, non-atomic. All prior main including independent #2685 preserved byte-for-byte; no deletions or auto-merge.

Owner asked whether to pursue D or pause until private home computer is available. Recommendation: pause actual qualification rather than start another speculative synthetic/architecture branch; finish approved documentation only. Owner has not selected a new host or authorized any host reads, setup or execution. When owner reports access to the private computer, separately scope a read-only local capability review, initially identify existing OS/runtime and independently controlled boundary feasibility; Windows alone does not meet the Linux candidate or actual isolation gates. If it cannot meet the requirements, revisit D documentary design on explicit owner choice. No automatic test or installation on return.
