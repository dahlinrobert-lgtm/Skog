# PM-033-DAILY-DELTA-003 — permanent Samråd archive custody candidate

2026-12-25. #2307 verified merged at c8172f797418ca881cc4589e2cfd784c9628997b.
Main archive now has 44 dated paths, including all 14 recovered original blob
identities; the fifteenth remains on #737 and the recovery branch pinned at
ce41216b30269695a287343c505d5a7076015082. Previous raw byte verification: 15/15,
not nationwide data or a full hosted geospatial integration check.

## Reuse the existing architecture

The daily collect-samrad.yml and the monthly
skogsstyrelsen-monthly-source-audit.yml both use collect_samrad.py and a
rebuildable create-pull-request branch. Only the regional monitor already has
the protected cumulative branch design. Repository ruleset listing currently
shows Protect main, Protect-project-manager-history and
Protect-regional-monitor-history; no dedicated Samråd history rule observed.
Do not infer effective privileges from this listing.

Proposed distinct samrad-monitor-history branch, limited to dated archive
objects plus independently qualified immutable observation receipts. Seed
from exact current main + #737/recovery union of existing objects, never
infer omitted historical days. Create-only branch provisioning and separate
active ruleset on exact ref with deletion/non-fast-forward protection,
no bypass and a verified read-only ruleset-evidence identity, patterned on
the existing regional gate. Owner approval is required before provisioning
or changing rules/permissions; no new secret, token, branch or cost here.

## Candidate implementation

scripts/samrad_archive_custody.py creates ONLY a local detached Git tree
from pinned local source tree/commit IDs. It reuses original Git blobs,
checks exact path/date/mode, refuses differing bytes at an existing name,
unions both archives idempotently and validates tree readback and addition-only
diff. It uses a temporary index, not the current index, HEAD or remote refs.
Nonarchive changes in source trees are deliberately not imported.
It does not itself call GitHub, fetch, commit, push or qualify raw payloads.
A trusted isolated Git repo/environment is assumed; this is not a sandbox,
a full protected-ref writer, a source-completeness gate or immutable WORM.

Six local test methods passed in Python 3.12.16 / Git 2.56.1, including a real
disposable local bare Git repository and competing sibling commits where
the second normal push is rejected; after union with the accepted head,
the retry adds its original observation without dropping the first. Also
tests review reconstruction, original latest preservation, idempotency,
conflicting path, symlink/nested/unknown path and invalid revision/date.
Command: python -m unittest discover -s tests -p test_samrad_archive_custody.py -v
py_compile PASS. Initial test failure exposed ls-tree ancestor metadata;
fixed by permitting only the two exact expected directory-tree entries.

## Integration gates (not activated)

1. Owner approves branch seed and protection separately, validate exact
   tree/readback and ruleset; retain original recovery branch and current PR.
2. Stage both collector routes, not only daily. Before collection require
   verified protection, exact scope and known retained history. Each producer
   qualifies its own new snapshot/manifest (exact blob/size/digest, gzip,
   scope and completeness checks). Persist immutable snapshot and per-run
   receipt first, even if later event-bundle/PR construction fails. Failed or
   partial observations get diagnostic receipts, never advance complete view;
   legacy files retained without upgrading their eligibility.
3. Candidate archive commit parent must equal latest verified protected head.
   Normal fast-forward push only; on concurrent rejection fetch bounded once
   and recompute union from exact original objects. No forced update or
   deletion, no silent overwrite. If persistence fails, stop downstream
   publication and retain bounded existing-copy failure evidence for
   explicit recovery. Independent readback and expected head receipt before
   derived latest or review branch may advance. Protect against file deletion
   even in fast-forward commits via exact prior-prefix comparison; a branch
   ruleset alone does not ensure this. Retention/rollback threats remain to be
   qualified, including failure before remote persistence.
4. Daily/monthly routes must coordinate archive writer and PR scopes;
   rebuild derived event data from the durable union without dropping old
   files; avoid duplicate archive ownership in competing PRs. Verify latest
   by complete observation timestamp and scope rather than whichever job
   finishes last. Keep current schedule, scope and rights. Existing daily
   workflow push paths currently can trigger real collection on merge of
   workflow/script changes: separate owner approval before any activation.
5. Qualification: no network local Git tests, then separately owner-approved
   hosted synthetic rehearsal of exact protected writer and failure/recovery,
   then explicit operational approval. No new national source access or
   private report, production switch, schedule or retention change here.

Next after custody qualification: compare actual production feature-delta
formats against the normalized candidate on identical inputs, with restore
and checkpoint/index overhead. Do not delete original archives to save space.

## 2026-12-25 — owner-provisioned seed, protection and writer guard

Owner approved creating the separate history branch with 45 already-existing
originals. Seed commit c317e0c953b3cc877ea6b668e19b912c1d47a4bb has exactly
archive-only tree f4997fcff5e1fc1c84e1c885bedee89117236dee, parent retained
recovery commit ce41216b30269695a287343c505d5a7076015082 (not orphan).
All 45 paths/blob identities/sizes match the recovery commit (18,038,753
reported compressed bytes); 44 main and #737's remaining original united.
Read-only verification of owner-created ruleset 30519055:
Protect-samrad-monitor-history, exact refs/heads/samrad-monitor-history,
active, deletion and non_fast_forward, empty bypass, current user can bypass
never. Same principle as regional. Effective branch-rules endpoint was
unavailable through connector; no deny-write/deletion probe performed.
The branch remains at seed, no automatic writers activated.

New scripts/samrad_archive_writer.py is a detached local commit preparation
and prefix-validation guard. Validates exact observed ruleset shape,
archive-only tree, exact single parent and strict monotonic blob/path prefix
for every transition from pinned seed (bounded 4096 transitions, no trusted
checkpoint renewal yet). Explicit qualified-blob allowlist; collisions,
unapproved additions, mismatched source, ambiguous rule, empty commit,
merge, ordinary fast-forward deletion or rewrite, and delete/re-add chain
rejected. Idempotent event retries do not create a commit. Does not mutate
working index or refs, call provider, look up credential, fetch or push.
Rule metadata input is not authenticated enforcement evidence; upstream
source qualification and independent receipt ledger remain mandatory.

13/13 local test methods PASS (6 earlier + 7 writer, 1.463 s,
Python 3.12.16/Git 2.56.1), compile PASS.
Command: python -m unittest discover -s tests -p 'test_samrad_archive_*.py' -v.
Actual read-only retrieved ruleset metadata also passed qualify_ruleset.
Local competing writers use Git update-ref CAS in disposable test only:
stale expected head fails, recomputation preserves both observations;
ordinary deletion + later re-add detected by full chain. No production
branch mutation after seed, no remote write qualification, no schedule,
new source, actual provider checks, secrets or cost. Current user bypass
metadata does not establish effective privileges of the future Actions
identity. Need bounded real hosted evidence of protected writer and
independently retained expected head before production publication.
