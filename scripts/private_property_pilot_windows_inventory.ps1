# Read-only Windows host-floor and historical Boden metadata inventory.
# Not a trust, isolation, source-identity or pilot authorization decision.
[CmdletBinding()]
param(
    [string]$Workspace = $env:LOCALAPPDATA,
    [string]$CandidateFolder = ''
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$GiB = 1073741824L
$maxFiles = 5000

# Check drive type before touching a path; walk ancestors without traversing
# junctions, symbolic links or offline placeholders. Never open file contents.
function Get-LocalFolder([string]$Path) {
    if ($Path -notmatch '^[A-Za-z]:[\\/]') { throw 'not_local_absolute' }
    $full = [System.IO.Path]::GetFullPath($Path)
    if ($full -notmatch '^[A-Za-z]:\\' -or $full.Substring(2).Contains(':')) { throw 'not_local_absolute' }
    $drive = $full.Substring(0, 2)
    $disk = Get-CimInstance -ClassName Win32_LogicalDisk -Filter "DeviceID='$drive'" -Property DriveType,Size,FreeSpace -OperationTimeoutSec 10
    if ($null -eq $disk -or $disk.DriveType -ne 3) { throw 'not_fixed_drive' }
    $parent = $full.Substring(0, 3)
    $parts = @($full.Substring(3).Split('\\') | Where-Object { $_ -ne '' })
    foreach ($part in @('') + $parts) {
        if ($part -ne '') { $parent = Join-Path -Path $parent -ChildPath $part }
        $entry = Get-Item -LiteralPath $parent -Force
        if (-not $entry.PSIsContainer -or
            ($entry.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -or
            ($entry.Attributes -band [System.IO.FileAttributes]::Offline) -or
            ([int]$entry.Attributes -band 0x00440000)) {
            throw 'unsafe_directory'
        }
    }
    return @{ Folder = $full; Disk = $disk }
}

$result = [ordered]@{
    schema = 'property_windows_inventory_v1'
    platform = 'Windows'
    host = [ordered]@{ status = 'unavailable'; logical_cpu = $null; total_ram_bytes = $null; available_ram_bytes = $null; windows_version = $null }
    workspace = [ordered]@{ status = 'unavailable'; total_volume_bytes = $null; free_volume_bytes = $null }
    candidate = [ordered]@{ status = 'not_requested'; scanned_files = 0; name_hint_count = 0; historical_zip_size_count = 0; historical_gpkg_size_count = 0; skipped_reparse_or_offline = 0 }
    host_floor_met = $false
    dedicated_memory_limit_verified = $false
    dedicated_disk_quota_verified = $false
    offline_isolation_verified = $false
    historical_package_identity_verified = $false
    pilot_ready = $false
    verdict = 'inventory_only_no_go'
}

try {
    $cs = Get-CimInstance -ClassName Win32_ComputerSystem -Property NumberOfLogicalProcessors,TotalPhysicalMemory -OperationTimeoutSec 10
    $os = Get-CimInstance -ClassName Win32_OperatingSystem -Property Version,FreePhysicalMemory -OperationTimeoutSec 10
    if ($cs.NumberOfLogicalProcessors -le 0 -or $cs.TotalPhysicalMemory -le 0 -or
        $null -eq $os.FreePhysicalMemory -or $os.FreePhysicalMemory -lt 0 -or
        ([long]$os.FreePhysicalMemory * 1024L) -gt [long]$cs.TotalPhysicalMemory -or $os.Version -notmatch '^\d+\.\d+\.\d+$') { throw 'invalid_host' }
    $result.host = [ordered]@{
        status = 'observed'
        logical_cpu = [int]$cs.NumberOfLogicalProcessors
        total_ram_bytes = [long]$cs.TotalPhysicalMemory
        available_ram_bytes = [long]$os.FreePhysicalMemory * 1024L
        windows_version = [string]$os.Version
    }
} catch { $result.host.status = 'unavailable' }

try {
    $work = Get-LocalFolder $Workspace
    if ($work.Disk.Size -le 0 -or $null -eq $work.Disk.FreeSpace -or $work.Disk.FreeSpace -gt $work.Disk.Size) { throw 'invalid_disk' }
    $result.workspace = [ordered]@{
        status = 'observed_fixed_volume'
        total_volume_bytes = [long]$work.Disk.Size
        free_volume_bytes = [long]$work.Disk.FreeSpace
    }
} catch { $result.workspace.status = 'unavailable_or_rejected' }

if ($CandidateFolder -ne '') {
    try {
        $scope = Get-LocalFolder $CandidateFolder
        # Only immediate children of the explicitly chosen, physically local,
        # non-sync directory. No recursion, hashing, extraction or file opens.
        $files = @(Get-ChildItem -LiteralPath $scope.Folder -File -Force |
            Select-Object -First ($maxFiles + 1))
        if ($files.Count -gt $maxFiles) {
            $result.candidate.status = 'limit_exceeded_no_result'
        } else {
            foreach ($file in $files) {
                if (($file.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -or
                    ($file.Attributes -band [System.IO.FileAttributes]::Offline) -or
                    ([int]$file.Attributes -band 0x00440000)) {
                    $result.candidate.skipped_reparse_or_offline++
                    continue
                }
                $result.candidate.scanned_files++
                $ext = $file.Extension.ToLowerInvariant()
                if ($ext -notin @('.zip', '.gpkg')) { continue }
                if ($file.BaseName -match '(?i)2582|boden') { $result.candidate.name_hint_count++ }
                if ($ext -eq '.zip' -and $file.Length -eq 16967303L) { $result.candidate.historical_zip_size_count++ }
                if ($ext -eq '.gpkg' -and $file.Length -eq 43380736L) { $result.candidate.historical_gpkg_size_count++ }
            }
            $result.candidate.status = 'metadata_only_no_identity'
        }
    } catch {
        # No partial candidate counts, file names, exception text or paths.
        $result.candidate = [ordered]@{ status = 'unavailable_or_rejected'; scanned_files = 0; name_hint_count = 0; historical_zip_size_count = 0; historical_gpkg_size_count = 0; skipped_reparse_or_offline = 0 }
    }
}

$result.host_floor_met = (
    $result.host.status -eq 'observed' -and
    $result.workspace.status -eq 'observed_fixed_volume' -and
    $result.host.logical_cpu -ge 4 -and
    $result.host.total_ram_bytes -ge 8 * $GiB -and
    $result.workspace.free_volume_bytes -ge 8 * $GiB
)
$result | ConvertTo-Json -Depth 4 -Compress
