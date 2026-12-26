# PM-033 — connector-compatible exact journal bootstrap (2026-12-26)

#2379 merged. Owner asked to continue after proposed journal provisioning. Preflight: samrad-monitor-journal absent, protected samrad-monitor-history unchanged at c317e0c953b3cc877ea6b668e19b912c1d47a4bb, 45 originals, active ruleset 30519055 exact branch with deletion/non_fast_forward and no bypass. No production journal ref or object provisioned yet.

The authorized GitHub connector can create Git commits only with at least one parent. Existing local parentless journal genesis therefore cannot be provisioned through that interface. This change supports a second, explicitly bounded genesis shape: exactly one parent, the pinned archive seed; genesis tree must still contain only the exact canonical genesis.json, not inherited archive paths. Existing parentless mode remains valid; unrelated genesis parents, inherited tree paths and ordinary journal rewrites fail closed. Archive-only seed shape validated. Root remains independently pinned, first-parent replay stops at root and does not interpret seed ancestry as receipt events. The anchored genesis necessarily references preexisting archive history as ancestry, but adds no duplicate forest payloads and changes no archive ref. Intent and receipt parent rules unchanged.

Both local real-data replay modes (parentless and seed parent) PASS against exact retained Dec 23/Dec 22 originals. Each preserved original and candidate across simulated runner loss, restored receipt exactly, two journal events, ten negative cases (including unrelated genesis parent and inherited archive paths); metadata 2095 bytes per local replay, unchanged. py_compile PASS. Local rule fixture only, no remote or production identity qualification.

## Exact prospective production bootstrap

Archive seed `c317e0c953b3cc877ea6b668e19b912c1d47a4bb`; scope from independently pinned repaired latest manifest blob 8f626962713061e24ab882ebdf98db52c06d2526: `9c597758897297d34eb6ae733e56c5998587de4ff478fd8e82ae1a510dcfa76a`. Config blob 6467025b98baff2b5aa0b39c36ae5df5f3de02f3 unchanged. Canonical 216-byte genesis JSON (no terminal newline):

```json
{"schema":1,"scope_hash":"9c597758897297d34eb6ae733e56c5998587de4ff478fd8e82ae1a510dcfa76a","seed":"c317e0c953b3cc877ea6b668e19b912c1d47a4bb","tail":"111629f51f88daa069e10dedcd7111ffcab62c86a1d07112ef5356bbdccf0ac1"}
```

SHA-256 4aa09105779a57157042695d5e20c807d75826579adc3ca9d30fddf6b550156c; Git blob 2bf98f6703f17d49644b88352516f1e648f2c161. After this guard change merges, fresh preflight then create tree without base (only genesis.json, mode 100644), commit parent exactly seed, verify complete tree/parent/blob separately, create missing journal branch at that exact commit (never overwrite). Owner must activate exact-target deletion and force-push protection, empty bypass, no linear-history requirement because intents retain extra parents; independently verify rules and initial root/tail. No collector, workflow, archive, private data, source calls, paid service, manual dispatch or old PR closure included. Actual remote identity/independent witness/canary still HOLD.

Fresh main 9f7a597cc938dd086ab5611ebd52ff4bb3774dc4; eleven relevant pins unchanged. Known old #737 manifest overlap only, no candidate path overlap. No auto-merge.
