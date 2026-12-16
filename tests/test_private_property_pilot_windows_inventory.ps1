# Self-contained Windows CI; no Pester, network or real property data.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$script = Join-Path $PSScriptRoot '../scripts/private_property_pilot_windows_inventory.ps1'
$tmp = Join-Path ([System.IO.Path]::GetTempPath()) ('invented-inventory-' + [guid]::NewGuid().ToString('N'))
function Assert([bool]$Condition, [string]$Message) {
    if (-not $Condition) { throw $Message }
}
try {
    New-Item -ItemType Directory -Path $tmp | Out-Null
    # Invented fixtures only; names and file lengths are not file identity.
    $f = Join-Path $tmp 'invented-boden-2582.zip'
    $stream = [System.IO.File]::Open($f, [System.IO.FileMode]::CreateNew)
    try { $stream.SetLength(16967303L) } finally { $stream.Dispose() }
    Set-Content -LiteralPath (Join-Path $tmp 'candidate-2582.gpkg') -Value 'invented'
    New-Item -ItemType Directory -Path (Join-Path $tmp 'nested') | Out-Null
    Set-Content -LiteralPath (Join-Path $tmp 'nested/2582.zip') -Value 'ignored'
    $raw = & $script -Workspace $tmp -CandidateFolder $tmp
    $r = $raw | ConvertFrom-Json
    Assert ($r.host.status -eq 'observed') 'host census not observed'
    Assert ($r.workspace.status -eq 'observed_fixed_volume') 'fixed volume not observed'
    Assert ($r.candidate.status -eq 'metadata_only_no_identity') 'candidate scope rejected'
    Assert ($r.candidate.scanned_files -eq 2) 'not a direct child-only inventory'
    Assert ($r.candidate.name_hint_count -eq 2) 'wrong filename hints'
    Assert ($r.candidate.historical_zip_size_count -eq 1) 'wrong historical size hint'
    Assert ($r.candidate.historical_gpkg_size_count -eq 0) 'unexpected historical GPKG size'
    Assert (-not $r.pilot_ready -and -not $r.historical_package_identity_verified -and -not $r.offline_isolation_verified -and -not $r.dedicated_disk_quota_verified -and -not $r.dedicated_memory_limit_verified) 'inventory cannot authorize'
    Assert ($raw -notmatch 'invented-boden|candidate-2582|invented-inventory|nested') 'private file/path disclosed'
    $none = (& $script -Workspace $tmp | ConvertFrom-Json)
    Assert ($none.candidate.status -eq 'not_requested') 'implicit scan'
    $bad = (& $script -Workspace $tmp -CandidateFolder '..' | ConvertFrom-Json)
    Assert ($bad.candidate.status -eq 'unavailable_or_rejected' -and $bad.candidate.scanned_files -eq 0 -and -not $bad.pilot_ready) 'relative scope accepted'
    $badWorkspace = (& $script -Workspace '..' | ConvertFrom-Json)
    Assert ($badWorkspace.workspace.status -eq 'unavailable_or_rejected' -and -not $badWorkspace.host_floor_met) 'unknown workspace floor accepted'
    'PASS: local metadata, scope, redaction, no automatic approval'
} finally {
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
}
