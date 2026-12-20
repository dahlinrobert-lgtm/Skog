# Private mail-derived Project Manager tasks (candidate)

## Scope and evidence
The existing private Project Manager History repository is already registered as an active inventory project. The ordinary collector reads all open issue pages and projects only issue metadata into the authenticated private snapshot; no new API permission or publisher change is needed for this UI candidate. The existing scheduler and workflow views remain unchanged.

Owner-requested mail tasks are ordinary private issues, with exact title format:
`[PM-MAIL][P0|P1|P2][YYYY-MM-DD or NO-DATE] Action title`.
P0 is an urgent owner action; P1 covers scheduled failure review; P2 is general follow-up. Dates are issue-provided due dates, not verified account expiration times. Only exact repository identity, private=true, successful observation, valid unique open issue IDs, exact title syntax, and exact private issue links are accepted. Invalid data is unknown, not zero. Partial/stale snapshots show an explicit qualification. No inbox data is fetched by the browser; real issue content, credentials, IDs from emails, and recipient details must never be embedded in the public repository. Existing issue metadata is projected via the established private snapshot. On logout or render failure, list and summary are reset. The general work list excludes issues rendered in this panel; total work KPI is unchanged.

## Intake boundary
Email is an alert, not proof of unresolved status or trigger. Verify the actual schedule event and workflow/run identity in GitHub before treating it as a scheduled failure; group by exact repository/workflow identity and check for an existing open task and already processed historical run. Check newer comparable runs before declaring continued failure. Successful routine runs do not generate tasks. Account/expiry alerts need owner review; no automatic credential rotation, token values, direct token-setting links, downloads, reruns, or issue closure. Keep real issues in the private history repository only; use sanitized titles and summaries. No change to production data, source rights, permissions, workflow cadence, collector or Azure.

## Verification
Local Node 24.24.0 syntax check and 5/5 focused synthetic tests (private/invalid/duplicates/dates/URL/order, stale/empty/unknown, UI wiring). Test command: `node --test tests/test_project_manager_mail_tasks.cjs`. No browser execution, hosted CI or live snapshot acceptance yet. After PR review/merge, wait for an ordinary published inventory; verify the exact private owner view, link, ordering and non-duplication, no manual dispatch. The existing read model means a newly opened issue appears only after successful inventory/publication; the candidate panel is not deployed.

Central handover to be updated after current overlapping PR is reconciled; do not overwrite existing history. No private task identifiers, actual mail details or credentials are recorded in this public document.
