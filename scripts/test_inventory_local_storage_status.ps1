# Synthetic report, bindings and attribute observations, never a private report.
$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "inventory-local-storage-residency-candidate.ps1")
. (Join-Path $PSScriptRoot "inventory-local-storage-status-candidate.ps1")
$rootA = "a" * 64
$rootB = "b" * 64
$reportTime = "2026-12-20T20:00:00.0000000Z"
$writeTime = "2026-12-19T13:00:00.0000000Z"
$now = "2026-12-21T08:00:00Z"
$aliases = @("boden_property", "planned_harvest", "completed_harvest")
function New-ProjectionFixture {
    $rows = @(for ($n = 0; $n -lt 3; $n++) {
        [pscustomobject]@{
            root_id = $rootA
            relative_path = "private-fixture\private-candidate-$n.zip"
            size_bytes = [long](100 + $n)
            last_write_time_utc = $writeTime
            name = "private-fixture-name"
            sha256 = "synthetic-secret-never-return"
        }
    })
    $bindings = @(for ($n = 0; $n -lt 3; $n++) {
        [pscustomobject]@{
            dataset_alias = $aliases[$n]
            root_id = $rows[$n].root_id
            relative_path = $rows[$n].relative_path
        }
    })
    $flags = @(0x20, 0x40400, 0x400400)
    $evidence = @(for ($n = 0; $n -lt 3; $n++) {
        [pscustomobject]@{
            root_id = $rows[$n].root_id
            relative_path = $rows[$n].relative_path
            size_bytes = $rows[$n].size_bytes
            last_write_time_utc = $writeTime
            report_generated_at_utc = $reportTime
            attributes = $flags[$n]
            attribute_source = "directory_enumeration"
            fixed_local_volume = $true
        }
    })
    [pscustomobject]@{
        report = [pscustomobject]@{
            schema_version = "2.1"
            scan_mode = "read-only"
            generated_at_utc = $reportTime
            inventory_status = "complete"
            discovery_complete = $true
            hash_enabled = $false
            error_count = 0
            root_count = 1
            file_count = 3
            roots = @([pscustomobject]@{ root_id=$rootA; status="complete"; file_count=3; error_count=0 })
            files = $rows
        }
        bindings = $bindings
        evidence = $evidence
        now = $now
    }
}
function Invoke-Projection($fixture) {
    $result = New-InventoryStatusProjectionCandidate -Report $fixture.report -Bindings $fixture.bindings -EvidenceRows $fixture.evidence -NowUtc $fixture.now
    if (@($result).Count -ne 1 -or $result.schema_version -cne "status-candidate-1" -or
        $result.max_age_hours -ne 36 -or @($result.datasets).Count -ne 3 -or
        ($result.datasets.dataset_alias -join ",") -cne ($aliases -join ",")) {
        throw "Unexpected projection structure."
    }
    if ((@($result.PSObject.Properties.Name | Sort-Object) -join ",") -cne "datasets,file_read_authorized,max_age_hours,observed_at_utc,physical_residency_verified,reason,report_state,schema_version") {
        throw "Unexpected top-level field."
    }
    foreach ($entry in @($result) + @($result.datasets)) {
        if ($entry.file_read_authorized -isnot [bool] -or $entry.file_read_authorized -or
            $entry.physical_residency_verified -isnot [bool] -or $entry.physical_residency_verified) {
            throw "Unexpected authority or proof."
        }
    }
    foreach ($entry in $result.datasets) {
        if ((@($entry.PSObject.Properties.Name | Sort-Object) -join ",") -cne "candidate_count,dataset_alias,file_read_authorized,physical_residency_verified,reason,scope_covered,status") {
            throw "Unexpected dataset field."
        }
    }
    $json = $result | ConvertTo-Json -Depth 6 -Compress
    if ($json -match 'private-fixture|private-candidate|synthetic-secret|relative_path|root_id|sha256|[ab]{64}|\.zip') {
        throw "Private fixture metadata leaked."
    }
    if ($json.Length -gt 4096) { throw "Status exceeds fixture size budget." }
    return $result
}
function Assert-Unknown($result, $reason) {
    if ($result.report_state -cne "unknown" -or $result.reason -cne $reason) {
        throw "Expected global unknown: $reason."
    }
    foreach ($d in $result.datasets) {
        if ($d.status -cne "unknown" -or $d.reason -cne $reason -or $null -ne $d.candidate_count -or $d.scope_covered) {
            throw "Invalid global suppression: $reason."
        }
    }
}
function Assert-First($result, $reason, $count, $scope) {
    $d = $result.datasets[0]
    if ($result.report_state -cne "metadata_ready" -or $d.status -cne "unknown" -or $d.reason -cne $reason -or
        $d.candidate_count -ne $count -or $d.scope_covered -ne $scope) {
        throw "Expected dataset unknown: $reason."
    }
}
# Positive fixture decoded from JSON just as current inventory schema is.
$f = New-ProjectionFixture
$f = $f | ConvertTo-Json -Depth 10 | ConvertFrom-Json
$r = Invoke-Projection $f
if ($r.report_state -cne "metadata_ready" -or $r.observed_at_utc -cne $reportTime -or
    ($r.datasets.status -join ",") -cne "local_candidate_hint,remote_or_virtual_hint,not_fully_local_hint" -or
    @($r.datasets | Where-Object { $_.candidate_count -ne 1 -or -not $_.scope_covered }).Count -ne 0) {
    throw "Positive fixture assertion failed."
}
$count = 1
# Exact inclusive 36-hour age boundary; stale immediately after it.
$f = New-ProjectionFixture; $f.now = "2026-12-22T08:00:00Z"
if ((Invoke-Projection $f).report_state -cne "metadata_ready") { throw "Age boundary failed." }
$count++
$cases = @(
    @{ R="stale_report"; M={ param($f) $f.now="2026-12-22T08:00:00.0000001Z" } },
    @{ R="future_report"; M={ param($f) $f.now="2026-12-20T19:59:59Z" } },
    @{ R="invalid_reference_time"; M={ param($f) $f.now="2026-12-21T08:00:00+00:00" } },
    @{ R="invalid_report_time"; M={ param($f) $f.report.generated_at_utc="2026-02-30T00:00:00Z" } },
    @{ R="report_unavailable"; M={ param($f) $f.report=$null } },
    @{ R="unsupported_report"; M={ param($f) $f.report.schema_version="2.0" } },
    @{ R="incomplete_or_unsupported_inventory"; M={ param($f) $f.report.inventory_status="partial" } },
    @{ R="incomplete_or_unsupported_inventory"; M={ param($f) $f.report.discovery_complete=$false } },
    @{ R="incomplete_or_unsupported_inventory"; M={ param($f) $f.report.hash_enabled=$true } },
    @{ R="incomplete_or_unsupported_inventory"; M={ param($f) $f.report.error_count=1 } },
    @{ R="inventory_count_mismatch"; M={ param($f) $f.report.file_count=4 } },
    @{ R="inventory_count_mismatch"; M={ param($f) $f.report.file_count="3" } },
    @{ R="inventory_count_mismatch"; M={ param($f) $f.report.root_count=65 } },
    @{ R="invalid_inventory_scope"; M={ param($f) $f.report.roots[0].status="partial" } },
    @{ R="invalid_inventory_scope"; M={ param($f) $f.report.roots+=@($f.report.roots[0]); $f.report.root_count=2 } },
    @{ R="invalid_inventory_row"; M={ param($f) $f.report.files[0].root_id=$rootB } },
    @{ R="invalid_inventory_row"; M={ param($f) $f.report.files[0].relative_path="..\private-fixture.zip" } },
    @{ R="duplicate_inventory_identity"; M={ param($f) $f.report.files[1].relative_path=$f.report.files[0].relative_path.ToUpperInvariant() } },
    @{ R="root_count_mismatch"; M={ param($f) $f.report.roots[0].file_count=4 } },
    @{ R="invalid_binding"; M={ param($f) $f.bindings[0].dataset_alias="private-fixture" } },
    @{ R="invalid_binding"; M={ param($f) $f.bindings[1].relative_path=$f.bindings[0].relative_path } },
    @{ R="invalid_binding"; M={ param($f) $f.bindings[0].relative_path="C:\private-fixture.zip" } },
    @{ R="invalid_binding"; M={ param($f) $f.bindings[0].relative_path="a\\b" } },
    @{ R="invalid_evidence_set"; M={ param($f) $f.evidence[1]=$f.evidence[0] } },
    @{ R="invalid_evidence_set"; M={ param($f) $f.evidence[0].relative_path="private-fixture\other.zip" } }
)
foreach ($case in $cases) {
    $f = New-ProjectionFixture
    & $case.M $f
    Assert-Unknown (Invoke-Projection $f) $case.R
    $count++
}
$f = New-ProjectionFixture; $f.bindings[0].root_id=$rootB; $f.evidence=$f.evidence[1..2]
Assert-First (Invoke-Projection $f) "scope_not_covered" $null $false; $count++
$f = New-ProjectionFixture; $f.report.files=$f.report.files[1..2]; $f.report.file_count=2; $f.report.roots[0].file_count=2
Assert-First (Invoke-Projection $f) "candidate_not_observed" 0 $true; $count++
$f = New-ProjectionFixture; $f.evidence=$null
Assert-First (Invoke-Projection $f) "residency_evidence_missing" 1 $true; $count++
$f = New-ProjectionFixture; $f.evidence=@()
Assert-First (Invoke-Projection $f) "residency_evidence_missing" 1 $true; $count++
$f = New-ProjectionFixture; $f.evidence[0].report_generated_at_utc="2026-12-19T20:00:00Z"
Assert-First (Invoke-Projection $f) "residency_evidence_mismatch" 1 $true; $count++
$f = New-ProjectionFixture; $f.evidence[0].last_write_time_utc="2026-12-18T13:00:00Z"
Assert-First (Invoke-Projection $f) "residency_evidence_mismatch" 1 $true; $count++
$f = New-ProjectionFixture; $f.evidence[0].size_bytes=101
Assert-First (Invoke-Projection $f) "residency_evidence_mismatch" 1 $true; $count++
$f = New-ProjectionFixture; $f.evidence[0].relative_path=$f.evidence[0].relative_path.ToUpperInvariant()
Assert-First (Invoke-Projection $f) "residency_evidence_mismatch" 1 $true; $count++
$f = New-ProjectionFixture; $f.evidence[0].attribute_source="fileinfo_attributes"
Assert-First (Invoke-Projection $f) "attribute_source_unverified" 1 $true; $count++
$f = New-ProjectionFixture; $f.evidence[0].fixed_local_volume=$false
Assert-First (Invoke-Projection $f) "fixed_local_volume_unverified" 1 $true; $count++
$f = New-ProjectionFixture; $f.evidence[0].attributes=0x180000
Assert-First (Invoke-Projection $f) "pin_state_conflict" 1 $true; $count++
Write-Host "PASS: $count synthetic inventory status projection cases; no path leakage, proof or read authority."
