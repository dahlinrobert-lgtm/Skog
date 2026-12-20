# Fixed one-shot supervisor. Stage both reviewed scripts before disconnecting.
# Owner mode is only for the separately approved single file-read preflight.
[CmdletBinding()]
param(
    [ValidateSet('Plan','Fixture','Owner')]
    [string] $Mode='Plan',
    [string] $PythonRoot='',
    [switch] $ConfirmApprovedOneShot,
    [switch] $OwnerOfflineAssertion
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$ChildName='sentinel_reference_laser_windows_owner_preflight.ps1'
$ChildSize=10357
$ChildHash='69878cee90a4a90035a325a206e70e5e64177981b53ed0041b8e6f83589c2bc1'
$ReportLimit=8192

function New-Receipt([string] $Reason) {
    return [ordered]@{
        decision='HOLD'; reason=$Reason
        preflight_dispatched=$false; child_pin_verified=$false
        pre_network_census_passed=$false; post_network_census_passed=$false
        child_exit_confirmed=$false; child_handle_released=$false
        child_timed_out=$false; owner_report_accepted=$false
        actual_network_isolation_verified=$false; actual_runtime_provenance_verified=$false
        certificate_store_accessed=$false; native_binding_authorized=$false
        census_authorized=$false; listing_authorized=$false; download_authorized=$false
        network_configuration_changed=$false; explicit_network_probes=0
    }
}

function Assert-LocalFile([string] $Path) {
    if ($Path -notmatch '^[A-Za-z]:\\[^:]*$' -or $Path -match '[\x00-\x1f*?"<>|/]' -or $Path.Length -gt 240) {
        throw 'path_scope'
    }
    $parts=$Path.Substring(3).Split('\')
    foreach ($part in $parts) {
        if ([string]::IsNullOrEmpty($part) -or $part -eq '.' -or $part -eq '..' -or
            $part.EndsWith('.') -or $part.EndsWith(' ') -or
            $part -match '^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|$)') { throw 'path_segment' }
    }
    if (-not [string]::Equals($Path,[IO.Path]::GetFullPath($Path),[StringComparison]::OrdinalIgnoreCase)) {
        throw 'path_normalization'
    }
    $driveRoot=[IO.Path]::GetPathRoot($Path)
    if ([IO.DriveInfo]::new($driveRoot).DriveType -ne [IO.DriveType]::Fixed) { throw 'drive' }
    $p=$Path; $first=$true
    while ($null -ne $p) {
        $attributes=[IO.File]::GetAttributes($p)
        if (([long]$attributes -band 0x441400) -ne 0) { throw 'nonresident_or_reparse' }
        $directory=(($attributes -band [IO.FileAttributes]::Directory) -ne 0)
        if (($first -and $directory) -or (-not $first -and -not $directory)) { throw 'file_type' }
        if ([string]::Equals($p,$driveRoot,[StringComparison]::OrdinalIgnoreCase)) { break }
        $p=[IO.Path]::GetDirectoryName($p); $first=$false
    }
    if ($null -eq $p) { throw 'ancestor_scope' }
}

function Invoke-FixedChild([string] $Executable, [string] $Arguments, [int] $TimeoutMs) {
    # Fixed local direct child only; no shell, profile, arbitrary owner command
    # or execution-policy override. Pinned child has no external descendants.
    $info=[Diagnostics.ProcessStartInfo]::new()
    $info.FileName=$Executable
    $info.Arguments=$Arguments
    $info.UseShellExecute=$false
    $info.CreateNoWindow=$true
    $info.RedirectStandardOutput=$true
    $info.RedirectStandardError=$true
    $child=[Diagnostics.Process]::new()
    $child.StartInfo=$info
    $started=$false; $exited=$false; $released=$false; $timed=$false
    $code=$null; $output=$null; $accepted=$false
    try {
        $started=$child.Start()
        if (-not $started) { throw 'start' }
        $outTask=$child.StandardOutput.ReadToEndAsync()
        $errTask=$child.StandardError.ReadToEndAsync()
        if (-not $child.WaitForExit($TimeoutMs)) {
            $timed=$true
        } else {
            $exited=$true
            $code=$child.ExitCode
            if ($outTask.Wait(1000) -and $errTask.Wait(1000)) {
                $outText=$outTask.Result; $errText=$errTask.Result
                # Fixed, inspected child has small output. This is a receipt
                # cap after read, not adversarial streaming memory containment.
                if ($outText.Length -le $ReportLimit -and $errText.Length -eq 0) {
                    $output=$outText; $accepted=$true
                }
            }
        }
    } catch {
        $accepted=$false
    } finally {
        if ($started -and -not $exited) {
            try {
                if (-not $child.HasExited) { $child.Kill() }
                $exited=$child.WaitForExit(2000)
            } catch { $exited=$false }
        }
        try { $child.Dispose(); $released=$true } catch { $released=$false }
    }
    return @{ started=$started; exited=$exited; released=$released; timed=$timed
              code=$code; output=$output; accepted=($accepted -and $exited -and $released -and -not $timed) }
}

function Invoke-OfflineCensus([string] $Executable) {
    # Local-only OS metadata; no DNS/connect/probe and no state change.
    # No adapter names, IPs, routes or error details leave the child.
    $source=@'
$ErrorActionPreference='Stop'
try {
    $adapters=@(Get-NetAdapter -IncludeHidden -ErrorAction Stop)
    $v4=@(Get-NetRoute -AddressFamily IPv4 -ErrorAction Stop)
    $v6=@(Get-NetRoute -AddressFamily IPv6 -ErrorAction Stop)
    $up=@($adapters | Where-Object { $_.Status -eq 'Up' }).Count
    $unknown=@($adapters | Where-Object { $_.Status -notin @('Up','Disabled','Disconnected','Not Present','Lower Layer Down') }).Count
    $routes=@($v4)+@($v6)
    $defaults=@($routes | Where-Object { $_.DestinationPrefix -in @('0.0.0.0/0','::/0') }).Count
    if ($adapters.Count -gt 0 -and $up -eq 0 -and $unknown -eq 0 -and $defaults -eq 0) {
        Write-Output 'OFFLINE_CENSUS_PASS'
        exit 0
    }
} catch {}
Write-Output 'OFFLINE_CENSUS_HOLD'
exit 2
'@
    $encoded=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($source))
    $child=Invoke-FixedChild $Executable ("-NoLogo -NoProfile -NonInteractive -EncodedCommand "+$encoded) 10000
    return ($child.accepted -and $child.code -eq 0 -and $child.output.Trim() -ceq 'OFFLINE_CENSUS_PASS')
}

function Get-PrivateFileReceipt($Json) {
    $roles=@('python_exe','python_dll','ssl_module','ctypes_module','crypto_dll','ssl_dll','system_crypt32')
    if ($Json.reason -cne 'local_file_observation_only' -or $Json.decision -cne 'HOLD' -or
        $Json.files_observed -ne 7 -or $Json.file_observation_complete -isnot [bool] -or
        -not $Json.file_observation_complete -or @($Json.observations).Count -ne 7 -or
        $Json.requested_python_product_version -cne '3.12.10' -or
        $Json.python_product_version_matches -isnot [bool]) { throw 'owner_receipt' }
    foreach ($key in @('python_executed','runtime_version_verified','file_provenance_verified',
            'native_binding_authorized','certificate_store_accessed','census_authorized',
            'isolation_verified','external_deadline_verified','listing_authorized','download_authorized')) {
        if ($Json.$key -isnot [bool] -or $Json.$key) { throw 'owner_receipt_authority' }
    }
    foreach ($key in @('explicit_dll_loads','explicit_network_requests')) {
        if ($Json.$key -isnot [int] -and $Json.$key -isnot [long]) { throw 'owner_receipt_counter' }
        if ($Json.$key -ne 0) { throw 'owner_receipt_counter' }
    }
    $rows=@(); $total=0L
    for ($i=0; $i -lt $roles.Count; $i++) {
        $row=$Json.observations[$i]
        if ($row.role -cne $roles[$i] -or $row.pe_x64 -isnot [bool] -or -not $row.pe_x64 -or
            ($row.bytes -isnot [int] -and $row.bytes -isnot [long]) -or
            $row.bytes -lt 256 -or $row.bytes -gt 32MB -or
            $row.sha256 -isnot [string] -or $row.sha256 -cnotmatch '^[a-f0-9]{64}$' -or
            ($null -ne $row.version_resource -and
             ($row.version_resource -isnot [string] -or $row.version_resource -notmatch '^[0-9]{1,6}(\.[0-9]{1,6}){1,4}$'))) {
            throw 'owner_receipt_row'
        }
        $total += $row.bytes
        $rows += [ordered]@{role=$roles[$i]; bytes=$row.bytes; sha256=$row.sha256
                           pe_x64=$true; version_resource=$row.version_resource}
    }
    if ($total -gt 96MB -or $Json.total_bytes -ne $total) { throw 'owner_receipt_total' }
    $matches=($rows[0].version_resource -eq '3.12.10' -and $rows[1].version_resource -eq '3.12.10')
    if ($matches -ne $Json.python_product_version_matches) { throw 'owner_receipt_version' }
    return [ordered]@{file_observation_complete=$true; files_observed=7; total_bytes=$total
                      observations=$rows; python_product_version_matches=$matches}
}

function Invoke-ReceiptFixture {
    $fixture=[ordered]@{
        reason='local_file_observation_only'; decision='HOLD'
        files_observed=7; file_observation_complete=$true
        requested_python_product_version='3.12.10'; python_product_version_matches=$true
        total_bytes=1792; explicit_dll_loads=0; explicit_network_requests=0
        observations=@()
    }
    foreach ($key in @('python_executed','runtime_version_verified','file_provenance_verified',
            'native_binding_authorized','certificate_store_accessed','census_authorized',
            'isolation_verified','external_deadline_verified','listing_authorized','download_authorized')) {
        $fixture[$key]=$false
    }
    foreach ($role in @('python_exe','python_dll','ssl_module','ctypes_module','crypto_dll','ssl_dll','system_crypt32')) {
        $fixture.observations += [ordered]@{role=$role; bytes=256; sha256=('a'*64)
                                          pe_x64=$true; version_resource='3.12.10'}
    }
    $json=$fixture | ConvertTo-Json -Depth 8 -Compress | ConvertFrom-Json
    $valid=Get-PrivateFileReceipt $json
    if ($valid.files_observed -ne 7 -or $valid.total_bytes -ne 1792) { throw 'receipt_fixture_positive' }
    $failed=0
    foreach ($mutation in @('role','hash','authority','total')) {
        $json=$fixture | ConvertTo-Json -Depth 8 -Compress | ConvertFrom-Json
        switch ($mutation) {
            'role' { $json.observations[0].role='wrong' }
            'hash' { $json.observations[1].sha256='wrong' }
            'authority' { $json.census_authorized=$true }
            'total' { $json.total_bytes=1793 }
        }
        try { [void](Get-PrivateFileReceipt $json) } catch { $failed++ }
    }
    if ($failed -ne 4) { throw 'receipt_fixture_negative' }
    return $failed
}

$r=New-Receipt 'owner_preflight_not_authorized'
$scriptStream=$null
$hasher=$null
try {
    if ($Mode -eq 'Plan') {
        if ($PythonRoot -ne '' -or $ConfirmApprovedOneShot -or $OwnerOfflineAssertion) { throw 'plan_arguments' }
        $r=New-Receipt 'supervisor_plan_only'
        $r['child_sha256']=$ChildHash; $r['child_bytes']=$ChildSize
        $r['child_deadline_ms']=20000; $r['network_census_deadline_ms']=10000
    } elseif ($Mode -eq 'Fixture' -or
              ($Mode -eq 'Owner' -and $ConfirmApprovedOneShot -and $OwnerOfflineAssertion -and $PythonRoot -ne '')) {
        if ($Mode -eq 'Fixture' -and ($PythonRoot -ne '' -or $ConfirmApprovedOneShot -or $OwnerOfflineAssertion)) {
            throw 'fixture_arguments'
        }
        if (-not [Environment]::Is64BitProcess -or [Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
            throw 'platform'
        }
        $exe=[IO.Path]::Combine([Environment]::SystemDirectory,'WindowsPowerShell\v1.0\powershell.exe')
        $path=[IO.Path]::Combine($PSScriptRoot,$ChildName)
        Assert-LocalFile $exe
        Assert-LocalFile $path
        $scriptStream=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
        if ($scriptStream.Length -ne $ChildSize) { throw 'child_size' }
        $hasher=[Security.Cryptography.SHA256]::Create()
        $digest=[BitConverter]::ToString($hasher.ComputeHash($scriptStream)).Replace('-','').ToLowerInvariant()
        if ($digest -cne $ChildHash) { throw 'child_pin' }
        $r['child_pin_verified']=$true
        $argsPrefix='-NoLogo -NoProfile -NonInteractive -File "'+$path+'"'
        if ($Mode -eq 'Fixture') {
            # No real network census or owner inventory in hosted fixture.
            $fixture=Invoke-FixedChild $exe ($argsPrefix+' -Mode Fixture') 20000
            $stall=Invoke-FixedChild $exe '-NoLogo -NoProfile -NonInteractive -Command "Start-Sleep -Seconds 30"' 500
            if (-not $fixture.accepted -or $fixture.code -ne 0 -or
                -not $stall.timed -or -not $stall.exited -or -not $stall.released -or $stall.accepted) { throw 'fixture' }
            $json=$fixture.output | ConvertFrom-Json
            if ($json.reason -cne 'synthetic_pe_fixture_complete' -or $json.files_observed -ne 0) { throw 'fixture_receipt' }
            $r['reason']='synthetic_supervisor_complete'
            $r['synthetic_timeout_cleanup']=$true
            $r['synthetic_receipt_rejections']=Invoke-ReceiptFixture
        } else {
            # Owner-selected root, not searched; child strictly validates path.
            if ($PythonRoot -notmatch '^[A-Za-z]:\\[^:]*$' -or $PythonRoot -match '[\x00-\x1f*?"<>|/]' -or
                $PythonRoot.EndsWith('\') -or $PythonRoot.Length -gt 240) { throw 'root_syntax' }
            if (-not (Invoke-OfflineCensus $exe)) { throw 'pre_network_census' }
            $r['pre_network_census_passed']=$true
            $r['preflight_dispatched']=$true
            $result=Invoke-FixedChild $exe ($argsPrefix+' -Mode OwnerPreflight -PythonRoot "'+$PythonRoot+
                    '" -ConfirmOwnerPreflight -OwnerOfflineAssertion') 20000
            $r['child_exit_confirmed']=$result.exited
            $r['child_handle_released']=$result.released
            $r['child_timed_out']=$result.timed
            if (-not (Invoke-OfflineCensus $exe)) { throw 'post_network_census' }
            $r['post_network_census_passed']=$true
            if (-not $result.accepted -or $result.code -ne 0) { throw 'owner_child_failed' }
            $json=$result.output | ConvertFrom-Json
            $privateReceipt=Get-PrivateFileReceipt $json
            $r['owner_report_accepted']=$true
            $r['reason']='owner_file_observation_only'
            $r['private_file_report']=$privateReceipt
        }
    }
} catch {
    $r['reason']='supervisor_rejected_or_incomplete'
    $r['owner_report_accepted']=$false
    if ($r.Contains('private_file_report')) { $r.Remove('private_file_report') }
} finally {
    if ($null -ne $hasher) { $hasher.Dispose() }
    if ($null -ne $scriptStream) { $scriptStream.Dispose() }
}
$r | ConvertTo-Json -Depth 8 -Compress
if ($r.reason -in @('supervisor_plan_only','synthetic_supervisor_complete','owner_file_observation_only')) { exit 0 }
exit 2
