# Windows-hosted CI only. No path parameter and no actual inventory read.
$ErrorActionPreference = "Stop"
if ($env:GITHUB_ACTIONS -cne "true" -or -not $env:RUNNER_TEMP) {
    throw "Native directory fixture requires the disposable Windows CI runner."
}
. (Join-Path $PSScriptRoot "inventory-local-storage-residency-candidate.ps1")
. (Join-Path $PSScriptRoot "inventory-local-storage-status-candidate.ps1")
Add-Type -Path (Join-Path $PSScriptRoot "inventory-native-directory-fixture.cs")
$count = [InventoryNativeDirectoryFixture]::RunParserTests()
if ($count -ne 11) { throw "Native parser fixture count mismatch." }
$observations = @([InventoryNativeDirectoryFixture]::RunOwnedFixture())
if ($observations.Count -ne 3) { throw "Native observation count mismatch." }
$names = @("fixture-a.bin", "fixture-b.bin", "fixture-c.bin")
$aliases = @("boden_property", "planned_harvest", "completed_harvest")
$lengths = @(0,3,7)
$root = "a" * 64
$at = "2026-12-20T20:00:00Z"
$rows = @()
$bindings = @()
$evidence = @()
for ($i = 0; $i -lt 3; $i++) {
    $item = $observations[$i]
    if ($item.Ordinal -ne $i -or $item.Length -ne $lengths[$i] -or
        $item.LastWriteUtc -cne "2025-01-02T03:04:05.0000000Z") {
        throw "Native synthetic metadata mismatch."
    }
    $rows += [pscustomobject]@{
        root_id=$root; relative_path=$names[$i]; size_bytes=$item.Length
        last_write_time_utc=$item.LastWriteUtc
    }
    $bindings += [pscustomobject]@{
        dataset_alias=$aliases[$i]; root_id=$root; relative_path=$names[$i]
    }
    $evidence += [pscustomobject]@{
        root_id=$root; relative_path=$names[$i]; size_bytes=$item.Length
        last_write_time_utc=$item.LastWriteUtc; report_generated_at_utc=$at
        attributes=$item.Attributes; attribute_source="directory_enumeration"; fixed_local_volume=$true
    }
}
$report = [pscustomobject]@{
    schema_version="2.1"; scan_mode="read-only"; generated_at_utc=$at
    inventory_status="complete"; discovery_complete=$true; hash_enabled=$false
    error_count=0; root_count=1; file_count=3
    roots=@([pscustomobject]@{ root_id=$root; status="complete"; file_count=3; error_count=0 })
    files=$rows
}
function Assert-NoAuthority($result) {
    if ($result.report_state -cne "metadata_ready" -or @($result.datasets).Count -ne 3) {
        throw "Native projection structure mismatch."
    }
    foreach ($entry in @($result) + @($result.datasets)) {
        if ($entry.file_read_authorized -isnot [bool] -or $entry.file_read_authorized -or
            $entry.physical_residency_verified -isnot [bool] -or $entry.physical_residency_verified) {
            throw "Unexpected authority or proof."
        }
    }
    $json = $result | ConvertTo-Json -Depth 6 -Compress
    if ($json -match 'fixture-[abc]|\.bin|relative_path|root_id|[a]{64}|RUNNER_TEMP') {
        throw "Synthetic path metadata leaked."
    }
}
$r = New-InventoryStatusProjectionCandidate -Report $report -Bindings $bindings -EvidenceRows $evidence -NowUtc $at
Assert-NoAuthority $r
if (@($r.datasets | Where-Object { $_.status -cne "local_candidate_hint" -or $_.candidate_count -ne 1 -or -not $_.scope_covered }).Count -ne 0) {
    throw "Native ordinary-attribute projection mismatch."
}
$r = New-InventoryStatusProjectionCandidate -Report $report -Bindings $bindings -EvidenceRows $null -NowUtc $at
Assert-NoAuthority $r
if (@($r.datasets | Where-Object { $_.status -cne "unknown" -or $_.reason -cne "residency_evidence_missing" }).Count -ne 0) {
    throw "Missing native observations promoted."
}
$evidence[0].attribute_source = "fileinfo_attributes"
$r = New-InventoryStatusProjectionCandidate -Report $report -Bindings $bindings -EvidenceRows $evidence -NowUtc $at
Assert-NoAuthority $r
if ($r.datasets[0].status -cne "unknown" -or $r.datasets[0].reason -cne "attribute_source_unverified" -or
    $r.datasets[1].status -cne "local_candidate_hint") {
    throw "Unverified observation source was accepted."
}
Write-Host "PASS: 11 bounded native-buffer parser cases; 3 synthetic directory observations, 3 projection cases; no child-file query or read authorization."
