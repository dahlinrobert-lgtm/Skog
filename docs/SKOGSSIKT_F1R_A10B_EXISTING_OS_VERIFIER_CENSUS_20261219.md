# F1R-A10b1 — existing OS verifier identity census (2026-12-19)

Owner selected **investigate the existing Windows installation's built-in signature verification as separate trusted starting point**. Planning decision, not an actual trusted OS attestation or authorizing signature APIs, trust-store access, downloads, installation, elevation, configuration or costs. Prior architecture remains separate owner-local SDK/Build Tools. Existing verifier must be pre-existing, independent of the candidate, and reviewed for origin, custody, dependencies, exact API semantics and egress/revocation. A hash census is not proof of authenticity, loaded module closure, secure OS or support.

## Bounded owner-local file census

Existing 64-bit Windows PowerShell 5.1 Desktop at expected system location only; named standard-path files, no PATH lookup, no loading candidate modules/providers, no signature calls, trust store, registry inventory or external program launch. File reads only, path ancestry and fixed drive checks, no recursion; reparse/offline/recall-required rejected, max 32 MiB per file, SHA-256 and length/write-time check. No retained handles/atomic custody or full dependency inventory. Missing assembly or manifest at an expected path means not observed there, not missing from system. This is diagnostic only, never automatic verifier acceptance. The block is statically reviewed, not run on Windows. Copy only code, run once in existing non-elevated PowerShell, return JSON only; stop/no bypass if incomplete.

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
            $PSVersionTable.PSVersion.Minor -ne 1) { throw 'architecture_or_shell' }
        $Sys = [Environment]::SystemDirectory
        $ExpectedPs = Join-Path $Sys 'WindowsPowerShell\v1.0'
        if ($PSHOME -ine $ExpectedPs -or -not (Safe-Directory $Sys) -or
            -not (Safe-Directory $ExpectedPs)) { throw 'shell_scope' }
        $Stage = 'file_inventory'
        $Files = [ordered]@{
            'powershell.exe' = Join-Path $ExpectedPs 'powershell.exe'
            'System.Management.Automation.dll' = Join-Path $ExpectedPs 'System.Management.Automation.dll'
            'Microsoft.PowerShell.Security.dll' = Join-Path $ExpectedPs 'Microsoft.PowerShell.Security.dll'
            'Microsoft.PowerShell.Security.psd1' = Join-Path $ExpectedPs 'Modules\Microsoft.PowerShell.Security\Microsoft.PowerShell.Security.psd1'
            'module.Security.dll' = Join-Path $ExpectedPs 'Modules\Microsoft.PowerShell.Security\Microsoft.PowerShell.Security.dll'
            'wintrust.dll' = Join-Path $Sys 'wintrust.dll'
            'crypt32.dll' = Join-Path $Sys 'crypt32.dll'
            'cryptnet.dll' = Join-Path $Sys 'cryptnet.dll'
            'softpub.dll' = Join-Path $Sys 'softpub.dll'
            'mssip32.dll' = Join-Path $Sys 'mssip32.dll'
        }
        $Rows = @(foreach ($Label in $Files.Keys) { Observe $Files[$Label] $Label })
        [pscustomobject]@{
            decision='HOLD'; scope='existing_os_verifier_file_census_only'; observation_complete=$true
            ps_version=$PSVersionTable.PSVersion.ToString(); files=@($Rows)
            network_requests=0; external_programs_executed=0; signature_checked=$false
            trust_store_accessed=$false; provenance_verified=$false; acquisition_allowed=$false
            installation_allowed=$false
        } | ConvertTo-Json -Depth 4
    } catch {
        [pscustomobject]@{
            decision='HOLD'; scope='existing_os_verifier_file_census_only'; observation_complete=$false
            stopped_at=$Stage; network_requests=0; external_programs_executed=0
            signature_checked=$false; trust_store_accessed=$false; provenance_verified=$false
            acquisition_allowed=$false; installation_allowed=$false
        } | ConvertTo-Json
    }
}
```

Next independently review returned file observations, expected provider/module origin, actual OS trust/provenance and full dependency/egress/chain policy. Microsoft documents [Get-AuthenticodeSignature catalog selection](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.security/get-authenticodesignature?view=powershell-5.1); it cannot alone prove embedded-only or no-network/revocation freshness. No actual signature verification or acquisition until separate approved bounded plan, exact sample, expected signer, anchor policy, freshness, egress proof, and custody. Existing F1R trust/native SDK gates not waived. No Google 0/3 GET and actual browser 0/8, HOLD. No Azure/F03/customer data or production changes.

## A10b1 result and A10b2 follow-up (2026-12-19)

[#1804](https://github.com/dahlinrobert-lgtm/Skog/pull/1804) merged; PR/main customer UI and source runs success. Owner report complete, 7/10 named file paths observed, 3 not observed (two assembly names). No network, external programs, signature/store access or provenance. [A10b2 bounded GAC census](SKOGSSIKT_F1R_A10B2_OS_VERIFIER_GAC_CENSUS_20261219.md) records exact seven pins and prepares read-only follow-up, not a trust determination. 17 synthetic report tests, 200 combined local tests pass. PowerShell not Windows-executed by assistant. F2 Google 0/3 GET and actual browser 0/8 HOLD; no installation, acquisition, Azure/F03/customer data or production changes.
