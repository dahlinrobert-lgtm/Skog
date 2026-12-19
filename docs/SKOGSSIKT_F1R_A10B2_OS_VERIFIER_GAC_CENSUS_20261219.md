# F1R-A10b2 — existing Windows verifier GAC census (2026-12-19)

## Recorded observation

[#1804](https://github.com/dahlinrobert-lgtm/Skog/pull/1804) merged; customer UI PR/main 50410831622/50411106410 and source PR/main 50410831642/50411106394 successful at run level. Owner A10b1 report complete, PowerShell 5.1.26100.10248, seven of ten exact file paths observed. Three paths not observed: System.Management.Automation.dll and Microsoft.PowerShell.Security.dll in PSHOME, and the latter in the Security module directory. This is not proof of missing assemblies. Microsoft documents the [.NET Framework GAC](https://learn.microsoft.com/en-us/dotnet/framework/app-domains/gac); common assemblies may reside under Windows/Microsoft.NET/assembly. The observed hashes are local identities, not authenticated provenance. Zero reported network/external processes, no signature/store access or acquisition/install.

| Observed file | Bytes | SHA-256 |
| --- | ---: | --- |
| powershell.exe | 491520 | `95ce2acbc6cd9d7f4a22759d39a8d40fc2a53ceeecf068ef856849f0d2076961` |
| Microsoft.PowerShell.Security.psd1 | 776 | `fa7150089e8a67a0aad27cd324d119b9778ccbead6242397780c5d5077246d30` |
| wintrust.dll | 561856 | `2de26b4c20680ae57e0e723b27e70bfeb9cb3d33f8e79e88a0b51a7e19a5a1c8` |
| crypt32.dll | 1583016 | `48b06f94ba5b2614ceb1573d72fc71d00a97db79e1d24ce3e1c6e395f2f7bc10` |
| cryptnet.dll | 265920 | `440af621e97fd5fcb93f06393b8f3fd5af936de550e763380cc1f4c71cd6c795` |
| softpub.dll | 36864 | `1b6dca132e6b5411e24ca5076b434e764a2bf7ac25cebe575fe9375d57b6df75` |
| mssip32.dll | 32768 | `8c71160a0039e55aedf566465882076060d74989ba8b67a9b808ef0f2ac574cd` |

## Bounded owner follow-up (read-only)

Run once in the existing ordinary 64-bit Windows PowerShell 5.1 session. Copy only the block below. No elevation, download, external executables, module loading, signature API, certificate store query, configuration changes or installation. Recheck seven pins before and after; if Windows has updated, HOLD and return the sanitized stop rather than overriding pins. Only two exact named assemblies in GAC_MSIL/GAC_64, maximum eight version entries per directory, maximum 32 candidates and 32 MiB/file. Directory chain checks exclude reparse/offline/recall-required paths. Loaded assembly Location compared only to already observed paths; no traversal of unmatched paths, no claim of matching loaded bytes. Metadata/hashes and lexical paths do not prove OS integrity, full dependency closure or signer identity. PowerShell statically reviewed, not run on Windows by assistant.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Stage = 'scope'
    function Safe-Directory([string]$Path) {
        if ($Path -notmatch '^[A-Za-z]:\\' -or $Path.Length -gt 240) { throw 'path' }
        $Root = [IO.Path]::GetPathRoot($Path)
        if ([IO.DriveInfo]::new($Root).DriveType -ne [IO.DriveType]::Fixed) { throw 'drive' }
        $Parts = @($Path.Substring($Root.Length).Split('\') | Where-Object { $_ -ne '' })
        if ($Parts.Count -gt 20) { throw 'depth' }
        $Current = $Root
        foreach ($Part in @('') + $Parts) {
            if ($Part -ne '') {
                if ($Part -in @('.','..') -or $Part -match '[:*?<>|"\r\n]' -or
                    $Part.EndsWith('.') -or $Part.EndsWith(' ')) { throw 'component' }
                $Current = Join-Path $Current $Part
            }
            try { $Item = Get-Item -LiteralPath $Current -Force } catch [System.Management.Automation.ItemNotFoundException] { return $false }
            if ($Item -isnot [IO.DirectoryInfo] -or $Item.PSIsContainer -ne $true -or
                ([long]$Item.Attributes -band 0x441400) -ne 0) { throw 'directory' }
        }
        return $true
    }
    function Observe([string]$Path, [string]$Label) {
        $Parent = Split-Path -Parent $Path
        if (-not (Safe-Directory $Parent)) { return [pscustomobject]@{name=$Label; state='not_observed'} }
        try { $Item = Get-Item -LiteralPath $Path -Force } catch [System.Management.Automation.ItemNotFoundException] {
            return [pscustomobject]@{name=$Label; state='not_observed'}
        }
        if ($Item -isnot [IO.FileInfo] -or ([long]$Item.Attributes -band 0x441400) -ne 0 -or
            $Item.Length -le 0 -or $Item.Length -gt 33554432) { throw 'file_scope' }
        $Size = $Item.Length; $Stamp = $Item.LastWriteTimeUtc
        $Hash = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
        if (-not (Safe-Directory $Parent)) { throw 'changed_directory' }
        $After = Get-Item -LiteralPath $Path -Force
        if ($After -isnot [IO.FileInfo] -or ([long]$After.Attributes -band 0x441400) -ne 0 -or
            $After.Length -ne $Size -or $After.LastWriteTimeUtc -ne $Stamp) { throw 'changed_file' }
        [pscustomobject]@{name=$Label; state='observed'; bytes=$Size; sha256=$Hash}
    }
    try {
        if (-not [Environment]::Is64BitProcess -or $env:PROCESSOR_ARCHITECTURE -cne 'AMD64' -or
            $PSVersionTable.PSEdition -cne 'Desktop' -or $PSVersionTable.PSVersion.Major -ne 5 -or
            $PSVersionTable.PSVersion.ToString() -cne '5.1.26100.10248') { throw 'architecture_or_shell' }
        $Sys = [Environment]::SystemDirectory
        $ExpectedPs = Join-Path $Sys 'WindowsPowerShell\v1.0'
        if ($PSHOME -ine $ExpectedPs -or -not (Safe-Directory $Sys) -or
            -not (Safe-Directory $ExpectedPs)) { throw 'shell_scope' }
        $Stage = 'prior_pins'
        $Pins = @(
            @{name='powershell.exe'; path=(Join-Path $ExpectedPs 'powershell.exe'); bytes=491520; sha256='95ce2acbc6cd9d7f4a22759d39a8d40fc2a53ceeecf068ef856849f0d2076961'}
            @{name='Microsoft.PowerShell.Security.psd1'; path=(Join-Path $ExpectedPs 'Modules\Microsoft.PowerShell.Security\Microsoft.PowerShell.Security.psd1'); bytes=776; sha256='fa7150089e8a67a0aad27cd324d119b9778ccbead6242397780c5d5077246d30'}
            @{name='wintrust.dll'; path=(Join-Path $Sys 'wintrust.dll'); bytes=561856; sha256='2de26b4c20680ae57e0e723b27e70bfeb9cb3d33f8e79e88a0b51a7e19a5a1c8'}
            @{name='crypt32.dll'; path=(Join-Path $Sys 'crypt32.dll'); bytes=1583016; sha256='48b06f94ba5b2614ceb1573d72fc71d00a97db79e1d24ce3e1c6e395f2f7bc10'}
            @{name='cryptnet.dll'; path=(Join-Path $Sys 'cryptnet.dll'); bytes=265920; sha256='440af621e97fd5fcb93f06393b8f3fd5af936de550e763380cc1f4c71cd6c795'}
            @{name='softpub.dll'; path=(Join-Path $Sys 'softpub.dll'); bytes=36864; sha256='1b6dca132e6b5411e24ca5076b434e764a2bf7ac25cebe575fe9375d57b6df75'}
            @{name='mssip32.dll'; path=(Join-Path $Sys 'mssip32.dll'); bytes=32768; sha256='8c71160a0039e55aedf566465882076060d74989ba8b67a9b808ef0f2ac574cd'}
        )
        function Confirm-Pins {
            foreach ($Pin in $Pins) {
                $Row = Observe $Pin.path $Pin.name
                if ($Row.state -cne 'observed' -or $Row.bytes -ne $Pin.bytes -or $Row.sha256 -cne $Pin.sha256) { throw 'prior_pin' }
            }
        }
        Confirm-Pins
        $Stage = 'gac_census'
        $Windows = Split-Path -Parent $Sys
        $Gac = Join-Path $Windows 'Microsoft.NET\assembly'
        $Names = @('System.Management.Automation','Microsoft.PowerShell.Security')
        $Observed = @{}
        $Rows = @(foreach ($Name in $Names) {
            foreach ($Bucket in @('GAC_MSIL','GAC_64')) {
                $Base = Join-Path (Join-Path $Gac $Bucket) $Name
                if (-not (Safe-Directory $Base)) { continue }
                $Entries = @(Get-ChildItem -LiteralPath $Base -Force | Select-Object -First 9)
                if ($Entries.Count -gt 8) { throw 'entry_limit' }
                foreach ($Entry in $Entries) {
                    if ($Entry.Name -cnotmatch '^v4\.0_[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}__[0-9a-f]{16}$') { throw 'version_scope' }
                    if (-not (Safe-Directory $Entry.FullName)) { throw 'changed_directory' }
                    $Candidate = Join-Path $Entry.FullName ($Name + '.dll')
                    $Row = Observe $Candidate $Name
                    if ($Row.state -cne 'observed') { continue }
                    $Observed[$Candidate] = $Name
                    [pscustomobject]@{name=$Name; bucket=$Bucket; version_dir=$Entry.Name; bytes=$Row.bytes; sha256=$Row.sha256}
                }
            }
        })
        if ($Rows.Count -gt 32) { throw 'candidate_limit' }
        $Stage = 'loaded_state'
        $Loaded = @([AppDomain]::CurrentDomain.GetAssemblies())
        if ($Loaded.Count -gt 512) { throw 'loaded_limit' }
        $LoadedRows = @(foreach ($Name in $Names) {
            $Matching = @($Loaded | Where-Object { $_.GetName().Name -ceq $Name })
            $State = 'not_loaded'
            if ($Matching.Count -gt 0) {
                $State = 'outside_observed_paths'
                if ($Matching.Count -eq 1 -and -not $Matching[0].IsDynamic) {
                    $Location = $Matching[0].Location
                    if ($Location -and $Observed.ContainsKey($Location) -and $Observed[$Location] -ceq $Name) {
                        $State = 'matches_named_gac_path'
                    }
                }
            }
            [pscustomobject]@{name=$Name; state=$State}
        })
        $Stage = 'pin_recheck'
        Confirm-Pins
        [pscustomobject]@{
            decision='HOLD'; scope='existing_os_verifier_gac_census_only'; observation_complete=$true
            prior_pins_checked=7; prior_pins_unchanged=$true; candidates=@($Rows); loaded_observations=@($LoadedRows)
            network_requests=0; external_programs_executed=0; signature_checked=$false
            trust_store_accessed=$false; provenance_verified=$false; acquisition_allowed=$false; installation_allowed=$false
        } | ConvertTo-Json -Depth 5
    } catch {
        [pscustomobject]@{
            decision='HOLD'; scope='existing_os_verifier_gac_census_only'; observation_complete=$false
            stopped_at=$Stage; network_requests=0; external_programs_executed=0
            signature_checked=$false; trust_store_accessed=$false; provenance_verified=$false
            acquisition_allowed=$false; installation_allowed=$false
        } | ConvertTo-Json
    }
}
```

Return only JSON. Empty/partial results are valid HOLD observations, not proof of absence. Next review exact candidate identity and loaded state, independent OS provenance/trust basis and separately scoped egress/chain policy before any real signature API or vendor metadata. New offline strict shape parser and 17 tests, combined 200/200 local Linux synthetic tests; does not authenticate report or grant authority. F2 Google 0/3 GET and actual browser 0/8, HOLD. No Azure/F03/customer data or production changes.

## A10b2 result and A10c review (2026-12-19)

[#1807](https://github.com/dahlinrobert-lgtm/Skog/pull/1807) merged `fa716503327a340316c0989f2e80aee36b8f04ce`; UI PR/main 50478681720/50478976837 and source PR/main 50478681749/50478976794 success at run level. Owner A10b2 complete: 7 prior pins unchanged, two GAC_MSIL candidates (System.Management.Automation 6721024 bytes and Microsoft.PowerShell.Security 93696 bytes), both loaded lexical path matches; zero reported network/program/signature/store/provenance/acquisition/install activity. Nine distinct file identities observed across A10b1/b2, not trusted signatures or loaded-byte attestation. [A10c trust-basis review](SKOGSSIKT_F1R_A10C_OS_TRUST_BASIS_REVIEW_20261219.md) records exact hashes, owner choice between conditional OS baseline for diagnostic only vs independent verifier/reference. No circular self-trust or actual calls, no acquisition/install approval; separate exact sample, expected signer/anchor, isolation, freshness and native SDK gates remain. Reconstructed owner report regression added, 201/201 local tests green; CI pending. No new data/rights (source status/data overview unchanged), no Azure/F03/customer data or production changes; F2 Google 0/3 GET and actual browser 0/8 HOLD. Next obtain owner route choice, then separately prepare exact diagnostic approval (no execution implied).
