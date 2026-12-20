# F1R-A10d1 — owner-local network census preparation (2026-12-19)

[#1817](https://github.com/dahlinrobert-lgtm/Skog/pull/1817) merged `baaf3d2f9ac600d9ab9bd9adb0fbcf4b1e156230`. PR UI/source [50480624213](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50480624213)/[50480624194](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50480624194), main UI/source [50501368464](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50501368464)/[50501368501](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50501368501): success at run level.

Owner confirms practical ability to temporarily disconnect private Windows PC from all network connections including Ethernet, Wi-Fi and tethering at a later separately approved run. This confirms feasibility only; no actual disconnection, isolation, quiescence, restoration or signature execution evidence, and no authority for any of those actions. Other paths (Bluetooth PAN, virtual/VPN, radios etc.) not independently inventoried.

## First concrete local step — proposal, not authorized by feasibility answer

One read-only owner-local census while normally connected, ordinary Windows PowerShell 5.1 AMD64, no elevation or employer network, local console. Two local provider invocations at most (Get-NetAdapter with hidden adapters; Get-NetRoute with all compartments/active store). Explicit built-in module paths checked for fixed drive, reparse/recall and origin; uses conditional OS baseline, not independent module authenticity or dependency attestation. Local provider/module initialization may occur; no remote CIM, explicit network probes, configuration change, certificate store query, signature call, external program, file write, download or installation requested. Counts only; no raw identifiers, names, MAC/IP, gateway, prefixes, SSIDs, paths or exceptions returned. Reading provider data internally is not the same as exporting it. Counts bounded in output (128 adapters, 4096 routes; one extra record detects overflow); these are not hard provider enumeration/time limits. No hard worker timeout; if it hangs, stop manually with Ctrl+C, do not retry. No claim that incidental OS service activity is independently measured.

The following block is staged for separate explicit owner approval, not to execute now. Do not disconnect or change settings. If approved later, copy only the reviewed block, once, in the existing private PowerShell console. Return only final sanitized JSON; any error/extra output/interrupt = HOLD, no repeat.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $WarningPreference = 'Stop'
    $VerbosePreference = 'SilentlyContinue'
    $DebugPreference = 'SilentlyContinue'
    $InformationPreference = 'SilentlyContinue'
    $ProgressPreference = 'SilentlyContinue'
    $Stage = 'scope'
    $Calls = 0
    $Report = [ordered]@{
        decision='HOLD'; scope='owner_local_network_census_only'
        observation_complete=$false; local_provider_calls=0; explicit_network_probes=0
        network_configuration_changed=$false; signature_checked=$false
        trust_store_accessed=$false; isolation_verified=$false; restoration_verified=$false
        acquisition_allowed=$false; installation_allowed=$false
    }
    function Confirm-LocalPath([string]$Path, [bool]$Directory) {
        if ($Path -notmatch '^[A-Za-z]:\\' -or $Path.Length -gt 240) { throw 'path' }
        $Root = [IO.Path]::GetPathRoot($Path)
        if ([IO.DriveInfo]::new($Root).DriveType -ne [IO.DriveType]::Fixed) { throw 'drive' }
        $Parts = @($Path.Substring($Root.Length).Split('\') | Where-Object { $_ -ne '' })
        if ($Parts.Count -gt 20) { throw 'depth' }
        $Current = $Root
        $Item = Get-Item -LiteralPath $Current -Force
        if ($Item -isnot [IO.DirectoryInfo] -or ([long]$Item.Attributes -band 0x441400) -ne 0) { throw 'root' }
        for ($i=0; $i -lt $Parts.Count; $i++) {
            $Part = $Parts[$i]
            if ($Part -in @('.','..') -or $Part -match '[:*?<>|"\r\n]' -or
                $Part.EndsWith('.') -or $Part.EndsWith(' ')) { throw 'component' }
            $Current = Join-Path $Current $Part
            $Item = Get-Item -LiteralPath $Current -Force
            if (([long]$Item.Attributes -band 0x441400) -ne 0) { throw 'attributes' }
            if ($i -lt ($Parts.Count-1) -or $Directory) {
                if ($Item -isnot [IO.DirectoryInfo]) { throw 'directory' }
            } elseif ($Item -isnot [IO.FileInfo]) { throw 'file' }
        }
    }
    try {
        $Answer = Read-Host 'Lokal privat dator, ingen frankoppling, endast en lasande inventering? Skriv JA'
        if ($Answer -cne 'JA' -or -not [Environment]::Is64BitProcess -or
            $env:PROCESSOR_ARCHITECTURE -cne 'AMD64' -or
            $PSVersionTable.PSEdition -cne 'Desktop' -or
            $PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1) { throw 'scope' }
        $Sys = [Environment]::SystemDirectory
        $ExpectedPs = Join-Path $Sys 'WindowsPowerShell\v1.0'
        if ($PSHOME -ine $ExpectedPs) { throw 'shell' }
        Confirm-LocalPath $ExpectedPs $true
        $Stage = 'module_origin'
        $ModuleRoot = Join-Path $ExpectedPs 'Modules'
        foreach ($Name in @('NetAdapter','NetTCPIP')) {
            $Base = Join-Path $ModuleRoot $Name
            $Manifest = Join-Path $Base ($Name + '.psd1')
            Confirm-LocalPath $Base $true
            Confirm-LocalPath $Manifest $false
            $Existing = @(Get-Module -Name $Name)
            if ($Existing.Count -gt 1 -or ($Existing.Count -eq 1 -and $Existing[0].ModuleBase -ine $Base)) { throw 'module' }
            Import-Module -Name $Manifest -Scope Local -ErrorAction Stop | Out-Null
            $Found = @(Get-Module -Name $Name)
            if ($Found.Count -ne 1 -or $Found[0].ModuleBase -ine $Base) { throw 'module' }
        }
        foreach ($Pair in @(@{Module='NetAdapter';Command='Get-NetAdapter'},@{Module='NetTCPIP';Command='Get-NetRoute'})) {
            $Cmd = @(Get-Command ($Pair.Module + '\' + $Pair.Command) -ErrorAction Stop)
            if ($Cmd.Count -ne 1 -or $Cmd[0].Module.ModuleBase -ine (Join-Path $ModuleRoot $Pair.Module)) { throw 'command_origin' }
        }
        $Stage = 'adapters'
        $Calls = 1
        $Adapters = @(NetAdapter\Get-NetAdapter -Name '*' -IncludeHidden -ErrorAction Stop | Select-Object -First 129)
        if ($Adapters.Count -gt 128) { throw 'adapter_limit' }
        $AC = [ordered]@{hardware_up=0;hardware_other=0;nonhardware_up=0;nonhardware_other=0;unknown_up=0;unknown_other=0}
        foreach ($A in $Adapters) {
            $Kind = 'unknown'
            if ($A.HardwareInterface -is [bool]) {
                if ($A.HardwareInterface) { $Kind='hardware' } else { $Kind='nonhardware' }
            }
            $State = if ([string]$A.Status -ceq 'Up') { 'up' } else { 'other' }
            $AC[$Kind + '_' + $State]++
        }
        $Stage = 'routes'
        $Calls = 2
        $Routes = @(NetTCPIP\Get-NetRoute -IncludeAllCompartments -PolicyStore ActiveStore -ErrorAction Stop | Select-Object -First 4097)
        if ($Routes.Count -gt 4096) { throw 'route_limit' }
        $RC = [ordered]@{ipv4_default=0;ipv6_default=0;other=0}
        foreach ($R in $Routes) {
            if ($R.DestinationPrefix -ceq '0.0.0.0/0') { $RC.ipv4_default++ }
            elseif ($R.DestinationPrefix -ceq '::/0') { $RC.ipv6_default++ }
            else { $RC.other++ }
        }
        $Stage = 'report'
        $Report.local_provider_calls = $Calls
        $Report.adapter_count = $Adapters.Count
        $Report.adapter_classes = $AC
        $Report.route_count = $Routes.Count
        $Report.route_classes = $RC
        $Report.observation_complete = $true
        $Report | ConvertTo-Json -Depth 4
    } catch {
        foreach ($Key in @('adapter_count','adapter_classes','route_count','route_classes')) { $Report.Remove($Key) }
        $Report.local_provider_calls = $Calls
        $Report.observation_complete = $false
        $Report.stopped_at = $Stage
        $Report | ConvertTo-Json -Depth 4
    }
}
```

Microsoft [Get-NetAdapter](https://learn.microsoft.com/en-us/powershell/module/netadapter/get-netadapter/) documents hidden-adapter enumeration and [Get-NetRoute](https://learn.microsoft.com/en-us/powershell/module/nettcpip/get-netroute) routing table enumeration including compartments. HardwareInterface classification is report-only; unknown and other states explicitly retained. Even all zero values or no default routes cannot prove no external egress. This is connected-state planning, not the actual isolation check. Local observation cannot attest external topology or radio state, shared-service quiescence, deferred requests or safe reconnection. No automatic restoration. Review practical external boundary/all-path denial and service/recovery method after the owner report; if not verifiable, retain HOLD and review independent offline environment instead of weakening the gate.

New offline `os_network_census_policy.py` / tests: exact bounded aggregate shape, counts reconcile, invalid scope/flags/probes/extra fields/overflow rejected, zero counts never grant authority. 13 new tests, 248/248 combined local regression pass; PS statically reviewed only, not Windows-executed by assistant, hosted CI pending. No new source or rights, no F2 Google requests (0/3) or actual browser cases (0/8), no Azure/F03/customer data or production changes.

## A10d1 owner result and A10d2 no-signature rehearsal (2026-12-19)

[#1834](https://github.com/dahlinrobert-lgtm/Skog/pull/1834) merged `fc5f94534a75cdef684e488f1cf7c0aa2e7cea35`; PR UI/source 50501775481/50501775391 and main UI/source 50504884585/50504884659 success at run level. Owner expressly approved and reports A10d1 completed (consent consumed): 2 local provider calls, 0 explicit probes; 18 adapters hardware_up/other 1/2, nonhardware_up/other 3/12, unknown 0/0; 41 routes IPv4/IPv6 default 1/0, other 40; all change/signature/store/isolation/restoration/acquisition/installation flags false. Reconstructed owner report shape accepted, not authenticated host or egress proof. [A10d2 no-signature rehearsal proposal](SKOGSSIKT_F1R_A10D2_OWNER_OFFLINE_REHEARSAL_20261219.md) stages distinct offline/restored census phases for separate approval, at most four local provider calls total, manually reversible owner disconnection/restoration, no script network changes, signature calls, probes or service manipulation. No actual disconnection or permission yet; no hard provider deadline. 14 new report replay/comparison tests, 262 combined local regression pass; hosted CI pending. Aggregate comparison cannot prove external isolation, exact restoration, service quiescence/deferred work. Real signature remains HOLD until independent boundary/service/recovery and native SDK/retained identity, pinned worker and separate exact execution approval; if unverifiable reconsider independent environment. No source/rights/customer/production/Azure/F03 changes. F2 Google 0/3 GET and actual browser 0/8 HOLD. Next separate owner approval for two-phase no-signature rehearsal only.
