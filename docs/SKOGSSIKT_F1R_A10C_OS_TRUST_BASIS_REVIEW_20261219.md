# F1R-A10c — OS trust basis and bounded verifier review (2026-12-19)

## Owner A10b2 observation

[#1807](https://github.com/dahlinrobert-lgtm/Skog/pull/1807) merged `fa716503327a340316c0989f2e80aee36b8f04ce`. Customer UI PR/main [50478681720](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50478681720)/[50478976837](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50478976837), source PR/main [50478681749](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50478681749)/[50478976794](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50478976794): success at run level. Owner returned complete A10b2 census: seven prior file pins checked and unchanged; two exact GAC_MSIL candidates and both already-loaded observations match named GAC paths.

| Assembly | Version directory | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| System.Management.Automation | v4.0_3.0.0.0__31bf3856ad364e35 | 6721024 | `da1e7260dbe790cf5ff0106821ce1ff75fb760e03542199d60c66a57b7cd4912` |
| Microsoft.PowerShell.Security | v4.0_3.0.0.0__31bf3856ad364e35 | 93696 | `9d24d2a9d3b5326a9bd8fcae8863fa5af32d37d7d0eee175600d7d4e89af8010` |

Both report `matches_named_gac_path`. No reported network requests, external programs, signature check, certificate store access, provenance verification, acquisition or installation. Nine distinct named file identities now observed across A10b1/A10b2 (not ten paths; original two missing assembly names now observed in GAC). Reconstructed report values replayed through existing shape parser; 201/201 local synthetic/regression tests, including one new report replay. Exact path matching does not attest bytes in memory, recursive dependency completeness, publisher or integrity of the running OS. The strong-name directory token is not an Authenticode certificate pin. No independent host evidence or clock evidence inferred.

## Decision gate: trust basis, not another census

Previous owner choice was to investigate built-in Windows verification, not to accept Windows as a trust root, invoke APIs, read stores, download or install. A10b1/A10b2 file discovery is complete. Do not iterate paths further without a specific unresolved dependency.

Two distinct routes are possible:

- **A — Conditional owner OS baseline (recommended for a limited diagnostic rehearsal only)**. Owner explicitly confirms this personal Windows installation, managed update channel and existing OS trust configuration may be treated as an assumption for a fixed-scope diagnostic. It is not independent proof of Windows' own provenance; no tool may validate itself into trusted status. Any candidate installer will still require independently justified expected publisher and anchor identities, complete package closure, freshness, custody and review. A compromised host remains outside what this assumption can prove.
- **B — Independent verification baseline**. If the owner does not accept A, remain HOLD and prepare a separately trusted verifier/environment or independent authenticated publisher/reference evidence. No tool or acquisition chosen and no costs authorized. Do not silently downgrade route B to self-verification.

Owner choice authorizes preparation of this route only. A separate exact execution proposal (sample identity/hash, call surface, expected output, resource/time bounds, egress containment/recovery, store scope, privacy and approval) must precede any diagnostic. No need to disconnect the host or execute anything now.

## API boundary and later acceptance

Microsoft [Get-AuthenticodeSignature](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.security/get-authenticodesignature) may choose the catalog signature over embedded content. A single Valid status is neither embedded-only evidence nor proof of absence of network requests. At most use the cmdlet as a diagnostic under separately approved isolation, never the final installer gate.

Microsoft [WINTRUST_DATA](https://learn.microsoft.com/en-us/windows/win32/api/wintrust/ns-wintrust-wintrust_data) describes cache-only revocation retrieval; [CertGetCertificateChain](https://learn.microsoft.com/en-us/windows/win32/api/wincrypt/nf-wincrypt-certgetcertificatechain) distinguishes URL caching for chain construction from revocation caching and documents disabling automatic root updates. These settings are relevant design inputs, not evidence that every provider or service performs zero egress. Missing/stale CRL/OCSP, chain errors, unknown root/publisher, ambiguous signer/timestamp/embedded-vs-catalog, inconsistent retained identity or cleanup failure all remain HOLD. Cached success alone does not establish freshness. No actual calls, store enumeration, trust changes, network policy changes or cache clearing in this PR.

Before an eventual real signature diagnostic: select exactly one already-existing non-secret sample, bind stable file identity and SHA-256 pre/post, identify independent expected signer/anchor and timestamp scope, review actual no-egress enforcement and restoration (not just flags), define bounded process lifecycle and sanitized report, review outcome separately. Native SDK ABI remains a separate required gate; no unreviewed P/Invoke or circular SDK bootstrap. No signature/publisher/chain acceptance or package acquisition follows automatically from a diagnostic. The real metadata and browser gates remain F2 0/3 GET and actual browser 0/8, HOLD. No Azure/F03/customer data or production changes.

## Owner route A selected and diagnostic proposal (2026-12-19)

Owner selected A (2026-12-19): existing private Windows OS baseline as explicit conditional diagnostic assumption only; no real execution, download or installation approved. [A10c fixed diagnostic proposal](SKOGSSIKT_F1R_A10C_BOUNDED_SIGNATURE_DIAGNOSTIC_20261219.md) selects one previously pinned non-secret system32/mssip32.dll (32768 bytes, exact SHA-256), one module-qualified signature cmdlet call proposed but not implemented/authorized; catalog-vs-embedded/status only, self-family diagnostic not independent provenance. Exact nine pins, retained identity, verified external no-egress boundary, bounded owned process lifecycle and restoration, local provider/store implications and separate consent remain gates. No direct store query or change, no network configuration changes. New mock-only report contract and 18 tests; 219/219 combined local regression, hosted CI pending. No runnable real worker; next review a practicable isolation/containment plan, prepare pinned runner and separately request exact execution approval. No new data/rights, F2 Google 0/3 GET and actual browser 0/8 HOLD; no Azure/F03/customer data or production change.
