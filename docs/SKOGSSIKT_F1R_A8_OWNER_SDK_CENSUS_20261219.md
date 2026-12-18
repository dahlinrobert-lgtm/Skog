# F1R-A8 — existing SDK/compiler owner census (2026-12-19)

## Scope and evidence

After merged [#1792](https://github.com/dahlinrobert-lgtm/Skog/pull/1792) `a285e737ea54559ec6b233338205191483fbdf4e`, UI PR [50406552934](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50406552934), UI main [50407008777](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50407008777), source PR [50406553088](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50406553088) and source main [50407008779](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50407008779) succeeded at run level. A7 remains synthetic: 9 new tests, 122/122 local combined at previous checkpoint. Real SDK ABI not established.

Read-only owner inventory on selected private AMD64 Windows PC. Standard known Program Files locations only: Visual Studio 2019, 2022 and 18 (2026), Community/Professional/Enterprise/BuildTools; Windows Kits 10 Include versions; Hostx64/x64 and Hostx64/x86 cl.exe and c1.dll, selected MSVC and SDK headers. [Microsoft command-line tool locations](https://learn.microsoft.com/en-us/cpp/build/building-on-the-command-line?view=msvc-170), [SDK/header locations](https://learn.microsoft.com/en-us/cpp/windows/overview-of-windows-programming-in-cpp?view=msvc-180). No recursive search or PATH-based resolution, no custom/preview location coverage. Empty result means *not observed in tested paths*, not uninstalled. No registry discovery, vswhere, vcvarsall.bat, compiler execution, signature check, installation, elevation, trust changes, Google, Azure/F03 or customer data. Filesize cap 32 MiB/file, up to 6 SDK versions and 6 toolsets, 5 named observations each per candidate; max 32 entries per version root. Checks fixed drives and directory ancestry, rejects reparse/offline/recall-required attributes, checks file size/write timestamp before and after bounded hash. This is path-based metadata, not atomic retained file custody, complete dependency closure, trust or provenance. File-version metadata is descriptive only.

PowerShell block below is statically reviewed, **not runtime-tested on Windows**. Run once in existing 64-bit PowerShell, not admin. Copy only code within fence. Report only JSON. Do not retry on stop, change privileges or search additional locations without review.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Stage = 'initial'
    function Get-SafeDirectory([string]$Path) {
        if ($Path -notmatch '^[A-Za-z]:\\' -or
            [IO.DriveInfo]::new([IO.Path]::GetPathRoot($Path)).DriveType -ne [IO.DriveType]::Fixed) { throw 'drive' }
        $Current = [IO.Path]::GetPathRoot($Path)
        $Parts = @($Path.Substring($Current.Length).Split('\') | Where-Object { $_ -ne '' })
        foreach ($Part in @('') + $Parts) {
            if ($Part -ne '') {
                if ($Part -in @('.','..') -or $Part -match '[:*?<>|"\r\n]') { throw 'path_component' }
                $Current = Join-Path $Current $Part
            }
            try { $Item = Get-Item -LiteralPath $Current -Force } catch [System.Management.Automation.ItemNotFoundException] { return $false }
            if ($Item -isnot [IO.DirectoryInfo] -or $Item.PSIsContainer -ne $true -or
                ([long]$Item.Attributes -band 0x441400) -ne 0) { throw 'directory' }
        }
        return $true
    }
    function Get-Versions([string]$Path, [string]$Pattern) {
        if (-not (Get-SafeDirectory $Path)) { return }
        $Entries = @(Get-ChildItem -LiteralPath $Path -Force | Select-Object -First 33)
        if ($Entries.Count -gt 32) { throw 'entry_limit' }
        foreach ($Entry in $Entries) {
            if ($Entry.Name -cmatch $Pattern) {
                if (-not (Get-SafeDirectory $Entry.FullName)) { throw 'changed_directory' }
                Write-Output $Entry.Name
            }
        }
    }
    function Observe-File([string]$Path, [string]$Label) {
        if (-not (Get-SafeDirectory (Split-Path -Parent $Path))) {
            return [pscustomobject]@{ name=$Label; state='not_observed' }
        }
        try { $Item = Get-Item -LiteralPath $Path -Force } catch [System.Management.Automation.ItemNotFoundException] {
            return [pscustomobject]@{ name=$Label; state='not_observed' }
        }
        if ($Item -isnot [IO.FileInfo] -or ([long]$Item.Attributes -band 0x441400) -ne 0 -or
            $Item.Length -le 0 -or $Item.Length -gt 33554432) { throw 'file_scope' }
        $Size = $Item.Length; $Stamp = $Item.LastWriteTimeUtc
        $Hash = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
        if (-not (Get-SafeDirectory (Split-Path -Parent $Path))) { throw 'changed_directory' }
        $After = Get-Item -LiteralPath $Path -Force
        if ($After -isnot [IO.FileInfo] -or ([long]$After.Attributes -band 0x441400) -ne 0 -or
            $After.Length -ne $Size -or $After.LastWriteTimeUtc -ne $Stamp) { throw 'changed_file' }
        [pscustomobject]@{ name=$Label; state='observed'; bytes=$Size; sha256=$Hash; file_version=$After.VersionInfo.FileVersion }
    }
    try {
        if (-not [Environment]::Is64BitProcess -or $env:PROCESSOR_ARCHITECTURE -cne 'AMD64') { throw 'architecture' }
        $PF = [Environment]::GetFolderPath([Environment+SpecialFolder]::ProgramFiles)
        $PF86 = [Environment]::GetFolderPath([Environment+SpecialFolder]::ProgramFilesX86)
        if ([string]::IsNullOrWhiteSpace($PF) -or [string]::IsNullOrWhiteSpace($PF86) -or $PF -eq $PF86) { throw 'root' }
        $Stage = 'sdk_census'
        $Kit = Join-Path $PF86 'Windows Kits\10\Include'
        $SdkVersions = @(Get-Versions $Kit '^10\.0\.\d{1,6}\.\d{1,6}$')
        if ($SdkVersions.Count -gt 6) { throw 'sdk_limit' }
        $Sdk = @(foreach ($Version in $SdkVersions) {
            $Base = Join-Path $Kit $Version
            [pscustomobject]@{ sdk_version=$Version; files=@(
                Observe-File (Join-Path $Base 'um\windows.h') 'um/windows.h'
                Observe-File (Join-Path $Base 'um\wintrust.h') 'um/wintrust.h'
                Observe-File (Join-Path $Base 'um\softpub.h') 'um/softpub.h'
                Observe-File (Join-Path $Base 'shared\minwindef.h') 'shared/minwindef.h'
                Observe-File (Join-Path $Base 'ucrt\corecrt.h') 'ucrt/corecrt.h'
            ) }
        })
        $Stage = 'compiler_census'
        $Toolsets = @(foreach ($Major in @('2019','2022','18')) {
            $Root = if ($Major -eq '2019') { $PF86 } else { $PF }
            foreach ($Edition in @('Community','Professional','Enterprise','BuildTools')) {
                $Tools = Join-Path $Root "Microsoft Visual Studio\$Major\$Edition\VC\Tools\MSVC"
                foreach ($Version in @(Get-Versions $Tools '^14\.\d{1,3}\.\d{1,6}$')) {
                    [pscustomobject]@{ major=$Major; edition=$Edition; version=$Version; root=(Join-Path $Tools $Version) }
                }
            }
        })
        if ($Toolsets.Count -gt 6) { throw 'toolset_limit' }
        $Compilers = @(foreach ($Toolset in $Toolsets) {
            [pscustomobject]@{
                vs_major=$Toolset.major; edition=$Toolset.edition; toolset=$Toolset.version
                files=@(
                    Observe-File (Join-Path $Toolset.root 'bin\Hostx64\x64\cl.exe') 'Hostx64/x64/cl.exe'
                    Observe-File (Join-Path $Toolset.root 'bin\Hostx64\x64\c1.dll') 'Hostx64/x64/c1.dll'
                    Observe-File (Join-Path $Toolset.root 'bin\Hostx64\x86\cl.exe') 'Hostx64/x86/cl.exe'
                    Observe-File (Join-Path $Toolset.root 'bin\Hostx64\x86\c1.dll') 'Hostx64/x86/c1.dll'
                    Observe-File (Join-Path $Toolset.root 'include\stddef.h') 'include/stddef.h'
                )
            }
        })
        [pscustomobject]@{
            decision='HOLD'; scope='existing_default_sdk_compiler_census'
            observation_complete=$true; sdk_candidates=$Sdk.Count; toolset_candidates=$Compilers.Count
            network_requests=0; external_programs_executed=0; compiler_executed=$false
            signature_checked=$false; provenance_verified=$false; installation_allowed=$false
            sdk=@($Sdk); compilers=@($Compilers)
        } | ConvertTo-Json -Depth 6
    } catch {
        [pscustomobject]@{
            decision='HOLD'; scope='existing_default_sdk_compiler_census'
            observation_complete=$false; stopped_at=$Stage
            network_requests=0; external_programs_executed=0; compiler_executed=$false
            signature_checked=$false; provenance_verified=$false; installation_allowed=$false
        } | ConvertTo-Json
    }
}
```

## Acceptance and next gate

- Expect HOLD, observation_complete=true with observed candidate counts and named hashes, or sanitized stopped_at. No actual Windows SDK compiler invocation.
- A candidate still requires review of exact toolset/SDK, supported runtime/build status, source/issuer provenance, dependency and environment inventory, path custody and egress. A zero-candidate result triggers a separate architecture decision; no automatic download or install.
- Future probe bytes from main merge #1792: `skogskoll/tests/browser/authenticode_sdk_probe.c`, 2937 bytes, SHA-256 `085c888bfff008c8cfcdd34d5abb00f375a721bb26c392f8737f163dae46f2d6`, Git blob `881fd994d059eb4aea11fd2468878ab67da793d4` (exact raw blob readback). Do not stage or compile now.
- Separately authorize the reviewed syntax-only compiler invocation with exact inputs and limits, no linking or WinVerifyTrust. The real SDK ABI, provider-state extraction, final-file symlink negative, egress, chain/revocation/timestamp, provenance and browser gates remain open. No Google metadata (0/3 GET), no actual browser (0/8). HOLD.
