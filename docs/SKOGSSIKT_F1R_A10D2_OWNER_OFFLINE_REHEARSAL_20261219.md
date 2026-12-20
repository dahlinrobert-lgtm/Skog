# F1R-A10d2 — owner-local no-signature offline/restoration rehearsal proposal (2026-12-19)

## Recorded A10d1 checkpoint

[#1834](https://github.com/dahlinrobert-lgtm/Skog/pull/1834) merged `fc5f94534a75cdef684e488f1cf7c0aa2e7cea35`. PR UI/source [50501775481](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50501775481)/[50501775391](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50501775391) and main UI/source [50504884585](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50504884585)/[50504884659](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50504884659) succeeded at run level. Owner explicitly approved one connected-state census and reports completion. That approval is consumed; no repeat authorized. Reconstructed exact reported values accepted by existing shape validator (not authenticated OS/network telemetry).

| Reported class | Up | Other |
| --- | ---: | ---: |
| HardwareInterface true | 1 | 2 |
| HardwareInterface false | 3 | 12 |
| Unknown hardware class | 0 | 0 |
| Total | 4 | 14 |

18 adapter rows; 41 route rows (IPv4 default 1, IPv6 default 0, other 40). Two local provider calls and zero explicit probes reported; all change/signature/store/isolation/restoration/acquisition/installation flags false. This establishes only reported connected-state aggregate observation. Nonhardware does not necessarily mean a VPN or internet-access path; counts do not identify adapters or correlate routes. Other rows are not proof of disabled/unreachable devices. No independently measured egress or service state.

## Proposed next owner gate (not yet authorized)

Rehearse ordinary manual disconnection and restoration *without signature diagnostic*, sample access, downloads, installations, service manipulation or external network probes. One offline census and one restored census, maximum two local provider calls each (four total); no retry. Previous connected observation is comparison reference, no new connected baseline requested. The following is a preparation only. Owner must separately approve exact phase limits and manual changes before any disconnection.

1. Before the approved rehearsal, save the instruction locally for reading without internet, ensure local console/no remote dependency, no employer VPN/proxy, no running upload/download/meeting or other work dependent on connection. Privately note original Ethernet/Wi-Fi/Bluetooth/cellular/tether/VPN state and restoration method (no identifiers shared); if uncertain how to restore, stop before changes. No credentials, photos, identifiers or raw connection details requested.
2. Owner manually disconnects wired Ethernet and USB tethering/docks/other physical uplinks, disables wireless paths (Wi-Fi, Bluetooth PAN, cellular/other radios if present), checks VPN/virtual transport cannot use another uplink, and confirms no unexpected path or automatic reconnection in the intended interval. Do not rely on airplane mode alone: [Microsoft Windows network settings](https://support.microsoft.com/en-gb/windows/experience/connectivity-networking/essential-network-settings-and-tasks-in-windows) documents remembered Wi-Fi/Bluetooth states. Only owner-authorized reversible changes; no script changes to adapters, firewall, VPN, registry, services, trust or cache; do not make persistent changes or disable unrelated devices. If an unknown path remains, report uncertainty instead of trying additional changes. Local GUI observations and owner statement still do not establish an independent outside-host deny boundary.
3. While manually offline, run the exact block once, phase OFFLINE and JA. Return only sanitized JSON later. If errors/extra output/hang, stop with Ctrl+C; no retry or signature operation. Output does not authorize anything.
4. Ordinary owner-controlled restoration of *only changes made for this no-signature rehearsal*, using original private notes; no automatic reconnect by script, no network testing. If restoration fails, seek ordinary local recovery; do not run any additional diagnostics or change system policy based on this runbook. No restriction on normal owner recovery from disconnected state. If the offline census stopped, stop the test and report stop, do not run restored census as a substitute.
5. After normal intended restoration, run the same exact block once, phase RESTORED and JA. Send only the two sanitized JSONs to assistant, plus brief owner statement whether manual reversible isolation/restoration was feasible or uncertain. No IP/MAC/address, adapter names/SSID or device identifiers. If interrupted or a phase fails, no retry. Compare report aggregates offline and restored against past A10d1; do not demand an exact restored count where routing changed normally. Any active physical/unknown row or default route offline warrants review; remaining active virtual rows are not proof of network access or denial. Even all zero values and equal restoration counts are not proof. `network_configuration_changed=false` refers only to the script, not the owner's reversible manual changes. Phase labels are owner assertions, not measured isolation or restoration.

## Exact staged block — execution only after separate permission

Same local provider/path checks and aggregation as A10d1; only phase/scope/prompt differ. No network configuration change or signaturing by code. No hard provider timeout; manually stop on hang and no retry. Do not paste/run this now.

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
        decision='HOLD'; scope='owner_local_network_rehearsal_only'; phase='unselected'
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
        $Phase = Read-Host 'Valj godkand fas: OFFLINE eller RESTORED'
        if ($Phase -ceq 'OFFLINE') { $Report.phase='offline' }
        elseif ($Phase -ceq 'RESTORED') { $Report.phase='restored' }
        else { throw 'scope' }
        $Answer = Read-Host 'Privat lokal dator, ratt fas, endast lasande inventering, ingen signatur? Skriv JA'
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

## Boundary of evidence and next gate

No real signature worker will run during rehearsal. Ordinary restoration is safe to consider separately from the future signature-provider service/recovery problem; a rehearsal cannot show that a future provider has no deferred requests after reconnect. Do not run that diagnostic on a reconnectable host until the external boundary, service quiescence/deferred work and independently justified restoration method are satisfied, along with native SDK/retained identity, reviewed pinned runner and explicit one-shot approval. If these cannot be shown, choose a separately trusted offline environment; no downgrade to process-only isolation or trust-cache modification. No new installation/cost authorized.

`os_network_rehearsal_policy.py` / tests: reconstruct owner A10d1 values, compare two exact distinct labeled aggregate phases, flag offline active physical/unknown/nonhardware/default routes and restored-count difference; reject malformed/incomplete/oversized/extra scope reports. All authority flags false. 14 new offline tests, 262/262 combined local regression pass. PowerShell only static review, no new Windows execution or actual disconnection. Hosted CI pending. No new source or rights, no F2 Google requests (0/3) or actual browser cases (0/8); no Azure/F03/customer data or production changes.
