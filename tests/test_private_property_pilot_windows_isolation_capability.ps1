# Test the collector with fabricated local metadata and no real VM launch.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$script = Join-Path $PSScriptRoot '../scripts/private_property_pilot_windows_isolation_capability.ps1'
function Assert([bool]$Condition, [string]$Message) {
    if (-not $Condition) { throw $Message }
}
$mode = 'observed'
function Get-ItemPropertyValue {
    [CmdletBinding()] param([string]$Path, [string]$Name)
    if ($mode -eq 'error') { throw 'secret-path' }
    if ($mode -eq 'mixed') { return 'unrecognized-private-value' }
    return 'Core'
}
function Get-CimInstance {
    [CmdletBinding()] param([string]$ClassName, [string[]]$Property, [string]$Filter, [int]$OperationTimeoutSec)
    if ($mode -eq 'error') { throw 'secret-host' }
    switch ($ClassName) {
        'Win32_ComputerSystem' { [pscustomobject]@{HypervisorPresent=$true} }
        'Win32_Processor' {
            [pscustomobject]@{Architecture=9;VirtualizationFirmwareEnabled=$true;SecondLevelAddressTranslationExtensions=$true;VMMonitorModeExtensions=$false}
            if ($mode -eq 'mixed') {
                [pscustomobject]@{Architecture=12;VirtualizationFirmwareEnabled=$false;SecondLevelAddressTranslationExtensions=$null;VMMonitorModeExtensions=$false}
            }
        }
        'Win32_OptionalFeature' {
            [pscustomobject]@{Name='Microsoft-Hyper-V-All';InstallState=2}
            [pscustomobject]@{Name='Containers-DisposableClientVM';InstallState=3}
            [pscustomobject]@{Name='VirtualMachinePlatform';InstallState=1}
            if ($mode -eq 'mixed') {
                [pscustomobject]@{Name='VirtualMachinePlatform';InstallState=1}
                [pscustomobject]@{Name='Microsoft-Windows-Subsystem-Linux';InstallState=4}
            }
        }
        default { throw 'unexpected query' }
    }
}
function Test-Path {
    [CmdletBinding()] param([string]$LiteralPath, [string]$PathType)
    if ($mode -eq 'error') { throw 'secret-path' }
    return ($LiteralPath -like '*Oracle\VirtualBox\VBoxManage.exe')
}
function Assert-NoGo($r) {
    Assert (-not $r.pilot_ready -and -not $r.offline_isolation_verified -and -not $r.dedicated_memory_limit_verified -and -not $r.dedicated_disk_quota_verified) 'capability cannot authorize'
}
$observed = & $script
$r = $observed | ConvertFrom-Json
Assert ($r.edition -eq 'Core' -and $r.architecture -eq 'x64') 'edition/architecture wrong'
Assert ($r.hypervisor_present -eq $true -and $r.firmware_virtualization -eq $true -and $r.slat -eq $true -and $r.monitor_mode_extensions -eq $false) 'boolean observations wrong'
Assert ($r.features.hyper_v -eq 'disabled' -and $r.features.sandbox -eq 'absent' -and $r.features.virtual_machine_platform -eq 'enabled' -and $r.features.subsystem_linux -eq 'not_reported') 'feature states wrong'
Assert ($r.virtualbox_standard_marker -eq $true -and $r.vmware_standard_marker -eq $false) 'standard marker evidence wrong'
Assert-NoGo $r

$mode = 'mixed'
$raw = & $script
$m = $raw | ConvertFrom-Json
Assert ($m.edition -eq 'unknown' -and $m.architecture -eq 'unknown' -and $null -eq $m.firmware_virtualization -and $null -eq $m.slat) 'mixed or invalid metadata promoted'
Assert ($m.monitor_mode_extensions -eq $false -and $m.features.virtual_machine_platform -eq 'unknown' -and $m.features.subsystem_linux -eq 'unknown') 'duplicate or unknown states wrong'
Assert ($raw -notmatch 'unrecognized-private-value|Oracle\\|Program Files|VMware\\') 'raw path or private value disclosed'
Assert-NoGo $m

$mode = 'error'
$raw = & $script
$e = $raw | ConvertFrom-Json
Assert ($e.edition -eq 'unknown' -and $null -eq $e.hypervisor_present -and $null -eq $e.firmware_virtualization -and $e.features.hyper_v -eq 'unknown' -and $null -eq $e.virtualbox_standard_marker) 'failure not unknown'
Assert ($raw -notmatch 'secret-host|secret-path') 'exception disclosed'
Assert-NoGo $e
'PASS: observed, mixed, missing and error capability indicators; no automatic authorization'
