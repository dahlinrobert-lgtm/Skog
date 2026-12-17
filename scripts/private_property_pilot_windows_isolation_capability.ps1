# Windows capability indicators only; no feature activation, runtime launch or
# property-file access. Unknown or absent evidence never authorizes a pilot.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Uniform-Bool([object[]]$Rows, [string]$Field) {
    if ($Rows.Count -eq 0) { return $null }
    $values = @($Rows | ForEach-Object { $_.$Field })
    if ($values.Count -ne $Rows.Count) { return $null }
    foreach ($value in $values) {
        if ($value -isnot [bool]) { return $null }
    }
    if (@($values | Select-Object -Unique).Count -ne 1) { return $null }
    return $values[0]
}

function Find-StandardMarker([string[]]$RelativeNames) {
    $observed = $false
    foreach ($root in @($env:ProgramFiles, [Environment]::GetEnvironmentVariable('ProgramFiles(x86)'))) {
        if ([string]::IsNullOrWhiteSpace($root) -or $root -notmatch '^[A-Za-z]:\\') { continue }
        try {
            foreach ($name in $RelativeNames) {
                if (Test-Path -LiteralPath (Join-Path $root $name) -PathType Leaf -ErrorAction Stop) {
                    return $true
                }
            }
            $observed = $true
        } catch { }
    }
    # False = not detected at examined standard paths, not proof of absence.
    if ($observed) { return $false }
    return $null
}

$featureNames = [ordered]@{
    hyper_v = 'Microsoft-Hyper-V-All'
    sandbox = 'Containers-DisposableClientVM'
    virtual_machine_platform = 'VirtualMachinePlatform'
    subsystem_linux = 'Microsoft-Windows-Subsystem-Linux'
}
$r = [ordered]@{
    schema = 'property_windows_isolation_capability_v1'
    edition = 'unknown'
    architecture = 'unknown'
    hypervisor_present = $null
    firmware_virtualization = $null
    slat = $null
    monitor_mode_extensions = $null
    features = [ordered]@{}
    virtualbox_standard_marker = $null
    vmware_standard_marker = $null
    dedicated_memory_limit_verified = $false
    dedicated_disk_quota_verified = $false
    offline_isolation_verified = $false
    pilot_ready = $false
    verdict = 'capability_inventory_only_no_go'
}
foreach ($key in $featureNames.Keys) { $r.features[$key] = 'unknown' }

try {
    $edition = Get-ItemPropertyValue -Path 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' -Name EditionID
    if ($edition -in @('Core','CoreN','CoreSingleLanguage','CoreCountrySpecific','Professional','ProfessionalN','ProfessionalEducation','ProfessionalEducationN','ProfessionalWorkstation','ProfessionalWorkstationN','Enterprise','EnterpriseN','Education','EducationN','IoTEnterprise','IoTEnterpriseS')) {
        $r.edition = [string]$edition
    }
} catch { }
try {
    $cs = @(Get-CimInstance -ClassName Win32_ComputerSystem -Property HypervisorPresent -OperationTimeoutSec 10)
    $r.hypervisor_present = Uniform-Bool $cs 'HypervisorPresent'
} catch { }
try {
    $cpus = @(Get-CimInstance -ClassName Win32_Processor -Property Architecture,VirtualizationFirmwareEnabled,SecondLevelAddressTranslationExtensions,VMMonitorModeExtensions -OperationTimeoutSec 10)
    if ($cpus.Count -gt 0) {
        $arch = @($cpus | ForEach-Object { $_.Architecture } | Select-Object -Unique)
        if ($arch.Count -eq 1 -and $null -ne $arch[0]) {
            $r.architecture = switch ([int]$arch[0]) { 0 {'x86'} 9 {'x64'} 12 {'arm64'} default {'unknown'} }
        }
        $r.firmware_virtualization = Uniform-Bool $cpus 'VirtualizationFirmwareEnabled'
        $r.slat = Uniform-Bool $cpus 'SecondLevelAddressTranslationExtensions'
        $r.monitor_mode_extensions = Uniform-Bool $cpus 'VMMonitorModeExtensions'
    }
} catch { }
try {
    $filter = ($featureNames.Values | ForEach-Object { "Name='$_'" }) -join ' OR '
    $features = @(Get-CimInstance -ClassName Win32_OptionalFeature -Filter $filter -Property Name,InstallState -OperationTimeoutSec 10)
    foreach ($key in $featureNames.Keys) {
        $matches = @($features | Where-Object { $_.Name -ceq $featureNames[$key] })
        if ($matches.Count -eq 0) { $r.features[$key] = 'not_reported' }
        elseif ($matches.Count -eq 1 -and $null -ne $matches[0].InstallState) {
            $r.features[$key] = switch ([int]$matches[0].InstallState) { 1 {'enabled'} 2 {'disabled'} 3 {'absent'} default {'unknown'} }
        }
    }
} catch { }
$r.virtualbox_standard_marker = Find-StandardMarker @('Oracle\VirtualBox\VBoxManage.exe')
$r.vmware_standard_marker = Find-StandardMarker @('VMware\VMware Workstation\vmware.exe','VMware\VMware Player\vmplayer.exe')
$r | ConvertTo-Json -Depth 4 -Compress
