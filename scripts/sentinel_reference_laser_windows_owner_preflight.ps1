# Candidate only. Do not execute OwnerPreflight until separate owner approval.
# Plan/Fixture never touch installed executable files or trust stores.
[CmdletBinding()]
param(
    [ValidateSet('Plan', 'Fixture', 'OwnerPreflight')]
    [string] $Mode = 'Plan',
    [string] $PythonRoot = '',
    [switch] $ConfirmOwnerPreflight,
    [switch] $OwnerOfflineAssertion
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$MaxFileBytes = 32MB
$MaxTotalBytes = 96MB
$MaxSeconds = 10
$Roles = @(
    @{ Role='python_exe'; Relative='python.exe'; Dll=$false },
    @{ Role='python_dll'; Relative='python312.dll'; Dll=$true },
    @{ Role='ssl_module'; Relative='DLLs\_ssl.pyd'; Dll=$true },
    @{ Role='ctypes_module'; Relative='DLLs\_ctypes.pyd'; Dll=$true },
    @{ Role='crypto_dll'; Relative='DLLs\libcrypto-3.dll'; Dll=$true },
    @{ Role='ssl_dll'; Relative='DLLs\libssl-3.dll'; Dll=$true },
    @{ Role='system_crypt32'; Relative='Crypt32.dll'; Dll=$true }
)

function New-Report([string] $Reason) {
    return [ordered]@{
        decision='HOLD'; reason=$Reason; candidate_only=$true
        file_observation_complete=$false; files_observed=0
        python_executed=$false; runtime_version_verified=$false
        file_provenance_verified=$false; native_binding_authorized=$false
        certificate_store_accessed=$false; census_authorized=$false
        explicit_dll_loads=0; explicit_network_requests=0
        isolation_verified=$false; external_deadline_verified=$false
        listing_authorized=$false; download_authorized=$false
    }
}

function Get-PeFixtureHeader([byte[]] $Bytes, [bool] $ExpectDll) {
    # Conservative fixed prefix: not a PE loader, authenticator or full parser.
    if ($Bytes.Length -lt 256 -or $Bytes.Length -gt 4096) { throw 'header_size' }
    if ($Bytes[0] -ne 0x4d -or $Bytes[1] -ne 0x5a) { throw 'dos_magic' }
    $off = [BitConverter]::ToInt32($Bytes, 60)
    if ($off -lt 64 -or $off -gt ($Bytes.Length - 26)) { throw 'pe_offset' }
    if ([BitConverter]::ToUInt32($Bytes, $off) -ne 0x4550) { throw 'pe_magic' }
    if ([BitConverter]::ToUInt16($Bytes, $off + 4) -ne 0x8664) { throw 'machine' }
    $optional = [BitConverter]::ToUInt16($Bytes, $off + 20)
    if ($optional -lt 112 -or $optional -gt ($Bytes.Length - $off - 24)) { throw 'optional_size' }
    if ([BitConverter]::ToUInt16($Bytes, $off + 24) -ne 0x20b) { throw 'optional_magic' }
    $flags = [BitConverter]::ToUInt16($Bytes, $off + 22)
    if (($flags -band 2) -eq 0 -or ((($flags -band 0x2000) -ne 0) -ne $ExpectDll)) { throw 'image_flags' }
    return $true
}

function Get-CanonicalLocalPath([string] $Path) {
    # Reject UNC, devices, ADS, relative names, ambiguous normalization.
    if ($Path -notmatch '^[A-Za-z]:\\[^:]*$' -or
        $Path -match '[*?"<>|/]' -or $Path.Length -gt 240) { throw 'path_scope' }
    $parts = $Path.Substring(3).Split('\')
    foreach ($part in $parts) {
        if ([string]::IsNullOrEmpty($part) -or $part -eq '.' -or $part -eq '..' -or
            $part.EndsWith('.') -or $part.EndsWith(' ') -or
            $part -match '^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|$)') { throw 'path_segment' }
    }
    $full = [IO.Path]::GetFullPath($Path)
    if (-not [string]::Equals($Path, $full, [StringComparison]::OrdinalIgnoreCase)) { throw 'path_normalization' }
    return $full
}

function Assert-LocalResident([string] $Path, [bool] $IsDirectory) {
    # 0x441400 includes offline, reparse and recall attributes. No hydration.
    $driveRoot = [IO.Path]::GetPathRoot($Path)
    $drive = [IO.DriveInfo]::new($driveRoot)
    if ($drive.DriveType -ne [IO.DriveType]::Fixed) { throw 'drive_type' }
    $p = $Path
    $first = $true
    while ($null -ne $p) {
        $attributes = [IO.File]::GetAttributes($p)
        if (([long]$attributes -band 0x441400) -ne 0) { throw 'nonresident_or_reparse' }
        $directory = (($attributes -band [IO.FileAttributes]::Directory) -ne 0)
        if (($first -and $directory -ne $IsDirectory) -or (-not $first -and -not $directory)) {
            throw 'not_expected_type'
        }
        if ([string]::Equals($p, $driveRoot, [StringComparison]::OrdinalIgnoreCase)) { break }
        $p = [IO.Path]::GetDirectoryName($p)
        $first = $false
    }
    if ($null -eq $p) { throw 'ancestor_scope' }
}

function Read-BoundedImage([string] $Path, [bool] $ExpectDll, [long] $Remaining, $Clock) {
    Assert-LocalResident $Path $false
    if ($Clock.Elapsed.TotalSeconds -ge $MaxSeconds) { throw 'deadline' }
    $stream = $null
    $sha = $null
    try {
        # No inspection or execution of the DLL; ordinary file-byte read.
        $stream = [IO.File]::Open($Path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
        $size = $stream.Length
        if ($size -lt 256 -or $size -gt $MaxFileBytes -or $size -gt $Remaining) { throw 'file_budget' }
        $prefix = New-Object byte[] ([int][Math]::Min(4096, $size))
        $got = 0
        while ($got -lt $prefix.Length) {
            if ($Clock.Elapsed.TotalSeconds -ge $MaxSeconds) { throw 'deadline' }
            $n = $stream.Read($prefix, $got, $prefix.Length - $got)
            if ($n -le 0) { throw 'short_header' }
            $got += $n
        }
        [void](Get-PeFixtureHeader $prefix $ExpectDll)
        $stream.Position = 0
        $sha = [Security.Cryptography.SHA256]::Create()
        $buffer = New-Object byte[] 65536
        $remainingBytes = $size
        while ($remainingBytes -gt 0) {
            if ($Clock.Elapsed.TotalSeconds -ge $MaxSeconds) { throw 'deadline' }
            $n = $stream.Read($buffer, 0, [int][Math]::Min($buffer.Length, $remainingBytes))
            if ($n -le 0) { throw 'short_file' }
            [void]$sha.TransformBlock($buffer, 0, $n, $buffer, 0)
            $remainingBytes -= $n
        }
        [void]$sha.TransformFinalBlock([byte[]]@(), 0, 0)
        if ($stream.Length -ne $size -or $stream.ReadByte() -ne -1) { throw 'size_changed' }
        $digest = [BitConverter]::ToString($sha.Hash).Replace('-', '').ToLowerInvariant()
        # Metadata only; a version resource is not proof of executable identity.
        $version = [Diagnostics.FileVersionInfo]::GetVersionInfo($Path).ProductVersion
        if ($null -eq $version -or $version -notmatch '^[0-9]{1,6}(\.[0-9]{1,6}){1,4}$') { $version = $null }
        Assert-LocalResident $Path $false
        if ($Clock.Elapsed.TotalSeconds -ge $MaxSeconds) { throw 'deadline' }
        return [ordered]@{ bytes=$size; sha256=$digest; pe_x64=$true; version_resource=$version }
    } finally {
        if ($null -ne $sha) { $sha.Dispose() }
        if ($null -ne $stream) { $stream.Dispose() }
    }
}

function Invoke-PeFixture {
    $b = New-Object byte[] 4096
    $b[0]=0x4d; $b[1]=0x5a; $b[60]=64
    $b[64]=0x50; $b[65]=0x45; $b[68]=0x64; $b[69]=0x86
    $b[84]=240; $b[86]=2; $b[88]=11; $b[89]=2
    [void](Get-PeFixtureHeader $b $false)
    $b[87]=0x20
    [void](Get-PeFixtureHeader $b $true)
    $failed = 0
    foreach ($offset in @(0,60,64,68,84,86,88)) {
        $bad = [byte[]]$b.Clone()
        $bad[$offset] = 0
        if ($offset -eq 68) { $bad[$offset]=0x4c }
        try { [void](Get-PeFixtureHeader $bad $true) } catch { $failed++ }
    }
    if ($failed -ne 7) { throw 'fixture_mutation' }
    $pathRejects = 0
    foreach ($badPath in @('\\server\share\python', 'C:relative', 'C:\abc\..\python',
                           'C:\abc\file:stream', 'C:\abc\name.', 'C:\abc\NUL', 'C:\abc\*')) {
        try { [void](Get-CanonicalLocalPath $badPath) } catch { $pathRejects++ }
    }
    if ($pathRejects -ne 7) { throw 'fixture_path_mutation' }
    $r = New-Report 'synthetic_pe_fixture_complete'
    $r['synthetic_positive_cases']=2
    $r['synthetic_negative_cases']=$failed
    $r['synthetic_path_rejections']=$pathRejects
    return $r
}

$r = New-Report 'owner_preflight_not_authorized'
try {
    if ($Mode -eq 'Plan') {
        if ($PythonRoot -ne '' -or $ConfirmOwnerPreflight -or $OwnerOfflineAssertion) { throw 'plan_arguments' }
        $r = New-Report 'preflight_plan_only'
        $r['roles'] = @($Roles | ForEach-Object { $_.Role })
        $r['max_files']=7; $r['max_file_bytes']=$MaxFileBytes
        $r['max_total_bytes']=$MaxTotalBytes; $r['inner_seconds']=$MaxSeconds
    } elseif ($Mode -eq 'Fixture') {
        if ($PythonRoot -ne '' -or $ConfirmOwnerPreflight -or $OwnerOfflineAssertion) { throw 'fixture_arguments' }
        $r = Invoke-PeFixture
    } elseif ($ConfirmOwnerPreflight -and $OwnerOfflineAssertion -and $PythonRoot -ne '') {
        # Switches are owner assertions, not proof of consent or no egress.
        # The approved invocation is to be separately pinned and reviewed.
        $clock = [Diagnostics.Stopwatch]::StartNew()
        if (-not [Environment]::Is64BitProcess -or -not [Environment]::Is64BitOperatingSystem -or
            [Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) { throw 'platform' }
        $root = Get-CanonicalLocalPath $PythonRoot
        Assert-LocalResident $root $true
        $system = Get-CanonicalLocalPath ([Environment]::SystemDirectory)
        Assert-LocalResident $system $true
        $rows = @()
        $total = 0L
        foreach ($role in $Roles) {
            $parent = if ($role.Role -eq 'system_crypt32') { $system } else { $root }
            $path = Get-CanonicalLocalPath ([IO.Path]::Combine($parent, $role.Relative))
            $observation = Read-BoundedImage $path $role.Dll ($MaxTotalBytes - $total) $clock
            $total += $observation.bytes
            $observation['role']=$role.Role
            $rows += $observation
        }
        $r = New-Report 'local_file_observation_only'
        $r['file_observation_complete']=$true; $r['files_observed']=$rows.Count
        $r['observations']=$rows; $r['total_bytes']=$total
        $r['requested_python_product_version']='3.12.10'
        $r['python_product_version_matches']=($rows[0].version_resource -eq '3.12.10' -and
                                             $rows[1].version_resource -eq '3.12.10')
    }
} catch {
    # Never output exception details, paths, or partial fingerprints.
    $r = New-Report 'preflight_rejected_or_incomplete'
}
$r | ConvertTo-Json -Depth 6 -Compress
if ($r.reason -in @('preflight_plan_only','synthetic_pe_fixture_complete','local_file_observation_only')) { exit 0 }
exit 2
