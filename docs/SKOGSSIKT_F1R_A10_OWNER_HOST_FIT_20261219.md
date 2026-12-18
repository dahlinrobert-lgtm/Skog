# F1R-A10a — host fit and independent provenance preparation (2026-12-19)

## Evidence and candidate (planning only)

[#1797](https://github.com/dahlinrobert-lgtm/Skog/pull/1797) merged `d737d881d151d43d3d862eebe751fb430450cf89`. UI PR/main [50408561938](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50408561938)/[50408826507](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50408826507), source PR/main [50408561909](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50408561909)/[50408826508](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50408826508) successful at run level. Owner selected separate vendor-verified environment; no acquisition or installation approved.

Developer planning review of Microsoft's public [2026 release history](https://learn.microsoft.com/en-us/visualstudio/releases/2026/release-history) observed Stable 18.13.2, build 12514.329, released 2026-12-16. Candidate release for review only, not a byte pin, final selection or approval. [Product system requirements](https://learn.microsoft.com/en-us/visualstudio/releases/2026/vs-system-requirements) list supported 64-bit Windows 11 editions and Build Tools disk range 2.3–60 GB according to installed features. [Windows 11 Home/Pro lifecycle](https://learn.microsoft.com/en-us/lifecycle/products/windows-11-home-and-pro) lists 24H2 retired October 2026, 25H2, 26H1, 26H2 in support at this checkpoint, subject to precise edition/release and later recheck. Do not equate compiler ability to target older Windows with a supported installer host. Check actual host OS build and edition; exact MSVC x64-host x64/x86 and compatible SDK component version, licensed use, and minimal dependency closure must be reviewed from the chosen release catalog, not inferred from a rolling component list. No catalog/installer bytes acquired. The disk range is not a measured package size, layout cost or capacity threshold; quarantine + installed + temporary/cache + reserve budgets must be assessed separately.

## Owner read-only report

Run once in existing 64-bit PowerShell without administrator rights. Copy only the block, not surrounding text. Static review only; not run on Windows. Queries a fixed local read-only HKLM 64-bit OS version key, process architecture/CPU count, and five known directory roles for fixed-drive available-space floor in GiB. Directory ancestry is inspected before accessing descendants; reparse/offline/recall-required rejected; no recursive walk, no raw drive names or host/user identifiers. Root groups reflect lexical drive roots only (not proven independent physical volumes); do not sum per-role space. Local memory, support/patch attestation, licensing, privilege/installer footprint and distribution provenance remain unverified. No system configuration changes, external program, network request, signature/trust call, downloads, file writes or installer actions by this block. Output always HOLD; only sanitized JSON, no raw exceptions. If stop, do not bypass or rerun without review.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Stage = 'architecture'
    $BaseKey = $null; $Key = $null
    try {
        if (-not [Environment]::Is64BitProcess -or -not [Environment]::Is64BitOperatingSystem -or
            $env:PROCESSOR_ARCHITECTURE -cne 'AMD64') { throw 'architecture' }
        $Stage = 'os_metadata'
        $BaseKey = [Microsoft.Win32.RegistryKey]::OpenBaseKey(
            [Microsoft.Win32.RegistryHive]::LocalMachine, [Microsoft.Win32.RegistryView]::Registry64)
        $Key = $BaseKey.OpenSubKey('SOFTWARE\Microsoft\Windows NT\CurrentVersion', $false)
        if ($null -eq $Key) { throw 'registry' }
        $Edition = $Key.GetValue('EditionID')
        $Display = $Key.GetValue('DisplayVersion')
        $Build = $Key.GetValue('CurrentBuildNumber')
        $Ubr = $Key.GetValue('UBR')
        $Type = $Key.GetValue('InstallationType')
        if ($Edition -isnot [string] -or $Edition -cnotmatch '^[A-Za-z0-9]{1,40}$' -or
            $Display -isnot [string] -or $Display -cnotmatch '^[0-9]{2}H[12]$' -or
            $Build -isnot [string] -or $Build -cnotmatch '^[0-9]{4,6}$' -or
            $Ubr -isnot [int] -or $Ubr -lt 0 -or $Ubr -gt 999999 -or
            $Type -isnot [string] -or $Type -cne 'Client') { throw 'os_metadata' }
        $Stage = 'capacity'
        $Paths = [ordered]@{
            system = [Environment]::SystemDirectory
            program_files = [Environment]::GetFolderPath([Environment+SpecialFolder]::ProgramFiles, [Environment+SpecialFolderOption]::DoNotVerify)
            program_files_x86 = [Environment]::GetFolderPath([Environment+SpecialFolder]::ProgramFilesX86, [Environment+SpecialFolderOption]::DoNotVerify)
            local_app_data = [Environment]::GetFolderPath([Environment+SpecialFolder]::LocalApplicationData, [Environment+SpecialFolderOption]::DoNotVerify)
            temp = [IO.Path]::GetTempPath()
        }
        $Roots = [ordered]@{}
        $Rows = @(foreach ($Role in $Paths.Keys) {
            $Path = $Paths[$Role]
            if ($Path -notmatch '^[A-Za-z]:\\' -or $Path.Length -gt 240) { throw 'path_scope' }
            $Root = [IO.Path]::GetPathRoot($Path)
            $Drive = [IO.DriveInfo]::new($Root)
            if ($Drive.DriveType -ne [IO.DriveType]::Fixed) { throw 'drive' }
            $Parts = @($Path.Substring($Root.Length).Split('\') | Where-Object { $_ -ne '' })
            if ($Parts.Count -gt 20) { throw 'depth' }
            $Current = $Root
            foreach ($Part in @('') + $Parts) {
                if ($Part -ne '') {
                    if ($Part -in @('.','..') -or $Part -match '[:*?<>|"\r\n]' -or
                        $Part.EndsWith('.') -or $Part.EndsWith(' ')) { throw 'component' }
                    $Current = Join-Path $Current $Part
                }
                $Item = Get-Item -LiteralPath $Current -Force
                if ($Item -isnot [IO.DirectoryInfo] -or $Item.PSIsContainer -ne $true -or
                    ([long]$Item.Attributes -band 0x441400) -ne 0) { throw 'directory' }
            }
            $RootKey = $Root.ToUpperInvariant()
            if (-not $Roots.Contains($RootKey)) {
                $FreeGiB = [long][Math]::Floor($Drive.AvailableFreeSpace / 1GB)
                if ($FreeGiB -lt 0 -or $FreeGiB -gt 1000000) { throw 'capacity' }
                $Roots[$RootKey] = [pscustomobject]@{ root_group = $Roots.Count; free_gib_floor = $FreeGiB }
            }
            [pscustomobject]@{
                role = $Role; root_group = $Roots[$RootKey].root_group
                free_gib_floor = $Roots[$RootKey].free_gib_floor
            }
        })
        [pscustomobject]@{
            decision='HOLD'; scope='owner_sdk_host_fit_only'; observation_complete=$true
            os_edition=$Edition; display_version=$Display; build=[int]$Build; ubr=$Ubr
            architecture='AMD64'; is_64bit_process=$true; logical_processors=[Environment]::ProcessorCount
            root_capacity=@($Rows); network_requests=0; external_programs_executed=0
            acquisition_allowed=$false; installation_allowed=$false; compiler_executed=$false
        } | ConvertTo-Json -Depth 4
    } catch {
        [pscustomobject]@{
            decision='HOLD'; scope='owner_sdk_host_fit_only'; observation_complete=$false
            stopped_at=$Stage; network_requests=0; external_programs_executed=0
            acquisition_allowed=$false; installation_allowed=$false; compiler_executed=$false
        } | ConvertTo-Json
    } finally {
        if ($null -ne $Key) { $Key.Dispose() }
        if ($null -ne $BaseKey) { $BaseKey.Dispose() }
    }
}
```

The report contract `sdk_host_fit_policy.py` is bounded JSON shape validation (16 KiB, unique keys, exact roles and fields, exact integer/nonboolean counters, group consistency, no authority or extra private fields), not authentication or a supported-OS adjudicator. 20 synthetic tests; combined 165/165 exact-source Authenticode + host-fit tests local Linux. No PowerShell runtime verification. An observed low/zero capacity is a valid observation, never approval. Report review must precede final candidate selection.

## Independent provenance work remaining

- A10a public documentation identifies a release candidate only; it is not the signed manifest or binary evidence. Freeze a named release/channel and exact component/catalog IDs only after host/terms review.
- A10b define an approved *pre-existing* trust basis (e.g. separately reviewed existing OS signature verification in a controlled environment, or independently vetted reviewer/verifier with an anchored publisher trust policy). Neither has been established here. An installer or its own manifest verifier cannot attest itself. A SHA-256 from the same download path alone, HTTPS alone, or a displayed publisher name alone is insufficient to establish independent provenance.
- Exact approved origin, signed manifest/catalog identity, trust anchor and signer policy, timestamp, chain/revocation freshness, package/dependency membership/size/hash, immutable custody and independent review must be reconciled before installation authorization. If independent published pins/catalog signatures or trusted reviewer context cannot be established, HOLD. No candidate pins fabricated.
- Any actual metadata capture, bootstrapper retrieval, layout operation, signature API, external verification, trust-store access/change, isolation configuration, deployment or installation requires separate review and explicit scope. Existing F1R native adapter, final-file symlink, chain/egress gates remain unresolved; no Google 0/3 GET and actual browser 0/8, HOLD. No Azure/F03/customer data or production changes.

## Owner result (2026-12-19)

Actual owner-reported JSON completed, Core 26H2 build 26300.10251 AMD64 / 16 logical processors; all five roles root group 0 and 484 available GiB floor. Reported 0 network requests/external programs, acquisition/install/compiler false, HOLD. Reconstructed values accepted by exact main report parser; no independent authentication. [A10b follow-up](SKOGSSIKT_F1R_A10B_PROVENANCE_CLOSURE_20261219.md) compares documented OS build and plans independent review. No automatic authorization.
